"""The data site's images for sharing (scripts/display/build.py and setters.py call these): PNGs that a link
preview or another page can show, each with its headline, its date, NEM time and AEMO's credit in the image.

  - img/day/latest.png and img/day/<date>.png: the NEM's latest complete day, output by fuel across the five
    regions every 5 minutes, stacked, rooftop solar on top and charging below zero.
  - img/setters/latest.png and img/setters/<month>.png: who set the price in a month across the NEM, by fuel
    (the five regions' shares averaged).

Fuels and regions only, never a company. The site's own colours and font (Montserrat, from the site's woff2
files) on the site's dark ground, 1200 by 630 pixels, the size link previews use.

    png = day_image({region: day_file, ...}, built_at)
    png = setters_image(month_file)
"""
from __future__ import annotations

import io
import os
from datetime import date

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FONTS = os.path.join(ROOT, "nemdata", "public", "assets", "fonts")
GROUND, TEXT, MUTED, RULE, BRAND = "#0d0f10", "#f1f3f4", "#a9b1b6", "#2b3338", "#f5b335"
# The same colours as the pages (nemdata/public/assets/palette.js); a figure for two kinds is striped in both.
COLOUR = {"brown_coal": "#8B4513", "black_coal": "#666666", "gas": "#FFA500", "hydro": "#4682B4", "wind": "#008000", "solar": "#FFFF00",
          "rooftop": "#FFF799", "battery": "#00FFFF", "battery_charging": "#009999", "pumping": "#66C2C2", "load": "#06C2C2",
          "basslink": "#600060", "other": "#B9C2C8"}
BOTH = {"coal": ("black_coal", "brown_coal"), "charging": ("battery_charging", "pumping")}
EDGED = {"brown_coal", "basslink"}  # too dark for the ground on their own: a thin light edge
BROWN = ("VIC1", "SA1")             # every coal station there burns brown coal, and black in New South Wales and Queensland
# The figures in a day's file, bottom of the stack first, and the layers drawn from them.
STACK = [("coal", "Coal"), ("gas", "Gas"), ("hydro", "Hydro"), ("other", "Other"), ("battery", "Batteries"), ("wind", "Wind"),
         ("solar", "Solar farms"), ("rooftop", "Rooftop solar")]
LAYERS = [("black_coal", "Black coal"), ("brown_coal", "Brown coal"), ("gas", "Gas"), ("hydro", "Hydro (incl. pumped)"), ("other", "Other"),
          ("battery", "Batteries generating"), ("wind", "Wind"), ("solar", "Solar farms"), ("rooftop", "Rooftop solar")]
SETTERS = {"coal": "Coal", "gas": "Gas", "hydro": "Hydro (incl. pumped)", "other": "Other", "battery": "Batteries generating", "wind": "Wind",
           "solar": "Solar farms", "basslink": "Basslink", "charging": "Charging and pumping", "loads": "Other loads"}
OFFERS = {"coal": "Coal offers", "gas": "Gas offers", "hydro": "Hydro offers", "other": "Other generators' offers",
          "battery": "Battery offers", "wind": "Wind farm offers", "solar": "Solar farm offers", "basslink": "Basslink's offers",
          "charging": "Offers to charge batteries or pump water", "loads": "Other loads' offers"}
from .build import CREDIT  # one credit wording everywhere
SITE = "nemdata.gencost2050.au"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_FONT: dict[str, str] = {}


def font() -> str:
    """The site's Montserrat, converted once from its woff2 files for matplotlib; DejaVu Sans if that fails."""
    if "family" in _FONT:
        return _FONT["family"]
    family = "DejaVu Sans"
    try:
        import tempfile

        from fontTools.ttLib import TTFont
        from matplotlib import font_manager

        out = tempfile.mkdtemp(prefix="nemfonts-")
        for w, style in (("300", "Light"), ("400", "Regular"), ("600", "SemiBold")):
            f = TTFont(os.path.join(FONTS, f"montserrat-latin-{w}-normal.woff2"))
            f.flavor = None
            # The subset files all call themselves "Montserrat Thin"; name each by its own weight.
            names = f["name"]
            for rec in list(names.names):
                if rec.nameID in (1, 2, 4, 6, 16, 17):
                    names.removeNames(nameID=rec.nameID)
            for nid, text in ((1, "Montserrat"), (2, style), (4, f"Montserrat {style}"), (6, f"Montserrat-{style}"), (16, "Montserrat"), (17, style)):
                names.setName(text, nid, 3, 1, 0x409)
            f["OS/2"].usWeightClass = int(w)
            path = os.path.join(out, f"montserrat-{w}.ttf")
            f.save(path)
            font_manager.fontManager.addfont(path)
        family = "Montserrat"
    except Exception:  # noqa: BLE001 - the image still draws, in matplotlib's own font
        pass
    _FONT["family"] = family
    return family


def paint(kind: str) -> dict:
    """A shape's fill for matplotlib: its colour, or for two kinds in one figure the first kind's with the other's stripes."""
    a, b = BOTH.get(kind, (kind, None))
    out = {"facecolor": COLOUR.get(a, MUTED), "linewidth": 0}
    if b:
        return {**out, "hatch": "////", "edgecolor": COLOUR[b]}
    return {**out, "edgecolor": TEXT, "linewidth": 0.6} if kind in EDGED else out


def figure():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": font(), "text.color": TEXT, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "hatch.linewidth": 4.0})
    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=GROUND)
    return plt, fig


def png(plt, fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=GROUND, dpi=100)
    plt.close(fig)
    return buf.getvalue()


def words(fig, title: str, sub: str, words_line: str = "") -> None:
    import textwrap

    fig.text(0.04, 0.945, "\n".join(textwrap.wrap(title, 78)), fontsize=19, color=BRAND, va="top", fontweight=400, linespacing=1.3)
    fig.text(0.04, 0.80, sub, fontsize=11.5, color=MUTED, va="top")
    a, b = CREDIT.split("Calculations:", 1)
    foot = f"{a.strip()}\nCalculations:{b}  {SITE}"
    fig.text(0.04, 0.03, foot, fontsize=8.2, color=MUTED, va="bottom", linespacing=1.35)
    if words_line:
        fig.text(0.04, 0.095, words_line, fontsize=10, color=TEXT, va="bottom")


def day_words(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.strftime('%A')} {d.day} {MONTHS[d.month - 1]} {d.year}"


def nem_day(days: dict[str, dict]) -> dict:
    """The five regions' day files added up: output by fuel (5-minute; `layers` has black and brown coal apart), rooftop
    solar (half-hourly, held for each 5 minutes) and charging. Intervals with no output figures in any region stay empty."""
    n = 288
    out = {k: [0.0] * n for k, _ in STACK}
    brown = [0.0] * n
    gap = [False] * n
    charging = [0.0] * n
    roof = all(d.get("rooftop_solar") and len(d["rooftop_solar"].get("mw") or []) == 48 for d in days.values())
    for d in days.values():
        for i in range(n):
            vals = [d["output"][k][i] for k, _ in STACK if k != "rooftop"]
            if any(v is None for v in vals) or d["charging"][i] is None:
                gap[i] = True
                continue
            for (k, _), v in zip([s for s in STACK if s[0] != "rooftop"], vals):
                out[k][i] += v
            if d["region"] in BROWN:
                brown[i] += d["output"]["coal"][i]
            charging[i] += d["charging"][i]
            if roof:
                out["rooftop"][i] += d["rooftop_solar"]["mw"][i // 6] or 0.0
    layers = {**out, "black_coal": [c - b for c, b in zip(out["coal"], brown)], "brown_coal": brown}
    return {"out": out, "layers": layers, "charging": charging, "gap": gap, "roof": roof}


def day_headline(nem: dict, day: str) -> str:
    keys = [k for k, _ in STACK if nem["roof"] or k != "rooftop"]
    energy = {k: sum(v for v, g in zip(nem["out"][k], nem["gap"]) if not g) for k in keys}
    total = sum(energy.values()) or 1.0
    pct = {k: 100 * v / total for k, v in energy.items()}
    top = max(keys, key=lambda k: pct[k])
    label = dict(STACK)
    lead = {"other": "Other sources", "solar": "Solar farms"}.get(top, label[top])
    ws = pct["wind"] + pct["solar"] + (pct.get("rooftop", 0.0) if nem["roof"] else 0.0)
    ws_name = "wind and solar (rooftops included)" if nem["roof"] else "wind and solar farms"
    together = " together" if top in ("wind", "solar", "rooftop") else ""
    return f"{lead} made {pct[top]:.0f}% and {ws_name}{together} {ws:.0f}% of the power generated in the NEM on {day_words(day)}."


def day_image(days: dict[str, dict]) -> tuple[bytes, str]:
    """The NEM's day as a PNG, and its headline (for alt text)."""
    any_day = next(iter(days.values()))
    day = any_day["date"]
    nem = nem_day(days)
    headline = day_headline(nem, day)
    plt, fig = figure()
    ax = fig.add_axes([0.07, 0.15, 0.9, 0.53], facecolor=GROUND)
    x = [i + 1 for i in range(288)]  # interval ends, in 5-minute steps from midnight
    keys = [s for s in LAYERS if nem["roof"] or s[0] != "rooftop"]
    import math

    clean = [[0.0 if g else v / 1000 for v, g in zip(nem["layers"][k], nem["gap"])] for k, _ in keys]
    base = [0.0] * 288
    for (k, _), y in zip(keys, clean):
        above = [a + b for a, b in zip(base, y)]
        ax.fill_between(x, above, base, **paint(k))
        base = above
    ax.fill_between(x, [0.0 if g else c / 1000 for c, g in zip(nem["charging"], nem["gap"])], 0, **paint("charging"))
    for i, g in enumerate(nem["gap"]):
        if g:
            ax.axvspan(i + 0.5, i + 1.5, color="#3a4045", linewidth=0)
    top = max(sum(c[i] for c in clean) for i in range(288))
    bottom = min(min(c / 1000 for c in nem["charging"]), 0.0)
    step = 5 if top < 30 else 10
    ax.set_ylim(math.floor(bottom / 5) * 5 if bottom < 0 else 0, math.ceil(top / step) * step)
    ax.set_xlim(0, 288)
    ax.set_xticks([36, 72, 108, 144, 180, 216, 252], ["3 am", "6 am", "9 am", "noon", "3 pm", "6 pm", "9 pm"])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}".replace("-", "−")))
    ax.grid(axis="y", color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.tick_params(length=0, labelsize=11)
    ax.set_ylabel("GW", fontsize=11)
    # The key, above the chart in the stack's order, on a second row where the first is full.
    xk, yk = 0.07, 0.748
    for k, label in keys + [("charging", "Charging and pumping (below zero)")]:
        t = fig.text(xk + 0.015, yk, label, fontsize=10, color=TEXT, va="center")
        fig.canvas.draw()
        if t.get_window_extent().x1 / fig.bbox.width > 0.97:
            xk, yk = 0.07, yk - 0.036
            t.set_position((xk + 0.015, yk))
            fig.canvas.draw()
        fig.patches.append(plt.Rectangle((xk, yk - 0.01), 0.011, 0.021, transform=fig.transFigure, **paint(k)))
        xk = t.get_window_extent().x1 / fig.bbox.width + 0.018
    words(fig, headline, f"Output by fuel across the five NEM regions, every 5 minutes, {day_words(day)}. NEM time (AEST, no daylight saving).")
    return png(plt, fig), headline


def setters_headline(doc: dict) -> str:
    nem = (doc.get("regions") or {}).get("all") or {}
    share = nem.get("share") or {}
    m = doc["month"]
    when = f"{MONTHS[int(m[5:7]) - 1]} {m[:4]}"
    if not share:
        return f"Who set the price across the NEM in {when}: no figures on hand."
    top = max(share, key=share.get)
    what = OFFERS.get(top, f"{top} offers")
    return f"{what} set the price most often across the NEM in {when}: in {share[top]:.1f}% of 5-minute intervals, on average over the five regions."


def setters_image(doc: dict) -> tuple[bytes, str]:
    """A month of who set the price across the NEM, as a PNG, and its headline."""
    nem = (doc.get("regions") or {}).get("all") or {}
    share = {k: v for k, v in (nem.get("share") or {}).items() if v and v > 0}
    m = doc["month"]
    when = f"{MONTHS[int(m[5:7]) - 1]} {m[:4]}"
    headline = setters_headline(doc)
    plt, fig = figure()
    ax = fig.add_axes([0.25, 0.17, 0.68, 0.56], facecolor=GROUND)
    keys = sorted(share, key=lambda k: share[k])
    labels = [SETTERS.get(k, k) for k in keys]
    for i, k in enumerate(keys):
        ax.barh(i, share[k], height=0.62, **paint("load" if k == "loads" else k))
    for i, k in enumerate(keys):
        ax.text(share[k] + 0.6, i, "under 0.1%" if share[k] < 0.05 else f"{share[k]:.1f}%", va="center", fontsize=11.5, color=TEXT)
    ax.set_yticks(range(len(keys)), labels)
    ax.set_xlim(0, max(share.values(), default=10) * 1.15)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="x", color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, labelsize=12)
    words(fig, headline, f"Share of 5-minute intervals in which each fuel's offers set the energy price, {when}. NEM time (AEST, no daylight saving).",
          "This shows which offers set the price, as AEMO records them. It says nothing about why.")
    return png(plt, fig), headline
