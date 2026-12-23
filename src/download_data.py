"""Fetch official Olist Kaggle archive. If download fails, place the nine official CSVs in data/raw."""
from pathlib import Path
from urllib.request import urlretrieve
import zipfile, tempfile, hashlib
ROOT=Path(__file__).resolve().parents[1]; RAW=ROOT/'data/raw'; RAW.mkdir(parents=True,exist_ok=True)
url='https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce'
names={f'olist_{x}_dataset.csv' for x in ['customers','orders','order_items','order_payments','order_reviews','products','sellers','geolocation']}|{'product_category_name_translation.csv'}
if names.issubset(p.name for p in RAW.glob('*.csv')): print('Nine source files already present.'); raise SystemExit(0)
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'olist.zip';urlretrieve(url,p)
 print('Archive SHA-256',hashlib.sha256(p.read_bytes()).hexdigest())
 with zipfile.ZipFile(p) as z:
  assert names.issubset(z.namelist()),'Unexpected archive layout'
  for name in names:
   with z.open(name) as f, (RAW/name).open('wb') as out:
    import shutil;shutil.copyfileobj(f,out)
print('Downloaded official Olist source.')
