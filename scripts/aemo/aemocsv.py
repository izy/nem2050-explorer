"""Split AEMO's multi-table CSV files into one plain CSV per table.

An AEMO file has comment rows (C), then for each table an information row (I: report, sub-type,
version, then the column names) followed by its data rows (D: the same three prefixes, then the
values). One file can hold several tables, and NEMWEB zips can hold more zips. A quoted text field
can run over several lines, so rows are read until their quotes balance.

The splitter copies data rows through as text (it does not parse values), so it is fast and keeps
AEMO's values exactly; DuckDB types them when it writes Parquet (store.py).
"""
from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass, field
from typing import BinaryIO, Iterable, Iterator


@dataclass
class TablePart:
    """One table found in a source: its identity, columns and where its rows were written."""

    report: str
    subtype: str
    version: int
    columns: list[str]
    path: str
    rows: int = 0
    members: list[str] = field(default_factory=list)

    @property
    def irow(self) -> tuple[str, str]:
        return (self.report.upper(), self.subtype.upper())


def iter_members(data: bytes | BinaryIO, name: str) -> Iterator[tuple[str, BinaryIO]]:
    """Yield (member name, binary stream) for every CSV in a file or zip, recursing into inner zips."""
    if name.lower().endswith(".zip"):
        zf = zipfile.ZipFile(data if not isinstance(data, bytes) else io.BytesIO(data))
        for info in zf.infolist():
            if info.is_dir():
                continue
            if info.filename.lower().endswith(".zip"):
                yield from iter_members(zf.read(info), info.filename)
            else:
                yield info.filename, zf.open(info)
    else:
        yield name, (io.BytesIO(data) if isinstance(data, bytes) else data)


def logical_lines(stream: BinaryIO) -> Iterator[str]:
    """Lines of a CSV, joining physical lines while a quoted field is still open."""
    text = io.TextIOWrapper(stream, encoding="latin-1", newline="")
    pending = None
    for line in text:
        line = line.rstrip("\r\n")
        if pending is not None:
            pending = pending + "\n" + line
            if pending.count('"') % 2 == 0:
                yield pending
                pending = None
            continue
        if line.count('"') % 2:
            pending = line
            continue
        yield line
    if pending is not None:
        yield pending


def split_fields_prefix(line: str, n: int = 4) -> list[str]:
    """The first n comma-separated fields of a row (AEMO never quotes these) and the rest."""
    parts = line.split(",", n)
    return parts


def split(sources: Iterable[tuple[str, bytes | BinaryIO]], outdir: str,
          want: set[tuple[str, str]] | None = None) -> dict[tuple[str, str, int, tuple[str, ...]], TablePart]:
    """Split sources into outdir/<REPORT>__<SUBTYPE>__v<VERSION>__<n>.csv, one per table, version and
    column list (AEMO sometimes ships the same version with different columns in different reports,
    for example BIDDAYOFFER_D v3 without MR_FACTOR in the daily bid files).

    Each output file starts with a header row of the table's own column names, then its data rows
    without the four prefix fields. `want` limits the output to these (report, subtype) pairs.
    """
    os.makedirs(outdir, exist_ok=True)
    parts: dict[tuple[str, str, int, tuple[str, ...]], TablePart] = {}
    handles: dict[tuple[str, str, int, tuple[str, ...]], io.TextIOWrapper] = {}
    try:
        for name, data in sources:
            for member, stream in iter_members(data, name):
                current = None
                for line in logical_lines(stream):
                    if not line:
                        continue
                    tag = line[:2]
                    if tag == "I,":
                        f = split_fields_prefix(line)
                        if len(f) < 5:
                            current = None
                            continue
                        # Older files leave a table's second name blank where newer ones say NULL
                        # (GENCONDATA until at least 2012): read both as NULL.
                        report, subtype, version = f[1].strip().upper(), f[2].strip().upper() or "NULL", int(f[3])
                        if want is not None and (report, subtype) not in want:
                            current = None
                            continue
                        columns = tuple(c.strip().upper() for c in f[4].split(","))
                        key = (report, subtype, version, columns)
                        part = parts.get(key)
                        if part is None:
                            n = sum(1 for k in parts if k[:3] == key[:3])
                            path = os.path.join(outdir, f"{report}__{subtype}__v{version}__{n}.csv")
                            part = TablePart(report, subtype, version, list(columns), path)
                            parts[key] = part
                            h = open(path, "w", encoding="latin-1", newline="")
                            h.write(",".join(columns) + "\n")
                            handles[key] = h
                        if member not in part.members:
                            part.members.append(member)
                        current = key
                    elif tag == "D," and current is not None:
                        f = split_fields_prefix(line)
                        if len(f) == 5:
                            handles[current].write(f[4] + "\n")
                            parts[current].rows += 1
                    # C rows (comments, END OF REPORT) and anything else are skipped
    finally:
        for h in handles.values():
            h.close()
    return parts
