"""Compare graph results with original coding records and replay raw generation samples."""
from backend.qa import ask,catalog,ROOT
from backend.graph import online
import json
db=online()
read=lambda f:json.loads((ROOT/f).read_text())
docs=read('data/evidence/reports.json')
samples=[]
for t in sorted({t for r in docs for t in r['themes']}):
    expected=sorted(r['code'] for r in docs if t in r['themes'])
    out=ask(db,'哪些公司涉及'+t+'？',generate=False)
    assert sorted(out['codes'])==expected,(t,out['codes'],expected)
    samples.append(dict(theme=t,codes=expected))
model=[]
for row in read('results/generation.json'):
    out=ask(db,row['q'])
    assert '缓存' in out['model']
    for name,ids in out['reference_map'].items():
        for i in ids:
            ref=out['refs'][int(i)-1]
            assert any(d['name']==name and d['url']==ref['url'] and d['evidence']==ref['evidence'] for d in docs)
    model.append(dict(q=row['q'],raw_mentions=out['mentioned'],source_numbers=out['reference_map'],alerts=out['alerts']))
negative=['比亚迪董事长是谁','宁德时代有多少员工','阳光电源的注册资本','比亚迪的客户有哪些','美的集团分红多少','比亚迪的采购金额']
for q in negative:
    assert ask(db,q,generate=False)['reason']
class BrokenReport:
    name='测试夹具'
    def run(self,q):
        rows=db.run(q)
        if rows and 'evidence' in rows[0]:rows[0]['evidence']=''
        return rows
bad=ask(BrokenReport(),'比亚迪',generate=False)
assert bad['alerts'] and bad['reason']
report=dict(engine=db.name,sets=samples,model=model,refusals=negative,conflict=bad['alerts'])
(ROOT/'results/evidence_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(len(samples),len(negative),model)
