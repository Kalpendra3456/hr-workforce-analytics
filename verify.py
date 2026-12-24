"""Regression checks for this snapshot. Run after the data and report builds."""
from pathlib import Path
import json
import sqlite3
import zipfile
import pandas as pd

root = Path(__file__).resolve().parent
with sqlite3.connect(root/'reports/workforce.sqlite') as conn:
    def one(query):
        return conn.execute(query).fetchone()
    assert one("SELECT count(*),count(distinct employee_id),sum(state='Active') FROM roster")== (9096,9096,6022)
    assert one("SELECT sum(pay) FROM roster WHERE state='Active'")== (20802671495,)
    assert one("SELECT sum(active),sum(annual_inr) FROM city_pay")== (6022,20802671495)
    assert one("SELECT count(*),count(distinct employee_id),sum(kind='Resignation') FROM departures")== (654,654,446)
    assert one("SELECT sum(scheduled),sum(absent),sum(extra) FROM presence")== (783000,38951,682735)
    assert one("SELECT sum(enrolled),sum(finished),sum(moves),sum(reviews) FROM development")== (8000,6381,2500,6000)
    assert one("SELECT hires FROM hiring_trend WHERE vintage='2025'")== (922,)
    assert one("PRAGMA integrity_check")== ('ok',)
    results = pd.read_sql_query('SELECT * FROM validation',conn)
    assert len(results)==12 and results.groupby('quarter').method.nunique().eq(3).all()
    assert results.groupby('quarter')['observed'].nunique().eq(1).all()
    assert results.auc.between(0,1).all() and results.query("method=='Prior rate'").auc.eq(.5).all()
    assert results.query("quarter=='2025Q4'")['observed'].eq(84).all()
    assert results.groupby('quarter').eligible.first().diff().dropna().tolist()==[-v for v in results.groupby('quarter')['observed'].first().tolist()[:-1]]
for package in (root/'dashboards/Workforce.pbit', root/'dashboards/People Analytics.pbix'):
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        pages=json.loads(z.read('Report/Layout').decode('utf-16le'))['sections']
        assert len(pages)==8
        assert len([key for key in z.namelist() if key.endswith('.png')]) == 8
        assert sum(json.loads(v['config'])['singleVisual']['visualType']=='donutChart' for page in pages for v in page['visualContainers'])==3
        for page in pages:
            visuals=[json.loads(v['config'])['singleVisual'] for v in page['visualContainers']]
            assert sum(v['visualType']=='card' for v in visuals)==4
            assert any(v['visualType']=='slicer' for v in visuals)
        if package.suffix=='.pbit':
            tables=json.loads(z.read('DataModelSchema').decode('utf-16le'))['model']['tables']
            assert len(tables)==5
            print(sum(len(t['measures']) for t in tables),'DAX measures')
assert (root/'dashboards/Workforce.pbit').is_file()
print('All workforce checks passed')


# Verify the published materials when running from a complete checkout.
if (root/'README.md').exists():
    import re
    from hashlib import sha256
    for doc in [root/'README.md', *root.glob('docs/*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',doc.read_text(encoding='utf-8-sig')):
            assert (doc.parent/link.replace('%20',' ')).exists(), link
    images = sorted(root.glob('docs/screenshots/*.png'))
    gallery = re.findall(r'!\[[^\]]+\]\((docs/screenshots/[^)]+)\)', (root/'README.md').read_text(encoding='utf8'))
    assert [root/path for path in gallery] == images, 'Check all eight README previews and their order'
    assert len(images)==8 and len({sha256(f.read_bytes()).digest() for f in images})==8
    assert all(f.read_bytes().startswith(b'\x89PNG') for f in images)
    assert len(list(root.glob('reports/sql/*.csv')))==8
    assert (root/'dashboards/People Analytics.pbix').exists()
    print('Documentation and gallery verified')
