from scripts.build import V,E,OUT
from backend.db import Database,GRAPH,ROOT
import kuzu,json,csv,sys,os
from collections import deque,defaultdict
def rows(t):
    with (OUT/(t+'.csv')).open() as f:return list(csv.DictReader(f))

class Local:
    name='Kùzu 本地'
    def __init__(self):
        self.db=kuzu.Database(':memory:',buffer_pool_size=128<<20,max_num_threads=2)
        c=kuzu.Connection(self.db)
        for t,fs in V.items():
            c.execute(f"CREATE NODE TABLE {t}("+','.join(s+' STRING' for s in fs)+", PRIMARY KEY(uid))")
        for t,(a,b) in E.items():c.execute(f'CREATE REL TABLE {t}(FROM {a} TO {b})')
        for t in [*V,*E]:
            c.execute(f"""COPY {t} FROM '{OUT}/{t}.csv' (HEADER=true, AUTO_DETECT=false)""")
    def run(self,q):
        r=kuzu.Connection(self.db).execute(q)
        return [dict(zip(r.get_column_names(),row)) for row in r.get_all()]

def online():
    db=Database()
    db.name='TuGraph'
    if not db.exists(): raise RuntimeError('目标图不存在')
    return db

def check(db):
    totals={}
    for t in V:
        fields=V[t]
        result=db.run(f'MATCH (n:{t}) RETURN '+','.join('n.'+x+' AS '+x for x in fields))
        assert sorted(result,key=lambda r:r['uid'])==sorted(rows(t),key=lambda r:r['uid']),t
        totals[t]=len(result)
    for t,(a,b) in E.items():
        result=db.run(f'MATCH (a:{a})-[:{t}]->(b:{b}) RETURN a.uid AS src,b.uid AS dst')
        assert sorted((x['src'],x['dst']) for x in result)==sorted((x['src'],x['dst']) for x in rows(t)),t
        totals[t]=len(result)
    return totals

def upload():
    db=Database()
    if db.exists():raise RuntimeError('同名图已存在，不覆盖。请使用 --verify 或另取图名')
    db.run(f"CALL dbms.graph.createGraph('{GRAPH}','SZ listed companies',1)",graph='default')
    for t,fs in V.items():
        schema=dict(label=t,type='VERTEX',primary='uid',properties=[dict(name=f,type='STRING') for f in fs])
        db.run('CALL db.createVertexLabelByJson($json)',{'json':json.dumps(schema)})
    for t,pair in E.items():
        schema=dict(label=t,type='EDGE',constraints=[pair])
        db.run('CALL db.createEdgeLabelByJson($json)',{'json':json.dumps(schema)})
    for t in [*V,*E]:
        items=rows(t)
        if t in V:q=f"CALL db.upsertVertex('{t}', $data)"
        else:
            a,b=E[t]
            q=f"CALL db.upsertEdge('{t}', {{type:'{a}', key:'src'}}, {{type:'{b}', key:'dst'}}, $data)"
        for i in range(0,len(items),300):
            for msg in db.run(q,{'data':items[i:i+300]}):
                if msg.get('data_error'):raise RuntimeError(t)
        print(t,len(items),flush=True)
    return db

NETWORK='MATCH (c:Company)-[:INVOLVES]->(t:Theme) RETURN c.uid AS code,t.name AS theme'
def analyze(db,a,b):
    adj=defaultdict(set)
    for row in db.run(NETWORK):
        x,y=row['code'],row['theme']
        adj[x].add(y);adj[y].add(x)
    q=deque([[a]]); seen={a}; path=[]
    while q:
        line=q.popleft()
        if line[-1]==b:path=line;break
        for x in sorted(adj[line[-1]]-seen):
            q.append(line+[x]);seen.add(x)
    ranks=[]
    for k in list(adj):
        if k!=a and k.isdigit() and adj[a]&adj[k]:
            ranks.append(dict(code=k,score=round(len(adj[a]&adj[k])/len(adj[a]|adj[k]),4),common=sorted(adj[a]&adj[k])))
    return dict(path=path,common=sorted(adj[a]&adj[b]),ranks=sorted(ranks,key=lambda x:(-x['score'],x['code'])),cypher=NETWORK)
if __name__=='__main__':
    db=upload() if '--create' in sys.argv else online() if '--verify' in sys.argv else Local()
    counts=check(db)
    print(db.name,counts)
    (ROOT/'results'/('remote.json' if db.name=='TuGraph' else 'local.json')).write_text(json.dumps(counts,indent=2))
