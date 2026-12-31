"""Read the real workbook, normalize company identities and construct a typed graph."""
import json, csv, collections, re, hashlib, unicodedata
from openpyxl import load_workbook
from backend.db import ROOT
OUT=ROOT/'data/processed'
V={'Company':['uid','name','fullname','listed','rowno'],'Report':['uid','name','url','evidence']}
E={'IN_SECTOR':['Company','Industry'],'ON_BOARD':['Company','Board'],'LOCATED':['Company','City'],'IN_REGION':['City','Region'],'DISCLOSES':['Company','Report'],'COVERS':['Report','Theme'],'INVOLVES':['Company','Theme']}
for a,b in E.values():
    for t in [a,b]: V.setdefault(t,['uid','name'])

def norm(x):return ''.join(unicodedata.normalize('NFKC',x).split())
def build():
    book=next(ROOT.glob('第一阶段*/本地核验/*.xlsx'),None) or next((ROOT/'data/raw').glob('*.xlsx'))
    sheet=load_workbook(book,read_only=True,data_only=True).active
    sheet.reset_dimensions()
    rows=sheet.values
    fields=[norm(s) for s in next(rows)]
    vertices={t:{} for t in V}
    edges={t:set() for t in E}
    def node(t,k,*args):
        r=dict(zip(V[t],[k,*args] if args else [k,k],strict=True))
        assert vertices[t].setdefault(k,r)==r
        return k
    def link(t,a,b):
        assert a in vertices[E[t][0]] and b in vertices[E[t][1]]
        edges[t].add((a,b))
    companies={}
    for i,row in enumerate(rows,2):
        d=dict(zip(fields,row))
        k=d['A股代码']
        assert re.fullmatch('[0-9]{6}',k) and k not in companies
        n=norm(d['A股简称'])
        ind=d['所属行业'].split()[-1]
        board=d['板块']
        p,c=d['省份'],d['城市']
        assert all([p,c,board,n,ind])
        node('Company',k,n,d['公司全称'],str(d['A股上市日期']),str(i))
        city=node('City',p+'/'+c,c)
        link('LOCATED',k,city)
        link('IN_REGION',city,node('Region',p))
        link('IN_SECTOR',k,node('Industry',ind))
        link('ON_BOARD',k,node('Board',board))
        companies[k]=dict(vertices['Company'][k],city=c,region=p,industry=ind,board=board,themes=[],reports=[])
    for j,r in enumerate(json.loads((ROOT/'data/evidence/reports.json').read_text()),1):
        k=r['code']; x=companies[k]
        assert norm(r['name'])==x['name'] and r['url'].startswith('https://disc.static.szse.cn/') and '#page=' in r['url'],k
        rid=node('Report',k+'_'+str(j),r['title'],r['url'],r['evidence'])
        link('DISCLOSES',k,rid)
        x['reports'].append(r)
        for theme in r['themes']:
            link('COVERS',rid,node('Theme',theme))
            link('INVOLVES',k,theme)
            if theme not in x['themes']: x['themes'].append(theme)
    OUT.mkdir(exist_ok=True,parents=True)
    for t,items in vertices.items():
        with (OUT/(t+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,V[t]);w.writeheader();w.writerows(items.values())
    for t,items in edges.items():
        with (OUT/(t+'.csv')).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['src','dst']);w.writerows(sorted(items))
    stats=dict(vertices={t:len(r) for t,r in vertices.items()},edges={t:len(r) for t,r in edges.items()},sha256=hashlib.sha256(book.read_bytes()).hexdigest())
    for path,obj in [(OUT/'catalog.json',companies),(ROOT/'results/stats.json',stats),(ROOT/'data/schema.json',dict(vertices=V,edges=E))]:
        path.write_text(json.dumps(obj,ensure_ascii=False,indent=2))
    print(stats)
if __name__=='__main__':build()
