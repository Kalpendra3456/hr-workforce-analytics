import json,zipfile,csv,io,base64,zlib,uuid,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'data/mart'
out=root/'dashboards'
z=zipfile.ZipFile(out/'layout-base.zip')
dump=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
uid=lambda:uuid.uuid4().hex[:20]
model=dict(defaultPowerBIDataSourceVersion='powerBI_V3',culture='en-US',tables=[],relationships=[],sourceQueryCulture='en-US')
schema=dict(name='Workforce',compatibilityLevel=1550,model=model)
tab={}
fields={}
def read(name):
    return list(csv.DictReader(open(src/(name+'.csv'),encoding='utf-8-sig')))
def table(name,rows,spec):
    cols=[]
    buf=io.StringIO()
    wr=csv.writer(buf)
    for r in rows:wr.writerow([r[c] for c in spec])
    b=base64.b64encode(zlib.compress(buf.getvalue().encode(),9)[2:-4]).decode()
    types=[]
    for c,desc in spec.items():
        label,dtype=desc.split(':') if ':' in desc else (desc,'s')
        dt,mt={'s':('string','type text'),'i':('int64','Int64.Type'),'d':('double','type number')}[dtype]
        cols.append(dict(name=label,dataType=dt,sourceColumn=label,summarizeBy='none'))
        types.append('{"'+label+'", '+mt+'}')
        fields[name,label]='Column'
    m='let\n Data = Binary.Decompress(Binary.FromText(Text.Combine({'+','.join(dump(b[i:i+18000]) for i in range(0,len(b),18000))+'}), BinaryEncoding.Base64), Compression.Deflate),\n Rows = Csv.Document(Data,[Delimiter=",", Columns={'+','.join(dump(c['name']) for c in cols)+'}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n Result = Table.TransformColumnTypes(Table.ReplaceValue(Rows,"",null,Replacer.ReplaceValue,Table.ColumnNames(Rows)),{'+','.join(types)+'},"en-US")\nin Result'
    assert zlib.decompress(base64.b64decode(b),-15).decode()==buf.getvalue()
    t=dict(name=name,columns=cols,partitions=[dict(name=name,mode='import',source=dict(type='m',expression=m.splitlines()))],measures=[])
    tab[name]=t
    model['tables'].append(t)
def measure(t,n,e,fmt='#,0'):
    tab[t]['measures'].append(dict(name=n,expression=e,formatString=fmt))
    fields[t,n]='Measure'
def dataset(name, cols, measures):
    spec = dict(pair.split('=',1) for pair in cols.split('|'))
    rows=read(name.lower())
    if name=='Presence':
        for row in rows: row['weekday']=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][int(row['weekday'])]
    table(name,rows,spec)
    for row in measures.strip().splitlines():
        label,fmt,expr=row.split('|')
        measure(name,label,expr,{'n':'#,0','p':'0.0%','m':'#,0.00','r':'0.0000'}[fmt])

dataset('Roster','gender=Gender|city=City|dept=Department|contract=Contract|mode=Work mode|state=Status|pay=INR:i|rating=Rating:i|vintage=Hire year|hired=Hire month|band=Salary band',
"""
People|n|COUNTROWS(Roster)
Active staff|n|CALCULATE([People],KEEPFILTERS(Roster[Status]="Active"))+0
Active share|p|DIVIDE([Active staff],[People])
Resigned|n|CALCULATE([People],KEEPFILTERS(Roster[Status]="Resigned"))+0
Terminated|n|CALCULATE([People],KEEPFILTERS(Roster[Status]="Terminated"))+0
Remote share|p|DIVIDE(CALCULATE([People],KEEPFILTERS(Roster[Work mode]="Remote"))+0,[People])
Hybrid share|p|DIVIDE(CALCULATE([People],KEEPFILTERS(Roster[Work mode]="Hybrid"))+0,[People])
Women share|p|DIVIDE(CALCULATE([People],KEEPFILTERS(Roster[Gender]="Female"))+0,[People])
Full time share|p|DIVIDE(CALCULATE([People],KEEPFILTERS(Roster[Contract]="Full-Time"))+0,[People])
Active pay Cr|m|CALCULATE(SUM(Roster[INR]),Roster[Status]="Active")/10000000
Mean pay L|m|CALCULATE(AVERAGE(Roster[INR]),Roster[Status]="Active")/100000
Median pay L|m|CALCULATE(MEDIAN(Roster[INR]),Roster[Status]="Active")/100000
P90 pay L|m|CALCULATE(PERCENTILE.INC(Roster[INR],0.9),Roster[Status]="Active")/100000
Recorded hires|n|[People]
Cities|n|DISTINCTCOUNT(Roster[City])
Departments|n|DISTINCTCOUNT(Roster[Department])
""")
dataset('Departures','period=Month|yr=Year|kind=Exit type|reason=Recorded reason|notice=Notice:i',
"""
First exits|n|COUNTROWS(Departures)
Resignations|n|CALCULATE([First exits],KEEPFILTERS(Departures[Exit type]="Resignation"))+0
Resignation mix|p|DIVIDE([Resignations],[First exits])
Notice days|m|AVERAGE(Departures[Notice])
Short notice|n|CALCULATE([First exits],Departures[Notice]<30)+0
""")
dataset('Presence','period=Month|weekday=Weekday|qtr=Quarter|scheduled=Scheduled:i|hours=Hours:i|extra=Extra:i|absent=Absent:i|onleave=Leave:i|wfh=WFH:i',
"""
Staff days|n|SUM(Presence[Scheduled])
Absent days|n|SUM(Presence[Absent])
Leave days|n|SUM(Presence[Leave])
Days worked|n|[Staff days]-[Absent days]-[Leave days]
Attendance rate|p|DIVIDE([Days worked],[Staff days])
Absence rate|p|DIVIDE([Absent days],[Staff days])
Remote days|n|SUM(Presence[WFH])
Overtime hours|n|SUM(Presence[Extra])
Hours per day|m|DIVIDE(SUM(Presence[Hours]),[Days worked])
""")
dataset('Development','period=Month|yr=Year|qtr=Quarter|reviews=Review count:i|points=Points:d|goals=Goals:i|moves=Moves:i|raises=Raises:d|enrolled=Enrolled:i|finished=Finished:i|cost=Cost:d|adjustments=Adjustments:i|increments=Increments:d|requests=Requests:i|approved=Approved:i',
"""
Reviews|n|SUM(Development[Review count])
Mean rating|m|DIVIDE(SUM(Development[Points]),[Reviews])
Promotions|n|SUM(Development[Moves])
Mean raise|p|DIVIDE(SUM(Development[Raises]),[Promotions])/100
Enrollments|n|SUM(Development[Enrolled])
Completion|p|DIVIDE(SUM(Development[Finished]),[Enrollments])
Course cost L|m|SUM(Development[Cost])/100000
Pay changes|n|SUM(Development[Adjustments])
Mean increment|p|DIVIDE(SUM(Development[Increments]),[Pay changes])/100
Leave approval|p|DIVIDE(SUM(Development[Approved]),SUM(Development[Requests]))
""")
dataset('Validation','quarter=Test quarter|method=Model|eligible=Eligible:i|observed=Observed:i|expected=Expected:d|actual=Actual:d|predicted=Predicted:d|auc=AUC:d|brier=Error score:d|precision=AP:d',
"""
Tree AUC|r|CALCULATE(AVERAGE(Validation[AUC]),Validation[Model]="Boosted trees")
Logistic AUC|r|CALCULATE(AVERAGE(Validation[AUC]),Validation[Model]="Logistic")
Base Brier|r|CALCULATE(AVERAGE(Validation[Error score]),Validation[Model]="Prior rate")
Tree Brier|r|CALCULATE(AVERAGE(Validation[Error score]),Validation[Model]="Boosted trees")
ROC AUC|r|AVERAGE(Validation[AUC])
Brier score|r|AVERAGE(Validation[Error score])
Avg precision|r|AVERAGE(Validation[AP])
Observed rate|p|AVERAGE(Validation[Actual])
Forecast rate|p|AVERAGE(Validation[Predicted])
Risk set|n|AVERAGE(Validation[Eligible])
Exit count|n|AVERAGE(Validation[Observed])
""")

layout=json.loads(z.read('Report/Layout').decode('utf-16le'))
layout['sections']=[]
def lit(v):return {'expr':{'Literal':{'Value':v}}}
def st(s):return lit("'"+s+"'")
def color(s):return {'solid':{'color':st(s)}}
def prop(**p):return [dict(properties=p)]
navy='#201D49'
teal='#5542D8'
white='#FFFFFF'
art=[]
layout['resourcePackages'].append(dict(resourcePackage=dict(name='RegisteredResources',type=1,items=art,disabled=False)))
def page(title,subtitle):
    global vs
    vs=[]
    n=len(layout['sections'])
    name=f'page{n+1}.png'
    art.append(dict(name=name,path=name,type=100))
    resource=dict(expr=dict(ResourcePackageItem=dict(PackageName='RegisteredResources',PackageType=1,ItemName=name)))
    background=prop(color=color('#EFF1FA'),transparency=lit('0D'),image=dict(image=dict(name=st(name),url=resource,scaling=st('Fit'))))
    layout['sections'].append(dict(id=n,name=uid(),displayName=title,filters='[]',ordinal=n,visualContainers=vs,config=dump(dict(objects=dict(background=background))),displayOption=1,width=1440,height=900))
def add(single,x,y,w,h):
    i=len(vs)+1
    pos=dict(x=x,y=y,width=w,height=h,z=i*1000,tabOrder=i*1000)
    vs.append(dict(**pos,config=dump(dict(name=uid(),layouts=[dict(id=0,position=pos)],singleVisual=single)),filters='[]'))
def vis(kind,title,items,x,y,w,h,sort=None):
    pr={};fr={};sel=[];refs=[]
    for role,field in items:
        if '.' in field:t,n=field.split('.',1)
        else:t,n=next((a,b) for (a,b),k in fields.items() if b==field and k=='Measure')
        alias=t.lower()
        fr[alias]=dict(Name=alias,Entity=t,Type=0)
        ref={fields[t,n]:dict(Expression=dict(SourceRef=dict(Source=alias)),Property=n)}
        refs.append(ref)
        q=t+'.'+n
        sel.append(dict(**ref,Name=q,NativeReferenceName=n))
        pr.setdefault(role,[]).append(dict(queryRef=q))
    query=dict(Version=2,From=list(fr.values()),Select=sel)
    if sort is not None:query['OrderBy']=[dict(Direction=1 if sort==0 else 2,Expression=refs[sort])]
    obj={}
    card=kind=='card'
    hero=card and x<200
    ink=white if hero else navy
    vc=dict(background=prop(show=lit('false'),transparency=lit('100D')),border=prop(show=lit('false')))
    if title:vc['title']=prop(show=lit('true'),text=st(title),fontColor=color('#F3EFFF' if hero else '#534F74' if card else navy),fontSize=lit('12D' if card else '13D'),fontFamily=st('Segoe UI Semibold'),alignment=st('center' if card else 'left'))
    if card:obj=dict(labels=prop(color=color(ink),fontSize=lit('26D'),fontFamily=st('Segoe UI Bold'),labelDisplayUnits=lit('1D')),categoryLabels=prop(show=lit('false')))
    elif kind=='slicer':obj=dict(data=prop(mode=st('Dropdown')),selection=prop(singleSelect=lit('false'),selectAllCheckboxEnabled=lit('true')),header=prop(show=lit('true'),fontColor=color(navy),textSize=lit('11D')))
    elif kind=='tableEx':
        obj=dict(grid=prop(rowPadding=lit('4D'),gridHorizontal=lit('false')),columnHeaders=prop(fontColor=color(white),backColor=color('#352D78'),fontSize=lit('11D')),values=prop(fontSize=lit('11D'),backColorPrimary=color('#F1F1FE'),backColorSecondary=color('#FFFFFF'),fontColorPrimary=color(navy),fontColorSecondary=color(navy)),total=prop(fontColor=color('#4231A9'),backColor=color('#E6E3FF')))
    elif kind=='donutChart':
        obj=dict(legend=prop(show=lit('true'),position=st('BottomCenter')),labels=prop(show=lit('true'),labelStyle=st('Percent of total'),fontSize=lit('10D')),slices=prop(innerRadius=lit('65D')))
    else:
        accent=teal if x<400 else '#009C90'
        obj=dict(dataPoint=prop(defaultColor=color(accent)),legend=prop(show=lit('true'),position=st('Top')),categoryAxis=prop(showAxisTitle=lit('false'),labelColor=color('#484763')),valueAxis=prop(showAxisTitle=lit('false'),gridlineColor=color('#E1E2F2')))
        if kind in ('clusteredBarChart','clusteredColumnChart'):obj['labels']=prop(show=lit('true'),labelDisplayUnits=lit('1D'),fontSize=lit('9D'))
        if kind=='lineChart':obj['lineStyles']=prop(showMarker=lit('true'),markerSize=lit('5D'),strokeWidth=lit('3D'))
    if kind=='lineChart' and len(items)>2:
        obj['dataPoint']=[dict(selector=dict(metadata=a['Name']),properties=dict(fill=color(c))) for a,c in zip(sel[1:],[teal,'#E56A3F'])]
    if kind=='tableEx':
        first=275 if items[0][1].endswith('reason') else 213
        widths=[first]+[(1312-first)//(len(items)-1)]*(len(items)-1)
        obj['columnWidth']=[dict(selector=dict(metadata=a['Name']),properties=dict(value=lit(str(v)+'D'))) for a,v in zip(sel,widths)]
    add(dict(visualType=kind,projections=pr,prototypeQuery=query,objects=obj,vcObjects=vc,drillFilterOtherVisuals=True),x,y,w,h)
def report(dataset,title,subtitle,filters,cards,left,right,detail,order=0):
    page(title,subtitle)
    n=len(layout['sections'])
    field=lambda c:dataset+'.'+c
    filters=filters.split('|')
    step=1368//len(filters)
    for i,f in enumerate(filters):
        vis('slicer','',[('Values',field(f))],44+i*step,129,step-20,67)
    pretty={'Active pay Cr':'Active payroll (Cr)','Mean pay L':'Mean pay (L)','Median pay L':'Median pay (L)','P90 pay L':'P90 pay (L)','People':'Roster size','Women share':'Women in workforce','Tree AUC':'Boosted tree AUC','Tree Brier':'Tree Brier score','Base Brier':'Baseline Brier score'}
    for i,m in enumerate(cards.split('|')):
        vis('card',pretty.get(m,m),[('Values',m)],109+352*i,232,234,89)
    charts=[(left,24,808),(right,848,568)]
    if n in (1,2,5):
        mix={1:('Status mix','Status'),2:('Work mode','Work mode'),5:('Contract mix','Contract')}[n]
        charts=[(left,24,512),((*mix,'People',False),552,380),(right,948,468)]
    for (label,col,values,trend),x,w in charts:
        kind='donutChart' if x==552 else 'lineChart' if trend else 'clusteredColumnChart' if (n==2 and x==24) or (n in (6,7) and x==848) else 'clusteredBarChart'
        vis(kind,label,[('Category',field(col))]+[('Y',m) for m in values.split('|')],x+30,358,w-44,245,0 if trend or kind=='clusteredColumnChart' else 1)
    cols=detail[1].split('|')
    vis('tableEx',detail[0],[('Values',field(f[1:]) if f.startswith('@') else f) for f in cols],54,644,1340,222,order)
core='Department|City|Work mode|Contract'
report('Roster','Workforce overview','Roster status   /   Hires through December 2025',core,
       'People|Active staff|Active share|Departments',
       ('Roster by department','Department','People',False),
       ('Active staff by city','City','Active staff',False),
       ('Workforce mix by city   /   Status comes from the employee file','@City|People|Active staff|Active share|Resigned|Terminated|Full time share|Remote share'),2)
report('Roster','Demographics','Representation across all eligible roster records',core,
       'People|Women share|Hybrid share|Remote share',
       ('People by gender','Gender','People',False),
       ('Employment type','Contract','People',False),
       ('Representation and work patterns','@Department|People|Women share|Active share|Full time share|Remote share|Hybrid share'),1)
report('Departures','Exit patterns','First event per ID in the separate 2024–25 activity log',
       'Year|Month|Exit type|Recorded reason','First exits|Resignations|Resignation mix|Notice days',
       ('First exits and resignations by month','Month','First exits|Resignations',True),
       ('First exits by recorded type','Exit type','First exits',False),
       ('Recorded reasons   /   Short notice means fewer than 30 days','@Recorded reason|First exits|Resignations|Resignation mix|Notice days|Short notice'),1)
report('Roster','Compensation','Active staff only   /   INR in crore (Cr) and lakh (L)',core,
       'Active pay Cr|Mean pay L|Median pay L|P90 pay L',
       ('Annual salary total by department in crore','Department','Active pay Cr',False),
       ('Active staff by salary band','Salary band','Active staff',False),
       ('Annual salary distribution by city   /   Snapshot values','@City|Active staff|Active pay Cr|Mean pay L|Median pay L|P90 pay L'),2)
report('Roster','Hiring cohorts','Recorded starts   /   2016–2025   /   All statuses',
       'Hire year|Department|City|Contract','Recorded hires|Full time share|Remote share|Cities',
       ('Starts by hire year','Hire year','Recorded hires',True),
       ('Starts by work mode','Work mode','Recorded hires',False),
       ('Hire cohorts   /   Current status shares vary with observation time','@Hire year|Recorded hires|Active staff|Active share|Full time share|Remote share|Hybrid share'))
report('Presence','Attendance and leave','2025   /   Separate panel of 3,000 IDs',
       'Quarter|Month|Weekday','Staff days|Attendance rate|Absence rate|Overtime hours',
       ('Absent and leave days by month','Month','Absent days|Leave days',True),
       ('Overtime by weekday','Weekday','Overtime hours',False),
       ('Attendance detail   /   Remote work counts as attendance','@Month|Staff days|Days worked|Remote days|Absent days|Leave days|Hours per day|Overtime hours'))
report('Development','Performance and growth','Monthly event totals   /   2024–2025',
       'Year|Quarter|Month','Reviews|Mean rating|Promotions|Completion',
       ('Training enrollments and reviews','Month','Enrollments|Reviews',True),
       ('Promotions by calendar quarter','Quarter','Promotions',False),
       ('Learning and progression   /   Course list cost in INR lakh','@Month|Reviews|Mean rating|Promotions|Mean raise|Enrollments|Completion|Course cost L|Pay changes'))
report('Validation','Attrition model audit','Next-quarter first exit   /   AUC near 0.50 indicates chance ranking',
       'Test quarter','Tree AUC|Logistic AUC|Base Brier|Tree Brier',
       ('Ranking performance by test quarter','Test quarter','Tree AUC|Logistic AUC',True),
       ('Mean Brier score by model   /   Lower is better','Model','Brier score',False),
       ('Quarterly results   /   Totals are row averages across the selected tests','@Test quarter|@Model|Risk set|Exit count|Observed rate|Forecast rate|ROC AUC|Brier score|Avg precision'))

def enc(o):return dump(o).encode('utf-16le')
model['annotations']=[dict(name='PBI_QueryOrder',value=dump(list(tab))),dict(name='__PBI_TimeIntelligenceEnabled',value='0')]
with zipfile.ZipFile(out/'Workforce.pbit','w',zipfile.ZIP_DEFLATED) as dst:
    for item in art:
        dst.write(out/'art'/item['path'],'Report/StaticResources/RegisteredResources/'+item['path'])
    for k in z.namelist():
        if k in ['SecurityBindings','DataModel','DiagramLayout']:continue
        data=z.read(k)
        if k=='Report/Layout':data=enc(layout)
        if k=='[Content_Types].xml':
            data=re.sub(b'<Override PartName="/(SecurityBindings|DiagramLayout)"[^>]+/>',b'',data).replace(b'/DataModel"',b'/DataModelSchema"')
            data=data.replace(b'</Types>',b'<Default Extension="png" ContentType="image/png" /></Types>')
        dst.writestr(k,data)
    dst.writestr('DataModelSchema',enc(schema))
(out/'Measures.dax').write_text('\n\n'.join('// '+t['name']+'\n'+m['name']+' = '+m['expression'] for t in model['tables'] for m in t['measures']),encoding='utf8')
print([(s['displayName'],len(s['visualContainers'])) for s in layout['sections']])
