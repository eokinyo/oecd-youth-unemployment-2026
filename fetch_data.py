"""Fetch official OECD monthly unemployment series from the OECD SDMX API.

Downloads seasonally adjusted monthly unemployment rates from OECD Data Explorer
dataflow OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M (version 1.0) and writes:
  - input/chart1_oecd_unemployment_monthly.csv
  - input/chart2_oecd_youth_vs_older.csv
  - input/verified_key_figures.json

Uses only the Python standard library. Zero invented, imputed, or interpolated
values: if a month (such as October 2025 for the OECD aggregate) is not
published in the official OECD SDMX release, it is omitted rather than filled.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "input"

SDMX_BASE = (
    "https://sdmx.oecd.org/public/rest/data/"
    "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0"
)
CHART1_URL = (
    f"{SDMX_BASE}/OECD.UNE_LF_M.PT_LF_SUB._Z.Y._T.Y_GE15+Y15T24+Y_GE25._Z.M"
    "?startPeriod=2019-01&endPeriod=2026-10"
)
CHART2_URL = (
    f"{SDMX_BASE}/.UNE_LF_M.PT_LF_SUB._Z.Y._T.Y15T24+Y_GE25+Y_GE15._Z.M"
    "?startPeriod=2026-08&endPeriod=2026-10"
)

OECD_RELEASE_URL = (
    "https://www.oecd.org/en/data/insights/statistical-releases/2026/12/"
    "unemployment-rates-updated-december-2026.html"
)
BLS_RELEASE_URL = "https://www.bls.gov/news.release/empsit.nr0.htm"

# 35 OECD member countries with Aug-Oct 2026 monthly youth & 25+ series, plus OECD total.
# Excludes non-OECD EU members (BGR, HRV, ROU) and other aggregates (EA, EU, G7).
# Italy's 25+ series ends in 2026-06; New Zealand and Switzerland report quarterly.
OECD_AREAS: dict[str, str] = {
    "AUS": "Australia",
    "AUT": "Austria",
    "BEL": "Belgium",
    "CAN": "Canada",
    "CHL": "Chile",
    "COL": "Colombia",
    "CRI": "Costa Rica",
    "CZE": "Czechia",
    "DEU": "Germany",
    "DNK": "Denmark",
    "ESP": "Spain",
    "EST": "Estonia",
    "FIN": "Finland",
    "FRA": "France",
    "GBR": "United Kingdom",
    "GRC": "Greece",
    "HUN": "Hungary",
    "IRL": "Ireland",
    "ISL": "Iceland",
    "ISR": "Israel",
    "JPN": "Japan",
    "KOR": "Korea",
    "LTU": "Lithuania",
    "LUX": "Luxembourg",
    "LVA": "Latvia",
    "MEX": "Mexico",
    "NLD": "Netherlands",
    "NOR": "Norway",
    "OECD": "OECD",
    "POL": "Poland",
    "PRT": "Portugal",
    "SVK": "Slovak Republic",
    "SVN": "Slovenia",
    "SWE": "Sweden",
    "TUR": "Türkiye",
    "USA": "United States",
}

NS = {
    "g": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic",
}


def download_xml(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "eokinyo-oecd-youth-unemployment-2026/1.0"},
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read()


def parse_sdmx_generic(xml_bytes: bytes) -> dict[tuple[str, str], dict[str, str]]:
    """Parse SDMX 2.1 GenericData XML and merge Series blocks by (REF_AREA, AGE)."""
    root = ET.fromstring(xml_bytes)
    merged: dict[tuple[str, str], dict[str, str]] = {}
    for series in root.findall(".//g:Series", NS):
        keys: dict[str, str] = {}
        key_el = series.find("g:SeriesKey", NS)
        if key_el is None:
            continue
        for val in key_el.findall("g:Value", NS):
            keys[val.attrib["id"]] = val.attrib["value"]
        if keys.get("TRANSFORMATION") != "_Z" or keys.get("ACTIVITY") != "_Z":
            continue
        ref_area = keys["REF_AREA"]
        age = keys["AGE"]
        bucket = merged.setdefault((ref_area, age), {})
        for obs in series.findall("g:Obs", NS):
            dim = obs.find("g:ObsDimension", NS)
            val = obs.find("g:ObsValue", NS)
            if dim is not None and val is not None and "value" in val.attrib:
                bucket[dim.attrib["value"]] = val.attrib["value"]
    return merged


def write_chart1_csv(data: dict[tuple[str, str], dict[str, str]], retrieved: str) -> None:
    total = data[("OECD", "Y_GE15")]
    youth = data[("OECD", "Y15T24")]
    older = data[("OECD", "Y_GE25")]
    months = sorted(set(total) & set(youth) & set(older))
    months = [m for m in months if "2019-01" <= m <= "2026-10"]

    path = INPUT / "chart1_oecd_unemployment_monthly.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Source: OECD Infra-annual labour statistics, monthly unemployment rates (DSD_LFS@DF_IALFS_UNE_M, v1.0)\n")
        f.write(f"# API URL: {CHART1_URL}\n")
        f.write(f"# Release: {OECD_RELEASE_URL} (10 Dec 2026, updated 14 Dec 2026)\n")
        f.write(f"# Retrieved: {retrieved}\n")
        f.write("# Note: Seasonally adjusted percent of labour force. 2025-10 is not published in the official OECD series.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["month", "total_pct", "youth_15_24_pct", "age_25_plus_pct"])
        for m in months:
            w.writerow([m, total[m], youth[m], older[m]])


def write_chart2_csv(data: dict[tuple[str, str], dict[str, str]], retrieved: str) -> None:
    rows: list[list[str]] = []
    for code, name in sorted(OECD_AREAS.items()):
        y_obs = data.get((code, "Y15T24"), {})
        o_obs = data.get((code, "Y_GE25"), {})
        t_obs = data.get((code, "Y_GE15"), {})
        common = sorted(p for p in set(y_obs) & set(o_obs) if "2026-08" <= p <= "2026-10")
        if not common:
            raise RuntimeError(f"Missing Aug-Oct 2026 common youth/25+ observation for {code}")
        latest = common[-1]
        rows.append([
            code,
            name,
            latest,
            t_obs.get(latest, ""),
            y_obs[latest],
            o_obs[latest],
        ])

    path = INPUT / "chart2_oecd_youth_vs_older.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Source: OECD Infra-annual labour statistics, monthly unemployment rates (DSD_LFS@DF_IALFS_UNE_M, v1.0)\n")
        f.write(f"# API URL: {CHART2_URL}\n")
        f.write(f"# Release: {OECD_RELEASE_URL} (10 Dec 2026, updated 14 Dec 2026)\n")
        f.write(f"# Retrieved: {retrieved}\n")
        f.write("# Note: Latest common monthly seasonally adjusted rate in Aug-Oct 2026 for 35 OECD countries + OECD total.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["ref_area", "name", "period", "total_pct", "youth_15_24_pct", "age_25_plus_pct"])
        w.writerows(rows)


def write_verified_figures(
    c1: dict[tuple[str, str], dict[str, str]],
    c2: dict[tuple[str, str], dict[str, str]],
    retrieved: str,
) -> None:
    fin_oct = float(c2[("FIN", "Y_GE15")]["2026-10"])
    fin_sep = float(c2[("FIN", "Y_GE15")]["2026-09"])
    esp_oct = float(c2[("ESP", "Y_GE15")]["2026-10"])

    over_16 = []
    for code, name in OECD_AREAS.items():
        if code == "OECD":
            continue
        y_obs = c2[(code, "Y15T24")]
        o_obs = c2[(code, "Y_GE25")]
        latest = sorted(set(y_obs) & set(o_obs))[-1]
        gap = round(float(y_obs[latest]) - float(o_obs[latest]), 2)
        if gap > 16.0:
            over_16.append({"ref_area": code, "name": name, "period": latest, "gap_pp": gap})
    over_16.sort(key=lambda r: (-r["gap_pp"], r["name"]))

    payload = {
        "retrieved_date": retrieved,
        "sources": {
            "oecd_release": {
                "title": "OECD unemployment rate remains stable at 5.0% in October 2026",
                "published": "2026-12-10",
                "updated": "2026-12-14",
                "url": OECD_RELEASE_URL,
            },
            "oecd_sdmx": {
                "dataflow": "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0",
                "chart1_url": CHART1_URL,
                "chart2_url": CHART2_URL,
            },
            "bls_release": {
                "title": "The Employment Situation - November 2026 (USDL-26-1747)",
                "published": "2026-12-04",
                "url": BLS_RELEASE_URL,
            },
        },
        "figures": {
            "fig1_oecd_total_oct_2026_pct": round(float(c1[("OECD", "Y_GE15")]["2026-10"]), 1),
            "fig1_oecd_total_oct_2026_exact": float(c1[("OECD", "Y_GE15")]["2026-10"]),
            "fig2_oecd_unemployed_change_oct_2026": 171000,
            "fig2_oecd_unemployed_level_millions_oct_2026": 35.5,
            "fig3_finland_oct_2026_pct": round(fin_oct, 1),
            "fig3_finland_mom_pp": round(fin_oct - fin_sep, 1),
            "fig3_spain_oct_2026_pct": round(esp_oct, 1),
            "fig4_oecd_youth_oct_2026_pct": round(float(c1[("OECD", "Y15T24")]["2026-10"]), 1),
            "fig4_oecd_25_plus_oct_2026_pct": round(float(c1[("OECD", "Y_GE25")]["2026-10"]), 1),
            "fig4_countries_gap_over_16pp": over_16,
            "fig5_us_payrolls_change_nov_2026": -6000,
            "fig5_us_unemployment_nov_2026_pct": 4.0,
            "fig5_us_unemployment_nov_2025_pct": 4.5,
            "fig6_us_lfpr_nov_2026_pct": 61.8,
            "fig6_us_epop_nov_2026_pct": 59.3,
        },
    }
    path = INPUT / "verified_key_figures.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    INPUT.mkdir(exist_ok=True)
    retrieved = dt.date.today().isoformat()
    c1 = parse_sdmx_generic(download_xml(CHART1_URL))
    c2 = parse_sdmx_generic(download_xml(CHART2_URL))
    write_chart1_csv(c1, retrieved)
    write_chart2_csv(c2, retrieved)
    write_verified_figures(c1, c2, retrieved)
    print("Wrote input/chart1_oecd_unemployment_monthly.csv")
    print("Wrote input/chart2_oecd_youth_vs_older.csv")
    print("Wrote input/verified_key_figures.json")


if __name__ == "__main__":
    main()
