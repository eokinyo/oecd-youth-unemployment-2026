# OECD Youth Unemployment Charts (W53, 2026)

Reproducible data download, verification, and chart generation code for the article **"Jobs have held up through the energy shock, but young workers are paying for it"** (week 53, December 2026).

## Charts

1. **`output/chart1_oecd_total_vs_youth.{png,svg,csv}`** — OECD total (ages 15 and over) and youth (ages 15 to 24) seasonally adjusted monthly unemployment rates, January 2019 to October 2026.
   - October 2026 check values: **5.0%** total (`5.04%`), **11.4%** youth (`11.45%`).
   - Note: October 2025 is not published in the official OECD monthly SDMX series (following the absence of an October 2025 US household survey observation) and is left as an explicit break rather than interpolated.
2. **`output/chart2_youth_vs_older_by_country.{png,svg,csv}`** — Horizontal dumbbell chart of youth (ages 15 to 24) versus ages 25 and over unemployment rates across 35 OECD member countries plus the OECD average (October 2026 or latest available month in August–October 2026), sorted by the youth-minus-25+ gap in percentage points.
   - OECD benchmark: **11.4%** youth vs **4.2%** ages 25+ (**7.2 pp** gap).
   - Countries with gaps above 16 percentage points: **Finland (17.5 pp)**, **Sweden (17.5 pp)**, **Chile (17.0 pp)**, **Estonia (16.3 pp)**, **Belgium (16.1 pp)**, and **Luxembourg (16.1 pp)**.
   - Narrowest gap: **Japan (0.9 pp; 3.2% vs 2.3%)**.
   - Coverage note: Italy's 25+ monthly series ends in June 2026; New Zealand and Switzerland report quarterly.

## Verified Key Figures (Primary Sources, Retrieved 23 Dec 2026)

All six article figures match their official primary releases with zero discrepancies:

| # | Metric | Verified Figure | Reference Period | Primary Source |
|---|--------|----------------|------------------|----------------|
| 1 | OECD total unemployment rate | **5.0%** (stable near 5% since Mar 2022) | Oct 2026 | OECD Release (10 Dec 2026, updated 14 Dec 2026) & SDMX |
| 2 | OECD unemployed persons | **+171,000** to **35.5 million** | Oct 2026 | OECD Release, Table 2 |
| 3 | Highest OECD unemployment rates | **Finland 10.6%** (−0.4 pp MoM), **Spain 10.3%** | Oct 2026 | OECD Release, Fig 2 / Table 1 & SDMX |
| 4 | OECD youth (15–24) vs 25+ rate | **11.4%** vs **4.2%**; >16 pp gap in BEL, CHL, EST, FIN, LUX, SWE | Oct 2026 (or latest) | OECD Release, Fig 3 / Table 4 & SDMX |
| 5 | US nonfarm payrolls & unemployment rate | **−6,000** payrolls; **4.0%** unemployment (vs **4.5%** a year earlier) | Nov 2026 | US BLS Employment Situation (4 Dec 2026), Table A-1 |
| 6 | US labour force participation & employment-population ratio | **61.8%** LFPR; **59.3%** EPOP | Nov 2026 | US BLS Employment Situation (4 Dec 2026), Table A-1 |

## Primary Sources

- **OECD Statistical Release:** *"OECD unemployment rate remains stable at 5.0% in October 2026"*, 10 December 2026 (updated 14 December 2026): https://www.oecd.org/en/data/insights/statistical-releases/2026/12/unemployment-rates-updated-december-2026.html
- **OECD Data Explorer (SDMX API):** Infra-annual labour statistics, monthly unemployment rates (`OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0`): https://data-explorer.oecd.org/
- **US Bureau of Labor Statistics:** *The Employment Situation — November 2026* (USDL-26-1747), 4 December 2026: https://www.bls.gov/news.release/empsit.nr0.htm

## Reproduce

```bash
python3 -m pip install -r requirements.txt
# Optional: refresh input/*.csv directly from the live OECD SDMX API
python3 fetch_data.py
# Rebuild PNGs, SVGs, tidy CSVs, and run verification tests
./run.sh
```

## License

MIT (see `LICENSE`).
