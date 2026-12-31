"""Compare TuGraph regression outputs to a separate local graph."""
from backend.graph import Local, ROOT, V, E
from backend.qa import ask
import json, statistics
from collections import Counter

folder = ROOT/'results'
def read(file):
    return json.loads((folder/file).read_text())
counts = read('remote.json')
assert counts == read('local.json')
checks = read('checks.json')
assert checks['engine']=='TuGraph' and checks['conflict']['alerts']
rows = read('evaluation.json')
assert len(rows)==50 and all(x['passed'] and x['engine']=='TuGraph' for x in rows)
db = Local()
ctx = ask(db,'储能',generate=False)
fields = ['answer','refs','codes','alerts']
for x in rows:
    y = ask(db,x['q'],ctx if x['kind']=='追问' else None,generate=False)
    assert all(y[k]==x[k] for k in fields),x['q']
audit = dict(engine='TuGraph',nodes=sum(counts[k] for k in V),edges=sum(counts[k] for k in E),
             examples=len(checks['examples']),passed=len(rows),categories=Counter(x['kind'] for x in rows),
             local_matching_fields=fields,local_matching_cases=len(rows),
             median_retrieval_seconds=round(statistics.median(x['seconds'] for x in rows),3))
print(audit)
(folder/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
