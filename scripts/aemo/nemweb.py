"""Polite access to NEMWEB: HTTP with a named User-Agent, directory listings, streamed downloads,
partial (range) reads of remote zips, and the monthly archive's file names.

If NEMWEB refuses a request (HTTP 401, 403 or 429), Refused is raised at once and the caller stops.
Nothing here tries to get round a refusal.
"""
from __future__ import annotations

import io
import re
import shutil
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime

HOST = "https://nemweb.com.au/"
USER_AGENT = "nem2050-explorer/aemo-data (+https://github.com/izy/nem2050-explorer)"
REFUSED = {401, 403, 429}

LISTING_ROW = re.compile(
    r"(\w+day, \w+ \d+, \d{4})\s+(\d+:\d+\s*[AP]M)\s+(&lt;dir&gt;|<dir>|\d+)\s+<A HREF=\"([^\"]+)\">([^<]+)</A>",
    re.I,
)


class Refused(Exception):
    def __init__(self, url: str, code: int):
        super().__init__(f"NEMWEB refused {url} (HTTP {code})")
        self.url, self.code = url, code


@dataclass(frozen=True)
class Listed:
    name: str
    url: str
    size: int | None  # None for a folder
    when: datetime  # NEMWEB's own clock (market time)


def _open(url: str, headers: dict | None = None, timeout: int = 120):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    return urllib.request.urlopen(req, timeout=timeout)


def get(url: str, headers: dict | None = None, tries: int = 3) -> bytes:
    """GET a whole response. Refusals raise Refused; 404 raises HTTPError; network errors retry."""
    last = None
    for attempt in range(tries):
        try:
            with _open(url, headers) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in REFUSED:
                raise Refused(url, e.code) from None
            if e.code == 404:
                raise
            last = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"could not fetch {url}: {last}")


def download(url: str, path: str, tries: int = 3) -> int:
    """Stream a URL to a file; returns its size."""
    last = None
    for attempt in range(tries):
        try:
            with _open(url) as resp, open(path, "wb") as out:
                shutil.copyfileobj(resp, out, 1 << 20)
                return out.tell()
        except urllib.error.HTTPError as e:
            if e.code in REFUSED:
                raise Refused(url, e.code) from None
            if e.code == 404:
                raise
            last = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"could not download {url}: {last}")


def parse_listing(html: str, folder_url: str) -> list[Listed]:
    out = []
    for day, clock, size, href, name in LISTING_ROW.findall(html):
        when = datetime.strptime(f"{day} {clock}", "%A, %B %d, %Y %I:%M %p")
        if href.startswith("http"):
            url = href
        elif href.startswith("/"):
            url = HOST.rstrip("/") + href
        else:
            url = folder_url + href
        out.append(Listed(name.strip(), url, int(size) if size.isdigit() else None, when))
    return out


def list_folder(url: str, fetch=get) -> list[Listed]:
    return parse_listing(fetch(url).decode("utf-8", "replace"), url)


# The monthly archive (MMSDM)

def mmsdm_month_url(base: str, year: int, month: int) -> str:
    return f"{base}{year}/MMSDM_{year}_{month:02d}/MMSDM_Historical_Data_SQLLoader/DATA/"


def mmsdm_whole_month_zip(base: str, year: int, month: int) -> str:
    return f"{base}{year}/MMSDM_{year}_{month:02d}.zip"


def mmsdm_table_of(name: str) -> tuple[str, int] | None:
    """(table, part) from an archive file name, in either naming (Aug 2024 on, or before)."""
    m = re.match(r"^PUBLIC_ARCHIVE#(.+?)#FILE(\d+)#\d{12}\.zip$", name, re.I)
    if m:
        return m.group(1).upper(), int(m.group(2))
    m = re.match(r"^PUBLIC_DVD_(.+?)_\d{12}(?:_v\d+)?\.zip$", name, re.I)
    if m:
        t = m.group(1).upper()
        n = re.match(r"^(.*[A-Z_])(\d)$", t)  # BIDPEROFFER1, P5MIN_CONSTRAINTSOLUTION2: numbered parts
        if n:
            return n.group(1), int(n.group(2))
        return t, 1
    return None


def quote_path(url: str) -> str:
    return url.replace("#", "%23")


class RangeFile(io.RawIOBase):
    """A seekable, read-only view of a remote file using HTTP range requests (for zip directories)."""

    def __init__(self, url: str, size: int, fetch_range=None):
        self.url, self.size, self.pos = url, size, 0
        self.fetch_range = fetch_range or self._fetch_range
        self.requests = 0

    def _fetch_range(self, start: int, end: int) -> bytes:
        return get(quote_path(self.url), headers={"Range": f"bytes={start}-{end}"})

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(b), self.size) - 1
        data = self.fetch_range(self.pos, end)
        self.requests += 1
        b[: len(data)] = data
        self.pos += len(data)
        return len(data)


_REMOTE_ZIPS: dict = {}


def _remote_zip(url: str, size: int, fetch_range=None) -> zipfile.ZipFile:
    """A remote zip opened once per run (its directory read with a few range requests)."""
    k = (url, size, id(fetch_range))
    if k not in _REMOTE_ZIPS:
        _REMOTE_ZIPS.clear()  # one month's zip at a time
        rf = RangeFile(url, size, fetch_range)
        _REMOTE_ZIPS[k] = zipfile.ZipFile(io.BufferedReader(rf, buffer_size=1 << 20))
    return _REMOTE_ZIPS[k]


def remote_zip_names(url: str, size: int, fetch_range=None) -> list[str]:
    return [i.filename for i in _remote_zip(url, size, fetch_range).infolist()]


def read_remote_member(url: str, size: int, member_suffix: str, fetch_range=None) -> tuple[str, bytes]:
    """Read one member of a remote zip (found by the end of its name) without downloading the rest."""
    zf = _remote_zip(url, size, fetch_range)
    matches = [i for i in zf.infolist() if i.filename.upper().endswith(member_suffix.upper())]
    if len(matches) != 1:
        raise FileNotFoundError(f"{member_suffix}: {len(matches)} matches in {url}")
    return matches[0].filename, zf.read(matches[0])
