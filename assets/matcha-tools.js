(()=>{"use strict";
const root=document.querySelector("[data-mm-tool]");if(!root)return;
const es=document.documentElement.lang==="es",lang=es?"es":"pt-BR",q=id=>document.getElementById(id);
const fmt=(v,d=2)=>new Intl.NumberFormat(lang,{maximumFractionDigits:d,minimumFractionDigits:d}).format(v);
const get=id=>{const el=q(id),v=el.valueAsNumber;if(!Number.isFinite(v)||!el.checkValidity())throw Error(es?"Revisa los valores y sus límites.":"Confira os valores e seus limites.");return v;};
const cash=(v,cur)=>new Intl.NumberFormat(lang,{style:"currency",currency:cur}).format(v);
const output=q("tool-result"),type=root.dataset.mmTool;
if(type==="map"){
 const buttons=[...root.querySelectorAll("[data-region]")],cities=[...root.querySelectorAll("[data-city]")],markers=[...root.querySelectorAll("[data-marker]")];
 function filter(region){
  for(const city of cities)city.hidden=region!=="all"&&city.dataset.cityRegion!==region;
  for(const marker of markers)marker.hidden=region!=="all"&&marker.dataset.markerRegion!==region;
  for(const btn of buttons)btn.setAttribute("aria-pressed",String(btn.dataset.region===region));
  const mapLabel={es:"Destinos visibles: ","pt-br":"Destinos visíveis: ",fr:"Destinations visibles : ",it:"Destinazioni visibili: "};
  output.textContent=(mapLabel[document.documentElement.lang.toLowerCase()]||mapLabel.es)+cities.filter(c=>!c.hidden).length;
 }
 for(const btn of buttons)btn.addEventListener("click",()=>filter(btn.dataset.region));
 for(const m of markers)m.addEventListener("click",()=>{const city=q(m.dataset.marker);if(city&&!city.hidden){city.scrollIntoView({block:"nearest"});city.querySelector("a").focus();}});
 filter("all");return;
}
const form=root.querySelector("form");
function calculate(){
 try{
  let str="";
  if(type==="savings"){
   const cur=q("currency").value,n=get("servings")*get("days"),coffee=get("coffee"),matcha=get("matcha");
   const old=n*coffee,now=n*matcha,saved=old-now;
   str=(es?"Café al mes: ":"Café por mês: ")+cash(old,cur)+" · "+(es?"Matcha al mes: ":"Matcha por mês: ")+cash(now,cur)+" · "+(saved>=0?(es?"Ahorro: ":"Economia: "):(es?"Coste adicional: ":"Custo adicional: "))+cash(Math.abs(saved),cur);
  }else if(type==="price"){
   const cur=q("currency").value,rows=[];
   for(let i=1;i<=3;i++){const name=q("name"+i).value.trim()||(es?"Opción ":"Opção ")+i;const converted=get("p"+i)*get("rate"+i);rows.push({name,per:converted/get("g"+i)*100});}
   rows.sort((a,b)=>a.per-b.per);
   str=rows.map(x=>x.name+": "+cash(x.per,cur)+" / 100 g").join(" · ");
  }else if(type==="ratio"){
   const g=get("grams"),w=get("water"),serv=get("servings");
   const ratioFmt=(v,d)=>new Intl.NumberFormat(lang,{minimumFractionDigits:d,maximumFractionDigits:v>0&&v<1?Math.max(d,Math.ceil(-Math.log10(v))+1):d}).format(v);
   str=(es?"Proporción: ":"Proporção: ")+"1 g : "+ratioFmt(w/g,1)+" ml · "+(es?"Para ":"Para ")+fmt(serv,0)+(es?" porciones: ":" porções: ")+ratioFmt(g*serv,1)+" g + "+ratioFmt(w*serv,1)+" ml · "+ratioFmt(g/w*100,2)+" g / 100 ml";
  }else if(type==="budget"){
   const cur=q("currency").value,d=get("days"),daily=get("lodging")+get("food")+get("transport")+get("tea"),once=get("fixed"),reserve=get("buffer");
   const base=d*daily+once,total=base*(1+reserve/100);
   str=(es?"Gasto diario: ":"Gasto diário: ")+cash(daily,cur)+" · "+(es?"Subtotal: ":"Subtotal: ")+cash(base,cur)+" · "+(es?"Reserva: ":"Reserva: ")+cash(total-base,cur)+" · "+(es?"Total estimado: ":"Total estimado: ")+cash(total,cur);
  }
  output.textContent=str;
 }catch(e){output.textContent=e.message;}
}
form.addEventListener("submit",e=>{e.preventDefault();calculate()});form.addEventListener("input",calculate);form.addEventListener("change",calculate);calculate();
})();
