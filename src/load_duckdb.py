from pathlib import Path
import duckdb
root=Path(__file__).resolve().parents[1]; con=duckdb.connect(str(root/'data/retention.duckdb')); con.execute('create schema if not exists raw')
for name in ['customers','orders','order_items','order_payments','order_reviews','products','sellers','geolocation','category_translation']:
 p=root/'data/raw'/('product_category_name_translation.csv' if name=='category_translation' else f'olist_{name}_dataset.csv')
 con.execute(f'create or replace table raw.{name} as select * from read_csv_auto(?, header=true, sample_size=-1, ignore_errors=false)',[str(p)])
 print(name, con.execute(f'select count(*) from raw.{name}').fetchone()[0])
con.close()
