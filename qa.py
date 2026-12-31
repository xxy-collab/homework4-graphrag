"""Constrained Text2Cypher. User text never becomes executable Cypher."""
import re,json,os,requests,unicodedata
from .graph import OUT,ROOT,analyze
catalog=json.loads((OUT/'catalog.json').read_text())
themes=sorted({t for x in catalog.values() for t in x['themes']},key=len,reverse=True)
source='https://www.szse.cn/market/product/stock/list/'
def clean(x):return ''.join(unicodedata.normalize('NFKC',x).split()).upper()
def quoted(x):return json.dumps(x,ensure_ascii=False)
def detect(q):
    text=clean(q)
    return sorted([k for k,v in catalog.items() if k in text or clean(v['name']) in text or clean(v['fullname']) in text],key=lambda k:min(i for i in (text.find(k),text.find(clean(catalog[k]['name'])),text.find(clean(catalog[k]['fullname']))) if i>=0))
def ask(db,q,prev=None,generate=True,use_cache=True):
    anchors=[]; trace=[]; notices=[];refs=[];ctx=prev or {}
    def query(s):
        trace.append(s)
        return db.run(s)
    def result(answer,codes=None,why='',kind='证据检索'):
        return dict(answer=answer,codes=codes or [],refs=refs,cypher=trace,alerts=notices,model=kind,reason=why,engine=db.name)
    def refuse(why):
        return result('当前证据不足。'+why,why=why,kind='拒答')
    if re.search('董事长|实控人|法定代表人|注册资本|员工|分红|毛利|利润|营收|估值|销量|客户|采购|交易额|股价|涨跌|买入|卖出|推荐|预测|市盈率|供应商|供货|股权|控股|实时|市值|净利润|营收|收益|202[0-46-9]年|明天|投资建议',q):
        return refuse('现有材料仅支持公司基本资料与 2025 年业务主题，无法证明交易、财务或预测类结论。')
    keys=detect(q)
    if any(n not in catalog for n in re.findall(r'(?<!\d)\d{6}(?!\d)',q)):return refuse('代码不在深市清单。')
    topic=[t for t in themes if t in q]
    if topic and re.search('哪些公司|哪些企业|涉及哪些企业',q):keys=[k for k in keys if catalog[k]['name'] not in topic]
    if '新能源车' in q and '新能源汽车' not in topic:topic.append('新能源汽车')
    if re.search('它|该公司|这家|他们|上面|这两家|其中|这些|那家|上述|刚才',q):
        keys=list(dict.fromkeys(keys+ctx.get('codes',[])))
        if not keys:return refuse('请先指定公司或查询一个概念。')
    cond=[]
    for field in ['region','industry','board','city']:
        vals=sorted({r[field] for r in catalog.values()},key=len,reverse=True)
        m=next((v for v in vals if v in q),None)
        if m:cond.append((field,m))
    if not keys and not topic and not cond:return refuse('请输入深市证券代码、公司简称、地区、行业或已核验的概念。')
    if len(keys)>50:return refuse('请缩小候选范围后再追问。')
    if len(keys)==2 and re.search('路径|关系链|怎么关联',q):
        r=analyze(db,*keys);trace.append(r['cypher'])
        if not r['path']:return refuse('仅沿公司和产业概念，未检出连通路径。')
        answer='最短主题路径为 '+' → '.join(catalog[x]['name'] if x in catalog else x for x in r['path'])+'。'
        keys=[x for x in r['path'] if x in catalog]
        topic=[x for x in r['path'] if x not in catalog]
    else:
        answer=''
        if not keys and not topic:keys=list(catalog)
        if topic:
            sets=[]
            for t in topic:
                sets.append({r['code'] for r in query('MATCH (c:Company)-[:INVOLVES]->(t:Theme {uid:'+quoted(t)+'}) RETURN c.uid AS code')})
            pool=set.intersection(*sets)
            if keys:pool&=set(keys)
            keys=sorted(pool)
        for field,m in cond:
            tail={'region':'-[:LOCATED]->(:City)-[:IN_REGION]->(v:Region','industry':'-[:IN_SECTOR]->(v:Industry','board':'-[:ON_BOARD]->(v:Board','city':'-[:LOCATED]->(v:City'}[field]
            pool={r['code'] for r in query('MATCH (c:Company)'+tail+' {name:'+quoted(m)+'}) RETURN c.uid AS code')}
            keys=[k for k in keys if k in pool]
        if not keys:return refuse('未检出符合全部条件的记录。未收录的业务不能据此判定为不存在。')
        if len(keys)==2 and re.search('共同|共有|都涉及|相同|共同点',q) and not topic:
            a,b=keys
            topic=sorted(r['name'] for r in query(f'MATCH (a:Company {{uid:"{a}"}})-[:INVOLVES]->(t:Theme)<-[:INVOLVES]-(b:Company {{uid:"{b}"}}) RETURN t.name AS name'))
            if not topic:return refuse('没有共同概念证据。')
            answer='、'.join(catalog[k]['name'] for k in keys)+'的共同概念是'+'、'.join(topic)+'。'
        elif len(keys)>1 or topic or cond:
            answer=f'匹配 {len(keys)} 家公司，'+('前 8 家为' if len(keys)>8 else '包括')+'、'.join(catalog[k]['name'] for k in keys[:8])+'。'
            if topic:answer+='概念条件为'+'、'.join(topic)+'。'
    total=len(keys)
    for k in keys[:8]:
        x=catalog[k]
        # Separate indexed lookups avoid a large intermediate join on TuGraph.
        base=f'MATCH (c:Company {{uid:"{k}"}})'
        sector=query(base+'-[:IN_SECTOR]->(i:Industry) RETURN c.name AS company,i.name AS industry,c.listed AS listed,c.rowno AS rowno')
        city=query(base+'-[:LOCATED]->(l:City)-[:IN_REGION]->(p:Region) RETURN l.name AS city,p.name AS region')
        board=query(base+'-[:ON_BOARD]->(b:Board) RETURN b.name AS board')
        info=[{**sector[0],**city[0],**board[0]}] if len(sector)==len(city)==len(board)==1 else []
        if len(info)!=1 or any(info[0][f]!=x[f] for f in ['industry','city','region','board','listed','rowno']) or info[0]['company']!=x['name']:
            notices.append('图数据库与清单不一致，已停止引用。')
            return refuse('公司属性存在冲突，请复核快照。')
        fact=f"{x['name']}（{k}）位于{x['region']}·{x['city']}，所属行业为{x['industry']}，于{x['listed']}在深交所{x['board']}上市。"
        refs.append(dict(title='深交所 A 股列表 · 第 '+x['rowno']+' 行',url=source,evidence=fact))
        reports=query(f'MATCH (c:Company {{uid:"{k}"}})-[:DISCLOSES]->(d:Report)-[:COVERS]->(t:Theme) RETURN d.name AS title,d.url AS url,d.evidence AS evidence,t.name AS theme')
        ts=sorted(set(y['theme'] for y in reports))
        if ts!=sorted(x['themes']) or any(not any(y['url']==r['url'] and y['evidence']==r['evidence'] and y['theme'] in r['themes'] for r in x['reports']) for y in reports):
            notices.append('年报证据存在冲突，已停止引用。')
            return refuse('请核对证据页和快照版本。')
        for y in reports:
            if not any(s['url']==y['url'] for s in refs):
                refs.append(dict(title=y['title']+' · 第 '+y['url'].split('=')[-1]+' 页',url=y['url'],evidence=y['evidence']))
        if topic and not (set(topic).intersection(ts) if answer.startswith("最短主题路径") else set(topic).issubset(ts)):
            notices.append('图中的概念关联缺少年报支持，已停止引用。')
            return refuse('请核对概念关系。')
        evidence_urls={r['url'] for r in reports if not topic or r['theme'] in topic}
        ids=[str(i) for i,r in enumerate(refs,1) if r['url'] in evidence_urls]
        anchors.append((x['name'],ids or [str(len(refs))]))
        if not answer:
            if not ts and re.search('概念|业务|主营|年报',q):return refuse('该公司的年报尚未纳入样本。')
            answer=fact+('已核验的概念有'+'、'.join(ts)+'。' if ts else '')
    if total>8:notices.append('仅展示前 8 家的证据，追问保留至多 50 家。')
    out=result(answer,keys[:50])
    out['count']=total
    def explain(text,label):
        covered=[name for name,_ in anchors if name in text]
        if len(anchors)>1 and len(covered)<len(anchors):
            notices.append(f'模型仅提到 {len(covered)}/{len(anchors)} 家，完整结果见图检索。')
        links='、'.join(name+'['+','.join(ids)+']' for name,ids in anchors)
        return dict(out,explanation=text+'　图谱依据：'+links+'。',model=label,
                    mentioned=covered,reference_map=dict(anchors))
    if generate:
        saved=ROOT/'results/generation.json'
        if use_cache and saved.exists():
            try:
                for row in json.loads(saved.read_text()):
                    if row['q']==q and row['answer']==answer and row['refs']==refs and row.get('explanation'):
                        return explain(row.get('raw',row['explanation']),'Qwen2.5 3B · 缓存')
            except ValueError:pass
        material='\n'.join(f"[{i+1}] "+r['evidence'] for i,r in enumerate(refs[:5]))
        try:
            url=os.getenv('LOCAL_LLM','http://127.0.0.1:18085')
            assert re.fullmatch(r'http://(127\.0\.0\.1|localhost):\d+',url)
            payload=dict(model='local',temperature=0,max_tokens=88,messages=[dict(role='system',content='根据核验结果和材料，写一两句中文解释，引用材料编号。不要猜测，不作投资建议。'),dict(role='user',content=f'问题 {q}\n核验结果 {answer}\n材料 {material}')])
            s=requests.Session();s.trust_env=False
            text=s.post(url+'/v1/chat/completions',json=payload,timeout=360).json()['choices'][0]['message']['content'].strip()
            corpus=answer+material
            supported=all(n in corpus for n in re.findall(r'\d+',text)) and all(t in corpus for t in themes if t in text) and all(catalog[k]['name'] in corpus for k in detect(text))
            if text and supported and not re.search('建议买|建议卖|必涨|供货|供应商',text):
                out['raw']=text
                return explain(text,'Qwen2.5 3B')
            else:notices.append('模型补充说明未通过核对，仅显示图检索结果。')
        except Exception:notices.append('本地模型暂不可用，仅显示图检索结果。')
    return out
