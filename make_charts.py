"""Rebuild both W53 charts and their tidy CSVs from the downloaded OECD input CSVs.

Chart 1: two-line monthly chart, OECD total (15+) and youth (15-24) unemployment
  rates, seasonally adjusted, January 2019 to October 2026, percent.
Chart 2: horizontal dumbbell chart, youth (15-24) versus ages 25 and over
  unemployment rate by OECD country (35 countries plus the OECD average),
  October 2026 or latest available month (Aug-Oct 2026), sorted by gap.

Source: OECD monthly unemployment rates (10 Dec 2026, updated 14 Dec 2026).
Run fetch_data.py to refresh input/*.csv from the live OECD SDMX API.
"""
from __future__ import annotations

import csv
import math
import re
from decimal import Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "input"
OUTPUT = ROOT / "output"

CHART1_INPUT = INPUT / "chart1_oecd_unemployment_monthly.csv"
CHART2_INPUT = INPUT / "chart2_oecd_youth_vs_older.csv"
CHART1_STEM = OUTPUT / "chart1_oecd_total_vs_youth"
CHART2_STEM = OUTPUT / "chart2_youth_vs_older_by_country"

WEBSITE_WIDTH_PX = 1600
WEBSITE_HEIGHT_PX = 950
CHART2_HEIGHT_PX = 1160
PNG_DPI = 200
SVG_DPI = 100
FIGSIZE_C1 = (WEBSITE_WIDTH_PX / SVG_DPI, WEBSITE_HEIGHT_PX / SVG_DPI)
FIGSIZE_C2 = (WEBSITE_WIDTH_PX / SVG_DPI, CHART2_HEIGHT_PX / SVG_DPI)

CAPTION = "Source: OECD; author's calculations."
SVG_HASHSALT = "oecd-youth-unemployment-2026"

TOTAL_COLOUR = "#1f4e79"
YOUTH_COLOUR = "#c0392b"
CONNECTOR_COLOUR = "#b8c2cc"
OECD_BG_COLOUR = "#eef3f8"


def read_input(path: Path) -> list[dict[str, str]]:
    """Read an input CSV, skipping # metadata header lines."""
    with open(path, encoding="utf-8", newline="") as f:
        lines = [line for line in f if not line.startswith("#")]
    return list(csv.DictReader(lines))


def all_months(start: str, end: str) -> list[str]:
    sy, sm = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    out = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y += 1
            m = 1
    return out


def gap_pp(row: dict[str, str]) -> Decimal:
    return Decimal(row["youth_15_24_pct"]) - Decimal(row["age_25_plus_pct"])


def chart2_sorted(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Largest youth-minus-25+ gap first; ties sorted alphabetically by country name."""
    return sorted(rows, key=lambda r: (-gap_pp(r), r["name"]))


def style() -> None:
    matplotlib.rcParams["svg.hashsalt"] = SVG_HASHSALT
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "font.family": "DejaVu Sans",
        "font.size": 16,
        "axes.titlesize": 20,
        "axes.labelsize": 15,
        "xtick.labelsize": 14,
        "ytick.labelsize": 14,
        "legend.fontsize": 14.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def add_title(
    fig,
    title: str,
    subtitle: str,
    title_y: float = 0.955,
    sub_y: float = 0.898,
    title_size: float = 22.5,
) -> None:
    fig.text(0.03, title_y, title, fontsize=title_size, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.03, sub_y, subtitle, fontsize=15.5, color="#444444", ha="left", va="top")


def add_caption(
    fig,
    note: str | None = None,
    note_y: float = 0.052,
    cap_y: float = 0.018,
    note_size: float = 12.0,
) -> None:
    if note:
        fig.text(
            0.03, note_y, note,
            fontsize=note_size, color="#555555", ha="left", va="bottom",
            linespacing=1.35,
        )
    fig.text(0.03, cap_y, CAPTION, fontsize=13.5, color="#555555", ha="left", va="bottom")


def _set_svg_pixel_size(path: Path, width_px: int, height_px: int) -> None:
    text = path.read_text(encoding="utf-8")
    pattern = r'(<svg[^>]* width=")[^"]+(" height=")[^"]+"'
    repl = rf'\g<1>{width_px}px\g<2>{height_px}px"'
    text, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise RuntimeError(f"could not set SVG pixel size on {path}")
    path.write_text(text, encoding="utf-8")


def save_chart(fig, stem: Path, width_px: int, height_px: int) -> None:
    """Save crisp PNG (200 DPI) and deterministic SVG with stable metadata."""
    OUTPUT.mkdir(exist_ok=True)
    fig.savefig(stem.with_suffix(".png"), dpi=PNG_DPI, metadata={"Software": None})
    fig.savefig(stem.with_suffix(".svg"), dpi=SVG_DPI, metadata={"Date": None})
    _set_svg_pixel_size(stem.with_suffix(".svg"), width_px, height_px)


def write_tidy(rows: list[dict[str, object]], fields: list[str], path: Path) -> None:
    OUTPUT.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


CHART1_FIELDS = ["chart", "month", "total_pct", "youth_15_24_pct", "age_25_plus_pct"]
CHART2_FIELDS = [
    "chart", "rank", "ref_area", "name", "period",
    "total_pct", "youth_15_24_pct", "age_25_plus_pct", "gap_pp",
]


def chart1_tidy(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    return [
        {
            "chart": 1,
            "month": r["month"],
            "total_pct": f"{Decimal(r['total_pct']):.2f}",
            "youth_15_24_pct": f"{Decimal(r['youth_15_24_pct']):.2f}",
            "age_25_plus_pct": f"{Decimal(r['age_25_plus_pct']):.2f}",
        }
        for r in rows
    ]


def chart2_tidy(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    out = []
    for i, r in enumerate(chart2_sorted(rows), start=1):
        g = gap_pp(r)
        out.append({
            "chart": 2,
            "rank": i,
            "ref_area": r["ref_area"],
            "name": r["name"],
            "period": r["period"],
            "total_pct": f"{Decimal(r['total_pct']):.2f}" if r["total_pct"] else "",
            "youth_15_24_pct": f"{Decimal(r['youth_15_24_pct']):.2f}",
            "age_25_plus_pct": f"{Decimal(r['age_25_plus_pct']):.2f}",
            "gap_pp": f"{g:.2f}",
        })
    return out


def build_chart1(rows: list[dict[str, str]]):
    style()
    by_month = {r["month"]: r for r in rows}
    timeline = all_months("2019-01", "2026-10")
    x = list(range(len(timeline)))
    youth_vals = [float(by_month[m]["youth_15_24_pct"]) if m in by_month else math.nan for m in timeline]
    total_vals = [float(by_month[m]["total_pct"]) if m in by_month else math.nan for m in timeline]

    fig, ax = plt.subplots(figsize=FIGSIZE_C1, dpi=SVG_DPI)
    fig.subplots_adjust(left=0.065, right=0.805, top=0.79, bottom=0.16)

    # Subtle reference shading from March 2022 onwards (period of ~5% OECD stability)
    mar22_idx = timeline.index("2022-03")
    ax.axvspan(mar22_idx, x[-1], color="#f5f7fa", zorder=0)
    ax.axvline(mar22_idx, color="#cbd5e1", linewidth=1.1, linestyle="--", zorder=1)
    ax.text(
        mar22_idx + 1.2, 18.8,
        "Total rate near 5% since Mar 2022",
        fontsize=13, color="#556270", va="top", ha="left",
    )

    ax.plot(x, youth_vals, color=YOUTH_COLOUR, linewidth=2.8, label="Youth (ages 15 to 24)", gid="line_youth")
    ax.plot(x, total_vals, color=TOTAL_COLOUR, linewidth=2.8, label="Total (ages 15 and over)", gid="line_total")

    # Mark final Oct 2026 points and direct end labels
    ax.scatter([x[-1]], [youth_vals[-1]], color=YOUTH_COLOUR, s=46, zorder=5)
    ax.scatter([x[-1]], [total_vals[-1]], color=TOTAL_COLOUR, s=46, zorder=5)

    ax.annotate(
        f"Youth (15–24)  {youth_vals[-1]:.1f}%",
        (x[-1], youth_vals[-1]),
        xytext=(10, 0), textcoords="offset points",
        va="center", ha="left", fontsize=14.5, fontweight="bold",
        color=YOUTH_COLOUR, annotation_clip=False,
    )
    ax.annotate(
        f"Total (15+)  {total_vals[-1]:.1f}%",
        (x[-1], total_vals[-1]),
        xytext=(10, 0), textcoords="offset points",
        va="center", ha="left", fontsize=14.5, fontweight="bold",
        color=TOTAL_COLOUR, annotation_clip=False,
    )

    # Annotate April 2020 pandemic peak cleanly
    apr20_idx = timeline.index("2020-04")
    ax.scatter([apr20_idx], [youth_vals[apr20_idx]], color=YOUTH_COLOUR, s=34, zorder=5)
    ax.annotate(
        f"Apr 2020 peak: {youth_vals[apr20_idx]:.1f}%",
        (apr20_idx, youth_vals[apr20_idx]),
        xytext=(10, 2), textcoords="offset points",
        va="center", ha="left", fontsize=12.5, color=YOUTH_COLOUR,
    )

    tick_idx = [i for i, m in enumerate(timeline) if m.endswith("-01")]
    tick_labels = [timeline[i][:4] for i in tick_idx]
    ax.set_xticks(tick_idx, tick_labels)
    ax.set_xlim(-1.0, len(timeline) - 0.3)
    ax.set_ylim(0, 21.0)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_yticklabels(["0%", "5%", "10%", "15%", "20%"])
    ax.set_ylabel("Unemployment rate")
    ax.grid(axis="y", color="#e5e5e5")
    ax.set_axisbelow(True)

    handles = [
        Line2D([], [], color=YOUTH_COLOUR, linewidth=2.8, label="Youth (ages 15 to 24)"),
        Line2D([], [], color=TOTAL_COLOUR, linewidth=2.8, label="Total (ages 15 and over)"),
    ]
    fig.legend(
        handles=handles, loc="upper left", bbox_to_anchor=(0.03, 0.858), ncol=2,
        frameon=False, handlelength=1.8, columnspacing=2.0,
    )

    note = (
        "Note: seasonally adjusted monthly unemployment rates for the OECD area. "
        "October 2025 is not published in the OECD monthly series."
    )
    add_title(
        fig,
        "OECD unemployment holds near 5%, while youth joblessness stays above 11%",
        "OECD unemployment rate, monthly, seasonally adjusted, January 2019 to October 2026",
        title_size=22.5,
    )
    add_caption(fig, note, note_y=0.055, cap_y=0.018)
    return fig, ax


def build_chart2(rows: list[dict[str, str]]):
    style()
    ordered = list(reversed(chart2_sorted(rows)))  # index 0 at bottom, largest gap at top
    n = len(ordered)
    y = list(range(n))

    fig, ax = plt.subplots(figsize=FIGSIZE_C2, dpi=SVG_DPI)
    fig.subplots_adjust(left=0.145, right=0.865, top=0.84, bottom=0.155)

    for i, r in enumerate(ordered):
        youth = float(r["youth_15_24_pct"])
        older = float(r["age_25_plus_pct"])
        gap = youth - older
        is_oecd = r["ref_area"] == "OECD"

        if is_oecd:
            ax.axhspan(i - 0.45, i + 0.45, color=OECD_BG_COLOUR, zorder=0)

        ax.hlines(
            i, older, youth,
            color="#4b6b8a" if is_oecd else CONNECTOR_COLOUR,
            linewidth=2.8 if is_oecd else 2.0,
            zorder=2,
        )
        ax.scatter(
            [older], [i],
            color=TOTAL_COLOUR, s=64 if is_oecd else 46, zorder=4,
            gid=f"dot_25plus_{r['ref_area']}",
        )
        ax.scatter(
            [youth], [i],
            color=YOUTH_COLOUR, s=64 if is_oecd else 46, zorder=4,
            gid=f"dot_youth_{r['ref_area']}",
        )

        # Right-hand aligned gap column well clear of the 26.0% dot + label
        gap_txt = f"{gap:.1f} pp"
        ax.text(
            32.0, i, gap_txt,
            va="center", ha="right",
            fontsize=12.2 if is_oecd else 11.6,
            fontweight="bold" if is_oecd else "normal",
            color="#111111" if is_oecd else "#333333",
            clip_on=False,
        )

        # Direct rate labels for OECD benchmark row and Finland/Japan extremes
        if is_oecd or r["ref_area"] in ("FIN", "JPN"):
            ax.text(
                older - 0.45, i, f"{older:.1f}%",
                va="center", ha="right", fontsize=11.0,
                fontweight="bold" if is_oecd else "normal",
                color=TOTAL_COLOUR,
            )
            ax.text(
                youth + 0.45, i, f"{youth:.1f}%",
                va="center", ha="left", fontsize=11.0,
                fontweight="bold" if is_oecd else "normal",
                color=YOUTH_COLOUR,
            )

    # Column header for gap values
    ax.text(
        32.0, n - 0.05, "Gap",
        va="bottom", ha="right", fontsize=12.5, fontweight="bold",
        color="#333333", clip_on=False,
    )

    labels = [
        f"{r['name']}*" if r["period"] != "2026-10" else r["name"]
        for r in ordered
    ]
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", length=0, labelsize=12.2)
    for tick_label, r in zip(ax.get_yticklabels(), ordered):
        if r["ref_area"] == "OECD":
            tick_label.set_fontweight("bold")
            tick_label.set_color("#111111")

    ax.set_ylim(-0.7, n - 0.25)
    ax.set_xlim(0, 29.0)
    ticks = [0, 5, 10, 15, 20, 25]
    ax.set_xticks(ticks, [f"{t}%" for t in ticks])
    ax.set_xlabel("Unemployment rate (percent)", labelpad=8)
    ax.grid(axis="x", color="#e5e5e5")
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)

    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=8.5, color=TOTAL_COLOUR, label="Ages 25 and over"),
        Line2D([], [], marker="o", linestyle="none", markersize=8.5, color=YOUTH_COLOUR, label="Youth (ages 15 to 24)"),
    ]
    fig.legend(
        handles=handles, loc="upper left", bbox_to_anchor=(0.03, 0.892), ncol=2,
        frameon=False, handlelength=1.2, columnspacing=2.0,
    )

    note = (
        "Note: seasonally adjusted monthly rates for 35 OECD countries with August to October 2026 data, sorted by youth minus 25+ gap (percentage points).\n"
        "*Latest available month: September 2026 for Belgium, Chile, Costa Rica and Slovenia; August 2026 for the United Kingdom.\n"
        "Italy's 25+ series ends in June 2026; New Zealand and Switzerland report quarterly."
    )
    add_title(
        fig,
        "Young workers face the widest gaps in northern Europe and Chile",
        "Unemployment rate for ages 15 to 24 versus ages 25 and over by OECD country, October 2026 or latest month",
        title_y=0.968, sub_y=0.923, title_size=23.5,
    )
    add_caption(fig, note, note_y=0.044, cap_y=0.014, note_size=11.5)
    return fig, ax


def main() -> None:
    rows1 = read_input(CHART1_INPUT)
    rows2 = read_input(CHART2_INPUT)

    fig1, _ = build_chart1(rows1)
    save_chart(fig1, CHART1_STEM, WEBSITE_WIDTH_PX, WEBSITE_HEIGHT_PX)
    plt.close(fig1)
    write_tidy(chart1_tidy(rows1), CHART1_FIELDS, CHART1_STEM.with_suffix(".csv"))

    fig2, _ = build_chart2(rows2)
    save_chart(fig2, CHART2_STEM, WEBSITE_WIDTH_PX, CHART2_HEIGHT_PX)
    plt.close(fig2)
    write_tidy(chart2_tidy(rows2), CHART2_FIELDS, CHART2_STEM.with_suffix(".csv"))

    for stem in (CHART1_STEM, CHART2_STEM):
        for ext in (".png", ".svg", ".csv"):
            print(stem.with_suffix(ext).relative_to(ROOT))


if __name__ == "__main__":
    main()
