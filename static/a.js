const $=i=>document.getElementById(i);
const post=(u,b)=>fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(r=>r.json());
async function tracker(){const t=await (await fetch("/api/tracker")).json();$("tr").replaceChildren(...t.map(x=>{const p=document.createElement("p");
p.textContent=`${x.concept}: ${x.bugs} bugs, ${x.hints} hints`;if(x.weak)p.className="weak";return p}))}
$("go").onclick=async()=>{const r=await post("/api/analyse",{code:$("code").value,lang:$("lang").value});$("out").replaceChildren();
if(r.error){$("out").textContent=r.error;return}
if(!r.bugs.length){$("out").textContent="No known bug patterns found. Nice!"}
r.bugs.forEach(b=>{const d=document.createElement("div");d.className="b";const t=document.createElement("p");
t.textContent=`[${b.concept}] Hint ${b.level}: ${b.text}`;const k=document.createElement("button");k.textContent="Unlock next hint";
k.onclick=async()=>{const h=await post("/api/hint",{id:r.id,i:b.i});t.textContent+=`\nHint ${h.level}: ${h.text}`;t.style.whiteSpace="pre-line";
if(h.level==4)k.remove();tracker()};d.append(t,k);$("out").append(d)});tracker()};tracker();
