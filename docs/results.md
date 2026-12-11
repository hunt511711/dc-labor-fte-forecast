# Forecast and staffing results (synthetic data)

## Backtest: last 26 weeks of FY26 held out

Average WAPE across the 18 DC and function series (lower is better):

| Method | Avg WAPE | Series where it won |
|---|---:|---:|
| Seasonal naive | 6.8% | 0 |
| YoY trend | 5.8% | 0 |
| Holt-Winters | 4.7% | 18 |
| **Best method per series** | **4.7%** | 18 |

## FY27: network

- Current headcount: **302** direct associates.
- Average weekly need: **306 FTE**; peak **375 FTE** in the week of 2027-04-25.
- Overtime covers up to 10% of straight time. Beyond that the plan needs **43 temporary FTE** at the peak week and **297 temp FTE-weeks** across the year.

## By DC

| dc_code   |   current_headcount |   avg_required |   peak_required | peak_week   |   peak_temps |   temp_fte_weeks |
|:----------|--------------------:|---------------:|----------------:|:------------|-------------:|-----------------:|
| DC01      |                  65 |           66.4 |            83.2 | 2027-04-25  |         11.8 |             68.2 |
| DC02      |                  56 |           56   |            69   | 2027-04-25  |          7.4 |             49.4 |
| DC03      |                  40 |           39.6 |            48.1 | 2027-04-18  |          4.1 |             21.3 |
| DC04      |                  54 |           53.7 |            65.6 | 2027-04-18  |          6.2 |             32.3 |
| DC05      |                  45 |           47.4 |            59.5 | 2027-04-25  |         10   |             78.9 |
| DC06      |                  42 |           42.8 |            54.4 | 2027-04-18  |          8.2 |             46.8 |
