"""Builds docs/index.html from seen.json. One self-contained, phone-friendly page."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PAGE = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0e1117">
<title>Vacantes de soporte</title>
<style>
:root{--bg:#0e1117;--card:#161a22;--card2:#1c212b;--tx:#e9ecf3;--mut:#9aa3b5;--bd:#262c38;--ac:#5b9bff;
--A:#2ecc9a;--B:#5b9bff;--C:#8b93a7;--ok:#2ecc9a;--warn:#f0b429;--bad:#ef5b5b;--track:#262c38}
@media (prefers-color-scheme:light){:root{--bg:#f3f5f9;--card:#fff;--card2:#f6f8fb;--tx:#171a21;--mut:#5a6477;--bd:#e0e5ee;--ac:#2563eb;
--A:#0f9d6e;--B:#2563eb;--C:#6b7487;--ok:#0f9d6e;--warn:#b7791f;--bad:#d64545;--track:#e3e8f0}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:0 14px}
header{padding:20px 0 8px}
h1{margin:0;font-size:22px;letter-spacing:-.2px}
.sub{color:var(--mut);font-size:13px;margin-top:2px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:14px 0 4px}
.stat{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:10px 8px;text-align:center}
.stat b{display:block;font-size:22px;line-height:1.1}.stat span{font-size:11px;color:var(--mut)}
.seg{display:flex;gap:4px;background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:4px;margin:12px 0 10px;overflow-x:auto}
.seg button{flex:1;white-space:nowrap;border:0;background:none;color:var(--mut);font:inherit;font-size:14px;font-weight:600;padding:9px 10px;border-radius:9px}
.seg button.on{background:var(--ac);color:#fff}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:6px}
.bar input,.bar select{font:inherit;font-size:15px;color:var(--tx);background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:9px 11px;min-width:0}
.bar input{flex:1 1 100%}.bar select{flex:1 1 30%}
.count{color:var(--mut);font-size:13px;margin:10px 2px}
.card{background:var(--card);border:1px solid var(--bd);border-left:4px solid var(--C);border-radius:14px;padding:14px;margin:0 0 12px}
.card.tA{border-left-color:var(--A)}.card.tB{border-left-color:var(--B)}
.head{display:flex;gap:12px;align-items:center}
.ring{--c:var(--ok);flex:none;width:58px;height:58px;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(var(--c) calc(var(--p)*1%),var(--track) 0)}
.ring b{width:46px;height:46px;border-radius:50%;background:var(--card);display:grid;place-items:center;font-size:14px}
.ring.mid{--c:var(--warn)}.ring.lo{--c:var(--bad)}
.ttl{min-width:0}.ttl h3{margin:0;font-size:16px;line-height:1.3;overflow-wrap:anywhere}
.ttl p{margin:2px 0 0;color:var(--mut);font-size:13px}
.badges{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 0}
.bd{font-size:12px;font-weight:600;border-radius:99px;padding:3px 9px;border:1px solid var(--bd);color:var(--mut)}
.bd.A{color:var(--A);border-color:var(--A)}.bd.B{color:var(--B);border-color:var(--B)}.bd.new{background:var(--warn);border-color:var(--warn);color:#1b1500}
.sum{background:var(--card2);border-radius:10px;padding:10px 12px;margin:12px 0 0;font-size:14.5px}
.sum i{display:block;font-style:normal;font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--mut);margin-bottom:3px}
.sum.none{color:var(--mut);font-style:italic}
.facts{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0 0}
.fact{background:var(--card2);border-radius:10px;padding:8px 10px;min-width:0}
.fact dt{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.5px}
.fact dd{margin:2px 0 0;font-size:14px;font-weight:600;overflow-wrap:anywhere}
.fact.ok dd{color:var(--ok)}.fact.warn dd{color:var(--warn)}.fact.bad dd{color:var(--bad)}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.tag{font-size:12px;color:var(--mut);background:var(--card2);border-radius:99px;padding:3px 9px}
details.why{margin-top:10px}details.why summary{cursor:pointer;color:var(--ac);font-size:14px;font-weight:600}
.why ul{margin:8px 0 0;padding:0;list-style:none;font-size:14px}
.why li{padding:4px 0;border-bottom:1px solid var(--bd)}.why li:last-child{border:0}
.why .pos b{color:var(--ok)}.why .neg b{color:var(--bad)}.why b{display:inline-block;min-width:34px}
.go{display:block;text-align:center;margin-top:12px;background:var(--ac);color:#fff;text-decoration:none;border-radius:11px;padding:11px;font-weight:700}
.empty{text-align:center;color:var(--mut);padding:36px 10px}
details.tp{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:12px 14px;margin:18px 0 60px}
details.tp summary{font-weight:650;cursor:pointer}
.tp label{display:block;margin:10px 0 4px;color:var(--mut);font-size:13px}
.tp input{width:100%;font:inherit;color:var(--tx);background:var(--card2);border:1px solid var(--bd);border-radius:10px;padding:9px 11px}
.tp .r{display:flex;gap:8px;margin-top:10px}
.tp button{flex:1;font:inherit;font-weight:600;color:var(--tx);background:var(--card2);border:1px solid var(--bd);border-radius:10px;padding:10px}
@media (min-width:560px){.stats{gap:10px}.bar input{flex:2 1 220px}.bar select{flex:1 1 120px}}
</style></head><body><div class="wrap">
<header><h1>Vacantes de soporte</h1><div class="sub" id="sub"></div>
<div class="stats" id="stats"></div></header>
<nav class="seg" id="seg"></nav>
<div class="bar"><input type="search" id="q" placeholder="Buscar empresa, título o país">
<select id="src"><option value="">Empresa</option></select>
<select id="min"><option value="0">Todo %</option><option value="15">15% o más</option><option value="25">25% o más</option><option value="35">35% o más</option></select>
<select id="ord"><option value="pct">Mayor %</option><option value="new">Más nuevas</option></select></div>
<div class="count" id="count"></div>
<main id="list"></main>
<details class="tp"><summary>Probar notificaciones</summary>
<label>Tema de ntfy (el mismo de la app)</label><input id="topic" placeholder="jobwatch-..." autocomplete="off">
<label>Correo para la prueba</label><input id="mail" type="email" placeholder="tucorreo@gmail.com">
<div class="r"><button id="tphone">Probar celular</button><button id="tmail">Probar correo</button></div>
<div class="sub" id="msg" style="margin-top:8px"></div>
<div class="sub" style="margin-top:8px">El tema y el correo se guardan solo en este teléfono. La prueba completa se hace en GitHub, Actions, Run workflow, con test_notify en 1.</div>
</details></div>
<script>
const DATA=__DATA__;
const $=s=>document.querySelector(s);
const NAMES={A:"Remotas",B:"2do nivel o global",C:"Otras",ALL:"Todas"};
let tier="A";
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const days=d=>d?(Date.parse(DATA.updated||new Date().toISOString())-Date.parse(d))/864e5:99;
const isNew=j=>days(j.first_seen)<=3;
const cls=p=>p>=30?"":p>=18?"mid":"lo";
function pick(j,re){for(const p of j.points||[]){const m=p.match(re);if(m)return m}return null}
function clean(s){
 let t=String(s||"").replace(/[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef\u3000-\u303f]+/g," ").replace(/[|●•▪]+/g," ").replace(/\s+/g," ").trim();
 if(t.length>=370){const i=t.lastIndexOf(". ");t=i>150?t.slice(0,i+1):t.slice(0,t.lastIndexOf(" "))+"…"}
 return t
}
function facts(j){
 const f=[];
 const st=j.remote_state||(j.remote?"remote":"unknown");
 f.push(["Modalidad",st==="remote"?"100% remoto":st==="hybrid"?"Híbrido o presencial":"No dice remoto",st==="remote"?"ok":st==="hybrid"?"warn":""]);
 const y=pick(j,/Pide (\d+) años?(?: \((.*)\))?/);
 if(y)f.push(["Experiencia",y[1]+(y[1]==="1"?" año":" años")+(y[2]?" ("+y[2]+")":""),/muy por encima|faltan/.test(y[0])?"warn":"ok"]);
 else if((j.points||[]).length>2)f.push(["Experiencia","No la indica",""]);
 let sp=["Patrocinio","No mencionado",""];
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
 for(const p of j.points||[]){
  const m=p.match(/^Palabras clave: (.*)/)||p.match(/^Conoces la plataforma: (.*)/);
  if(m)m[1].split(",").forEach(x=>out.push(x.trim()));
 }
 return [...new Set(out)].slice(0,8);
}
function card(j){
 const sum=clean(j.summary);
 const why=(j.reasons&&j.reasons.length?j.reasons:(j.points||[]).map(p=>"· "+p));
 const badges=[isNew(j)?'<span class="bd new">Nueva</span>':'',
  j.tier==="A"?'<span class="bd A">Remota</span>':j.tier==="B"?'<span class="bd B">2do nivel o global</span>':'',
  j.gcs?'<span class="bd B">GCS</span>':'',
  j.live?'':'<span class="bd">Ya no aparece en el portal</span>',
  '<span class="bd">Vista '+esc((j.first_seen||"").slice(0,10))+'</span>'].join("");
 return `<article class="card t${{j.tier}">
 <div class="head"><div class="ring ${{cls(j.pct)}" style="--p:${{Math.min(100,j.pct*1.7)}"><b>${{j.pct}%</b></div>
 <div class="ttl"><h3>${{esc(j.title)}</h3><p>${{esc(j.company)} · ${{esc(j.loc)||"sin ubicación"}</p></div></div>
 <div class="badges">${{badges}</div>
 ${{sum?`<div class="sum"><i>Resumen</i>${{esc(sum)}</div>`:`<div class="sum none"><i>Resumen</i>El portal no entregó la descripción. Abre la vacante para leerla. Se reintenta en la próxima corrida.</div>`}
 <dl class="facts">${{facts(j).map(f=>`<div class="fact ${{f[2]}"><dt>${{f[0]}</dt><dd>${{esc(f[1])}</dd></div>`).join("")}</dl>
 ${{tags(j).length?`<div class="tags">${{tags(j).map(t=>`<span class="tag">${{esc(t)}</span>`).join("")}</div>`:""}
 ${{why.length?`<details class="why"><summary>Por qué ${{j.pct}%</summary><ul>${{why.map(w=>{const m=String(w).match(/^([+-]\d+) (.*)/);return m?`<li class="${{m[1][0]==="+"?"pos":"neg"}"><b>${{m[1]}</b> ${{esc(m[2])}</li>`:`<li>${{esc(w)}</li>`}).join("")}</ul></details>`:""}
 <a class="go" href="${{esc(j.url)}" target="_blank" rel="noopener">Abrir vacante</a></article>`;
}
function render(){
 const n=k=>DATA.jobs.filter(j=>k==="ALL"||j.tier===k).length;
 $("#seg").innerHTML=Object.keys(NAMES).map(k=>`<button class="${{tier===k?"on":""}" data-k="${{k}">${{NAMES[k]} (${{n(k)})</button>`).join("");
 document.querySelectorAll("#seg button").forEach(b=>b.onclick=()=>{tier=b.dataset.k;render()});
 const q=$("#q").value.toLowerCase(),src=$("#src").value,min=+$("#min").value,ord=$("#ord").value;
 const rows=DATA.jobs.filter(j=>(tier==="ALL"||j.tier===tier)&&(!src||(j.source||j.company)===src)&&j.pct>=min&&(!q||(j.company+" "+j.title+" "+j.loc).toLowerCase().includes(q)))
  .sort((a,b)=>(b.live-a.live)||(ord==="new"?(b.first_seen>a.first_seen?1:-1):b.pct-a.pct));
 $("#count").textContent=rows.length+(rows.length===1?" vacante":" vacantes");
 $("#list").innerHTML=rows.map(card).join("")||'<div class="empty">No hay vacantes con este filtro.<br>Prueba con la pestaña Todas.</div>';
}
const J=DATA.jobs;
$("#sub").textContent="Actualizado "+(DATA.updated||"").slice(0,16).replace("T"," ")+" UTC. El porcentaje es una estimación por reglas, no una estadística.";
$("#stats").innerHTML=[[J.filter(j=>j.tier==="A").length,"Remotas"],[J.filter(j=>j.tier==="B").length,"2do nivel"],[J.filter(isNew).length,"Nuevas"],[J.length,"Historial"]].map(s=>`<div class="stat"><b>${{s[0]}</b><span>${{s[1]}</span></div>`).join("");
$("#src").innerHTML+=[...new Set(J.map(j=>j.source||j.company))].sort().map(s=>`<option>${{esc(s)}</option>`).join("");
["q","src","min","ord"].forEach(i=>$("#"+i).oninput=render);
try{$("#topic").value=localStorage.getItem("jw_topic")||"";$("#mail").value=localStorage.getItem("jw_mail")||""}catch(e){}
async function send(extra){
 const t=$("#topic").value.trim();if(!t){$("#msg").textContent="Escribe el tema primero.";return}
 try{localStorage.setItem("jw_topic",t);localStorage.setItem("jw_mail",$("#mail").value)}catch(e){}
 const h=Object.assign({"Title":"Prueba de vacantes","Priority":"high","Tags":"white_check_mark"},extra);
 const r=await fetch("https://ntfy.sh/"+encodeURIComponent(t),{method:"POST",headers:h,body:"Si ves esto, la notificación funciona."});
 $("#msg").textContent=r.ok?"Enviada. Revisa tu celular o tu correo.":"Falló ("+r.status+").";
}
$("#tphone").onclick=()=>send({}).catch(()=>$("#msg").textContent="Error de red");
$("#tmail").onclick=()=>{const m=$("#mail").value.trim();if(!m){$("#msg").textContent="Escribe el correo primero.";return}send({"Email":m}).catch(()=>$("#msg").textContent="Error de red")};
render();
</script></body></html>
"""


def build():
    try:
        state = json.load(open(os.path.join(HERE, "seen.json")))
    except Exception:
        state = {"jobs": {}}
    jobs = list(state["jobs"].values())
    latest = max((j.get("last_seen", "") for j in jobs), default="")
    out = []
    for j in jobs:
        out.append({"company": j.get("company", ""), "title": j.get("title", ""), "loc": j.get("loc", ""), "url": j.get("url", ""),
                    "pct": j.get("pct", 0), "tier": j.get("tier", "C"), "remote": bool(j.get("remote")),
                    "remote_state": j.get("remote_state", ""), "gcs": bool(j.get("gcs")), "salary": j.get("salary") or "",
                    "summary": j.get("summary", ""), "points": j.get("points", []), "reasons": j.get("reasons", []),
                    "first_seen": j.get("first_seen", ""), "source": j.get("source", j.get("company", "")),
                    "live": j.get("last_seen", "") == latest})
    data = {"updated": latest or "", "jobs": out}
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    html = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(html)
    return len(out)


if __name__ == "__main__":
    print("dashboard rows:", build())
