"""Rebuild the SQLite warehouse, reporting marts and out-of-time model evaluation."""
from pathlib import Path
import os
os.environ.setdefault('OMP_NUM_THREADS','2')
import sqlite3
import json
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, brier_score_loss, average_precision_score

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'reports'
MART = ROOT/'data/mart'
for folder in (OUT,MART):
    folder.mkdir(exist_ok=True,parents=True)

def validate(ok, message):
    if not ok:
        raise ValueError(message)

def backtest(raw):
    # Synthetic activity population defined in the original generator, independent of roster.
    users = pd.Index(range(1,3001),name='employee_id')
    first = raw['exit_records'].groupby('employee_id').exit_date.min().reindex(users)
    results, history = [], []
    for date in pd.date_range('2024-06-30','2025-09-30',freq='QE'):
        cut = str(date.date())
        end = str((date+pd.offsets.QuarterEnd()).date())
        ids = first.index[first.isna() | first.gt(cut)]
        x = pd.DataFrame(index=ids)
        for stream,col in [('leave_records','start_date'),('training_records','training_date'),
                           ('promotions','promotion_date'),('performance_reviews','review_date'),
                           ('salary_history','effective_date')]:
            events = raw[stream]
            for days in (30,90,180):
                start = str((date-pd.Timedelta(days=days)).date())
                count = events.loc[events[col].gt(start)&events[col].le(cut)].groupby('employee_id').size()
                x[f'{stream}_{days}'] = count.reindex(ids,fill_value=0)
        y = first.loc[ids].le(end).astype(int).to_numpy()
        if len(history)>=2:
            train = pd.concat([h[0] for h in history])
            target = np.concatenate([h[1] for h in history])
            models = {'Prior rate':None,'Logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)),
                      'Boosted trees':HistGradientBoostingClassifier(max_iter=50,max_leaf_nodes=5,
                            learning_rate=.05,random_state=42,early_stopping=False)}
            for name, model in models.items():
                score = (model.fit(train,target).predict_proba(x)[:,1] if model is not None
                         else np.full(len(y),target.mean()))
                results.append(dict(quarter=str(pd.Period(end,freq='Q')),method=name,
                    eligible=len(y),observed=int(y.sum()),expected=score.sum(),actual=y.mean(),
                    predicted=score.mean(),auc=roc_auc_score(y,score),brier=brier_score_loss(y,score),
                    precision=average_precision_score(y,score)))
        history.append((x,y))
    return pd.DataFrame(results)

def main():
    raw = {}
    audit = {}
    db = OUT/'workforce.sqlite'
    tmp = OUT/'build.tmp'
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    try:
        for p in sorted((ROOT/'data/input').glob('*.csv')):
            frame = pd.read_csv(p)
            key = ['attendance_date','status'] if p.stem=='attendance' else [frame.columns[0]]
            validate(not frame.duplicated(key).any(),p.name+' duplicate key')
            validate(not frame.drop(columns=['score'],errors='ignore').isna().any().any(),p.name+' missing values')
            for c in frame.columns:
                if c.endswith('_date'):
                    pd.to_datetime(frame[c],format='%Y-%m-%d',errors='raise')
            if 'employee_id' in frame and p.stem!='employees_india':
                validate(frame.employee_id.between(1,3000).all(),p.name+' event ID out of range')
            audit[p.stem] = len(frame)
            frame.to_sql(p.stem,con,index=False)
            raw[p.stem] = frame
        validate(raw['training_records'].program_id.isin(raw['training_programs'].program_id).all(),'Unknown program')
        validate(raw['attendance'].groupby('attendance_date').days.sum().eq(3000).all(),'Missing employee-days')
        con.executescript((ROOT/'sql/warehouse.sql').read_text(encoding='utf-8-sig'))
        tests = backtest(raw)
        tests.to_sql('validation',con,index=False)
        for name in ['roster','departures','presence','development','validation','hiring_trend','city_pay','training_mix']:
            frame = pd.read_sql_query('SELECT * FROM '+name,con)
            audit[name] = len(frame)
            frame.to_csv((MART if name in ['roster','departures','presence','development','validation'] else OUT)/(name+'.csv'),index=False)
        answers = OUT/'sql'
        answers.mkdir(exist_ok=True)
        statements = (ROOT/'sql/analysis.sql').read_text(encoding='utf-8-sig').split(';')
        for number, stmt in enumerate((q for q in statements if q.strip()),1):
            result = pd.read_sql_query(stmt, con)
            validate(len(result)>0,'Empty SQL report')
            result.to_csv(answers/f'{number:02}.csv',index=False)
        catalog = pd.read_sql_query(
            "SELECT m.name AS dataset,m.type AS object_type,p.name AS field,p.type AS storage "
            "FROM sqlite_master m JOIN pragma_table_info(m.name) p "
            "WHERE m.type IN ('table','view') ORDER BY m.name,p.cid",con)
        catalog.to_csv(OUT/'schema.csv',index=False)
        audit['future_hires_excluded'] = audit['employees_india']-audit['roster']
        audit['repeat_exit_rows_excluded'] = audit['exit_records']-audit['departures']
        validate(audit['development']==24,'Incomplete months')
        validate(con.execute('SELECT SUM(enrolled),SUM(moves),SUM(reviews),SUM(requests),SUM(adjustments) FROM development').fetchone()==tuple(audit[k] for k in ['training_records','promotions','performance_reviews','leave_records','salary_history']),'Event totals')
        (OUT/'quality.json').write_text(json.dumps(audit,indent=2))
        print(audit)
        print(tests.groupby('method')[['auc','brier','precision']].mean())
        for q in ['SELECT state,count(*),avg(pay),sum(pay) FROM roster GROUP BY state',
                  'SELECT sum(absent),sum(scheduled),sum(extra) FROM presence',
                  'SELECT kind,count(*) FROM departures GROUP BY kind']:
            print(con.execute(q).fetchall())
    finally:
        con.close()
    tmp.replace(db)

if __name__=='__main__':
    main()
