# Data dictionary and quality decisions

[Project overview](../README.md) · [Physical schema](../reports/schema.csv) · [Row counts](../reports/quality.json) · [DAX expressions](../dashboards/Measures.dax)

## Where each number comes from

These are synthetic files from the existing HR Workforce Analytics project. The generators assign employee status and events independently. This is a demonstration of analysis and data controls. It does not describe a real employer.

| Reporting table | Unit of observation | Source and interpretation |
|---|---|---|
| Roster | One EMP identifier | 10,000 records in employees_india, 9,096 with hire date through December 2025. Status is a supplied label with no effective date. This is a filtered roster, not historical headcount. |
| Departures | One numeric ID with an exit | First dated event per ID, with exit ID as tie breaker. Retain 654 of 750 events. Later records lack rehire evidence. |
| Presence | Month × weekday | 783,000 staff-days on 261 weekdays in 2025. Numerators use staff-days, never the 10,000-person roster. |
| Development | Calendar month | Reviews, promotions, training, salary changes and leave requests aggregate independently before joining. The 24 months must reconcile to each source. |
| Validation | Evaluation quarter × model | Four held-out quarters and three methods per quarter. A single population recurs across models. Counts in the totals row are averages to avoid triple counting. |

The five Power BI tables are independent. Page filters act within each table. The source does not establish a crosswalk between numeric event IDs and EMP identifiers. Department IDs remain codes because the separate department, location and job lookup keys use different conventions. The unlabeled recruitment IDs cannot establish a funnel, time to hire or acquisition costs. Hiring uses recorded start dates. Sales records are outside the HR scope.

## Source fields

| Input | Key | Fields retained and meaning |
|---|---|---|
| employees_india | employee_id | hire_date is the recorded start. gender, department_id, city, employment_type, employment_status and work_mode are source categories. salary_inr is treated as annual salary. performance_rating is the roster rating. |
| attendance | attendance_date + status | days counts staff-days. hours and overtime sum source working and overtime hours. The optional preparation step checks one record per ID per date before aggregation. |
| exit_records | exit_id | employee_id, exit_date, exit_type, exit_reason and notice_period_days. Reasons may conflict with types because they were sampled separately. |
| leave_records | leave_id | employee_id, start_date, total_leave_days and approval_status. Approval uses request counts, independent of the attendance calendar. |
| performance_reviews | review_id | employee_id, review_date, performance_rating and goals_completed. Each event carries equal weight. |
| promotions | promotion_id | employee_id, promotion_date and salary_increment_percent in percentage points. Multiple promotions per ID are possible. |
| salary_history | salary_id | employee_id, effective_date and increment_percent in percentage points. This stream cannot reconstruct roster salaries. |
| training_records | training_id | employee_id, program_id, training_date, completion_status and score. Missing scores are permitted. Completion depends on status. |
| training_programs | program_id | training_type and cost_per_employee. Enrollment cost uses list price for every registered participant. |

## KPI rules

- Active share divides records marked Active by all eligible records in the selection. Never interpret its complement as annual turnover.
- Annual salary totals cover active staff. One lakh equals 100,000 INR. One crore equals 10,000,000 INR. P90 uses the inclusive 90th percentile. These amounts exclude benefits and are not cash disbursements.
- Representation shares use all selected roster rows as the denominator. The women share uses the source Female category.
- Year-over-year hiring change compares recorded starts with the preceding year using SQL LAG. Differences are descriptive.
- Resignation mix divides first resignations by all first exits. Short notice means fewer than 30 days.
- Worked days include Present and Work From Home. Paid and sick leave are separate from absence. Hours per day divides reported hours by worked days.
- Completion divides completed training events by all enrollments. Mean raises are simple event averages. Review ratings use the review stream.
- Model results are documented in the [model card](model.md). No table of individual predictions is published.

## Rebuild limits

The provided inputs exclude names, contact details, dates of birth, managers, trainers, free-text feedback and leave reasons. The numeric IDs are synthetic. Do not substitute identifiable personnel files into a public repository. Before changing the period, update the cutoff, test quarters, source contracts, dashboard labels and expected totals together.
