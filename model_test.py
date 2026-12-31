import time,json
from backend.qa import ask,ROOT
from backend.graph import Local,online,os
d=online() if os.getenv("GRAPH_ENGINE")=="tugraph" else Local()
answers=[]
for q in ['比亚迪和宁德时代有哪些共同概念？','阳光电源和光伏有什么关联？','哪些公司涉及储能？']:
    start=time.time()
    r=ask(d,q,use_cache=False)
    answers.append(dict(q=q,elapsed=round(time.time()-start,1),**r))
    print(q,answers[-1]['elapsed'],r.get('explanation'),r['alerts'],flush=True)
if len(answers)==3 and all(r.get('explanation') for r in answers):
    dest=ROOT/'results/generation.json'
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(answers,ensure_ascii=False,indent=2))
    tmp.replace(dest)
else:
    raise RuntimeError('模型未完整返回三条解释，保留原有缓存')
