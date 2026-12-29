from pathlib import Path
import os,json,time,sys,csv
import pandas as pd, psycopg,jsonschema
base=Path(__file__).parent
cut='2026-06-01'
validator=jsonschema.Draft202012Validator(json.loads((base/'contract.json').read_text('utf8')))
def load(c):
 for table in 'account city category ad withdrawal dialog msg deal ack'.split():
  with (base.parent/'data'/f'{table}.csv').open(encoding='utf-8-sig',newline='') as f:
   with c.cursor().copy('COPY '+table+' FROM STDIN WITH (FORMAT CSV,HEADER true)') as cp:cp.write(f.read())
def build(c):
 start=time.perf_counter()
 cur=c.execute("""with m as (select ad_id,min(sent) first_at from dialog join msg on dialog_id=dialog.id group by ad_id),
 s as (select ad_id,max(ts) sold from deal join ack on deal_id=deal.id where canceled is null group by ad_id having count(*)=2)
 select a.id ad_id,published,cat,loc,first_at,sold from ad a left join m on m.ad_id=a.id left join s on s.ad_id=a.id
 where published+interval '30 days'<=%s::timestamp order by a.id""",(cut,))
 df=pd.DataFrame(cur.fetchall(),columns=[v.name for v in cur.description])
 if df.empty:raise ValueError('Нет данных. Используйте --seed в отдельной пустой базе.')
 for k in ('published','first_at','sold'):df[k]=pd.to_datetime(df[k])
 if ((df.first_at<df.published)|(df.sold<df.first_at)|(df.sold.notna()&df.first_at.isna())).any():raise ValueError('Ошибка хронологии')
 end=df.published+pd.Timedelta(days=30)
 df['day']=df.published.dt.strftime('%Y-%m-%d')
 df['contact']=(df.first_at<end).astype(int)
 df['sale']=(df.sold<end).astype(int)
 df['first_min']=((df.first_at-df.published).dt.total_seconds()/60).where(df.contact==1)
 data=json.loads(df[['ad_id','day','cat','loc','contact','sale','first_min']].to_json(orient='records'))
 for row in data:validator.validate(row)
 c.execute("""INSERT INTO dim_cat SELECT * FROM category ON CONFLICT(id) DO UPDATE SET label=excluded.label;
 INSERT INTO dim_city SELECT * FROM city ON CONFLICT(id) DO UPDATE SET label=excluded.label;
 INSERT INTO dim_day SELECT distinct published::date,date_trunc('month',published)::date FROM ad ON CONFLICT DO NOTHING;
 DELETE FROM fact""")
 with c.cursor().copy('COPY fact FROM STDIN') as cp:
  for row in data:cp.write_row(list(row.values()))
 check=c.execute("select count(*),sum(contact),sum(sale),percentile_cont(.5) within group(order by first_min) from fact").fetchone()
 print('Rows, contacts, sales, median:',check)
 if check[:3]!=(len(df),df.contact.sum(),df.sale.sum()):raise ValueError('Ошибка сверки')
 c.execute('insert into runs(n,ms,cutoff) values(%s,%s,%s)',(len(data),round(1000*(time.perf_counter()-start)),cut))
 return data,check
with psycopg.connect(os.environ['DATABASE_URL'],connect_timeout=5) as c:
 c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
 c.execute((base/'schema.sql').read_text('utf8'))
 if '--seed' in sys.argv and not c.execute('select exists(select from account)').fetchone()[0]:load(c)
 data,check=build(c)
 if '--test' in sys.argv:
  assert check==(960,672,240,92.0)
  assert build(c)[0]==data
  assert c.execute("select count(distinct d.ad_id) from dialog d join msg m on m.dialog_id=d.id join ad a on a.id=d.ad_id where sent<published+interval '30 days'").fetchone()[0]==672
  assert c.execute("""select count(*) from deal d join ad a on a.id=d.ad_id join ack b on b.deal_id=d.id and b.party='B' join ack s on s.deal_id=d.id and s.party='S' where greatest(b.ts,s.ts)<published+interval '30 days' and canceled is null""").fetchone()[0]==240
  try:
   with c.transaction():
    c.execute("update msg set sent='2000-01-01' where id=1")
    build(c)
  except ValueError as err:assert str(err)=='Ошибка хронологии'
  else:raise AssertionError()
  assert c.execute('select count(*) from fact').fetchone()[0]==960
  print('Independent SQL, repeat, rollback OK')
  from checks import check_demo
  check_demo(c,build)
 rows=c.execute('''select coalesce(label,'Итого'),count(*),sum(contact),sum(sale),round(avg(sale)*100,1),percentile_cont(.5) within group(order by first_min)
 from fact join dim_cat on cat=dim_cat.id group by rollup(label) order by label nulls last''').fetchall()
 runs=c.execute("select id,cutoff::date,n,ms,date_trunc('second',finished at time zone 'UTC') from runs order by id desc limit 10").fetchall()
from report import export
export(rows,runs)
with (base/'fact.csv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=data[0].keys());writer.writeheader();writer.writerows(data)
