# HR Workforce Analytics

**6,022 employees are marked active. Can we use that number to calculate attrition?** The exit log tracks a different population. This case study shows how to spot that mismatch, report workforce trends across six Indian cities and test whether recent activity predicts exits.

**Python · SQLite · Power BI · DAX · scikit-learn**  |  Synthetic data through December 2025

[Power BI report](dashboards/People%20Analytics.pbix) · [SQL analysis](sql/analysis.sql) · [Python pipeline](run_pipeline.py) · [51 DAX measures](dashboards/Measures.dax) · [Data dictionary](docs/data-dictionary.md) · [Model card](docs/model.md)

## 01 · Workforce overview

![Workforce overview with active headcount by city and roster status by department](docs/screenshots/01.png)

## Key business insights

| Question | Evidence | Recommended action |
|---|---|---|
| How large is the workforce? | Of 10,000 records, 904 have hire dates after 2025. Of the remaining 9,096, 6,022 are marked active. | Apply the same hire cutoff to every roster report. Obtain status history before reporting historical headcount. |
| Where is payroll concentrated? | Hyderabad accounts for 1,067 active staff and 17.88% of annualized active salaries. The six-city total is ₹2,080.27 crore. | Separate headcount effects from salary differences before comparing city budgets. [City breakdown](reports/city_pay.csv) |
| Did hiring grow? | Recorded starts rose from 888 in 2024 to 922 in 2025, up 3.83%. | Compare starts against approved staffing plans. The source has no applicant stages. [Yearly totals](reports/hiring_trend.csv) |
| How much absence was recorded? | 38,951 of 783,000 scheduled staff-days were absent, about 4.97%. Recorded leave was counted separately. | Compare rates by month instead of raw absence totals. [Attendance](reports/sql/06.csv) |
| Which programs warrant follow-up? | 6,381 of 8,000 enrollments were completed. Soft Skills had the largest volume and lowest completion rate at 78.86%. | Check course maturity and in-progress enrollments before revising content. [Training mix](reports/training_mix.csv) |
| Can we predict exits? | Boosted trees averaged 0.5125 ROC-AUC. Historical prevalence had lower average probability error. | Keep aggregate monitoring. The experiment does not support individual targeting. [Quarterly evaluation](reports/sql/08.csv) |

**A critical distinction.** The employee master uses EMP identifiers. Activity logs independently sample 3,000 numeric IDs. No verified crosswalk exists. The report separates the two populations and counts only the first exit for each activity ID. Dividing 654 exits by 6,022 active roster entries would give a misleading attrition rate.

## Dashboard gallery

Open [People Analytics.pbix](dashboards/People%20Analytics.pbix) in Power BI Desktop. Start with the overview above, select a city or department and inspect the other visuals on that page. Filters are local to each page. The report includes **32 KPI cards, 27 slicers, 19 charts and eight detail tables**.

### 02 · Demographics

Compare workforce representation and contract mix across departments and cities.

![Gender, work mode and contract distribution](docs/screenshots/02.png)

### 03 · Exit patterns

Resignations account for 446 of 654 first recorded exits (68.2%). This is the share of exits classified as resignations.

![First exits and resignations by month, type and reason](docs/screenshots/03.png)

### 04 · Compensation

Compare median and 90th percentile annual salaries for active staff by city.

![Annual pay distribution in lakh and crore](docs/screenshots/04.png)

### 05 · Hiring cohorts

Select a hire year to see how recorded starts vary by contract and work mode.

![Recorded hires by year, employment type and work mode](docs/screenshots/05.png)

### 06 · Attendance and leave

Compare absences with recorded leave and check weekday overtime totals.

![Attendance, leave and overtime for the 2025 activity panel](docs/screenshots/06.png)

### 07 · Performance and growth

Review training completion alongside promotion counts and review ratings.

![Reviews, promotions and training across 24 months](docs/screenshots/07.png)

### 08 · Attrition model audit

Select a quarter to compare ranking quality and probability error against a historical baseline.

![Out-of-time performance of logistic regression and gradient boosting](docs/screenshots/08.png)

<a name="architecture"></a>

## Project architecture

### Data pipeline

```mermaid
flowchart TD
    A["Nine synthetic CSV extracts"] --> B["Python validation"]
    B --> C["SQLite warehouse"]
    C --> D["Roster and hire cohorts"]
    C --> E["First exits, attendance and development"]
    C --> F["Eight SQL reports"]
    B --> G["Rolling event counts"]
    G --> H["Quarterly model evaluation"]
    H --> C
    D --> I["Five Power BI tables"]
    E --> I
    H --> I
    I --> J["Power BI template and Desktop report"]
```

[Warehouse SQL](sql/warehouse.sql) uses window functions, ranked exits, monthly aggregation before joins and reconciliation views. [Analysis queries](sql/analysis.sql) export one result per business question into [reports/sql](reports/sql). The [schema](reports/schema.csv) and [quality report](reports/quality.json) are generated with each run.

### Power BI data model

The five tables are independent. Each arrow shows which pages use a table. Slicers affect only their own page.

```mermaid
flowchart LR
    R["Roster · one row per eligible employee"] --> A["01 Workforce overview"]
    R --> B["02 Demographics"]
    R --> D["04 Compensation"]
    R --> E["05 Hiring cohorts"]
    X["Departures · first exit per activity ID"] --> C["03 Exit patterns"]
    P["Presence · month and weekday"] --> F["06 Attendance and leave"]
    T["Development · month"] --> G["07 Performance and growth"]
    V["Validation · quarter and model"] --> H["08 Attrition model audit"]
```

See the [reporting definitions](docs/data-dictionary.md) and [warehouse fields](reports/schema.csv). The original entity diagram in the numbered folders describes a proposed schema. It does not establish a link between the roster and activity IDs.

## Reproduce locally

Download the project and run these commands from the extracted repository root with Python 3.12 or newer. SQLite is included with Python. No external database or private source folder is required.

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS or Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run_pipeline.py
python dashboards/build_report.py
python verify.py
```

1. The pipeline validates the [reduced inputs](data/input), trains both models, writes CSVs and creates `reports/workforce.sqlite`. Open the database in a SQLite client to explore the views. The database is a generated artifact.
2. The [report builder](dashboards/build_report.py) embeds the five reporting tables in [Workforce.pbit](dashboards/Workforce.pbit) using a local Power BI layout resource. Open the template in Desktop and use Save As to create a fresh PBIX. Refresh inside the existing PBIX reloads its embedded snapshot. Preserve manual changes separately.
3. [Checks](verify.py) test totals, uniqueness, quarter eligibility, report packages and visual counts. [GitHub Actions](.github/workflows/verify.yml) runs the build on pushes and pull requests. Screenshots are captures of the supplied Desktop report and require recapture after report changes.
4. Optional source preparation uses `python src/prepare.py "path/to/HR-Workforce-Analytics"` with the original project folder containing `03_data_engineering/cleanded_data`. This replaces the reduced inputs. The included extract already removes contact fields and aggregates 783,000 attendance rows before distribution.

The numbered directories from the original project remain available for reference. The current eight-page report and its source files live in [dashboards](dashboards).

## Project scope

The analysis uses simulated records through December 2025. Hiring trends use recorded start dates because the recruitment extract contains IDs only. Pay is an annualized snapshot. Event histories are independent synthetic streams. No claim of real-world savings, employee behavior or causal impact is made.

## Report design

Open **People Analytics.pbix** for the redesigned report. The header marks the current page out of eight. The page tabs provide navigation. Select a donut segment or a bar to explore the other visuals on the page. Hover over truncated category labels for details.

All charts, cards, filters and tables use native Power BI visuals. Titles, icons and page indicators are in the [page artwork](dashboards/art). The optional [drawing script](dashboards/draw_pages.py) rebuilds that artwork on Windows with Pillow and Segoe UI. Run it before the template builder if you change the header text. If Desktop reports an evaluation error on first import of the template, close the prompt and use Refresh. The PBIX includes the loaded data.
