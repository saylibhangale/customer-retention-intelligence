"""Reproducible Olist retention case study. No simulated rows enter the retrospective model."""
from pathlib import Path
import json, hashlib, re, unicodedata
import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, precision_score, recall_score
import pickle
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw'; OUT=ROOT/'data/processed'; REP=ROOT/'reports'
OUT.mkdir(parents=True,exist_ok=True); REP.mkdir(exist_ok=True)
def load(name): return pd.read_csv(RAW/f'olist_{name}_dataset.csv')
def export(df,name): df.to_csv(OUT/f'{name}.csv',index=False,float_format='%.6f')
def normalize(t): return ''.join(c for c in unicodedata.normalize('NFKD',str(t).lower()) if not unicodedata.combining(c))
TOPICS={'Delivery':['atras','demor','entrega','prazo','chegou','recebi','transport'],
        'Product quality':['qualidade','defeito','quebrad','danific','estragad','ruim','fragil'],
        'Wrong / missing item':['errado','falt','diferente','incompleto','troc'],
        'Service':['atendimento','suporte','respost','contato','reclam'],
        'Price / value':['preco','caro','valor','barato']}
def topic(t):
    x=normalize(t)
    if not x.strip() or x=='nan': return 'No text'
    for label,keys in TOPICS.items():
        if any(re.search(r'\b'+re.escape(k),x) for k in keys):return label
    return 'Other text'
def main():
    c,o,i,p,r=map(load,['customers','orders','order_items','order_payments','order_reviews'])
    for k in ['order_purchase_timestamp','order_delivered_customer_date','order_estimated_delivery_date']:o[k]=pd.to_datetime(o[k])
    r['review_answer_timestamp']=pd.to_datetime(r.review_answer_timestamp)
    assert c.customer_id.is_unique and o.order_id.is_unique
    assert not i.duplicated(['order_id','order_item_id']).any()
    sums=i.groupby('order_id').agg(item_sales=('price','sum'),freight=('freight_value','sum'),items=('order_item_id','size')).reset_index()
    pay=p.groupby('order_id').payment_value.sum().rename('paid').reset_index()
    rv=r.sort_values(['review_answer_timestamp','review_id']).drop_duplicates('order_id',keep='last').copy()
    rv['topic']=rv.review_comment_message.map(topic)
    rv['rating_sentiment']=np.select([rv.review_score.le(2),rv.review_score.eq(3)],['Negative','Neutral'],default='Positive')
    base=o.merge(c[['customer_id','customer_unique_id','customer_state']],on='customer_id',validate='one_to_one').merge(sums,on='order_id',how='left',validate='one_to_one').merge(pay,on='order_id',how='left',validate='one_to_one').merge(rv[['order_id','review_score','review_answer_timestamp','topic','rating_sentiment']],on='order_id',how='left',validate='one_to_one')
    base['late']=(base.order_delivered_customer_date.dt.normalize()>base.order_estimated_delivery_date.dt.normalize()).astype(int)
    base['late_days']=(base.order_delivered_customer_date.dt.normalize()-base.order_estimated_delivery_date.dt.normalize()).dt.days.clip(lower=0)
    # Exclude sparse trailing months; 2018-08-31 is last substantially complete acquisition month.
    end=pd.Timestamp('2018-09-01')
    d=base[(base.order_status=='delivered') & base.order_purchase_timestamp.lt(end) & base.item_sales.notna() & base.order_delivered_customer_date.notna()].copy()
    d['purchase_month']=d.order_purchase_timestamp.dt.strftime('%Y-%m')
    d['first_purchase']=d.groupby('customer_unique_id').order_purchase_timestamp.transform('min')
    d['cohort']=d.first_purchase.dt.strftime('%Y-%m')
    d['month_age']=(d.order_purchase_timestamp.dt.year-d.first_purchase.dt.year)*12+d.order_purchase_timestamp.dt.month-d.first_purchase.dt.month
    d['late_group']=np.where(d.late.eq(1),'Late','On time')
    # Tableau transaction mart: no raw review text and no anonymized string IDs exposed publicly.
    export(d[['order_id','customer_unique_id','customer_state','order_purchase_timestamp','purchase_month','cohort','month_age','item_sales','freight','paid','items','late','late_days','late_group','review_score','topic','rating_sentiment']].rename(columns={'order_purchase_timestamp':'purchase_date'}),'orders')
    cohorts=d.groupby('cohort').customer_unique_id.nunique().rename('cohort_customers')
    co=d.groupby(['cohort','month_age']).customer_unique_id.nunique().rename('active_customers').reset_index().merge(cohorts,on='cohort')
    # Fill observable inactive months; never fill unobserved future months.
    index=[]
    for m,n in cohorts.items():
        maxage=(2018-int(m[:4]))*12+8-int(m[5:])
        for a in range(maxage+1): index.append((m,a,n))
    co=pd.DataFrame(index,columns=['cohort','month_age','cohort_customers']).merge(co[['cohort','month_age','active_customers']],on=['cohort','month_age'],how='left')
    co['active_customers']=co.active_customers.fillna(0).astype(int)
    co['retention_pct']=100*co.active_customers/co.cohort_customers;export(co,'cohorts')
    # Prediction snapshot: observe only delivered orders and submitted reviews before cutoff, target purchase in next 90d.
    def snapshot(cut):
        t=pd.Timestamp(cut); h=d[d.order_delivered_customer_date.lt(t)&d.order_purchase_timestamp.lt(t)].copy()
        h['observed_score']=h.review_score.where(h.review_answer_timestamp.lt(t))
        h['negative']=h.observed_score.le(2).where(h.observed_score.notna())
        h['review_observed']=h.observed_score.notna().astype(int)
        g=h.sort_values('order_purchase_timestamp').groupby('customer_unique_id').agg(first=('order_purchase_timestamp','min'),last=('order_purchase_timestamp','max'),orders=('order_id','size'),historical_sales=('item_sales','sum'),aov=('item_sales','mean'),late_rate=('late','mean'),avg_review=('observed_score','mean'),negative_rate=('negative','mean'),review_count=('review_observed','sum'),state=('customer_state','last')).reset_index()
        g['recency_day']=(t-g['last']).dt.days;g['tenure_day']=(t-g['first']).dt.days
        g=g[g.recency_day.le(180)].copy()
        future=d[d.order_purchase_timestamp.ge(t)&d.order_purchase_timestamp.lt(t+pd.Timedelta(days=90))].groupby('customer_unique_id').item_sales.sum()
        g['future_sales']=g.customer_unique_id.map(future).fillna(0);g['repeat_90']=g.future_sales.gt(0).astype(int)
        g['snapshot']=cut
        return g
    train=pd.concat([snapshot(t) for t in ['2017-07-01','2017-08-01','2017-09-01','2017-10-01','2017-11-01','2017-12-01']],ignore_index=True)
    # Purge overlap in label windows: train last window ends Mar 1, test starts Jun 1.
    val=snapshot('2018-03-01');test=snapshot('2018-06-01')
    numeric=['orders','historical_sales','aov','late_rate','avg_review','negative_rate','review_count','recency_day','tenure_day']
    cat=['state']; features=numeric+cat
    pre=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True)),('scale',StandardScaler())]),numeric),('state',OneHotEncoder(handle_unknown='ignore'),cat)])
    model=Pipeline([('pre',pre),('model',LogisticRegression(max_iter=1000,C=.5))])
    model.fit(train[features],train.repeat_90)
    vprob=model.predict_proba(val[features])[:,1]
    # Select top 10% response propensity in validation; fixed cutoff then evaluate on test.
    threshold=float(np.quantile(vprob,.90))
    prob=model.predict_proba(test[features])[:,1];pred=(prob>=threshold).astype(int)
    test['repeat_probability']=prob;test['inactivity_probability']=1-prob
    test['expected_90d_revenue_proxy']=prob*test.aov
    test['revenue_opportunity_proxy']=(1-prob)*test.aov  # one hypothetical repeat basket; NOT observed lost revenue
    test['risk_band']=pd.qcut(test.inactivity_probability.rank(method='first'),[0,.5,.8,1],labels=['Lower relative','Elevated relative','Highest relative']).astype(str)
    test['segment']=np.select([(test.orders>=2)&(test.recency_day<=90),(test.historical_sales>=test.historical_sales.quantile(.8))&(test.recency_day>90),test.tenure_day.le(30),test.recency_day.gt(90)],['Recent repeat','High-value inactive','New','Inactive'],default='Recent one-time')
    # RFM scores based on unique ordering, score 1-5; frequency tiers handle heavy ties.
    test['r_score']=pd.qcut(test.recency_day.rank(method='first'),5,labels=[5,4,3,2,1]).astype(int)
    test['historical_customer_value']=test.historical_sales
    test['f_score']=np.minimum(test.orders,5);test['m_score']=pd.qcut(test.historical_sales.rank(method='first'),5,labels=[1,2,3,4,5]).astype(int)
    test['customer_key']=test.customer_unique_id.map(lambda x:hashlib.sha256(x.encode()).hexdigest()[:12])
    export(test.drop(columns=['customer_unique_id','first','last']),'customer_snapshot')
    with open(REP/'repeat_model.pkl','wb') as f:pickle.dump(model,f)
    metrics={'train_rows':len(train),'validation_rows':len(val),'test_rows':len(test),'test_actual_repeat_rate':float(test.repeat_90.mean()),'roc_auc':float(roc_auc_score(test.repeat_90,prob)),'pr_auc':float(average_precision_score(test.repeat_90,prob)),'baseline_pr_auc':float(test.repeat_90.mean()),'brier':float(brier_score_loss(test.repeat_90,prob)),'baseline_brier':float(brier_score_loss(test.repeat_90,np.repeat(train.repeat_90.mean(),len(test)))),'precision_at_validation_threshold':float(precision_score(test.repeat_90,pred,zero_division=0)),'recall_at_validation_threshold':float(recall_score(test.repeat_90,pred,zero_division=0)),'threshold':threshold,'test_predicted_positive':int(pred.sum())}
    coef=pd.DataFrame({'feature':model['pre'].get_feature_names_out(),'log_odds_coefficient':model['model'].coef_[0]});export(coef,'model_coefficients')
    dec=test.assign(decile=pd.qcut(test.repeat_probability.rank(method='first'),10,labels=range(1,11)).astype(int)).groupby('decile').agg(customers=('repeat_90','size'),actual_repeat_rate=('repeat_90','mean'),predicted_repeat_rate=('repeat_probability','mean')).reset_index();export(dec,'model_deciles')
    # Aggregate review experience: latest review per order, star-based sentiment, rule topics are exploratory.
    v=d[d.review_score.notna()].copy()
    exp=v.groupby(['topic','rating_sentiment']).agg(reviews=('order_id','size'),avg_rating=('review_score','mean')).reset_index();export(exp,'experience')
    # Customer first-sale experience and 90-day repeat: only first order with full observation, no causal conclusions.
    first=d.sort_values('order_purchase_timestamp').drop_duplicates('customer_unique_id').copy()
    first=first[first.order_purchase_timestamp.lt(end-pd.Timedelta(days=90))]
    nexts=d[['customer_unique_id','order_purchase_timestamp']].merge(first[['customer_unique_id','order_purchase_timestamp']].rename(columns={'order_purchase_timestamp':'first_ts'}),on='customer_unique_id')
    yes=nexts[nexts.order_purchase_timestamp.gt(nexts.first_ts)&nexts.order_purchase_timestamp.le(nexts.first_ts+pd.Timedelta(days=90))].customer_unique_id.unique()
    first['repeat_90']=first.customer_unique_id.isin(yes).astype(int)
    first['rating_group']=first.rating_sentiment.fillna('No rating')
    first['late_group']=np.where(first.late.eq(1),'Late','On time')
    first['first_order_month']=first.order_purchase_timestamp.dt.strftime('%Y-%m')
    export(first.groupby(['late_group','rating_group']).agg(customers=('customer_unique_id','size'),repeat_customers=('repeat_90','sum'),repeat_rate=('repeat_90','mean')).reset_index(),'experience_retention')
    # A/B experiment is purely simulated; deterministic random assignment/outcomes, not source data.
    rng=np.random.default_rng(20261222); n=10000; groups=rng.permutation(np.repeat(['Control','Offer'],n//2)); y=rng.binomial(1,np.where(groups=='Offer',.035,.025)); sim=pd.DataFrame({'group':groups,'repeat_purchase':y})
    tab=sim.groupby('group').repeat_purchase.agg(['size','sum','mean']).reset_index().rename(columns={'size':'customers','sum':'repeat_customers','mean':'repeat_rate'})
    x=tab.set_index('group'); p1=x.loc['Offer','repeat_rate'];p0=x.loc['Control','repeat_rate'];n1=x.loc['Offer','customers'];n0=x.loc['Control','customers']; pooled=(p1*n1+p0*n0)/(n1+n0)
    lift=p1-p0;se=(p1*(1-p1)/n1+p0*(1-p0)/n0)**.5; z=lift/(pooled*(1-pooled)*(1/n1+1/n0))**.5
    tab['scenario']='SIMULATED — not observed Olist campaign'; export(tab,'experiment')
    # sensitivity model, assumes one retained basket, contribution margin 35%, all-target intervention cost.
    rows=[]
    for l in [.005,.01,.02,.03,.05]:
        for cost in [.5,1,2,5]:
            sales=10000*l*test.aov.median();rows.append({'lift_pp':100*l,'intervention_cost_brl':cost,'target_count':10000,'assumed_revenue_brl':sales,'net_contribution_brl':sales*.35-10000*cost})
    export(pd.DataFrame(rows),'strategy_scenarios')
    summary={'source':'Olist public anonymized commercial data; historical 2016–2018, currency BRL','raw_orders':len(o),'raw_customers':c.customer_unique_id.nunique(),'analysis_delivered_orders':len(d),'analysis_customers':d.customer_unique_id.nunique(),'item_sales_brl':float(d.item_sales.sum()),'repeat_customer_rate':float(d.groupby('customer_unique_id').size().gt(1).mean()),'late_delivery_rate':float(d.late.mean()),'reviewed_orders':len(v),'negative_rating_rate':float(v.review_score.le(2).mean()),'first_order_90d_eligible_customers':len(first),'first_order_90d_repeat_rate':float(first.repeat_90.mean()),'risk_snapshot_customers':len(test),'expected_90d_revenue_one_basket_proxy_brl':float(test.expected_90d_revenue_proxy.sum()),'maximum_one_basket_opportunity_proxy_brl':float(test.revenue_opportunity_proxy.sum()),'experiment_simulated_lift_pp':100*lift,'experiment_simulated_p_value':float(2*norm.sf(abs(z))),'experiment_simulated_ci_pp':[100*(lift-1.96*se),100*(lift+1.96*se)],'model':metrics}
    (REP/'metrics.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2)); assert len(d)==d.order_id.nunique(); assert test.repeat_probability.between(0,1).all()
if __name__=='__main__':main()
