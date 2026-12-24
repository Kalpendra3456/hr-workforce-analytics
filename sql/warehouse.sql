-- Stable snapshot boundary for the employee master. No ID inference across populations.
CREATE INDEX exit_history ON exit_records(employee_id,exit_date);
CREATE TABLE roster AS
SELECT employee_id,gender,city,department_id AS dept, employment_type AS contract,
       work_mode AS mode, employment_status AS state, salary_inr AS pay,
       performance_rating AS rating, substr(hire_date,1,4) AS vintage,
       substr(hire_date,1,7) AS hired,
       CASE WHEN salary_inr<1000000 THEN '01  Under 10 lakh'
            WHEN salary_inr<2000000 THEN '02  10 to <20 lakh'
            WHEN salary_inr<3000000 THEN '03  20 to <30 lakh'
            ELSE '04  30 lakh or more' END AS band
FROM employees_india WHERE hire_date <= '2025-12-31';
CREATE TABLE departures AS
WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER(PARTITION BY employee_id ORDER BY exit_date,exit_id) AS seq
 FROM exit_records
)
SELECT employee_id,substr(exit_date,1,7) AS period, substr(exit_date,1,4) AS yr,
       exit_type AS kind,exit_reason AS reason,notice_period_days AS notice
FROM ranked WHERE seq=1;
CREATE TABLE presence AS
SELECT substr(attendance_date,1,7) AS period, strftime('%w',attendance_date) AS weekday,
       'Q'||CAST((CAST(substr(attendance_date,6,2) AS INTEGER)+2)/3 AS INTEGER) AS qtr,
       SUM(days) AS scheduled,SUM(hours) AS hours,SUM(overtime) AS extra,
       SUM(CASE WHEN status='Absent' THEN days ELSE 0 END) AS absent,
       SUM(CASE WHEN status LIKE '%Leave' THEN days ELSE 0 END) AS onleave,
       SUM(CASE WHEN status='Work From Home' THEN days ELSE 0 END) AS wfh
FROM attendance GROUP BY 1,2,3;
-- Common calendar, not a person-level join between independently sampled event streams.
CREATE TABLE development AS
WITH r AS (SELECT substr(review_date,1,7) m,count(*) reviews,sum(performance_rating) points,
                  sum(goals_completed) goals FROM performance_reviews GROUP BY 1),
p AS (SELECT substr(promotion_date,1,7) m,count(*) moves,sum(salary_increment_percent) raises FROM promotions GROUP BY 1),
t AS (SELECT substr(training_date,1,7) m,count(*) enrolled,sum(completion_status='Completed') finished,
             sum(cost_per_employee) cost FROM training_records JOIN training_programs USING(program_id) GROUP BY 1),
s AS (SELECT substr(effective_date,1,7) m,count(*) adjustments,sum(increment_percent) increments FROM salary_history GROUP BY 1),
l AS (SELECT substr(start_date,1,7) m,count(*) requests,sum(approval_status='Approved') approved FROM leave_records GROUP BY 1)
SELECT m AS period,substr(m,1,4) yr,'Q'||CAST((CAST(substr(m,6,2) AS INTEGER)+2)/3 AS INTEGER) qtr,
       reviews,points,goals,moves,raises,enrolled,finished,cost,adjustments,increments,requests,approved
FROM r JOIN p USING(m) JOIN t USING(m) JOIN s USING(m) JOIN l USING(m);
CREATE VIEW hiring_trend AS
WITH h AS (SELECT vintage, count(*) hires FROM roster GROUP BY vintage),
v AS (SELECT *,LAG(hires) OVER(ORDER BY vintage) prior FROM h)
SELECT *, ROUND(100.0*(hires-prior)/NULLIF(prior,0),2) AS growth_pct FROM v;
CREATE VIEW city_pay AS
WITH a AS (SELECT city,count(*) active, sum(pay) annual_inr,avg(pay) mean_inr
           FROM roster WHERE state='Active' GROUP BY city)
SELECT *,DENSE_RANK() OVER(ORDER BY annual_inr DESC) AS payroll_rank,
       ROUND(100.0*annual_inr/SUM(annual_inr) OVER(),2) AS payroll_share_pct FROM a;
CREATE VIEW training_mix AS
SELECT training_type, COUNT(*) enrollments, ROUND(100.0*AVG(completion_status='Completed'),2) completion_pct,
       SUM(cost_per_employee) AS list_cost FROM training_records JOIN training_programs USING(program_id)
GROUP BY training_type;
