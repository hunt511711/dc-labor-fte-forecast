# DC Labor FTE Forecast

Forecast weekly volume for six distribution centers, turn it into the staff each one needs, and show where overtime is enough and where temps have to be booked. Everything runs on seeded synthetic data.

![FY27 required FTE vs headcount](images/fy27_fte_vs_headcount.png)

## The problem

A regional network of six DCs staffs to an average week. Every spring, volume climbs about 25% for six or seven weeks. Planners need to know, months ahead:

- how many people each DC needs, week by week, for receiving, picking and loading;
- how much of the gap overtime can absorb;
- how many temporary associates to book with the agency, and for which weeks.

## Approach

1. **Synthetic history.** `generator/generate_data.py` builds three fiscal years (FY24 to FY26, 4-4-5 style 52-week years starting in July) of weekly volume for 6 DCs × 3 functions. It includes a spring peak, holiday dips, a smaller fall bump, a different growth rate per DC (Prairie Glen +12% a year, Harbor Point −2%) and noise. It also writes engineered labor standards (units per hour) and current headcount.
2. **Three forecasting methods**, all easy to explain to an operations audience (`fte/forecast.py`):
   - *Seasonal naive*: same week last year.
   - *YoY trend*: same week last year × growth of the last 13 weeks.
   - *Holt-Winters*: damped additive trend with 52-week multiplicative seasonality (statsmodels).
3. **Backtest.** The last 26 weeks of FY26 are held out. Each of the 18 series is scored by WAPE (total miss divided by total volume) and keeps its best method.
4. **Forecast FY27** (52 weeks) with the chosen method.
5. **Convert to FTE** (`fte/staffing.py`): hours = volume ÷ units per hour; FTE = hours ÷ productive hours (40 × (1 − 6% absence − 6% time off) = 35.2). The gap to headcount is covered by overtime first (up to 10% of straight time) and by temps after that.
6. **Excel planning workbook** (`excel/FY27_Staffing_Plan.xlsx`) with live formulas and named inputs, so a planner can change the absence rate, a labor standard or headcount and watch the plan recalculate.

## Results

![Backtest accuracy](images/backtest_accuracy.png)

| Method | Avg WAPE (26 held-out weeks) | Series where it won |
|---|---:|---:|
| Seasonal naive | 6.8% | 0 |
| YoY trend | 5.8% | 0 |
| Holt-Winters | 4.7% | 18 |

![Backtest for DC01 picking](images/backtest_dc01_picking.png)

**FY27 staffing, network:**

- Current headcount is 302. Average weekly need is 306 FTE, so the network is staffed about right for a normal week.
- The spring peak needs **375 FTE in the week of April 25, 2027**. Overtime covers the first 30; the plan needs **43 temps** that week and **297 temp FTE-weeks** over the year.
- **Prairie Glen (DC05)** grows fastest. It needs the most temp FTE-weeks (79) though it is one of the smaller DCs, which points to a permanent hire rather than more temps.

| DC | Headcount | Avg required | Peak required | Peak temps | Temp FTE-weeks |
|---|---:|---:|---:|---:|---:|
| DC01 Riverton | 65 | 66.4 | 83.2 | 11.8 | 68.2 |
| DC02 Maple Falls | 56 | 56.0 | 69.0 | 7.4 | 49.4 |
| DC03 Copper Ridge | 40 | 39.6 | 48.1 | 4.1 | 21.3 |
| DC04 Harbor Point | 54 | 53.7 | 65.6 | 6.2 | 32.3 |
| DC05 Prairie Glen | 45 | 47.4 | 59.5 | 10.0 | 78.9 |
| DC06 Sunmesa | 42 | 42.8 | 54.4 | 8.2 | 46.8 |

Full numbers are in [docs/results.md](docs/results.md).

## The Excel workbook

| Sheet | What it holds |
|---|---|
| Summary | Headcount, average and peak required FTE, temp and overtime FTE-weeks by DC |
| Inputs | Hours per FTE, absence, time off and overtime cap (named ranges, yellow cells) |
| Standards | Units per hour and headcount by DC and function (editable) |
| Forecast | 936 rows: weekly forecast with SUMIFS lookups and FTE, gap, overtime and temp formulas |
| Weekly | Network and per-DC weekly totals; weeks that need temps are highlighted |

The formulas were recalculated in LibreOffice and match the Python plan.

## Run it

```bash
pip install -r requirements.txt
python generator/generate_data.py     # data/
python analysis/run_forecast.py       # output/ and docs/results.md
python analysis/make_charts.py        # images/
python excel/build_workbook.py        # excel/FY27_Staffing_Plan.xlsx
pytest
```

## Repository layout

```
generator/   synthetic data generator (seed 1977)
fte/         forecasting methods, backtest, staffing conversion
analysis/    pipeline runner and charts
excel/       workbook builder and the workbook
data/        generated inputs
output/      backtest scores, FY27 forecast, staffing plan
docs/        results
images/      charts used above
tests/       unit tests
```

## Notes

- All names, volumes and standards are synthetic. The six DCs are fictional.
- The FTE math uses one productive-hours factor for every DC. A real plan would add DC-specific absence history, a learning curve for new temps and agency lead times.
- Holt-Winters is fit on just two years of history here. With more years, a model with holiday regressors would be worth testing against it.

## License

MIT
