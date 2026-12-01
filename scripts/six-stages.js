(()=>{'use strict';
const $=id=>document.getElementById(id), svg=$('six-map'), select=$('six-select'), unit=$('six-currency'), list=$('six-list'), scroller=$('six-scroll'), toggle=$('six-toggle'), dlg=$('six-dialog'), body=$('six-dbody'), rows=[...svg.querySelectorAll('g[data-six-route]')];
const pkg=JSON.parse($('research-data').textContent), routes=new Map(pkg.six_stage.routes.map(r=>[r.id,r]));
let asList=window.matchMedia('(max-width:650px)').matches,activeRecord=null;
const matches=(row,key)=>key==='all'||(key==='featured'?row.dataset.featured==='1':key.startsWith('g:')?row.dataset.group===key.slice(2):row.dataset.sixRoute===key);
function layout(){let y=Number(svg.dataset.head),n=0;const key=select.value;
 for(const row of rows){const on=matches(row,key);row.setAttribute('display',on?'inline':'none');if(on){row.setAttribute('transform',`translate(0,${y})`);y+=Number(row.dataset.height);n++}list.querySelector(`[data-six-list="${row.dataset.sixRoute}"]`).hidden=!on}
 y+=6;svg.setAttribute('height',y);svg.setAttribute('viewBox',`0 0 ${svg.getAttribute('width')} ${y}`);$('six-status').textContent=`显示 ${n} / ${rows.length} 条`;
 scroller.scrollLeft=0;scroller.hidden=asList;list.hidden=!asList;toggle.setAttribute('aria-pressed',String(asList));toggle.textContent=asList?'切换六列图':'切换文字卡片';
 $('six-text-key').hidden=!asList;
}
function currency(){for(const el of svg.querySelectorAll('[data-six-unit]')){if(el.dataset.sixUnit===unit.value)el.removeAttribute('display');else el.setAttribute('display','none')}
 for(const el of list.querySelectorAll('[data-six-list-unit]'))el.hidden=el.dataset.sixListUnit!==unit.value;
 const m=unit.value;$('six-unit-note').textContent=m==='orig'?'图内默认显示作者披露的原训练设备；卡数代表并行规模而非总卡时。蓝框继承上游权重时，不把历史造塔账重复加进下游，也不代表上游零成本。':`${m==='H200'?'H200 SXM':'Ascend 910B2 PAK3'}：按稠密 FP16 标称峰值与等有效利用率换算情景值，非实测吞吐、非最低配置。原文献缺墙钟时仅折合等容量张数；原卡型未知不强行折算。`;
}
function showRecord(a){const orig=document.getElementById(a.getAttribute('href').slice(1));if(!orig||typeof dlg.showModal!=='function')return false;const row=a.closest('[data-six-route]'),r=routes.get(row.dataset.sixRoute);const cp=orig.cloneNode(true);cp.removeAttribute('id');body.replaceChildren(cp);$('six-dtitle').textContent=r.name+' · '+r.sub;
 if(unit.value!=='orig'){const note=document.createElement('p');note.className='small';const text=a.querySelector('[data-six-unit="'+unit.value+'"]')?.textContent;note.textContent=(text?'当前折算读数：'+text+'。':'')+$('six-unit-note').textContent;body.append(note)}
 const go=document.createElement('a');go.textContent='查看这条路线的完整拓扑步骤 →';go.href='#six-detail-'+r.id;body.append(go);dlg.showModal();activeRecord=a;return true}
svg.addEventListener('click',ev=>{const a=ev.target.closest('a[data-six-stop],a[data-six-via]');if(a&&!ev.ctrlKey&&!ev.metaKey&&!ev.shiftKey&&!ev.altKey&&showRecord(a))ev.preventDefault()});
$('six-close').addEventListener('click',()=>dlg.close());dlg.addEventListener('close',()=>{if(activeRecord){activeRecord.focus({preventScroll:true});activeRecord=null}});
dlg.addEventListener('click',ev=>{if(ev.target===dlg){const b=dlg.getBoundingClientRect();if(ev.clientX<b.left||ev.clientX>b.right||ev.clientY<b.top||ev.clientY>b.bottom)dlg.close()}});
body.addEventListener('click',ev=>{let a=ev.target.closest('a[href^="#"]');if(a){activeRecord=null;dlg.close();const t=$(a.hash.slice(1));if(t){for(let d=t.closest('details');d;d=d.parentElement?.closest('details'))d.open=true;requestAnimationFrame(()=>t.scrollIntoView({block:'start'}))}}});
select.addEventListener('change',layout);unit.addEventListener('change',currency);toggle.addEventListener('click',()=>{asList=!asList;layout()});
$('six-save').addEventListener('click',()=>{const cp=svg.cloneNode(true);for(const row of cp.querySelectorAll('[display="none"]'))row.remove();for(const a of cp.querySelectorAll('a')){const r=routes.get(a.closest('[data-six-route]').dataset.sixRoute),n=r.stops.concat(r.transitions).find(n=>n.id===(a.dataset.sixStop||a.dataset.sixVia))||r.stops[0];if(n.refs.length)a.setAttribute('href',n.refs[0].url);else a.removeAttribute('href')}
 cp.setAttribute('height',Number(cp.getAttribute('height'))+34);cp.setAttribute('viewBox',`0 0 ${cp.getAttribute('width')} ${cp.getAttribute('height')}`);const tx=document.createElementNS('http://www.w3.org/2000/svg','text');tx.setAttribute('x','15');tx.setAttribute('y',Number(cp.getAttribute('height'))-12);tx.setAttribute('font-size','13');tx.setAttribute('fill','#38574a');tx.textContent=`${pkg.as_of}　·　${select.selectedOptions[0].textContent}　·　${$('six-unit-note').textContent}`;cp.append(tx);
 const data=`<?xml version="1.0" encoding="UTF-8"?>
`+new XMLSerializer().serializeToString(cp);const url=URL.createObjectURL(new Blob([data],{type:'image/svg+xml'}));const down=document.createElement('a');down.href=url;down.download='audio-encoder-six-stages-'+select.value.replace(':','-')+'-'+unit.value+'.svg';document.body.append(down);down.click();down.remove();setTimeout(()=>URL.revokeObjectURL(url),1500)});
layout();currency();document.querySelector('.six-toolbar').hidden=false;
})();
