"use strict";
const el = id => document.getElementById(id);
const data = JSON.parse(el("data").textContent);
const fmt = digits => new Intl.NumberFormat("es-CO",{maximumFractionDigits:digits});
const integer=fmt(0), small=fmt(2), precise=fmt(12);
const money = x => "$ " + integer.format(Math.round(Math.abs(x)));
const sign = x => x>0?"+":x<0?"−":"";
const signed = x => (Math.abs(x)>=0.5?sign(x):"") + money(x);
const pct = fraction => small.format(100*fraction) + " %";
const tone = v => Math.abs(v)<0.5?"":v>0?"pos":"neg";
const presets = {fall:[-10,-15,-10],usd:[0,0,10],mixed:[5,-8,4]};
const keys = ["CO","US","fx"];
const labels = ["Acciones de Colombia","Acciones de EE. UU.","Dólar (USD/COP)"];
const colors = {CO:"var(--co)",US:"var(--us)",cash:"var(--cash)",fund:"var(--fund)"};
function add(parent, tag, value, css) {
  const node=document.createElement(tag);
  if(value!==undefined) node.textContent=value;
  if(css) node.className=css;
  parent.append(node);
  return node;
}
el("mode").textContent=({demo:"Demo · Datos ficticios",fixture:"Prueba · Datos ficticios",csv:"CSV · Datos privados",mcp:"MCP · Datos privados"})[data.source];
el("date").textContent="Corte  "+data.as_of.slice(0,10)+" · "+data.as_of.slice(11,16)+" (UTC"+data.as_of.slice(-6)+")";
keys.forEach((key,i)=>{
  const div=add(el("sliders"),"div",undefined,"slider");
  const row=add(div,"div",undefined,"row");
  const label=add(row,"label",labels[i]);label.htmlFor=key;
  const out=add(row,"output");out.id=key+"Value";out.setAttribute("for",key);
  const input=add(div,"input");
  Object.assign(input,{type:"range",min:"-50",max:"50",step:"1",id:key,value:"0"});
  input.addEventListener("input",update);
});
const initial=compute(data,{CO:0,US:0,fx:0});
el("total").textContent=money(initial.base);
el("meta").textContent=initial.rows.length+" posiciones  ·  1 USD = "+precise.format(data.usd_cop)+" COP";
el("usd").textContent=pct(initial.usd);
el("top").textContent=pct(initial.top3);
el("cash").textContent=money(initial.buckets.find(b=>b.key==="cash").value);
for (const b of initial.buckets) {
  if(b.value>0) {
    const bar=add(el("band"),"i");bar.style.flexGrow=b.value/initial.base;bar.style.background=colors[b.key];
  }
  const row=add(el("buckets"),"div");
  add(row,"i").style.background=colors[b.key];
  add(row,"span",b.label);add(row,"b",pct(b.value/initial.base));
}
function update() {
  const shocks={};
  keys.forEach(k=>{
    shocks[k]=Number(el(k).value);
    el(k+"Value").textContent=sign(shocks[k])+Math.abs(shocks[k])+" %";
  });
  document.querySelectorAll("[data-preset]").forEach(button=>{
    button.setAttribute("aria-pressed",String(keys.every((k,i)=>shocks[k]===presets[button.dataset.preset][i])));
  });
  const result=compute(data,shocks);
  const delta=result.after-result.base;
  el("after").textContent=money(result.after);
  el("change").textContent=signed(delta)+"  ("+pct(delta/result.base)+")";
  el("change").className=tone(delta);
  el("effects").replaceChildren();
  keys.forEach((k,i)=>{
    const card=add(el("effects"),"div",labels[i],"effect");
    add(card,"b",signed(result.effects[k]),tone(result.effects[k]));
  });
  const filter=el("filter").value;
  const rows=result.rows.filter(p=>["all",p.kind,p.currency].includes(filter));
  el("n").textContent=rows.length+" / "+result.rows.length;
  const tbody=el("rows");tbody.replaceChildren();
  if (!rows.length) add(add(tbody,"tr"),"td","Sin posiciones en esta vista.").colSpan=7;
  for(const p of rows){
    const row=add(tbody,"tr");
    const name=add(row,"td",p.symbol);
    add(name,"small",p.name+" · "+p.market);
    add(row,"td",precise.format(p.units));
    add(row,"td",p.currency+" "+precise.format(p.price));
    add(row,"td",pct(p.base/result.base));
    add(row,"td",money(p.base));
    add(row,"td",money(p.after));
    add(row,"td",signed(p.change),tone(p.change));
  }
}
function apply(values) { keys.forEach((k,i)=>{el(k).value=String(values[i]);});update(); }
el("filter").addEventListener("change",update);
el("reset").addEventListener("click",()=>apply([0,0,0]));
el("print").addEventListener("click",()=>window.print());
document.querySelectorAll("[data-preset]").forEach(b=>b.addEventListener("click",()=>apply(presets[b.dataset.preset])));
update();
