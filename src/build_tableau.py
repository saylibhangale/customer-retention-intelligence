"""Build editable Tableau workbook with a bundled Hyper extract and CSV fallback.
Tableau Desktop rendering must be validated on a Tableau installation."""
from pathlib import Path
import json, zipfile, xml.etree.ElementTree as E
import pandas as pd
from tableauhyperapi import HyperProcess, Telemetry, Connection, CreateMode, TableDefinition, SqlType, Inserter, TableName
R=Path(__file__).resolve().parents[1]; P=R/'data/processed'; T=R/'tableau'; T.mkdir(exist_ok=True)
m=json.loads((R/'reports/metrics.json').read_text()); model=m['model']
o=pd.read_csv(P/'orders.csv'); c=pd.read_csv(P/'customer_snapshot.csv'); co=pd.read_csv(P/'cohorts.csv'); ex=pd.read_csv(P/'experience.csv'); er=pd.read_csv(P/'experience_retention.csv'); de=pd.read_csv(P/'model_deciles.csv'); exp=pd.read_csv(P/'experiment.csv'); sc=pd.read_csv(P/'strategy_scenarios.csv')
rows=[]; specs=[]
def chart(name,labels,values,kind='Bar',series=None,color='#168276',fmt='n#,##0.0',vertical=False):
    labels=list(labels); values=list(values); series=['All']*len(labels) if series is None else list(series)
    for a,b,v in zip(labels,series,values):rows.append((name,str(a),str(b),float(v)))
    specs.append(dict(name=name,kind=kind,color=color,fmt=fmt,vertical=vertical,multi=len(set(series))>1))
month=o.groupby('purchase_month').agg(sales=('item_sales','sum'),customers=('customer_unique_id','nunique')).reset_index()
chart('Monthly item sales (BRL)',month.purchase_month,month.sales,'Line',fmt='n#,##0',vertical=True)
chart('Monthly purchasing customers',month.purchase_month,month.customers,'Line',fmt='n#,##0',vertical=True,color='#5966A8')
late=er.groupby('late_group').agg(customers=('customers','sum'),repeats=('repeat_customers','sum'));chart('90-day repeat by first delivery (%)',late.index,100*late.repeats/late.customers,fmt='n0.00',color='#D38A4E')
seg=c.groupby('segment').agg(customers=('customer_key','size'),revenue=('historical_sales','sum')).sort_values('customers',ascending=False)
chart('Customer lifecycle segments',seg.index,seg.customers,fmt='n#,##0')
chart('Observed historical value by segment (BRL)',seg.index,seg.revenue,fmt='n#,##0',color='#5966A8')
# Weighted pooled rate by age, restricted to 2017 cohorts with full first 6 months.
heat=co[(co.cohort>='2017-01')&(co.cohort<='2018-02')&(co.month_age<=6)].copy()
chart('Cohort monthly activity (%)',heat.cohort,heat.retention_pct,'Square',series=['M'+str(x) for x in heat.month_age],fmt='n0.0')
rv=o.review_score.value_counts().sort_index();chart('Review ratings distribution',rv.index.astype(str),rv,vertical=True,fmt='n#,##0',color='#5966A8')
neg=ex[(ex.rating_sentiment=='Negative') & (~ex.topic.isin(['No text']))].groupby('topic').reviews.sum().sort_values(ascending=False);chart('Negative-rated review text topics',neg.index,neg,fmt='n#,##0',color='#BD624E')
e2=er.groupby('rating_group').agg(customers=('customers','sum'),repeats=('repeat_customers','sum'));chart('90-day repeat by first rating (%)',e2.index,100*e2.repeats/e2.customers,fmt='n0.00')
chart('Repeat likelihood by model decile (%)',de.decile.map(lambda v:f'{v:02d}'),100*de.actual_repeat_rate,'Line',vertical=True,fmt='n0.00')
grp=c.groupby('risk_band').agg(customers=('customer_key','size'),opp=('revenue_opportunity_proxy','sum'))
chart('Relative inactivity risk groups',grp.index,grp.customers,fmt='n#,##0',color='#BD624E')
chart('One-basket opportunity proxy (BRL)',grp.index,grp.opp,fmt='n#,##0',color='#D38A4E')
chart('Simulated repeat rate by treatment (%)',exp.group,100*exp.repeat_rate,fmt='n0.00',color='#5966A8',vertical=True)
chart('Scenario net contribution (BRL)',sc.lift_pp.map(lambda x:f'{x:g} pp'),sc.net_contribution_brl,'Square',series=sc.intervention_cost_brl.map(lambda x:f'R$ {x:g}'),fmt='n#,##0')
sdf=pd.DataFrame(rows,columns=['Panel','Category','Series','Value']);sdf.to_csv(T/'retention_summary.csv',index=False)
ext=T/'Retention.hyper'
use_hyper=True
try:
 with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
    with Connection(hp.endpoint,str(ext),CreateMode.CREATE_AND_REPLACE) as cx:
        cx.catalog.create_schema('Extract')
        td=TableDefinition(TableName('Extract','Extract'),[TableDefinition.Column('Panel',SqlType.text()),TableDefinition.Column('Category',SqlType.text()),TableDefinition.Column('Series',SqlType.text()),TableDefinition.Column('Value',SqlType.double())])
        cx.catalog.create_table(td)
        with Inserter(cx,td) as ins:ins.add_rows(rows);ins.execute()
        assert cx.execute_scalar_query('SELECT COUNT(*) FROM "Extract"."Extract"')==len(rows)
except Exception as e:
    use_hyper=False
    print('Hyper server unavailable; using portable CSV extract:',e)

def add(p,tag,**attrs): return E.SubElement(p,tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
def txt(p,tag,s,**attrs): q=add(p,tag,**attrs);q.text=str(s);return q
def fmt(p,attr,val):add(p,'format',attr=attr,value=val)
def style(p,element,values):
    rule=add(p,'style-rule',element=element)
    for a,v in values.items():fmt(rule,a,v)
def title(p,s,sz=12,color='#19394A',bold='true'):
    f=add(p,'formatted-text');txt(f,'run',s,fontname='Tableau Medium',fontsize=sz,fontcolor=color,bold=bold)
source='hyper.retention' if use_hyper else 'textscan.retention'
w=E.Element('workbook',{'xmlns:user':'http://www.tableausoftware.com/xml/user','version':'18.1','original-version':'18.1','source-platform':'mac'})
ds=add(add(w,'datasources'),'datasource',caption='Retention | validated aggregate marts',inline='true',name=source,version='18.1')
if use_hyper:
    conn=add(ds,'connection',**{'class':'hyper','dbname':'Data/Extracts/Retention.hyper','schema':'Extract','tablename':'Extract','authentication':'auth-none'})
    add(conn,'relation',name='Extract',table='[Extract].[Extract]',type='table')
else:
    conn=add(ds,'connection',**{'class':'textscan','directory':'Data','filename':'retention_summary.csv','password':'','server':''})
    rel=add(conn,'relation',name='retention_summary.csv',table='[retention_summary#csv]',type='table')
    cols=add(rel,'columns',character_set='UTF-8',header='yes',locale='en_US',separator=',')
    for idx,f in enumerate(sdf.columns):add(cols,'column',datatype='real' if f=='Value' else 'string',name=f,ordinal=idx)
metadata=add(conn,'metadata-records')
def coldef(parent,f):
    a={'datatype':'real' if f=='Value' else 'string','name':f'[{f}]','role':'measure' if f=='Value' else 'dimension','type':'quantitative' if f=='Value' else 'nominal'}
    return add(parent,'column',**a)
for ix,f in enumerate(sdf.columns):
    mr=add(metadata,'metadata-record',**{'class':'column'})
    for k,v in [('remote-name',f),('remote-type',5 if f=='Value' else 129),('local-name',f'[{f}]'),('parent-name','[Extract]' if use_hyper else '[retention_summary.csv]'),('remote-alias',f),('ordinal',ix),('local-type','real' if f=='Value' else 'string'),('aggregation','Sum' if f=='Value' else 'Count'),('contains-null','false')]:txt(mr,k,v)
    coldef(ds,f)
ws=add(w,'worksheets')
def instance(dep,f):
    isv=f=='Value'; name=f'[{"sum" if isv else "none"}:{f}:{"qk" if isv else "nk"}]'
    a={'column':f'[{f}]','derivation':'Sum' if isv else 'None','name':name,'type':'quantitative' if isv else 'nominal'}
    if not isv:a['pivot']='key'
    add(dep,'column-instance',**a);return f'[{source}].{name}'
for s in specs:
    sh=add(ws,'worksheet',name=s['name']);title(add(add(sh,'layout-options'),'title'),s['name'])
    tab=add(sh,'table');view=add(tab,'view');add(add(view,'datasources'),'datasource',caption='Retention | validated aggregate marts',name=source)
    dep=add(view,'datasource-dependencies',datasource=source)
    for f in sdf.columns:
        q=coldef(dep,f)
        if f=='Value':q.set('default-format',s['fmt'])
    refs={f:instance(dep,f) for f in sdf.columns}
    fil=add(view,'filter',**{'class':'categorical','column':refs['Panel']}); add(fil,'groupfilter',function='member',level='[none:Panel:nk]',member='"'+s['name']+'"')
    add(view,'aggregation',value='true')
    st=add(tab,'style');style(st,'worksheet',{'background-color':'#FFFFFF'});style(st,'gridline',{'line-visibility':'off'});style(st,'label',{'fontname':'Tableau Book','font-size':'10','font-color':'#405C67'})
    pane=add(add(tab,'panes'),'pane');add(add(pane,'view'),'breakdown',value='auto');add(pane,'mark',**{'class':s['kind']})
    if s['kind']=='Square':
        enc=add(pane,'encodings');add(enc,'color',column=refs['Value']);add(enc,'text',column=refs['Value'])
        a,b=refs['Category'],refs['Series']
    else:
        enc=add(pane,'encodings')
        if s['kind']=='Bar':add(enc,'text',column=refs['Value'])
        if s['multi']:add(enc,'color',column=refs['Series'])
        a,b=(refs['Value'],refs['Category']) if s['vertical'] else (refs['Category'],refs['Value'])
    pst=add(pane,'style');style(pst,'mark',{'color':s['color'],'mark-labels-show':'true' if s['kind']!='Line' else 'false','mark-labels-cull':'true'})
    txt(tab,'rows',a);txt(tab,'cols',b)
dashs=add(w,'dashboards');wins=add(w,'windows')
def dash(name,sub,kpis,chartnames,action):
    d=add(dashs,'dashboard',name=name);add(d,'style');add(d,'size',maxheight=850,maxwidth=1360,minheight=850,minwidth=1360)
    zones=add(d,'zones');root=add(zones,'zone',id=1,x=0,y=0,w=100000,h=100000,type='layout-basic');i=1
    def zone(x,y,ww,hh,bg,**kw):
        nonlocal i;i+=1;q=add(root,'zone',id=i,x=x,y=y,w=ww,h=hh,**kw)
        return q
    def zs(q,bg):
        st=add(q,'zone-style');fmt(st,'background-color',bg);fmt(st,'border-style','none');fmt(st,'margin','8')
    def block(s,x,y,ww,hh,bg='#FFFFFF',color='#19394A',size=12):
        q=zone(x,y,ww,hh,bg,type='text');title(q,s,size,color);zs(q,bg)
    block(name.upper(),1500,1000,97000,6500,'#163B42','#FFFFFF',19)
    block(sub,1500,8000,97000,4800,'#DDEFEA','#21474C',11)
    for j,(lab,val) in enumerate(kpis):
        x=1500+j*24500
        q=zone(x,14000,23500,15000,'#FFFFFF',type='text')
        f=add(q,'formatted-text');txt(f,'run',lab+'\n',fontname='Tableau Book',fontsize=11,fontcolor='#597079');txt(f,'run',val,fontname='Tableau Medium',fontsize=24,fontcolor='#147D70',bold='true');zs(q,'#FFFFFF')
    if len(chartnames)==3:
        rects=[(1500,31000,48000,33000),(50500,31000,48000,33000),(1500,66000,97000,24500)]
    else:rects=[(1500,31000,48000,59500),(50500,31000,48000,59500)]
    for n,(x,y,ww,hh) in zip(chartnames,rects):q=zone(x,y,ww,hh,'#FFFFFF',name=n);zs(q,'#FFFFFF')
    block(action,1500,92500,97000,6500,'#DDEFEA','#21474C',10);zs(root,'#EEF4F3')
    win=add(wins,'window',name=name,**{'class':'dashboard','maximized':'true'});vp=add(win,'viewpoints')
    for n in chartnames:add(add(vp,'viewpoint',name=n),'zoom',type='entire-view')
    add(win,'active',id='4')
dash('01 Executive overview','Olist | Delivered orders through August 2018 | BRL merchandise value, excluding freight',
 [('Customers',f"{m['analysis_customers']:,}"),('Delivered orders',f"{m['analysis_delivered_orders']:,}"),('Item sales',f"R$ {m['item_sales_brl']/1e6:.2f}M"),('Historical repeat rate',f"{m['repeat_customer_rate']:.2%}")],
 ['Monthly item sales (BRL)','Monthly purchasing customers','90-day repeat by first delivery (%)'],'Focus on repeat purchase. Delivery comparisons are descriptive, not causal.')
dash('02 Customer intelligence','June 1, 2018 snapshot | Purchase history known at scoring date | Relative segmentation',
 [('Eligible customers',f'{len(c):,}'),('Observed basket',f"R$ {c.aov.median():.0f}"),('High-value inactive',f"{(c.segment=='High-value inactive').sum():,}"),('Repeat in held-out 90d',f"{model['test_actual_repeat_rate']:.2%}")],
 ['Customer lifecycle segments','Observed historical value by segment (BRL)','Cohort monthly activity (%)'],'Observed customer spend is not lifetime value; cohort activity measures monthly purchasing, not continuous survival.')
dash('03 Customer experience','Latest order rating and Portuguese keyword categories | No causal attribution',
 [('Reviewed orders',f"{m['reviewed_orders']:,}"),('Negative ratings',f"{m['negative_rating_rate']:.1%}"),('Late deliveries',f"{m['late_delivery_rate']:.1%}"),('90-day first repeat',f"{m['first_order_90d_repeat_rate']:.2%}")],
 ['Review ratings distribution','Negative-rated review text topics','90-day repeat by first rating (%)'],'Review score defines rating sentiment; keyword topics are exploratory, single-label and not independently validated.')
dash('04 Prediction and revenue risk','Time-based holdout | 90-day repeat propensity | Model is modest; not a production churn classifier',
 [('ROC AUC',f"{model['roc_auc']:.3f}"),('PR AUC',f"{model['pr_auc']:.3f}"),('Naive PR baseline',f"{model['baseline_pr_auc']:.3f}"),('Expected one basket',f"R$ {m['expected_90d_revenue_one_basket_proxy_brl']/1000:.1f}K")],
 ['Repeat likelihood by model decile (%)','Relative inactivity risk groups','One-basket opportunity proxy (BRL)'],'Opportunity = (1 − repeat probability) × historical average basket. Hypothetical upper opportunity, not measured lost revenue.')
dash('05 Retention strategy','SIMULATION ONLY | Randomized synthetic campaign | Assumed 35% contribution margin',
 [('Simulated lift',f"{m['experiment_simulated_lift_pp']:+.2f} pp"),('p-value',f"{m['experiment_simulated_p_value']:.3f}"),('Target size','10,000'),('Margin assumption','35%')],
 ['Simulated repeat rate by treatment (%)','Scenario net contribution (BRL)'],'Pilot a controlled retention test; compare incremental contribution after all targeting costs. No actual Olist treatment data.')
E.indent(w); wb=T/'Customer-Retention-Intelligence.twb';E.ElementTree(w).write(wb,encoding='utf-8',xml_declaration=True)
pack=T/'Customer-Retention-Intelligence.twbx'
with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(wb,wb.name)
    if use_hyper:z.write(ext,'Data/Extracts/Retention.hyper')
    else:z.write(T/'retention_summary.csv','Data/retention_summary.csv')
with zipfile.ZipFile(pack) as z:
    assert z.testzip() is None
    root=E.fromstring(z.read(wb.name));assert len(root.find('dashboards'))==5
    assert ('Data/Extracts/Retention.hyper' if use_hyper else 'Data/retention_summary.csv') in z.namelist()
print('Packaged',pack,len(specs),'worksheets',len(rows),'extract rows')
