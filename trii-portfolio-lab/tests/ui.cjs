"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const {compute} = require("../trii_lab/ui/engine.js");
const html = readFileSync("DEMO.html","utf8");
const data = JSON.parse(html.match(/id="data">([^<]+)/)[1]);

test("all portfolio components reconcile for 125 scenarios", () => {
  for(const CO of [-50,-10,0,15,50])
    for(const US of [-50,-15,0,8,50])
      for(const fx of [-50,-10,0,10,50]) {
        const r = compute(data,{CO,US,fx});
        const direct = 2150000 + 6230000*(1+CO/100) + (360000 + 6460000*(1+US/100))*(1+fx/100);
        assert.ok(Math.abs(direct-r.after)<0.001);
        assert.ok(Math.abs(r.base+r.effects.CO+r.effects.US+r.effects.fx-r.after)<0.001);
        assert.equal(r.buckets.reduce((s,x)=>s+x.value,0),15200000);
      }
});

test("display engine and Decimal calculation agree for the documented demo",()=>{
  const r=compute(data,{CO:-10,US:-15,fx:-10});
  assert.equal(r.after,13022900);
  assert.equal(r.usd,6820000/15200000);
  assert.equal(r.top3,9470000/15200000);
  assert.deepEqual(r.effects,{CO:-623000,US:-969000,fx:-585100});
});

test("embedded scripts update summary, filters, reset and currency shock",()=>{
  // Small DOM double for hermetic tests. It does not emulate layout.
  const nodes=new Map();
  class Element {
    constructor(){this.dataset={};this.style={};this.children=[];this.listeners={};}
    set id(v){nodes.set(v,this);}
    setAttribute(k,v){this[k]=v;}
    append(n){this.children.push(n);}
    replaceChildren(){this.children=[];}
    addEventListener(k,f){this.listeners[k]=f;}
  }
  for(const m of html.matchAll(/ id="([^"]+)"/g)) nodes.set(m[1],new Element());
  const presets=Array.from(html.matchAll(/data-preset="([^"]+)"/g),m=>{
    const node=new Element();node.dataset.preset=m[1];return node;
  });
  const get=id=>nodes.get(id);
  get("filter").value="all";
  get("data").textContent=JSON.stringify(data);
  const ctx=vm.createContext({
    document:{getElementById:get,createElement:()=>new Element(),querySelectorAll:()=>presets},
    window:{print:()=>{}}
  });
  for(const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(match[1],ctx);
  const value=()=>Number(get("after").textContent.replace(/\D/g,""));
  assert.equal(get("rows").children.length,8);
  assert.equal(value(),15200000);
  presets[0].listeners.click();
  assert.equal(value(),13022900);
  get("filter").value="USD";get("filter").listeners.change();
  assert.equal(get("rows").children.length,4);
  assert.equal(value(),13022900);
  get("reset").listeners.click();
  assert.equal(value(),15200000);
  get("fx").value="10";get("fx").listeners.input();
  assert.equal(value(),15882000);
});
