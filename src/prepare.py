"""Build a portable, reduced synthetic extract from the original HR folder."""
import sys
from pathlib import Path
import pandas as pd

source = Path(sys.argv[1]) / '03_data_engineering' / 'cleanded_data'
target = Path(__file__).resolve().parents[1] / 'data/input'
target.mkdir(exist_ok=True, parents=True)
keep = {
    'employees_india': 'employee_id gender hire_date department_id city employment_type employment_status salary_inr performance_rating work_mode',
    'exit_records': 'exit_id employee_id exit_date exit_type exit_reason notice_period_days',
    'leave_records': 'leave_id employee_id start_date total_leave_days approval_status',
    'performance_reviews': 'review_id employee_id review_date performance_rating goals_completed',
    'promotions': 'promotion_id employee_id promotion_date salary_increment_percent',
    'training_records': 'training_id employee_id program_id training_date completion_status score',
    'training_programs': 'program_id training_type cost_per_employee',
    'salary_history': 'salary_id employee_id effective_date increment_percent',
    'attendance': 'employee_id attendance_date status working_hours overtime_hours'
}
for name, cols in keep.items():
    frame = pd.read_csv(source / (name+'.csv'), usecols=cols.split())
    if name == 'attendance':
        assert not frame.duplicated(['employee_id','attendance_date']).any()
        assert frame.groupby('attendance_date').employee_id.nunique().eq(3000).all()
        frame = frame.groupby(['attendance_date','status'],as_index=False).agg(
            days=('employee_id','size'),hours=('working_hours','sum'),overtime=('overtime_hours','sum'))
    frame.to_csv(target / (name+'.csv'),index=False)
    print(name,len(frame))
