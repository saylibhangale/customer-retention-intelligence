from pathlib import Path
import pandas as pd, numpy as np, json, zipfile, xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]; D=R/'data/processed'; M=json.loads((R/'reports/metrics.json').read_text())
def test_order_grain():
 o=pd.read_csv(D/'orders.csv'); assert o.order_id.is_unique; assert len(o)==M['analysis_delivered_orders']
def test_revenue():
 o=pd.read_csv(D/'orders.csv');assert np.isclose(o.item_sales.sum(),M['item_sales_brl'],atol=.01)
def test_customer_count():
 o=pd.read_csv(D/'orders.csv');assert o.customer_unique_id.nunique()==M['analysis_customers']
def test_status_period():
 o=pd.read_csv(D/'orders.csv');assert pd.to_datetime(o.purchase_date).max()<pd.Timestamp('2018-09-01')
def test_cohort_bounds():
 c=pd.read_csv(D/'cohorts.csv');assert c.retention_pct.between(0,100).all();assert (c[c.month_age==0].retention_pct==100).all()
def test_score_grain():
 c=pd.read_csv(D/'customer_snapshot.csv');assert c.customer_key.is_unique;assert len(c)==M['model']['test_rows'];assert c.repeat_90.isin([0,1]).all()
def test_scores():
 c=pd.read_csv(D/'customer_snapshot.csv');assert c.repeat_probability.between(0,1).all();assert np.allclose(c.repeat_probability+c.inactivity_probability,1,atol=1e-6)
def test_model_horizon():
 c=pd.read_csv(D/'customer_snapshot.csv');assert c.snapshot.nunique()==1;assert c.snapshot.iloc[0]=='2018-06-01'
def test_scenario_only():
 e=pd.read_csv(D/'experiment.csv');assert e.scenario.str.startswith('SIMULATED').all();assert e.customers.sum()==10000
def test_experiment_denominators():
 e=pd.read_csv(D/'experience_retention.csv');assert (e.repeat_customers<=e.customers).all();assert e.customers.sum()==M['first_order_90d_eligible_customers']
def test_tableau_package():
 p=R/'tableau/Customer-Retention-Intelligence.twbx'
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None;root=ET.fromstring(z.read('Customer-Retention-Intelligence.twb'))
  assert len(root.find('dashboards'))==5;assert len(root.find('worksheets'))==14
  s={x.get('name') for x in root.find('worksheets')}
  for d in root.find('dashboards'):
   assert {z.get('name') for z in d.findall('.//zone') if z.get('name')}.issubset(s)
  assert 'Data/retention_summary.csv' in z.namelist() or 'Data/Extracts/Retention.hyper' in z.namelist()
def test_dbt_reconciliation():
 import duckdb
 with duckdb.connect(str(R/'data/retention.duckdb'),read_only=True) as con:
  n,v=con.execute('select count(*),sum(item_sales) from analytics.fct_orders').fetchone()
  assert n==M['analysis_delivered_orders'];assert np.isclose(v,M['item_sales_brl'])
