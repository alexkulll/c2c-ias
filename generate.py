from pathlib import Path
from datetime import datetime,timedelta
import csv,json
p=Path(__file__).parent
db={t:[] for t in 'account city category ad withdrawal dialog msg deal ack'.split()}
def add(t,**row):
 db[t].append({k:v.isoformat() if isinstance(v,datetime) else v for k,v in row.items()})
for i in range(1,152):add('account',id=i)
for t,labels in [('city',['Екатеринбург','Пермь','Тюмень']),('category',['Транспорт','Электроника','Мебель','Спорт'])]:
 for i,name in enumerate(labels,1):add(t,id=i,label=name)
for i in range(1,961):
 n=i%10;c=i//10%4;b=101+i%50
 d=datetime(2026,1,1)+timedelta(days=i*37%120,hours=i%12)
 add('ad',id=i,seller=1+i%100,cat=c+1,loc=1+i//40%3,price=1000+100*(i%80),published=d)
 if n==9:
  add('withdrawal',ad_id=i,withdrawn=d+timedelta(days=2))
  continue
 add('dialog',id=i,ad_id=i,buyer=b)
 if n==1:add('dialog',id=i+1000,ad_id=i,buyer=151)
 if n!=7:
  tm=d+(timedelta(days=30) if n==8 else timedelta(minutes=i%187+1))
  add('msg',id=i,dialog_id=i,sent=tm)
  add('msg',id=i+3000,dialog_id=i,sent=tm+timedelta(minutes=15))
  if n==1:add('msg',id=i+1000,dialog_id=i+1000,sent=tm)
 if n<6:
  r=d+timedelta(days=1)
  add('deal',id=i,ad_id=i,buyer=b,reserved=r,canceled=r+timedelta(days=1) if n==5 else None)
  if n!=5:add('ack',deal_id=i,party='S',ts=r+timedelta(hours=3))
  if n<4-c or n==4:add('ack',deal_id=i,party='B',ts=r+(timedelta(days=31) if n==4 else timedelta(hours=4)))
for t,rows in db.items():
 with (p/'data'/f'{t}.csv').open('w',encoding='utf-8-sig',newline='') as file:
  w=csv.DictWriter(file,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print({k:len(v) for k,v in db.items()})
(p/'START.html').write_text((p/'template.html').read_text('utf8').replace('RAW_DATA',json.dumps(db,ensure_ascii=False,separators=(',',':'))),encoding='utf8')

