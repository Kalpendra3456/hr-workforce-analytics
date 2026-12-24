-- Run in SQLite against reports/workforce.sqlite. Each block returns one result.
-- 01 | Roster status by team
SELECT dept, COUNT(*) AS people, SUM(state='Active') AS active,
       ROUND(100.0*AVG(state='Active'),2) AS active_pct
FROM roster GROUP BY dept ORDER BY active DESC;

-- 02 | Representation within each location
WITH groups_by_city AS (
  SELECT city,gender,COUNT(*) AS people FROM roster GROUP BY city,gender
)
SELECT *,ROUND(100.0*people/SUM(people) OVER(PARTITION BY city),2) AS share_pct
FROM groups_by_city ORDER BY city,people DESC;

-- 03 | Rolling first exits
WITH x AS (
  SELECT period,COUNT(*) AS first_exits,SUM(kind='Resignation') AS resignations
  FROM departures GROUP BY period
)
SELECT *,SUM(first_exits) OVER(ORDER BY period ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS trailing_up_to_3_months
FROM x ORDER BY period;

-- 04 | Annual salary concentration
SELECT * FROM city_pay ORDER BY payroll_rank;

-- 05 | Changes in recorded hires
SELECT * FROM hiring_trend ORDER BY vintage;

-- 06 | Normalize overtime by worked days
SELECT period,SUM(scheduled) AS staff_days,ROUND(100.0*SUM(absent)/SUM(scheduled),2) AS absent_pct,
       ROUND(1.0*SUM(extra)/NULLIF(SUM(scheduled-absent-onleave),0),3) AS overtime_per_worked_day
FROM presence GROUP BY period ORDER BY period;

-- 07 | Compare learning categories
SELECT * FROM training_mix ORDER BY completion_pct DESC;

-- 08 | Skill relative to the historical prevalence benchmark
WITH benchmark AS (
 SELECT *,MAX(CASE WHEN method='Prior rate' THEN brier END) OVER(PARTITION BY quarter) AS baseline
 FROM validation
)
SELECT quarter,method,ROUND(auc,4) AS auc,ROUND(brier,6) AS brier,
       ROUND(1-brier/NULLIF(baseline,0),5) AS brier_skill
FROM benchmark ORDER BY quarter,brier;
