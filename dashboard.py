"""Builds docs/index.html from seen.json. One self-contained dashboard page."""
import json
import analyze
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PAGE = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#eef2f6">
<title>Radar de vacantes</title>
<style>
:root{--bg:#eef2f6;--sf:#fff;--sf2:#f5f8fb;--ink:#0f2133;--mu:#5b6b7d;--ln:#d9e1ea;--ac:#0b7a8a;--acs:#e1f2f4;
--hi:#0f9d6e;--mid:#c98a07;--lo:#c25a4f;--sh:0 1px 2px rgba(15,33,51,.06),0 6px 20px -8px rgba(15,33,51,.12)}
@media (prefers-color-scheme:dark){:root{--bg:#0b131c;--sf:#111c28;--sf2:#16232f;--ink:#e7eef6;--mu:#8da0b4;--ln:#223244;--ac:#3cc3d3;--acs:#12303a;
--hi:#34d399;--mid:#e6b54a;--lo:#ef8579;--sh:0 1px 2px rgba(0,0,0,.4)}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 ui-sans-serif,"Inter","Segoe UI",system-ui,-apple-system,sans-serif;font-variant-numeric:tabular-nums}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer}
:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
.app{max-width:1320px;margin:0 auto;padding:0 16px 40px}
.top{display:flex;align-items:center;gap:12px;padding:18px 0 14px}
.logo{width:34px;height:34px;border-radius:10px;background:var(--ac);display:grid;place-items:center;flex:none}
.top h1{margin:0;font-size:19px;font-weight:700;letter-spacing:-.2px;flex:1}
.upd{color:var(--mu);font-size:13px}
.ib{width:38px;height:38px;border-radius:10px;border:1px solid var(--ln);background:var(--sf);display:grid;place-items:center}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}
.kpi{background:var(--sf);border:1px solid var(--ln);border-radius:14px;padding:14px 16px;text-align:left;box-shadow:var(--sh);min-width:0;display:flex;flex-direction:column;gap:2px}
.kpi:hover{border-color:var(--ac)}
.kpi b{font-size:30px;line-height:1.1;font-weight:700;letter-spacing:-.5px}
.kpi span{color:var(--mu);font-size:13px}
.kpi small{color:var(--mu);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi .row2{display:flex;justify-content:space-between;align-items:flex-end;gap:8px}
.spark{width:70px;height:24px;fill:var(--ac);opacity:.85;flex:none}
.layout{display:grid;grid-template-columns:1fr;gap:16px;align-items:start}
.rail{background:var(--sf);border:1px solid var(--ln);border-radius:14px;padding:14px;box-shadow:var(--sh)}
.sec{margin-top:16px}.sec:first-child{margin-top:0}
.sec h2{margin:0 0 8px;font-size:13px;font-weight:600;color:var(--mu)}
.search{width:100%;border:1px solid var(--ln);background:var(--sf2);border-radius:10px;padding:10px 12px}
.nav{display:flex;flex-wrap:wrap;gap:6px}
.nav button{border:1px solid var(--ln);background:var(--sf2);border-radius:99px;padding:7px 12px;font-size:14px;display:flex;gap:8px;align-items:center}
.nav button.on{background:var(--ac);border-color:var(--ac);color:#fff}
.nav button em{font-style:normal;opacity:.7;font-size:13px}
.cos{display:flex;flex-direction:column;gap:2px}
.co{display:grid;grid-template-columns:1fr auto;gap:2px 8px;border:0;background:none;text-align:left;padding:6px 8px;border-radius:8px;position:relative}
.co:hover{background:var(--sf2)}.co.on{background:var(--acs)}
.co i{grid-column:1/3;height:3px;border-radius:2px;background:var(--ac);opacity:.55;display:block}
.co em{font-style:normal;color:var(--mu);font-size:13px}
.sl{display:flex;gap:10px;align-items:center}.sl input{flex:1;accent-color:var(--ac)}.sl b{min-width:42px;text-align:right}
select.ord{width:100%;border:1px solid var(--ln);background:var(--sf2);border-radius:10px;padding:9px 10px}
.main{min-width:0}
.cnt{color:var(--mu);font-size:13px;margin:2px 2px 10px}
.row{display:grid;grid-template-columns:64px minmax(0,1fr) auto;gap:14px;width:100%;text-align:left;background:var(--sf);border:1px solid var(--ln);border-radius:14px;padding:14px;margin-bottom:10px;box-shadow:var(--sh);align-items:start}
.row:hover{border-color:var(--ac)}.row.sel{border-color:var(--ac);box-shadow:0 0 0 2px var(--acs),var(--sh)}
.sc{display:flex;flex-direction:column;gap:6px;align-items:flex-start}
.sc b{font-size:24px;line-height:1;font-weight:700;letter-spacing:-.5px}.sc b small{font-size:13px;font-weight:600;color:var(--mu)}
.meter{display:flex;gap:2px;--b:var(--hi)}.meter.b-mid{--b:var(--mid)}.meter.b-lo{--b:var(--lo)}
.meter i{display:block;width:4px;height:12px;border-radius:1px;background:var(--ln)}.meter i.on{background:var(--b)}
.sc.hi b{color:var(--hi)}.sc.mid b{color:var(--mid)}.sc.lo b{color:var(--lo)}
.bd{min-width:0}
.bd h3{margin:0;font-size:16px;line-height:1.3;font-weight:650;overflow-wrap:anywhere}
.who{display:flex;flex-wrap:wrap;gap:2px 14px;margin-top:2px;font-size:13px;color:var(--mu)}.who strong{color:var(--ink);font-weight:600}
.sm{margin:8px 0 0;color:var(--mu);font-size:14px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.ch{font-size:12px;font-weight:600;border-radius:6px;padding:3px 8px;background:var(--sf2);color:var(--mu);border:1px solid var(--ln)}
.ch.rm{background:var(--acs);color:var(--ac);border-color:transparent}.ch.nw{background:var(--ink);color:var(--bg);border-color:transparent}.ch.l2{color:var(--ac);border-color:var(--ac)}.ch.ap{background:var(--ink);color:var(--bg);border-color:transparent}.ch.rj{text-decoration:line-through}
.row.done{opacity:.55}.row.unseen h3::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ac);margin-right:8px;vertical-align:2px}
.when{font-size:12px;color:var(--mu);white-space:nowrap}
.empty{background:var(--sf);border:1px dashed var(--ln);border-radius:14px;padding:36px 16px;text-align:center;color:var(--mu)}
.empty button{margin-top:12px;border:1px solid var(--ac);color:var(--ac);background:none;border-radius:10px;padding:9px 14px;font-weight:600}
.detail{position:fixed;inset:0;z-index:30;background:var(--bg);overflow:auto;transform:translateX(100%);visibility:hidden;transition:transform .22s ease,visibility 0s .22s;padding:0 0 30px}
.detail.open{transform:none;visibility:visible;transition:transform .22s ease}
.dh{position:sticky;top:0;background:var(--bg);padding:12px 16px;display:flex;align-items:center;gap:10px;border-bottom:1px solid var(--ln);z-index:2}
.dh button{border:1px solid var(--ln);background:var(--sf);border-radius:10px;padding:8px 12px;font-weight:600}
.db{padding:16px}
.dt{margin:0;font-size:21px;line-height:1.25;font-weight:700;letter-spacing:-.3px;overflow-wrap:anywhere}
.big{display:flex;align-items:center;gap:14px;margin:16px 0;background:var(--sf);border:1px solid var(--ln);border-radius:14px;padding:14px}
.big b{font-size:40px;line-height:1;font-weight:700;letter-spacing:-1px}.big .meter i{width:7px;height:20px}
.big.hi b{color:var(--hi)}.big.mid b{color:var(--mid)}.big.lo b{color:var(--lo)}
.big span{color:var(--mu);font-size:13px}
.blk{margin-top:18px}.blk h4{margin:0 0 8px;font-size:14px;font-weight:650}
.blk p{margin:0;line-height:1.6}
.fg{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.f{background:var(--sf);border:1px solid var(--ln);border-radius:10px;padding:9px 11px;min-width:0}
.f span{display:block;font-size:12px;color:var(--mu)}.f b{display:block;font-size:14px;font-weight:650;overflow-wrap:anywhere}
.f.ok b{color:var(--hi)}.f.warn b{color:var(--mid)}.f.bad b{color:var(--lo)}
.tg{display:flex;flex-wrap:wrap;gap:6px}.tg span{background:var(--sf);border:1px solid var(--ln);border-radius:99px;padding:3px 10px;font-size:13px}
.br{display:grid;grid-template-columns:minmax(0,1fr) 84px 34px;gap:8px;align-items:center;font-size:14px;padding:5px 0}
.br .t{overflow-wrap:anywhere}.br .bar{height:6px;border-radius:3px;background:var(--ln);position:relative;overflow:hidden}
.br .bar u{position:absolute;top:0;bottom:0;border-radius:3px;text-decoration:none}
.br.p .bar u{left:0;background:var(--hi)}.br.n .bar u{right:0;background:var(--lo)}.br.p .v{color:var(--hi)}.br.n .v{color:var(--lo)}
.br .v{font-weight:650;text-align:right}
.go{display:block;flex:1;text-align:center;text-decoration:none;background:var(--ac);color:#fff;border-radius:12px;padding:13px;font-weight:700}
.nodet{color:var(--mu);font-style:italic}
[hidden]{display:none!important}
.top{position:relative}.top h1{min-width:0}
.st{display:flex;align-items:center;gap:8px;border:1px solid var(--ln);background:var(--sf);border-radius:99px;padding:7px 13px;font-size:13px;font-weight:600;min-width:0}
.st span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dot{width:9px;height:9px;border-radius:50%;background:var(--mu);flex:none}
.st.ok .dot{background:var(--hi)}.st.bad .dot{background:var(--lo)}.st.bad{border-color:var(--lo);color:var(--lo)}
.st.run .dot{width:13px;height:13px;background:none;border:2px solid var(--ln);border-top-color:var(--ac);animation:sp .8s linear infinite}
@keyframes sp{to{transform:rotate(360deg)}}
.runbar{background:var(--sf);border:1px solid var(--ln);border-radius:12px;padding:10px 14px;margin-bottom:14px;font-size:13px;color:var(--mu)}
.rbar{height:6px;border-radius:3px;background:var(--ln);margin-top:8px;overflow:hidden}
.rbar i{display:block;height:100%;background:var(--ac);border-radius:3px;transition:width 1s linear}
.pop{position:absolute;right:50px;top:calc(100% - 8px);width:min(340px,92vw);z-index:35;background:var(--sf);border:1px solid var(--ln);border-radius:14px;padding:14px;box-shadow:0 12px 32px -8px rgba(0,0,0,.3)}
.pop h2{margin:0 0 8px;font-size:14px}
.ru{display:grid;grid-template-columns:10px 1fr auto 52px;gap:10px;align-items:center;padding:8px 4px;border-top:1px solid var(--ln);text-decoration:none;color:var(--ink);font-size:13px}
.ru i{width:8px;height:8px;border-radius:50%;background:var(--mu)}.ru.ok i{background:var(--hi)}.ru.bad i{background:var(--lo)}.ru.run i{background:var(--ac)}
.ru em{font-style:normal;color:var(--mu)}.ru b{font-weight:600;text-align:right;color:var(--mu)}
.go2{display:block;margin-top:12px;padding:10px;border-radius:10px;background:var(--ac);color:#fff;text-align:center;text-decoration:none;font-size:14px;font-weight:650}
.go2.off{background:var(--sf2);color:var(--mu)}
.nx{margin:10px 0 0;color:var(--mu);font-size:13px}
.toast{position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:40;background:var(--ink);color:var(--bg);border-radius:12px;padding:10px 12px 10px 16px;display:flex;gap:14px;align-items:center;font-size:14px;max-width:92vw;box-shadow:0 10px 30px rgba(0,0,0,.35)}
.toast button{border:0;background:var(--ac);color:#fff;border-radius:8px;padding:7px 12px;font-weight:650}
.acts{display:flex;gap:10px;margin-top:20px}.sv{border:1px solid var(--ln);background:var(--sf);border-radius:12px;padding:0 16px;font-weight:650}.sv.on{border-color:var(--ac);color:var(--ac)}
.ph{display:none;background:var(--sf);border:1px dashed var(--ln);border-radius:14px;padding:40px 16px;text-align:center;color:var(--mu)}
dialog{border:1px solid var(--ln);border-radius:16px;background:var(--sf);color:var(--ink);padding:18px;width:min(420px,92vw)}
dialog::backdrop{background:rgba(5,12,20,.55)}
dialog h2{margin:0 0 12px;font-size:17px}dialog label{display:block;margin:10px 0 4px;color:var(--mu);font-size:13px}
dialog input{width:100%;border:1px solid var(--ln);background:var(--sf2);border-radius:10px;padding:10px 12px}
.dr{display:flex;gap:8px;margin-top:14px}.dr button{flex:1;border:1px solid var(--ln);background:var(--sf2);border-radius:10px;padding:10px;font-weight:600}
.dr button.pr{background:var(--ac);border-color:var(--ac);color:#fff}
#msg{margin-top:10px;font-size:13px;color:var(--mu);min-height:18px}
@media (min-width:720px){.more summary{display:none}}
.more summary{cursor:pointer;margin-top:14px;color:var(--ac);font-weight:600;font-size:14px}
@media (max-width:719px){.kpi{padding:10px 12px}.kpi small{display:none}.kpi .row2 b{font-size:24px}.spark{width:54px}.top h1{font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.st{max-width:56vw}.pop{right:0;left:0;margin:0 auto}.kpis{grid-template-columns:1fr 1fr;gap:10px}.kpi b{font-size:26px}.row{grid-template-columns:54px minmax(0,1fr);}.when{grid-column:2}.upd{display:none}.nav button{padding:7px 11px}.cos{flex-direction:row;flex-wrap:wrap;gap:6px}.co{border:1px solid var(--ln);background:var(--sf2);border-radius:99px;display:flex;gap:8px;padding:5px 11px}.co i{display:none}.co.on{background:var(--ac);color:#fff;border-color:var(--ac)}.co.on em{color:#fff}}
@media (min-width:900px) and (max-width:1099px){.layout{grid-template-columns:250px minmax(0,1fr)}.detail{left:auto;width:460px;border-left:1px solid var(--ln);box-shadow:-20px 0 40px -20px rgba(0,0,0,.3)}}
@media (min-width:1100px){.layout{grid-template-columns:250px minmax(0,1fr) 430px}
.rail,.detail{position:sticky;top:16px}
.detail{inset:auto;top:16px;height:calc(100vh - 32px);transform:none;visibility:visible;transition:none;border:1px solid var(--ln);border-radius:14px;background:var(--sf);box-shadow:var(--sh)}
.dh{background:var(--sf);border-radius:14px 14px 0 0}.dh .back{display:none}.dh .lb{font-weight:650}
.ph{display:block}.detail.empty-d .db{display:none}
.big,.f,.tg span{background:var(--sf2)}}
.dh .lb{display:none}
@media (min-width:1100px){.dh .lb{display:block}}
@media (prefers-reduced-motion:reduce){.detail{transition:none!important}}
</style></head><body><div class="app">
<header class="top"><div class="logo"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12l6-6"/></svg></div>
<h1>Radar de vacantes</h1><span class="upd" id="upd"></span>
<button class="st" id="st" aria-haspopup="true"><i class="dot"></i><span id="stt">Comprobando</span></button>
<button class="ib" id="gear" aria-label="Notificaciones"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0112 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 003.4 0"/></svg></button>
<div class="pop" id="pop" hidden></div></header>
<div class="runbar" id="runbar" hidden><div id="runtxt"></div><div class="rbar"><i id="runfill"></i></div></div>
<section class="kpis" id="kpis"></section>
<div class="layout">
<aside class="rail">
<div class="sec"><input class="search" id="q" type="search" placeholder="Buscar vacante" aria-label="Buscar"></div>
<div class="sec"><h2>Tipo</h2><div class="nav" id="tiers"></div></div>
<details class="more" id="more"><summary>Más filtros</summary>
<div class="sec"><h2>Empresa</h2><div class="cos" id="cos"></div></div>
<div class="sec"><h2>Score mínimo</h2><div class="sl"><input id="min" type="range" min="0" max="50" step="5" value="0" aria-label="Score mínimo"><b id="minv">0%</b></div></div>
<div class="sec"><h2>Orden</h2><select class="ord" id="ord"><option value="score">Mayor score</option><option value="new">Más recientes</option></select></div>
</details>
</aside>
<main class="main"><div class="cnt" id="cnt"></div><div id="list"></div></main>
<section class="detail empty-d" id="detail" aria-live="polite"></section>
</div></div>
<div class="toast" id="toast" hidden><span id="toastt"></span><button id="toastb"></button></div>
<dialog id="set"><h2>Notificaciones</h2>
<label for="topic">Tema de ntfy</label><input id="topic" autocomplete="off" placeholder="jobwatch-...">
<label for="mail">Correo</label><input id="mail" type="email" placeholder="tucorreo@gmail.com">
<div class="dr"><button id="tphone" class="pr">Probar celular</button><button id="tmail">Probar correo</button></div>
<div id="msg"></div><div class="dr"><button id="cls">Cerrar</button></div></dialog>
<script>
const DATA=__DATA__;
const J=DATA.jobs;
const $=s=>document.querySelector(s);
const NOW=Date.parse(DATA.updated||new Date().toISOString());
const S={tier:"ALL",q:"",src:"",min:0,ord:"score",sel:null};
const TIERS=[["ALL","Todas"],["N","Sin ver"],["A","Remotas"],["B","2do nivel o global"],["C","Otras"],["K","Consultoría"],["R","Relacionadas"],["S","Guardadas"],["X","Aplicadas"]];
const STAR=(function(){try{return JSON.parse(localStorage.getItem("jw_star")||"[]")}catch(e){return[]}})();
function saveStar(){try{localStorage.setItem("jw_star",JSON.stringify(STAR))}catch(e){}}
const isStar=u=>STAR.indexOf(u)>=0;
const MARK=(function(){try{return JSON.parse(localStorage.getItem("jw_mark")||"{}")}catch(e){return{}}})();
function saveMark(){try{localStorage.setItem("jw_mark",JSON.stringify(MARK))}catch(e){}}
function status(j){if(j.app)return j.app.status;return MARK[j.url]==="applied"?"applied":MARK[j.url]?"seen":"new"}
const done=j=>{const s=status(j);return s==="applied"||s==="rejected"};
function inTier(j,k){return k==="ALL"||(k==="S"?isStar(j.url):k==="N"?status(j)==="new":k==="X"?done(j):k==="K"?j.role==="consultoria":k==="R"?j.domain==="lab_rel":j.tier===k&&j.domain!=="lab_rel")}
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const age=j=>j.first_seen?Math.max(0,(NOW-Date.parse(j.first_seen))/864e5):99;
function ago(j){const d=Math.floor(age(j));return d<=0?"Hoy":d===1?"Ayer":"Hace "+d+" días"}
const band=p=>p>=30?"hi":p>=18?"mid":"lo";
function meter(p){const n=Math.round(Math.min(p,60)/6);let s="";for(let i=0;i<10;i++)s+='<i'+(i<n?' class="on"':'')+'></i>';return '<span class="meter b-'+band(p)+'" aria-hidden="true">'+s+'</span>'}
function pick(j,re){const a=j.points||[];for(let i=0;i<a.length;i++){const m=a[i].match(re);if(m)return m}return null}
function clean(s){
 let t=String(s||"").replace(/[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef\u3000-\u303f]+/g," ").replace(/[|●•▪]+/g," ").replace(/\s+/g," ").trim();
 if(t.length>=370){const i=t.lastIndexOf(". ");t=i>150?t.slice(0,i+1):t.slice(0,t.lastIndexOf(" "))+"…"}
 return t
}
function facts(j){
 const f=[],st=j.remote_state||(j.remote?"remote":"unknown");
 f.push(["Modalidad",st==="remote"?"100% remoto":st==="hybrid"?"Híbrido o presencial":"No indica",st==="remote"?"ok":st==="hybrid"?"warn":""]);
 const y=pick(j,/Pide (\d+) años?(?: \((.*)\))?/);
 if(y)f.push(["Experiencia",y[1]+(y[1]==="1"?" año":" años")+(y[2]?" ("+y[2]+")":""),/muy por encima|faltan/.test(y[0])?"warn":"ok"]);
 else if((j.points||[]).length>2)f.push(["Experiencia","No la indica",""]);
 let sp=["Patrocinio","No indica",""];
 if(pick(j,/NO patrocina/))sp=["Patrocinio","No patrocina visa","bad"];
 else if(pick(j,/Ofrece patrocinio/))sp=["Patrocinio","Ofrece patrocinio","ok"];
 else if(pick(j,/Menciona LATAM/))sp=["Patrocinio","Abierto a LATAM o global","ok"];
 else if(pick(j,/Exige autorización/))sp=["Patrocinio","Exige autorización local","bad"];
 f.push(sp);
 const l=pick(j,/Pide idioma: (.*)/);if(l)f.push(["Idioma extra",l[1],"bad"]);
 if(j.salary)f.push(["Salario",j.salary,""]);else{const s=pick(j,/Salario (.*)/);if(s)f.push(["Salario",s[1],""])}
 if(pick(j,/Turnos|guardias/))f.push(["Horario","Turnos o guardias","warn"]);
 const v=pick(j,/Viaje (\d+)%/);if(v)f.push(["Viaje",v[1]+"%",+v[1]>=40?"warn":""]);
 return f;
}
function tags(j){
 const out=[];
 (j.points||[]).forEach(p=>{const m=p.match(/^Palabras clave: (.*)/)||p.match(/^Conoces la plataforma: (.*)/);if(m)m[1].split(",").forEach(x=>out.push(x.trim()))});
 return out.filter((x,i)=>out.indexOf(x)===i).slice(0,10);
}
function rows(){
 const q=S.q.toLowerCase();
 return J.filter(j=>inTier(j,S.tier)&&(!S.src||j.source===S.src)&&j.pct>=S.min&&(!q||(j.company+" "+j.title+" "+j.loc).toLowerCase().includes(q)))
  .sort((a,b)=>(b.live-a.live)||(done(a)-done(b))||((a.domain==="lab_rel")-(b.domain==="lab_rel"))||(S.ord==="new"?(age(a)-age(b))||(b.pct-a.pct):(b.pct-a.pct)));
}
function spark(){
 const c=[];for(let i=0;i<14;i++)c.push(0);
 J.forEach(j=>{const d=Math.floor(age(j));if(d<14)c[13-d]++});
 const m=Math.max.apply(null,c.concat([1]));
 return '<svg class="spark" viewBox="0 0 70 24" aria-hidden="true">'+c.map((v,i)=>{const h=Math.max(1.5,v/m*22);return '<rect x="'+(i*5)+'" y="'+(24-h)+'" width="3.5" height="'+h+'" rx="1"/>'}).join("")+'</svg>';
}
function kpis(){
 const A=J.filter(j=>inTier(j,"A")).length,B=J.filter(j=>inTier(j,"B")).length,N=J.filter(j=>age(j)<=7).length;
 const best=J.filter(j=>j.domain!=="lab_rel").sort((a,b)=>b.pct-a.pct)[0];
 $("#kpis").innerHTML=
  '<button class="kpi" data-a="tier" data-v="A"><span>Remotas</span><b>'+A+'</b><small>100% desde casa</small></button>'+
  '<button class="kpi" data-a="tier" data-v="B"><span>2do nivel o global</span><b>'+B+'</b><small>Presenciales o híbridas</small></button>'+
  '<button class="kpi" data-a="new"><span>Nuevas esta semana</span><div class="row2"><b>'+N+'</b>'+spark()+'</div></button>'+
  (best?'<button class="kpi" data-a="sel" data-v="'+esc(best.url)+'"><span>Mejor score</span><b>'+best.pct+'%</b><small>'+esc(best.company)+'</small></button>':'<div class="kpi"><span>Mejor score</span><b>0%</b></div>');
}
function rail(){
 const n=k=>J.filter(j=>inTier(j,k)).length;
 $("#tiers").innerHTML=TIERS.map(t=>'<button class="'+(S.tier===t[0]?"on":"")+'" data-a="tier" data-v="'+t[0]+'">'+t[1]+' <em>'+n(t[0])+'</em></button>').join("");
 const by={};J.forEach(j=>{by[j.source]=(by[j.source]||0)+1});
 const list=Object.keys(by).sort((a,b)=>by[b]-by[a]),mx=by[list[0]]||1;
 $("#cos").innerHTML=list.map(c=>'<button class="co'+(S.src===c?" on":"")+'" data-a="src" data-v="'+esc(c)+'"><span>'+esc(c)+'</span><em>'+by[c]+'</em><i style="width:'+Math.round(by[c]/mx*100)+'%"></i></button>').join("");
}
function row(j){
 const st=j.remote_state||(j.remote?"remote":"unknown");
 const ch=[];
 if(age(j)<=3)ch.push('<span class="ch nw">Nueva</span>');
 if(j.tier==="A")ch.push('<span class="ch rm">Remota</span>');else if(st==="hybrid")ch.push('<span class="ch">Híbrida</span>');
 if(j.tier==="B")ch.push('<span class="ch l2">2do nivel o global</span>');
 if(j.domain==="lab_it")ch.push('<span class="ch">IT de laboratorio</span>');
 if(j.role==="consultoria")ch.push('<span class="ch l2">Consultoría</span>');
 if(j.domain==="lab_rel")ch.push('<span class="ch">Relacionada</span>');
 if(isStar(j.url))ch.push('<span class="ch l2">Guardada</span>');
 const s=status(j);if(s==="applied")ch.push('<span class="ch ap">Aplicada</span>');else if(s==="rejected")ch.push('<span class="ch rj">Descartada</span>');
 if(!j.live)ch.push('<span class="ch">Cerrada</span>');
 const sm=clean(j.summary);
 return '<button class="row'+(S.sel===j.url?" sel":"")+(done(j)?" done":"")+(s==="new"?" unseen":"")+'" data-a="sel" data-v="'+esc(j.url)+'">'+
  '<div class="sc '+band(j.pct)+'"><b>'+j.pct+'<small>%</small></b>'+meter(j.pct)+'</div>'+
  '<div class="bd"><h3>'+esc(j.title)+'</h3><div class="who"><strong>'+esc(j.company)+'</strong><span>'+esc(j.loc||"Sin ubicación")+'</span></div>'+
  '<p class="sm">'+(sm?esc(sm):'<span class="nodet">Sin descripción disponible. Abre la vacante para leerla.</span>')+'</p>'+
  '<div class="chips">'+ch.join("")+'</div></div><span class="when">'+ago(j)+'</span></button>';
}
function list(){
 const r=rows();
 $("#cnt").textContent=r.length+(r.length===1?" vacante":" vacantes")+(DATA.off?" · "+DATA.off+" fuera de laboratorio ocultas":"")+(DATA.other?" · "+DATA.other+" de otros roles ocultas":"")+(DATA.block?" · "+DATA.block+" por idioma u horario ocultas":"");
 $("#list").innerHTML=r.length?r.map(row).join(""):'<div class="empty">Ninguna vacante coincide con estos filtros.<br><button data-a="clear">Quitar filtros</button></div>';
}
function detail(){
 const d=$("#detail"),j=J.find(x=>x.url===S.sel);
 if(!j){d.className="detail empty-d";d.innerHTML='<div class="dh"><span class="lb">Detalle</span></div><div class="ph" style="margin:16px">Elige una vacante para ver su resumen, datos clave y cómo se calculó el score.</div>';return}
 const sm=clean(j.summary),tg=tags(j);
 const rs=(j.reasons&&j.reasons.length)?j.reasons.map(x=>{const m=String(x).match(/^([+-]\d+) (.*)/);return m?{n:+m[1],t:m[2]}:null}).filter(Boolean):[];
 d.className="detail open";
 d.innerHTML='<div class="dh"><button class="back" data-a="close">Volver</button><span class="lb">Detalle</span></div><div class="db">'+
  '<h2 class="dt">'+esc(j.title)+'</h2><div class="who" style="font-size:14px;margin-top:4px"><strong>'+esc(j.company)+'</strong><span>'+esc(j.loc||"Sin ubicación")+'</span></div>'+
  '<div class="big '+band(j.pct)+'"><b>'+j.pct+'%</b><div>'+meter(j.pct)+'<span>Score de compatibilidad<br>Detectada '+esc((j.first_seen||"").slice(0,10))+'</span></div></div>'+
  '<div class="blk"><h4>Resumen</h4><p'+(sm?'':' class="nodet"')+'>'+(sm?esc(sm):'El portal no entregó la descripción. Abre la vacante para leerla.')+'</p></div>'+
  '<div class="blk"><h4>Datos clave</h4><div class="fg">'+facts(j).map(f=>'<div class="f '+f[2]+'"><span>'+f[0]+'</span><b>'+esc(f[1])+'</b></div>').join("")+'</div></div>'+
  (tg.length?'<div class="blk"><h4>Coincidencias con tu perfil</h4><div class="tg">'+tg.map(t=>'<span>'+esc(t)+'</span>').join("")+'</div></div>':'')+
  (rs.length?'<div class="blk"><h4>Desglose del score</h4>'+rs.map(x=>'<div class="br '+(x.n>0?"p":"n")+'"><span class="t">'+esc(x.t)+'</span><span class="bar"><u style="width:'+Math.min(100,Math.abs(x.n)*4)+'%"></u></span><span class="v">'+(x.n>0?"+":"")+x.n+'</span></div>').join("")+'</div>':'')+
  '<div class="acts"><a class="go" href="'+esc(j.url)+'" target="_blank" rel="noopener">Abrir vacante</a>'+
   (/linkedin\.com/.test(j.url)?'<a class="sv" href="https://www.google.com/search?q='+encodeURIComponent('"'+j.title+'" '+j.company+' careers OR jobs OR workday')+'" target="_blank" rel="noopener">Buscar en la empresa</a>':'')+'<button class="sv'+(isStar(j.url)?' on':'')+'" data-a="star" data-v="'+esc(j.url)+'">'+(isStar(j.url)?'Guardada':'Guardar')+'</button>'+
  (j.app?'<span class="sv on" style="display:flex;align-items:center">'+(j.app.status==="rejected"?"Descartada":"Aplicada")+' el '+esc(j.app.date)+'</span>':
   '<button class="sv'+(MARK[j.url]==="applied"?' on':'')+'" data-a="apply" data-v="'+esc(j.url)+'">'+(MARK[j.url]==="applied"?'Aplicada':'Marcar aplicada')+'</button>')+'</div></div>';
 d.scrollTop=0;
}
function all(){kpis();rail();list();detail()}
document.addEventListener("click",e=>{
 const t=e.target.closest("[data-a]");if(!t)return;
 const a=t.dataset.a,v=t.dataset.v;
 if(a==="tier"){S.tier=v;S.src="";list();rail()}
 else if(a==="src"){S.src=S.src===v?"":v;list();rail()}
 else if(a==="new"){S.tier="ALL";S.ord="new";$("#ord").value="new";list();rail()}
 else if(a==="sel"){S.sel=v;if(!MARK[v]){MARK[v]="seen";saveMark()}list();rail();detail()}
 else if(a==="apply"){MARK[v]=MARK[v]==="applied"?"seen":"applied";saveMark();list();rail();detail()}
 else if(a==="star"){const i=STAR.indexOf(v);if(i>=0)STAR.splice(i,1);else STAR.push(v);saveStar();list();rail();detail()}
 else if(a==="close"){S.sel=null;list();detail()}
 else if(a==="clear"){S.tier="ALL";S.src="";S.q="";S.min=0;$("#q").value="";$("#min").value=0;$("#minv").textContent="0%";list();rail()}
});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&S.sel&&!$("#set").open){S.sel=null;list();detail()}});
$("#q").oninput=e=>{S.q=e.target.value;list()};
$("#min").oninput=e=>{S.min=+e.target.value;$("#minv").textContent=S.min+"%";list()};
$("#ord").onchange=e=>{S.ord=e.target.value;list()};
$("#upd").textContent="Actualizado "+(DATA.updated||"").slice(0,16).replace("T"," ")+" UTC";
try{$("#topic").value=localStorage.getItem("jw_topic")||"";$("#mail").value=localStorage.getItem("jw_mail")||""}catch(e){}
$("#gear").onclick=()=>{try{$("#set").showModal()}catch(e){}};
$("#cls").onclick=()=>$("#set").close();
async function send(extra){
 const t=$("#topic").value.trim();if(!t){$("#msg").textContent="Escribe el tema de ntfy.";return}
 try{localStorage.setItem("jw_topic",t);localStorage.setItem("jw_mail",$("#mail").value)}catch(e){}
 const h=Object.assign({"Title":"Prueba de vacantes","Priority":"high","Tags":"white_check_mark"},extra);
 const r=await fetch("https://ntfy.sh/"+encodeURIComponent(t),{method:"POST",headers:h,body:"Si ves esto, la notificación funciona."});
 $("#msg").textContent=r.ok?"Enviada. Revisa tu celular o tu correo.":"No se pudo enviar ("+r.status+").";
}
$("#tphone").onclick=()=>send({}).catch(()=>$("#msg").textContent="Sin conexión.");
$("#tmail").onclick=()=>{const m=$("#mail").value.trim();if(!m){$("#msg").textContent="Escribe tu correo.";return}send({"Email":m}).catch(()=>$("#msg").textContent="Sin conexión.")};
if(window.matchMedia("(min-width:1100px)").matches){const r=rows();if(r.length)S.sel=r[0].url}
let RUNS=[],POLL=null,PREV="";
function repo(){const h=location.hostname,p=location.pathname.split("/")[1];return h.slice(-10)===".github.io"&&p?h.split(".")[0]+"/"+p:"MEET1099/lab-job-monitor"}
function fmtAgo(ms){const m=Math.floor(ms/6e4);if(m<1)return "hace un momento";if(m<60)return "hace "+m+" min";const h=Math.floor(m/60);return h<24?"hace "+h+" h":"hace "+Math.floor(h/24)+" d"}
function kind(r){if(r.status!=="completed")return r.status==="queued"?"queue":"run";return r.conclusion==="success"?"ok":(r.conclusion==="cancelled"||r.conclusion==="skipped")?"cancel":"bad"}
const KT={run:"En curso",queue:"En cola",ok:"Correcta",bad:"Falló",cancel:"Cancelada"};
function startOf(r){return Date.parse(r.run_started_at||r.created_at)}
function nextRun(){const n=new Date();let t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate()+(8-n.getUTCDay())%7,12,17);if(t<=Date.now())t+=6048e5;return new Date(t).toLocaleString("es",{weekday:"long",day:"numeric",month:"long",hour:"2-digit",minute:"2-digit"})}
function usual(){const d=RUNS.filter(r=>kind(r)==="ok").map(r=>(Date.parse(r.updated_at)-startOf(r))/6e4).sort((a,b)=>a-b);return d.length?Math.round(d[Math.floor(d.length/2)]):45}
function paintStatus(){
 const b=$("#st"),r=RUNS[0];
 if(!r){b.className="st";$("#stt").textContent="Estado no disponible";$("#runbar").hidden=true;return}
 const k=kind(r),el=Date.now()-startOf(r),mins=Math.max(1,Math.round(el/6e4));
 b.className="st "+(k==="queue"?"run":k);
 $("#stt").textContent=k==="run"?(window.innerWidth<720?"Buscando, ":"Buscando vacantes, ")+mins+" min":k==="queue"?"En cola":k==="ok"?"Al día, "+fmtAgo(Date.now()-Date.parse(r.updated_at)):k==="bad"?(window.innerWidth<720?"Falló la revisión":"Falló la última revisión"):"Revisión cancelada";
 const MIN=usual();$("#runbar").hidden=!live();
 if(live()){$("#runfill").style.width=Math.min(95,Math.max(4,el/(MIN*6e4)*100))+"%";$("#runtxt").textContent=el>MIN*6e4?"Terminando la revisión de los portales":"Revisando los portales, faltan unos "+Math.max(1,MIN-mins)+" min (estimado)"}
}
function live(){const k=RUNS[0]?kind(RUNS[0]):"";return k==="run"||k==="queue"}
function paintPop(){
 const h=RUNS.map(function(r){const k=kind(r);const d=(k==="run"||k==="queue")?"":Math.round((Date.parse(r.updated_at)-startOf(r))/6e4)+" min";return '<a class="ru '+k+'" href="'+esc(r.html_url)+'" target="_blank" rel="noopener"><i></i><span>'+KT[k]+'</span><em>'+esc(new Date(r.created_at).toLocaleString("es",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}))+'</em><b>'+d+'</b></a>'}).join("");
 $("#pop").innerHTML='<h2>Revisiones recientes</h2>'+(h||'<p class="nx">GitHub no respondió. Se vuelve a intentar en unos minutos.</p>')+
  (live()?'<span class="go2 off">Revisión en curso</span>':'<a class="go2" href="https://github.com/'+repo()+'/actions/workflows/watch.yml" target="_blank" rel="noopener">Iniciar revisión en GitHub</a><p class="nx">Ahí pulsa "Run workflow" y confirma con el botón verde.</p>')+
  '<p class="nx">Próxima revisión automática: '+esc(nextRun())+'</p>';
}
function toast(msg,label,fn){$("#toastt").textContent=msg;$("#toastb").textContent=label;$("#toastb").onclick=fn;$("#toast").hidden=false}
function sched(ms){clearTimeout(POLL);POLL=setTimeout(poll,ms)}
async function poll(){
 try{
  const res=await fetch("https://api.github.com/repos/"+repo()+"/actions/workflows/watch.yml/runs?per_page=6",{headers:{Accept:"application/vnd.github+json"}});
  if(!res.ok)throw new Error(res.status);
  const j=await res.json();RUNS=(j.workflow_runs||[]).slice(0,6);
  const k=RUNS[0]?kind(RUNS[0]):"";
  if(PREV==="run"||PREV==="queue"){
   if(k==="ok")toast("Terminó la revisión. Los datos nuevos tardan un minuto en publicarse.","Actualizar",function(){location.reload()});
   else if(k==="bad"){const u=RUNS[0].html_url;toast("La revisión falló.","Ver detalle",function(){window.open(u,"_blank")})}
  }
  PREV=k;paintStatus();paintPop();sched((k==="run"||k==="queue")?45000:300000);
 }catch(e){paintStatus();paintPop();sched(300000)}
}
$("#st").onclick=function(){$("#pop").hidden=!$("#pop").hidden};
document.addEventListener("click",function(e){if(!e.target.closest("#pop,#st"))$("#pop").hidden=true});
document.addEventListener("visibilitychange",function(){if(!document.hidden)sched(3000)});
setInterval(paintStatus,30000);
poll();
if(window.matchMedia("(min-width:720px)").matches)$("#more").open=true;
all();
</script></body></html>
"""


def build():
    try:
        state = json.load(open(os.path.join(HERE, "seen.json"), encoding="utf-8"))
    except Exception:
        state = {"jobs": {}}
    jobs = list(state["jobs"].values())
    latest = max((j.get("last_seen", "") for j in jobs), default="")
    out = []
    hidden = [analyze.hidden(j) for j in jobs]
    off, other, block = (hidden.count(k) for k in ("off", "other", "block"))
    for j, h in zip(jobs, hidden):
        if h:
            continue
        out.append({"company": j.get("company", ""), "title": j.get("title", ""), "loc": j.get("loc", ""), "url": j.get("url", ""),
                    "pct": j.get("pct", 0), "tier": j.get("tier", "C"), "remote": bool(j.get("remote")),
                    "remote_state": j.get("remote_state", ""), "gcs": bool(j.get("gcs")), "salary": j.get("salary") or "",
                    "summary": j.get("summary", ""), "points": j.get("points", []), "reasons": j.get("reasons", []),
                    "first_seen": j.get("first_seen", ""), "source": j.get("source", j.get("company", "")),
                    "app": j.get("app"), "domain": j.get("domain", ""), "role": j.get("role", "soporte"), "live": j.get("last_seen", "") == latest})
    data = {"updated": latest or "", "jobs": out, "off": off, "other": other, "block": block}
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    html = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(html)
    return len(out)


if __name__ == "__main__":
    print("dashboard rows:", build())
