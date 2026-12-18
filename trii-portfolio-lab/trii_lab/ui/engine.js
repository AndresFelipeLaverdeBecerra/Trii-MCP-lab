"use strict";
// Pure functions shared by the static report and Node tests. All monetary totals in COP.
function compute(data, shocks) {
  const rate = Number(data.usd_cop);
  const effects = {CO: 0, US: 0, fx: 0};
  const rows = data.positions.map(p => {
    const base = Number(p.price) * Number(p.units) * (p.currency === "USD" ? rate : 1);
    const delta = p.kind === "equity" ? base * shocks[p.market] / 100 : 0;
    const exchange = p.currency === "USD" ? (base + delta) * shocks.fx / 100 : 0;
    effects[p.market] += delta;
    effects.fx += exchange;
    return {...p, base, after: base + delta + exchange, change: delta + exchange};
  }).sort((a,b) => b.base - a.base);
  const sum = (key, list = rows) => list.reduce((s,r) => s + r[key], 0);
  const base = sum("base"), after = sum("after");
  const buckets = [
    ["CO", "Acciones CO", p => p.kind === "equity" && p.market === "CO"],
    ["US", "Acciones EE. UU.", p => p.kind === "equity" && p.market === "US"],
    ["fund", "Fondos", p => p.kind === "fund"],
    ["cash", "Efectivo", p => p.kind === "cash"]
  ].map(([key, label, filter]) => ({key, label, value: sum("base", rows.filter(filter))}));
  return {rows, base, after, effects, buckets,
    usd: sum("base", rows.filter(p=>p.currency==="USD")) / base,
    top3: sum("base", rows.slice(0,3)) / base};
}
if (typeof module !== "undefined") module.exports = {compute};
