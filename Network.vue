<script setup lang="ts">
import {onMounted,onBeforeUnmount,ref,watch} from 'vue'
import * as ec from 'echarts/core'
import {GraphChart} from 'echarts/charts'
import {CanvasRenderer} from 'echarts/renderers'
ec.use([GraphChart,CanvasRenderer])
const props=defineProps<{items:any[],home?:boolean}>()
const emit=defineEmits(['pick'])
const box=ref<HTMLElement>();let chart:any,ro:any
function draw(){
 if(!chart||!box.value)return
 chart.resize()
 const w=box.value.clientWidth,h=box.value.clientHeight
 const cs=props.items.slice(0,8)
 const ts=[...new Set<string>(cs.flatMap(x=>x.themes))].slice(0,9)
 const pos=[[.48,.13],[.14,.44],[.14,.82],[.84,.4]]
 const coords:any={'储能':[.46,.49],'新能源汽车':[.67,.26],'换电':[.76,.76],'光伏':[.34,.82],'充电设施':[.55,.84],'风电':[.26,.2],'智能驾驶':[.82,.14]}
 const labels=[...cs.map(c=>c.name),...ts]
 const nodes=labels.map((name,i)=>{
 const co=i<cs.length,j=co?i:i-cs.length
 const ang=2*Math.PI*j/(co?cs.length:ts.length)+(co?0:.32)
 let [x,y]=props.home?(co?pos[i]:(coords[name]||[.58,.58])):[.5+(co?.4:.23)*Math.cos(ang),.5+(co?.4:.23)*Math.sin(ang)]
 if(!props.home&&cs.length===1&&co){x=.5;y=.5}
 const size=Math.min(1,w/620,h/350)*(co?76:name==='储能'?83:66)
 return {id:name,name,x:w*x,y:h*y,symbolSize:Math.max(32,size),itemStyle:{color:co?'#2059ef':'#06ae9c',borderWidth:2,borderColor:'#ffffff80'},label:{show:true,color:'white',fontWeight:600,fontSize:Math.max(9,Math.min(15,size/4.8)),formatter:name.length>3&&size<64?name.slice(0,2)+'\n'+name.slice(2):name}}
 })
 const links=cs.flatMap(c=>c.themes.filter(t=>ts.includes(t)).map(t=>({source:c.name,target:t})))
 chart.setOption({animationDuration:320,series:[{type:'graph',layout:'none',roam:true,draggable:true,left:'13%',top:'14%',right:'14%',bottom:'15%',data:nodes,links,lineStyle:{color:'#82a7ff',width:1.7,opacity:.8,curveness:.12},emphasis:{focus:'adjacency'}}]},true)
 chart.off('click');chart.on('click',(e:any)=>{if(e.dataType==='node')emit('pick',cs.find(x=>x.name===e.name)||e.name)})
}
onMounted(()=>{chart=ec.init(box.value);ro=new ResizeObserver(draw);ro.observe(box.value!);draw()})
watch(()=>props.items,draw)
onBeforeUnmount(()=>{ro?.disconnect();chart?.dispose()})
</script>
<template><div ref="box" class="network"></div><div class="legend"><i/>公司 {{items.slice(0,8).length}} <i class="teal"/>产业概念 {{Math.min(9,new Set(items.slice(0,8).flatMap(x=>x.themes)).size)}} <span>拖动节点 · 滚轮缩放</span><button @click="draw">复位</button></div></template>
