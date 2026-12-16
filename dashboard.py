"""Builds docs/index.html from seen.json. One self-contained, phone-friendly page."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PAGE = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vacantes remotas</title>
<style>
:root{--bg:#0f1115;--card:#181b22;--tx:#e8eaf0;--mut:#98a0b3;--ac:#4f8cff;--ok:#2ecc71;--warn:#f1c40f;--bad:#e74c3c;--bd:#272b36}
@media (prefers-color-scheme:light){:root{--bg:#f5f6f8;--card:#fff;--tx:#1b1e25;--mut:#5d6578;--bd:#e1e4ea}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.4 system-ui,-apple-system,sans-serif}
header{padding:16px;border-bottom:1px solid var(--bd)}
h1{margin:0 0 4px;font-size:20px}.sub{color:var(--mut);font-size:13px}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
button,input,select{font:inherit;color:var(--tx);background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:8px 12px}
button.on{background:var(--ac);border-color:var(--ac);color:#fff}
input[type=search]{flex:1;min-width:140px}
main{padding:12px 16px 80px;max-width:760px;margin:auto}
.card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:14px;margin:10px 0}
.top{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}
.pct{min-width:54px;text-align:center;border-radius:10px;padding:4px 0;font-weight:700;font-size:15px}
.hi{background:rgba(46,204,113,.18);color:var(--ok)}.mid{background:rgba(241,196,15,.18);color:var(--warn)}.lo{background:rgba(231,76,60,.15);color:var(--bad)}
.t{font-weight:650}.co{color:var(--mut);font-size:14px}.sm{margin:8px 0;font-size:14px}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}.tag{font-size:12px;color:var(--mut);border:1px solid var(--bd);border-radius:99px;padding:2px 8px}
.tag.r{color:var(--ok);border-color:var(--ok)}.tag.n{color:var(--ac);border-color:var(--ac)}
a.go{display:inline-block;margin-top:10px;background:var(--ac);color:#fff;text-decoration:none;border-radius:10px;padding:8px 14px;font-weight:600}
details{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:10px 14px;margin:12px 0}
summary{font-weight:650;cursor:pointer}label{display:block;margin:10px 0 4px;color:var(--mut);font-size:13px}
#msg{margin-top:8px;font-size:14px}
</style></head><body>
<header><h1>Vacantes remotas</h1>
<div class="sub" id="sub"></div>
<div class="row" id="chips"></div>
<div class="row"><input type="search" id="q" placeholder="Buscar empresa o título">
<select id="src"><option value="">Todas las fuentes</option></select>
<select id="min"><option value="0">Todo %</option><option value="15">15%+</option><option value="25">25%+</option><option value="35">35%+</option></select></div>
</header>
<main>
<details id="tp"><summary>Probar notificaciones</summary>
<label>Tema de ntfy (el mismo de la app)</label><input id="topic" placeholder="jobwatch-..." autocomplete="off" style="width:100%">
<label>Correo para la prueba</label><input id="mail" type="email" placeholder="tucorreo@gmail.com" style="width:100%">
<div class="row"><button id="tphone">Probar celular</button><button id="tmail">Probar correo</button></div>
<div id="msg" class="sub"></div>
<div class="sub" style="margin-top:8px">El tema y el correo se guardan solo en este teléfono. La prueba completa del sistema se hace en GitHub, Actions, Run workflow, con test_notify en 1.</div>
</details>
<div id="list"></div>
</main>
<script>
const DATA=__DATA__;
const $=s=>document.querySelector(s);
let tier="A";
const names={A:"Remotas",B:"2do nivel o global",C:"Otras",ALL:"Todas"};
function chips(){ $("#chips").innerHTML=Object.keys(names).map(k=>`<button class="${tier===k?'on':''}" data-k="${k}">${names[k]} (${count(k)})</button>`).join("");
 document.querySelectorAll("#chips button").forEach(b=>b.onclick=()=>{tier=b.dataset.k;render()});}
function count(k){return DATA.jobs.filter(j=>k==="ALL"||j.tier===k).length}
function cls(p){return p>=30?"hi":p>=18?"mid":"lo"}
function esc(s){return String(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function render(){
 chips();
 const q=$("#q").value.toLowerCase(),src=$("#src").value,min=+$("#min").value;
 const rows=DATA.jobs.filter(j=>(tier==="ALL"||j.tier===tier)&&(!src||j.company===src||j.source===src)&&j.pct>=min&&(!q||(j.company+" "+j.title+" "+j.loc).toLowerCase().includes(q)))
  .sort((a,b)=>(b.live-a.live)||b.pct-a.pct||(b.first_seen>a.first_seen?1:-1));
 $("#list").innerHTML=rows.map(j=>`<div class="card"><div class="top"><div><div class="t">${esc(j.title)}</div><div class="co">${esc(j.company)} · ${esc(j.loc)||"sin ubicación"}</div></div><div class="pct ${cls(j.pct)}">${j.pct}%</div></div>
 ${j.summary?`<div class="sm">${esc(j.summary)}</div>`:""}
 <div class="tags">${j.remote?'<span class="tag r">Remota</span>':''}${j.tier==="B"?'<span class="tag n">2do nivel o global</span>':''}${j.live?'':'<span class="tag">No vista en la última corrida</span>'}<span class="tag">Vista ${esc((j.first_seen||"").slice(0,10))}</span>${(j.points||[]).slice(0,4).map(p=>`<span class="tag">${esc(p)}</span>`).join("")}</div>
 <a class="go" href="${esc(j.url)}" target="_blank" rel="noopener">Abrir vacante</a></div>`).join("")||'<div class="sub">Sin resultados con este filtro.</div>';
}
$("#sub").textContent=`Actualizado ${DATA.updated.slice(0,16).replace("T"," ")} UTC · ${DATA.jobs.length} en el historial. El porcentaje es una estimación por reglas.`;
const srcs=[...new Set(DATA.jobs.map(j=>j.source||j.company))].sort();
$("#src").innerHTML+=srcs.map(s=>`<option>${esc(s)}</option>`).join("");
["q","src","min"].forEach(i=>$("#"+i).oninput=render);
try{$("#topic").value=localStorage.getItem("jw_topic")||"";$("#mail").value=localStorage.getItem("jw_mail")||""}catch(e){}
async function send(extra){
 const t=$("#topic").value.trim(); if(!t){$("#msg").textContent="Escribe el tema primero.";return}
 try{localStorage.setItem("jw_topic",t);localStorage.setItem("jw_mail",$("#mail").value)}catch(e){}
 const h=Object.assign({"Title":"Prueba de vacantes","Priority":"high","Tags":"white_check_mark"},extra);
 const r=await fetch("https://ntfy.sh/"+encodeURIComponent(t),{method:"POST",headers:h,body:"Si ves esto, la notificación funciona."});
 $("#msg").textContent=r.ok?"Enviada. Revisa tu celular o tu correo.":"Falló ("+r.status+").";
}
$("#tphone").onclick=()=>send({}).catch(e=>$("#msg").textContent="Error de red");
$("#tmail").onclick=()=>{const m=$("#mail").value.trim(); if(!m){$("#msg").textContent="Escribe el correo primero.";return} send({"Email":m}).catch(e=>$("#msg").textContent="Error de red")};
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
                    "summary": j.get("summary", ""), "points": j.get("points", []), "first_seen": j.get("first_seen", ""),
                    "source": j.get("source", j.get("company", "")), "live": j.get("last_seen", "") == latest})
    data = {"updated": latest or "", "jobs": out}
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    html = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(html)
    return len(out)


if __name__ == "__main__":
    print("dashboard rows:", build())
