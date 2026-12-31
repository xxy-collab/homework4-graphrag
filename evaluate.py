import json,time
from backend.graph import Local,online,ROOT,os
from backend.qa import ask
db=online() if os.getenv('GRAPH_ENGINE')=='tugraph' else Local()
cases=[]
for name,city,board in [('比亚迪','深圳市','主板'),('宁德时代','宁德市','创业板'),('科大讯飞','合肥市','主板'),('阳光电源','合肥市','创业板'),('美的集团','佛山市','主板'),('长安汽车','重庆市','主板'),('海康威视','杭州市','主板'),('平安银行','深圳市','主板'),('汇川技术','深圳市','创业板'),('亿纬锂能','惠州市','创业板')]:
    cases.extend([('基础',name+'位于哪个城市',city),('基础',name+'在哪个上市板块',board)])
for q,answer in [('储能','7 家'),('换电','2 家'),('机器人','5 家'),('机器视觉','3 家'),('数据中心','2 家'),('人工智能','2 家'),('新能源汽车','4 家'),('动力电池','4 家'),('光伏','阳光电源'),('热管理','2 家')]:
    cases.append(('概念','哪些公司涉及'+q,answer))
for a,b,t in [('比亚迪','宁德时代','储能'),('阳光电源','长安汽车','新能源汽车'),('科大讯飞','海康威视','人工智能'),('美的集团','三花智控','机器人'),('大华股份','汇川技术','机器视觉')]:
    cases.extend([('多跳',a+'和'+b+'的共同概念',t),('多跳',a+'和'+b+'的最短路径','→')])
for field,expected in [('安徽',['002074','300274']),('福建',['300750']),('江苏',['300450']),('主板',['002074','002594','002837']),('创业板',['300207','300274','300450','300750'])]:
    cases.append(('追问','其中哪些在'+field,expected))
for q in ['比亚迪明天会涨吗','宁德时代净利润','600519属于哪个行业','平安银行有哪些概念','比亚迪给宁德时代供货吗']:cases.append(('拒答',q,'证据不足'))
ctx=ask(db,'储能',generate=False)
results=[]; qs=set()
for kind,q,v in cases:
    t=time.monotonic()
    out=ask(db,q,ctx if kind=='追问' else None,generate=os.getenv('FULL_LLM')=='1')
    qs.update(out['cypher'])
    results.append(dict(kind=kind,q=q,expect=v,passed=(sorted(out['codes'])==v if kind=='追问' else v in out['answer']),seconds=round(time.monotonic()-t,2),**out))
    print(len(results),q,out['model'],results[-1]['passed'],flush=True)
    (ROOT/'results/evaluation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
(ROOT/'data/queries.cypher').write_text(';\n'.join(sorted(qs))+';\n')
