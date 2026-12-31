from backend.graph import *
from backend.qa import ask
db=online() if os.getenv('GRAPH_ENGINE')=='tugraph' else Local()
rows=[]
for q in (ROOT/'data/examples.cypher').read_text().splitlines():
    r=db.run(q.strip(';'));rows.append(dict(cypher=q,rows=len(r),sample=r[:3]))
print('查询返回行数',[x['rows'] for x in rows])
class BadData:
    name='测试夹具'
    def run(self,q):
        r=db.run(q)
        if r and 'rowno' in r[0]:r[0]['rowno']='0'
        return r
r=ask(BadData(),'比亚迪',generate=False)
assert r['alerts'] and r['reason']
print('冲突拦截',r['alerts'])
(ROOT/'results/checks.json').write_text(json.dumps(dict(engine=db.name,examples=rows,conflict=r),ensure_ascii=False,indent=2))
