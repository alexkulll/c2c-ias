"""Проверка графа Archi, ссылок представлений и сохранённой витрины. Python 3."""
import xml.etree.ElementTree as E
from pathlib import Path
import csv
root=Path(__file__).parent
doc=E.parse(root/'models/C2C.archimate')
ids=[n.get('id') for n in doc.iter() if n.get('id')]
assert len(ids)==len(set(ids))
elements={n.get('id'):n for n in doc.iter() if n.get('id')}
folder={f.get('type'):f for f in doc.getroot()}
graph={e.get('id'):set() for k in folder if k not in ('relations','diagrams') for e in folder[k]}
for r in folder['relations']:
 a,b=r.get('source'),r.get('target')
 graph[a].add(b);graph[b].add(a)
seen=set()
todo=[next(iter(graph))]
while todo:
 x=todo.pop()
 if x not in seen:
  seen.add(x)
  todo.extend(graph[x]-seen)
assert len(seen)==len(graph)
for v in folder['diagrams']:
 local={e.get('id'):e.get('archimateElement') for e in v.findall('child')}
 assert set(local.values())<=graph.keys()
 for c in v.iter('sourceConnection'):
  r=elements[c.get('archimateRelationship')]
  for k in ('source','target'):assert local[c.get(k)]==r.get(k)
  assert c.get('id') in elements[c.get('target')].get('targetConnections').split()
print('Archi XML:',len(graph),'elements,',len(folder['relations']),'relations,',len(folder['diagrams']),'views, 1 connected component')
with (root/'postgres/fact.csv').open(encoding='utf-8-sig') as file:
 rows=list(csv.DictReader(file))
assert len(rows)==len(set(r['ad_id'] for r in rows))==960
assert all(0<=int(r['sale'])<=int(r['contact'])<=1 for r in rows)
assert [sum(int(r[k]) for r in rows) for k in ('contact','sale')]==[672,240]
print('fact.csv OK')
