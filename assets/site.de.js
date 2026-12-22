// Gedeelde scripts voor alle previewpagina's. Gegenereerd door build.py.
const VACT={"3d-laser-scanning-engineer-2": "3D Laser Scanning Engineer", "integrity-engineer-ndt-inspecteur-2": "Integrity Engineer / NDT Inspecteur", "senior-inspector-2": "(Senior) Inspector", "senior-integrity-engineer": "(Senior) Integrity Engineer", "project-engineer": "Project Engineer", "production-coordinator-assembly-2": "Production Coördinator Assembly", "transport-engineer-2": "Transport Engineer", "administrator-bedrijfsbureau": "Administrator Bedrijfsbureau", "project-leader-production": "Project Leader Production", "production-leader-subcontracting": "Production Leader Subcontracting", "engineer": "Engineer", "planner": "Planner", "assembler": "Assembler", "turn-around-team-2": "Turn Around Team", "qa-lead-auditor": "QA Lead Auditor", "qc-manager": "QC Manager", "qc-offshore": "QC Offshore", "coating-inspector": "Coating Inspector", "senior-welding-fabrication-qc-inspector": "Senior Welding & Fabrication QC Inspector", "qc-engineer": "QC Engineer", "qc-inspecteur-2": "QC Inspecteur", "las-inspecteur-2": "Las inspecteur", "mechanisch-inspecteur": "Mechanisch inspecteur", "plant-inspecteur": "Plant Inspecteur", "ndo-documentatie": "NDO Documentatie", "quality-manager-csa-2": "Quality Manager (CSA)", "supervisor-aanbouw-2": "Supervisor aanbouw", "mechanical-hydraulic-inspectors": "Mechanical/ Hydraulic Inspectors", "construction-manager": "Construction Manager", "voorman-ndo-2": "Voorman / NDO"};

(()=>{const track=document.getElementById("track");if(!track)return;
 const A={"bilfinger":3.81,"smulders":5.28,"damen":4.69,"deme":3.72,"ihc":1.68,"intero":3.54,"J-de-jonge":1.33,"kiwa":2.84,"hollandia":3.51,"one-dyas":1.45,"elia":2.67,"feadship":3.35,"mercon":1.45,"verwater":8.59,"sew":3.15,"spie":2.31,"strukton":4.28,"van-oord":1.48,"im-offshore":2.28,"robust-structures":4.02,"oceanco":6.49,"mercury":3.24};
 const own=new URL("logos/",document.querySelector('script[src*="assets/site"]').src);
 // gelijk visueel oppervlak per logo (bijgesneden bestanden): h = sqrt(opp/ar), begrensd
 const h=Object.entries(A).map(([s,a])=>{const hh=Math.min(58,Math.max(22,Math.sqrt(4200/a)));return `<img src="${own}${s}.webp" alt="${s}" style="height:${hh.toFixed(0)}px;width:${(hh*a).toFixed(0)}px">`}).join("");
 track.innerHTML=h+h.replace(/<img/g,'<img aria-hidden="true"');})();

(()=>{const nav=document.getElementById("nav"),top=document.querySelector(".hero h1,.phero h1");if(!nav||!top)return;
 new IntersectionObserver(([e])=>nav.classList.toggle("solid",!e.isIntersecting),{rootMargin:"-80px 0px 0px 0px"}).observe(top);})();
 (()=>{const n=document.getElementById("nav"),m=document.getElementById("mmenu");if(!n)return;let y=scrollY,t=0;
  addEventListener("scroll",()=>{if(t)return;t=requestAnimationFrame(()=>{t=0;const d=scrollY-y;if(Math.abs(d)<6)return;
   n.classList.toggle("up",d>0&&scrollY>140&&!(m&&!m.hidden));y=scrollY;});},{passive:true});
  n.addEventListener("focusin",()=>n.classList.remove("up"));})();

// Intro: logo + dunne lijnen die knooppunten verbinden en snel door beeld schieten; daarna schuift het scherm omhoog weg. Eén keer per sessie, klik = overslaan.
(()=>{
  const intro=document.getElementById("intro");
  const reveal=()=>requestAnimationFrame(()=>document.body.classList.add("go"));
  if(!intro){reveal();return}
  if(matchMedia("(prefers-reduced-motion: reduce)").matches||sessionStorage.q4sIntro){intro.remove();reveal();return}
  sessionStorage.q4sIntro=1;
  const net=intro.querySelector(".net"),NS="http://www.w3.org/2000/svg";
  // knooppunten rondom het logo; elk punt verbindt met de volgende en soms met een verder punt
  const pts=[[4,18],[22,8],[38,30],[58,6],[80,22],[97,10],[88,48],[96,84],[72,70],[52,94],[30,76],[8,90],[14,52],[44,62],[66,40]];
  const segs=[];pts.forEach((p,k)=>{segs.push([p,pts[(k+1)%pts.length]]);if(k%3==0)segs.push([p,pts[(k+5)%pts.length]])});
  const W=innerWidth/100,H=innerHeight/100;net.setAttribute("viewBox",`0 0 ${innerWidth} ${innerHeight}`);
  segs.forEach(([[a,b],[c,e]],k)=>{const l=document.createElementNS(NS,"line"),x1=a*W,y1=b*H,x2=c*W,y2=e*H;
    Object.entries({x1,y1,x2,y2}).forEach(([n,v])=>l.setAttribute(n,v.toFixed(1)));l.style.setProperty("--L",Math.hypot(x2-x1,y2-y1).toFixed(1)+"px");
    if(k%4==1)l.setAttribute("class","o");
    l.style.setProperty("--d",(k*.02).toFixed(2)+"s");l.style.setProperty("--t",(0.4+(k%3)*.08).toFixed(2)+"s");net.append(l)});
  let done=false;
  const end=()=>{if(done)return;done=true;intro.classList.add("out");reveal();setTimeout(()=>intro.remove(),650)};
  setTimeout(end,900);
  intro.addEventListener("click",end);
})();


// Sectorshowcase: loopt elke 6s door. Hover = na 140ms die sector (geen flikkeren bij langs-scrollen), autoplay pauzeert zolang de muis erin staat
(()=>{const root=document.getElementById("sx");if(!root)return;
 const li=[...root.querySelectorAll("li")],bg=[...root.querySelectorAll(".sxbg img")],inf=[...root.querySelectorAll(".sxi")];
 let cur=0,t=0;
 const set=k=>{if(k===cur)return;cur=k;[li,bg,inf].forEach(l=>l.forEach((e,j)=>e.classList.toggle("on",j===k)))};
 li.forEach((e,k)=>{e.addEventListener("mouseenter",()=>{clearTimeout(t);t=setTimeout(()=>set(k),140)});
   e.addEventListener("mouseleave",()=>clearTimeout(t));
   e.addEventListener("click",()=>{clearTimeout(t);set(k)});
   e.querySelector("em").addEventListener("animationend",()=>set((k+1)%li.length))});})();

// Vacaturelijst: foto zweeft mee met de muis (alleen met muis)
(()=>{const fl=document.getElementById("vfloat");if(!fl||!matchMedia("(hover:hover)").matches)return;
 const rows=[...document.querySelectorAll(".vr")].filter(r=>r.querySelector("img"));
 if(!rows.length)return;
 rows.forEach(r=>{const i=r.querySelector("img").cloneNode();i.sizes="300px";i.loading="eager";fl.append(i)});
 const imgs=[...fl.children];let x=0,y=0,cx=0,cy=0,raf=0;
 const loop=()=>{cx+=(x-cx)*.15;cy+=(y-cy)*.15;fl.style.left=cx+"px";fl.style.top=cy+"px";raf=requestAnimationFrame(loop)};
 rows.forEach((r,k)=>{r.addEventListener("mouseenter",e=>{if(!fl.classList.contains("on")){cx=e.clientX;cy=e.clientY}
   fl.classList.add("on");imgs.forEach((im,j)=>im.classList.toggle("on",j===k));if(!raf)loop()});
   r.addEventListener("mouseleave",()=>{fl.classList.remove("on")})});
 addEventListener("pointermove",e=>{x=e.clientX;y=e.clientY},{passive:true});})();

// Fotoband opent zodra hij in beeld komt
(()=>{const bands=document.querySelectorAll(".band,.kv,.road");if(!bands.length)return;
 const io=new IntersectionObserver((es,o)=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");o.unobserve(e.target)}}),{threshold:.25});
 bands.forEach(b=>io.observe(b));})();

// Cijfers tellen op zodra ze in beeld komen; eindwaarde staat al in de HTML (crawlers, geen JS)
(()=>{const els=[...document.querySelectorAll("[data-n]")];
 if(!els.length||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
 const run=el=>{const n=+el.dataset.n,suf=el.textContent.replace(/[\d.]/g,""),t0=performance.now(),d=1800;
   (function f(t){const p=Math.min((t-t0)/d,1),e=1-Math.pow(1-p,3);el.textContent=Math.round(n*e)+suf;if(p<1)requestAnimationFrame(f)})(t0)};
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){io.unobserve(e.target);run(e.target)}}),{threshold:.6});
 els.forEach(el=>{el.textContent="0"+el.textContent.replace(/[\d.]/g,"");io.observe(el)});})();
// Story-sliders (mobiel): segmentbalk, loopt zelf door, vasthouden = pauze, swipen mag altijd
(()=>{const mq=matchMedia("(max-width:760px)"),still=matchMedia("(prefers-reduced-motion: reduce)").matches;
 // homepage: altijd 4 vacatures, elke 2 dagen een andere set (zelfde set voor iedereen)
 document.querySelectorAll("[data-rotate]").forEach(l=>{const r=[...l.children],n=r.length;if(n<=4)return;
  const start=(Math.floor(Date.now()/1728e5)*4)%n;r.forEach((a,i)=>a.hidden=((i-start+n)%n)>=4);
  r.slice(start).concat(r.slice(0,start)).forEach(a=>l.appendChild(a));});
 document.querySelectorAll("[data-story]").forEach(tr=>{
  const sl=[...tr.children].filter(e=>!e.hidden),segs=document.createElement("div");segs.className="segs";
  if(!sl.length)return;
  const sw=tr.dataset.story==="swipe";
  segs.innerHTML=sl.map(()=>"<i></i>").join("");if(sw){segs.classList.add("dots");tr.after(segs)}else tr.before(segs);
  const box=tr.parentElement,bars=[...segs.children];if(tr.dataset.t)segs.style.setProperty("--t",tr.dataset.t);
  let cur=-1;
  const set=k=>{if(k===cur)return;cur=k;bars.forEach((b,j)=>{b.className=j<k?"done":""});
    void bars[k].offsetWidth;if(!still||sw)bars[k].className="on";sl.forEach((s,j)=>s.classList.toggle("act",j===k))};
  const go=k=>{k=(k+sl.length)%sl.length;tr.scrollTo({left:sl[k].offsetLeft-tr.offsetLeft-parseFloat(getComputedStyle(tr).paddingLeft||0),behavior:"smooth"});set(k)};
  bars.forEach((b,k)=>b.addEventListener("animationend",()=>{if(k===cur&&mq.matches&&!sw)go(k+1)}));
  if(sw)bars.forEach((b,k)=>b.addEventListener("click",()=>go(k)));
  const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)set(sl.indexOf(e.target))}),{root:tr,threshold:.6});
  const on=()=>{tr.classList.toggle("st",mq.matches);if(mq.matches){sl.forEach(s=>io.observe(s));if(cur<0)set(0)}else io.disconnect()};
  mq.addEventListener("change",on);on();
  tr.addEventListener("touchstart",()=>box.classList.add("hold"),{passive:true});
  tr.addEventListener("touchend",()=>box.classList.remove("hold"));
  new IntersectionObserver(([e])=>box.classList.toggle("hold",!e.isIntersecting)).observe(tr);
  tr.querySelectorAll(".tap").forEach(t=>t.addEventListener("click",()=>go(cur+(t.classList.contains("r")?1:-1))));
 });})();

// Turnstile (300 KB) pas laden als een formulier in de buurt komt of focus krijgt.
// Het formulier wordt gevolgd, niet de widget: die kan in een verborgen wizardstap staan.
(()=>{const fs=[...document.querySelectorAll(".cf-turnstile")].map(e=>e.closest("form")||e);if(!fs.length)return;let on=0;
 const go=()=>{if(on++)return;const s=document.createElement("script");s.src="https://challenges.cloudflare.com/turnstile/v0/api.js";s.async=true;document.head.append(s)};
 const io=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){io.disconnect();go()}},{rootMargin:"1000px"});
 fs.forEach(f=>{io.observe(f);f.addEventListener("focusin",go,{once:true})});})();

addEventListener("load",()=>{const v=document.getElementById("hv");if(!v)return;v.src=new URL("../media/hero.mp4",document.querySelector('script[src*="assets/site"]').src);v.play().catch(()=>{})});

(()=>{const d=document.querySelector("details.lang");if(!d)return;
 d.querySelectorAll("a[hreflang]").forEach(a=>a.addEventListener("click",()=>{try{localStorage.q4sLang=a.hreflang}catch(e){}}));
 document.addEventListener("click",e=>{if(!d.contains(e.target))d.open=false});
 document.addEventListener("keydown",e=>{if(e.key==="Escape")d.open=false});})();
(()=>{const b=document.querySelector(".burger"),m=document.getElementById("mmenu");if(!b||!m)return;
 b.addEventListener("click",()=>{const o=m.hidden;m.hidden=!o;b.setAttribute("aria-expanded",o)});
 m.addEventListener("click",e=>{if(e.target.closest("a")){m.hidden=true;b.setAttribute("aria-expanded","false")}});})();

// Vacaturefilter: zoekveld + disciplinerij werken op de typografische rijen
(()=>{const root=document.getElementById("vfilter");if(!root)return;
 const q=root.querySelector("input"),chips=[...root.querySelectorAll(".chip")],
  rows=[...document.querySelectorAll("#vlist .vr,#vlist .vc")],cnt=document.getElementById("vcount"),
  empty=document.getElementById("vempty");
 let disc="";
 const apply=()=>{const t=q.value.trim().toLowerCase();let n=0;
  rows.forEach(r=>{const ok=(!disc||r.dataset.d===disc)&&(!t||r.dataset.q.includes(t));
   r.hidden=!ok;if(ok)n++});
  cnt.textContent=n;empty.hidden=n>0};
 q.addEventListener("input",apply);
 chips.forEach(c=>c.addEventListener("click",()=>{disc=c.dataset.d||"";
  chips.forEach(x=>x.classList.toggle("on",x===c));apply()}));
 apply();})();

// Tabs kandidaat / opdrachtgever (#opdrachtgever opent de tweede tab)
(()=>{const t=document.getElementById("tabs");if(!t)return;
 const btns=[...t.querySelectorAll("button")],panes=[...document.querySelectorAll("[data-pane]")];
 const go=k=>{btns.forEach((b,j)=>b.setAttribute("aria-selected",j===k));
  panes.forEach((p,j)=>{p.hidden=j!==k})};
 btns.forEach((b,k)=>b.addEventListener("click",()=>{go(k);
  history.replaceState(null,"",k?"#opdrachtgever":location.pathname+location.search)}));
 if(location.hash==="#opdrachtgever"){go(1);const p=document.getElementById("opdrachtgever");
  requestAnimationFrame(()=>{p.scrollIntoView({block:"start"});const i=p.querySelector("input");if(i)i.focus({preventScroll:true})})}else go(0);})();

// ?vacature=<slug> vult de functietitel voor
(()=>{const w=document.getElementById("prefill");if(!w)return;
 const slug=new URLSearchParams(location.search).get("vacature"),title=slug&&VACT[slug];
 if(!title)return;
 w.hidden=false;w.querySelector("b").textContent=title;
 const f=document.getElementById("f-vacature");if(f)f.value=title;})();

// CV-wizard: stap voor stap, valideert per stap, samenvatting, bevestiging
(()=>{const f=document.getElementById("wz");if(!f)return;
 const st=[...f.querySelectorAll("[data-step]")],pr=[...f.querySelectorAll(".wz-prog li")],bar=f.querySelector(".wz-bar i"),
  prev=f.querySelector("[data-prev]"),next=f.querySelector("[data-next]");let k=0;
 const show=(i,init)=>{k=i;st.forEach((s,j)=>s.hidden=j!==i);pr.forEach((p,j)=>p.className=j<i?"done":j===i?"on":"");
  bar.style.width=((i+1)/st.length*100)+"%";prev.hidden=i===0;next.hidden=i===st.length-1;
  if(i===st.length-1)sum();if(!init)f.scrollIntoView({block:"start",behavior:"smooth"});};
 const ok=()=>{for(const el of st[k].querySelectorAll("input,select,textarea")){
   if(el.tagName==="SELECT"&&el.required&&el.selectedIndex===0){el.setCustomValidity("Bitte treffen Sie eine Auswahl");}else el.setCustomValidity("");
   if(!el.checkValidity()){el.reportValidity();return false}}return true};
 next.addEventListener("click",()=>{if(ok())show(k+1)});prev.addEventListener("click",()=>show(k-1));
 const val=n=>[...f.querySelectorAll(`[name="${n}"]`)].filter(x=>x.type!=="checkbox"||x.checked).map(x=>x.type==="checkbox"?x.value:x.value).filter(Boolean).join(", ");
 const sum=()=>{const r=[["Name",val("voornaam")+" "+val("achternaam")],["Contact",val("email")+" · "+val("telefoon")],["Verfügbar",val("beschikbaarheid")],["Arbeitsform",val("werkvorm")],["Einsatzgebiet",val("werkgebied")]];
  f.querySelector("#wz-sum").innerHTML=r.filter(x=>x[1].trim()&&!/^Kies/.test(x[1])).map(([a,b])=>`<b>${a}</b>${b.replace(/</g,"&lt;")}`).join("<br>")};
 f.querySelectorAll("select").forEach(s=>s.required=true);
 f.addEventListener("submit",e=>{e.preventDefault();if(!ok())return;
  const ts=f.querySelector(".cf-turnstile");if(ts&&!(window.turnstile&&turnstile.getResponse(ts)))return;
  const b=f.querySelector("button[type=submit]");b.disabled=true;
  q4sSend(f).then(ok=>{b.disabled=false;if(!ok)return;
  f.querySelector("[data-name]").textContent=val("voornaam")?", "+val("voornaam"):"";
  f.classList.add("sent");f.querySelector(".wz-done").hidden=false;f.scrollIntoView({block:"start",behavior:"smooth"})})});
 show(0,1);})();

// Bestand kiezen: nette dropzone (klik of sleep), toont gekozen bestand
document.querySelectorAll(".drop").forEach(d=>{const fi=d.querySelector("input"),fn=d.querySelector(".drop-f");
 const shown=()=>{const x=fi.files[0];fn.textContent=x?"✓ "+x.name:"";d.classList.toggle("has",!!x)};
 fi.addEventListener("change",shown);["dragenter","dragover"].forEach(t=>d.addEventListener(t,e=>{e.preventDefault();d.classList.add("over")}));
 ["dragleave","drop"].forEach(t=>d.addEventListener(t,()=>d.classList.remove("over")));
 d.addEventListener("drop",e=>{e.preventDefault();if(e.dataTransfer.files.length){fi.files=e.dataTransfer.files;shown()}})});

// Vacature-inhoud: actieve sectie in de inhoudsopgave
(()=>{const ls=[...document.querySelectorAll(".vd-g .lg-toc a[href^='#']")];if(!ls.length)return;
 const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)ls.forEach(a=>a.classList.toggle("on",a.hash==="#"+e.target.id))}),{rootMargin:"-30% 0px -60% 0px"});
 ls.forEach(a=>{const t=document.querySelector(a.hash);if(t)io.observe(t)})})();

// Google Maps pas laden na klik (cookies van Google), keuze onthouden
document.querySelectorAll("[data-map]").forEach(m=>{const go=()=>{m.innerHTML=`<iframe src="${m.dataset.map}" title="Kaart: Q4S, Driemanssteeweg 412, Rotterdam" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>`;try{localStorage.q4sMap=1}catch(e){}};
 if(localStorage.q4sMap)go();else m.querySelector("button").addEventListener("click",e=>{if(!e.target.closest("a"))go()})});

// Formulieren -> API-routes van q4s.nl (zelfde domein). Veldnamen omzetten.
const Q4S_MAP={"submit-cv":{voornaam:"firstName",achternaam:"lastName",telefoon:"phone",woonplaats:"location",beschikbaarheid:"availability",bericht:"message",vacature:"vacancySlug"},
 "submit-assignment":{"og-voornaam":"firstName","og-achternaam":"lastName","og-bedrijf":"company","og-email":"email","og-telefoon":"phone","og-sector":"sector","og-aanvraag":"request","og-bestand":"file"},
 contact:{naam:"name",onderwerp:"subject",bericht:"message"},newsletter:{nieuwsbrief:"newsletter"}};
async function q4sSend(f){const api=f.dataset.api,map=Q4S_MAP[api]||{},n=f.querySelector(".note");
 const ts=f.querySelector(".cf-turnstile"),tok=ts&&window.turnstile?turnstile.getResponse(ts):"";
 const fd=new FormData();for(const [k,v] of new FormData(f)){if(v instanceof File&&!v.size)continue;fd.append(map[k]||k,v)}
 fd.set("turnstileToken",tok||"");
 if(api==="submit-cv"){fd.set("discipline","Niet opgegeven");const li=fd.get("linkedin");if(li)fd.set("message",(fd.get("message")||"")+"\n\nLinkedIn: "+li)}
 if(api==="contact"){const x=[["Telefoon",fd.get("telefoon")],["Bedrijf",fd.get("bedrijf")]].filter(r=>r[1]).map(r=>r.join(": ")).join("\n");if(x)fd.set("message",fd.get("message")+"\n\n"+x)}
 const json=api==="contact"||api==="newsletter";let ok=false;
 try{const o=Object.fromEntries(fd);if(api==="newsletter"){o.alerts=!!f.querySelector("[name=alerts]:checked");o.newsletter=!!f.querySelector("[name=nieuwsbrief]:checked")}
  const r=await fetch("/api/"+api+"/",{method:"POST",body:json?JSON.stringify(o):fd,headers:json?{"Content-Type":"application/json"}:{}});ok=r.ok}catch(e){}
 if(ts&&window.turnstile)try{turnstile.reset(ts)}catch(e){}
 if(n){n.hidden=!(f.dataset.ok||!ok);n.classList.toggle("err",!ok);n.textContent=ok?(f.dataset.ok||""):"Senden fehlgeschlagen. Bitte versuchen Sie es erneut oder schreiben Sie an info@q4s.nl.";if(!n.hidden)n.scrollIntoView({block:"center",behavior:"smooth"})}
 return ok}
document.querySelectorAll("form[data-api]:not(#wz)").forEach(f=>{
 f.addEventListener("submit",async e=>{e.preventDefault();const n=f.querySelector(".note");
  if(f.classList.contains("ft-form")&&!f.querySelector("[name=alerts]:checked,[name=nieuwsbrief]:checked")){n.hidden=false;n.classList.add("err");n.textContent="Wähle Job-Alerts oder den Newsletter.";return}
  const ts=f.querySelector(".cf-turnstile"),v=f.querySelector(".verify");
  if(ts&&!(window.turnstile&&turnstile.getResponse(ts))){if(v)v.hidden=false;return}
  if(v)v.hidden=true;const b=f.querySelector("button[type=submit]");b.disabled=true;
  if(await q4sSend(f))f.reset();b.disabled=false});
});
