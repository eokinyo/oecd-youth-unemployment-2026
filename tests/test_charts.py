"""Verification and reproducibility tests for W53 OECD youth unemployment charts."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "input"
OUTPUT = ROOT / "output"

FORBIDDEN_CODES = [
    "DF_IALFS_UNE_M",
    "DSD_LFS",
    "UNE_LF_M",
    "PT_LF_SUB",
    "Y15T24",
    "Y_GE15",
    "Y_GE25",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        lines = [line for line in f if not line.startswith("#")]
    return list(csv.DictReader(lines))


def test_chart1_exact_oecd_values() -> None:
    rows = _read_csv(INPUT / "chart1_oecd_unemployment_monthly.csv")
    months = [r["month"] for r in rows]
    assert months[0] == "2019-01"
    assert months[-1] == "2026-10"
    assert "2025-10" not in months, "2025-10 is unpublished in OECD SDMX and must not be interpolated"
    assert len(rows) == 93

    oct26 = next(r for r in rows if r["month"] == "2026-10")
    assert round(float(oct26["total_pct"]), 1) == 5.0
    assert round(float(oct26["youth_15_24_pct"]), 1) == 11.4
    assert round(float(oct26["age_25_plus_pct"]), 1) == 4.2


def test_chart2_country_gaps_and_headline_figures() -> None:
    rows = _read_csv(OUTPUT / "chart2_youth_vs_older_by_country.csv")
    assert len(rows) == 36  # 35 OECD member countries + OECD average

    by_area = {r["ref_area"]: r for r in rows}
    assert round(float(by_area["FIN"]["total_pct"]), 1) == 10.6
    assert round(float(by_area["ESP"]["total_pct"]), 1) == 10.3
    assert round(float(by_area["OECD"]["youth_15_24_pct"]), 1) == 11.4
    assert round(float(by_area["OECD"]["age_25_plus_pct"]), 1) == 4.2
    assert round(float(by_area["JPN"]["gap_pp"]), 1) == 0.9

    over_16 = {r["ref_area"] for r in rows if r["ref_area"] != "OECD" and float(r["gap_pp"]) > 16.0}
    assert over_16 == {"BEL", "CHL", "EST", "FIN", "LUX", "SWE"}

    # Sorted descending by gap_pp
    gaps = [float(r["gap_pp"]) for r in rows]
    assert gaps == sorted(gaps, reverse=True)


def test_verified_key_figures_json() -> None:
    data = json.loads((INPUT / "verified_key_figures.json").read_text(encoding="utf-8"))
    f = data["figures"]
    assert f["fig1_oecd_total_oct_2026_pct"] == 5.0
    assert f["fig2_oecd_unemployed_change_oct_2026"] == 171000
    assert f["fig2_oecd_unemployed_level_millions_oct_2026"] == 35.5
    assert f["fig3_finland_oct_2026_pct"] == 10.6
    assert f["fig3_finland_mom_pp"] == -0.4
    assert f["fig3_spain_oct_2026_pct"] == 10.3
    assert f["fig4_oecd_youth_oct_2026_pct"] == 11.4
    assert f["fig4_oecd_25_plus_oct_2026_pct"] == 4.2
    assert f["fig5_us_payrolls_change_nov_2026"] == -6000
    assert f["fig5_us_unemployment_nov_2026_pct"] == 4.0
    assert f["fig5_us_unemployment_nov_2025_pct"] == 4.5
    assert f["fig6_us_lfpr_nov_2026_pct"] == 61.8
    assert f["fig6_us_epop_nov_2026_pct"] == 59.3


def test_no_dataset_codes_in_published_svgs() -> None:
    for name in ("chart1_oecd_total_vs_youth.svg", "chart2_youth_vs_older_by_country.svg"):
        text = (OUTPUT / name).read_text(encoding="utf-8")
        assert "Source: OECD; author's calculations." in text or "Source: OECD;" in text
        for code in FORBIDDEN_CODES:
            assert code not in text, f"Dataset code {code} leaked into {name}"


def test_deterministic_rebuild() -> None:
    targets = [
        OUTPUT / "chart1_oecd_total_vs_youth.png",
        OUTPUT / "chart1_oecd_total_vs_youth.svg",
        OUTPUT / "chart1_oecd_total_vs_youth.csv",
        OUTPUT / "chart2_youth_vs_older_by_country.png",
        OUTPUT / "chart2_youth_vs_older_by_country.svg",
        OUTPUT / "chart2_youth_vs_older_by_country.csv",
    ]
    before = {p.name: _sha256(p) for p in targets}
    subprocess.run([sys.executable, str(ROOT / "make_charts.py")], check=True, cwd=ROOT)
    after = {p.name: _sha256(p) for p in targets}
    assert before == after
