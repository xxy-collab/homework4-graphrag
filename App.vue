<script setup lang="ts">
import {computed,ref,onMounted,watch} from 'vue'
import {Waypoints,House,MessageSquare,Network,Filter,Route,Database,Moon,Sun,Search,Building2,Layers,MapPin,Layers3,ArrowUp,Sparkles,ExternalLink,X,Plus,Menu,ChevronRight} from 'lucide-vue-next'
import Graph from './Network.vue'
function localStorageX(d:boolean){localStorage.mode=d?"dark":"light"}
const nav=['研究总览','智能问答','图谱探索','公司筛选','关联分析','数据与证据'],icons=[House,MessageSquare,Network,Filter,Route,Database]
const page=ref(0),menu=ref(false),dark=ref(localStorage.mode==='dark'),all=ref<any[]>([]),meta=ref<any>({}),detail=ref<any>(),search=ref(''),q=ref(''),error=ref(''),busy=ref(false)
const tab=ref('region'),filters=ref<any>({}),limit=ref(25),selected=ref<string[]>([]),focus=ref('储能'),a=ref('002594'),b=ref('300750'),rel=ref<any>({})
const histories=ref<any[]>(JSON.parse(localStorage.chats||'[[]]')),idx=ref(0)
const messages=computed(()=>histories.value[idx.value])
watch(histories,()=>{localStorage.chats=JSON.stringify(histories.value)},{deep:true})
const suggestions=['比亚迪和宁德时代有哪些共同概念？','哪些公司涉及储能？','阳光电源和光伏有什么关联？']
function go(i:number){page.value=i;menu.value=false;detail.value=null;search.value='';window.scrollTo(0,0)}
function company(k:string){return all.value.find(x=>x.uid===k)}
const verified=computed(()=>all.value.filter(x=>x.themes.length))
const topics=computed(()=>[...new Set<string>(verified.value.flatMap(x=>x.themes))].sort())
const chosen=computed(()=>['002594','300750','300274','000625'].map(company))
const list=computed(()=>verified.value.filter(x=>x.themes.includes(focus.value)))
const fields:any={region:'地区',industry:'行业',board:'上市板块'}
function values(k:string){return [...new Set(all.value.map(x=>x[k]))]}
const ranking=computed(()=>values(tab.value).map(n=>({n,v:all.value.filter(c=>c[tab.value]===n).length})).sort((x,y)=>y.v-x.v).slice(0,8))
function match(c:any,s:string){return (c.uid+c.name+c.fullname).toLowerCase().includes(s.trim().toLowerCase())}
const matches=computed(()=>all.value.filter(c=>match(c,search.value)).slice(0,7))
const filtered=computed(()=>all.value.filter(c=>match(c,filters.value.s||'')&&Object.keys(fields).every(k=>!filters.value[k]||c[k]===filters.value[k])&&selected.value.every(t=>c.themes.includes(t))))
function show(x:any){if(typeof x==='string'){focus.value=x;go(2)}else{detail.value=x;search.value=''}}
function reset(){filters.value={};selected.value=[];limit.value=25}
async function analyze(){if(!a.value||!b.value)return;rel.value=await (await fetch('/api/path?a='+a.value+'&b='+b.value)).json()}
watch([a,b],analyze)
async function send(s:string){
 if(!s.trim()||busy.value)return
 const m=messages.value,codes=m.at(-1)?.codes||[]
 go(1);busy.value=true;q.value=''
 m.push({question:s})
 try{const lookup=async(generate:boolean)=>{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:s,codes,generate})});if(!r.ok)throw Error();return await r.json()};const first=await lookup(false);Object.assign(m.at(-1),first);if(!first.reason){m.at(-1).pending=true;Object.assign(m.at(-1),await lookup(true))}}
 catch{m.at(-1).answer='请求失败，请检查后端连接并重试。'}
 finally{m.at(-1).pending=false;busy.value=false}
}
onMounted(async()=>{try{const r=await fetch('/api/data');meta.value=await r.json();all.value=meta.value.companies;await analyze()}catch{error.value='连接失败，请检查服务状态。'}})
</script>
<template><div class="shell" :class="{dark}">
<aside :class="{open:menu}"><strong><Waypoints color="#265fff" :size="31"/>深见 SeekGraph</strong>
<button v-for="(n,i) in nav" :class="{active:i===page}" @click="go(i)"><component :is="icons[i]"/>{{n}}</button>
<small><i class="teal"/>{{meta.engine||'连接中'}}</small></aside>
<main><header><button class="mobile" @click="menu=!menu"><Menu/></button><h1>{{nav[page]}}</h1><div class="search"><Search/><input placeholder="搜索公司或代码" v-model="search" @keyup.enter="matches.length&&show(matches[0])" @keyup.esc="search=''"><section v-if="search"><button v-for="c in matches" @click="show(c)">{{c.name}} · {{c.uid}}</button><p v-if="!matches.length">未找到匹配项</p></section></div><button aria-label="切换主题" @click="dark=!dark;localStorageX(dark)"><Sun v-if="dark"/><Moon v-else/></button></header>
<p v-if="error">{{error}}</p><template v-else-if="all.length">
<template v-if="page===0">
<section class="kpis"><div v-for="(s,i) in ['深市公司','所属行业','地区','上市板块']"><component :is="[Building2,Layers,MapPin,Layers3][i]" :color="['#2863fa','#0db8a3','#10b66a','#6245fb'][i]" :size="32"/><div>{{s}}<b>{{[all.length,values('industry').length,values('region').length,values('board').length][i].toLocaleString()}}</b></div></div></section>
<div class="dashboard"><section class="graph"><h2>产业概念网络<button class="outline" @click="go(2)"><ExternalLink/>打开图谱</button></h2><Graph home :items="chosen" @pick="show"/></section>
<section class="bars"><h2>{{fields[tab]}}分布</h2><div class="tabs"><button v-for="k in ['region','industry']" :class="{on:tab===k}" @click="tab=k">{{fields[k]}}</button></div>
<button class="bar" v-for="(r,i) in ranking" @click="reset();filters[tab]=r.n;go(3)"><small>{{i+1}}</small>{{r.n}}<span><b :style="{width:100*r.v/ranking[0].v+'%'}"/></span>{{r.v}}</button></section></div></template>
<template v-if="page===1"><div class="tools"><button class="primary" :disabled="busy" @click="histories.unshift([]);idx=0"><Plus/>新会话</button><select v-model="idx"><option v-for="(m,i) in histories" :value="i">{{m[0]?.question||'新会话'}}</option></select><button :disabled="busy" @click="histories.splice(idx,1);if(!histories.length)histories.push([]);idx=0">删除当前会话</button></div>
<section v-if="!messages.length" class="empty"><Sparkles :size="38"/><h2>从一家公司开始</h2><p>输入深市证券代码、简称或产业概念，查看公司关系和年报依据。</p></section>
<section v-for="m in messages" class="msg"><h2>{{m.question}}</h2><p>{{m.answer||'正在检索图谱与生成解释…'}}</p><p v-if="m.explanation">{{m.explanation}}</p><small>{{m.engine}}　{{m.model}} {{m.pending&&busy?" · 本地模型正在生成补充说明":""}}</small><p class="warn" v-for="n in m.alerts">{{n}}</p>
<div class="tools"><button class="chip" v-for="k in m.codes?.slice(0,8)" @click="show(company(k))">{{company(k)?.name}}</button></div>
<details v-if="m.refs?.length" open><summary>证据来源 · {{m.refs.length}}</summary><p v-for="(r,i) in m.refs"><a :href="r.url" target="_blank" rel="noopener">[{{i+1}}] {{r.title}} ↗</a>　{{r.evidence}}</p></details>
<details v-if="m.codes?.some(k=>company(k)?.themes.length)"><summary>关联子图</summary><Graph :items="m.codes.map(company).filter(c=>c.themes.length)" @pick="show"/></details>
<details v-if="m.cypher?.length"><summary>查看检索语句</summary><pre>{{m.cypher.join('\n')}}</pre></details></section></template>
<section v-if="page<2" class="ask"><form @submit.prevent="send(q)"><Sparkles/><input v-model="q" maxlength="220" placeholder="向深见提问，查询企业与产业关联"><button class="primary" :disabled="busy" aria-label="发送"><ArrowUp/></button></form>
<div class="tools"><small>示例提问</small><button v-for="s in suggestions" @click="send(s)" class="chip">{{s}}</button></div></section>
<template v-if="page===2"><section><h2>概念探索<select v-model="focus"><option v-for="t in topics">{{t}}</option></select></h2><p>点选蓝色节点查看公司，点选绿色节点切换概念。图中最多呈现 8 家公司、9 个主题。</p><Graph :items="list" @pick="show"/><div class="tools"><button v-for="c in list" class="chip" @click="show(c)">{{c.name}}</button></div></section></template>
<template v-if="page===3"><section><div class="tools"><input placeholder="公司名或代码" v-model="filters.s"><select v-for="(f,k) in fields" v-model="filters[k]"><option :value="undefined">全部{{f}}</option><option v-for="v in values(String(k))">{{v}}</option></select><button @click="reset">重置</button></div>
<p>产业概念 · 多选取交集</p><div class="tools"><label v-for="t in topics" class="chip" :class="{active:selected.includes(t)}"><input type="checkbox" v-model="selected" :value="t">{{t}}</label></div></section>
<section><h2>匹配 {{filtered.length.toLocaleString()}} 家公司</h2><div class="scroll"><table><thead><tr><th v-for="n in ['公司','代码','行业','地区','板块','年报概念']">{{n}}</th></tr></thead><tbody><tr v-for="c in filtered.slice(0,limit)" @click="show(c)"><td>{{c.name}}</td><td>{{c.uid}}</td><td>{{c.industry}}</td><td>{{c.region}}</td><td>{{c.board}}</td><td>{{c.themes.join('、')||'未核验'}}</td></tr></tbody></table></div><button v-if="limit<filtered.length" @click="limit+=25">加载更多</button></section></template>
<template v-if="page===4"><section><h2>企业间最短路径</h2><div class="tools"><select v-model="a"><option v-for="c in verified" :value="c.uid">{{c.name}}</option></select>与<select v-model="b"><option v-for="c in verified" :value="c.uid">{{c.name}}</option></select></div>
<div class="tools chain"><template v-for="(k,i) in rel.path"><ChevronRight v-if="i"/><button class="primary" @click="show(company(k)||k)">{{company(k)?.name||k}}</button></template>{{rel.path?.length?'':'两个样本之间没有已核验的概念路径'}}</div><p>共同概念　{{rel.common?.join('、')||'无'}}　 · 仅沿公司与概念边遍历，不能据此推断交易关系。</p></section>
<section><h2>与{{company(a).name}}概念相似的公司</h2><p>Jaccard 相似度 = 共同概念数 ÷ 两家公司的概念并集数</p><button v-for="r in rel.ranks" class="rank" @click="b=r.code">{{company(r.code).name}}<span>{{r.common.join('、')}}</span>{{(r.score*100).toFixed(1)}}%</button></section></template>
<template v-if="page===5"><section><h2>数据范围</h2><p><a href="https://www.szse.cn/market/product/stock/list/" target="_blank">深交所 A 股列表 ↗</a>　2026-12-30 下载，共 {{all.length}} 家。下列 {{verified.length}} 家按 2025 年披露材料标注 {{topics.length}} 个主题，未核验不代表无相关业务。</p><div class="tools"><span class="chip" v-for="(v,k) in meta.counts">{{k}}　{{v}}</span></div></section><section><h2>年报证据索引</h2><div class="ref" v-for="c in verified"><a :href="c.reports[0].url" target="_blank">{{c.reports[0].title}} · 第 {{c.reports[0].url.split('#page=')[1]}} 页 ↗</a><p>{{c.reports[0].evidence}}</p></div></section></template>
</template></main>
<div class="veil" v-if="detail||menu" @click="detail=null;menu=false"></div>
<article v-if="detail"><h2>{{detail.name}} · {{detail.uid}} <button @click="detail=null"><X/></button></h2><h3>{{detail.fullname}}</h3><p>{{detail.industry}}　{{detail.region}} / {{detail.city}}</p><p>{{detail.board}}　上市日期 {{detail.listed}}</p><a href="https://www.szse.cn/market/product/stock/list/" target="_blank">深交所清单第 {{detail.rowno}} 行 ↗</a><div class="tools"><button v-for="t in detail.themes" class="chip" @click="show(t)">{{t}}</button></div><p v-if="!detail.themes.length">年报业务尚未核验</p><div v-for="r in detail.reports"><p>{{r.evidence}}</p><a :href="r.url" target="_blank">{{r.title}} · 第 {{r.url.split('#page=')[1]}} 页 ↗</a></div><button class="primary" @click="send(detail.name+'的基本信息')">向深见提问</button></article></div></template>
