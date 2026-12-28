/* What Directions cannot do on a 3D ski map, asked of the map's own route code: every start and every goal the menus offer
   (not "My location", which can be anywhere).
   node tools/ski_ways.js [--pairs] <slug> ...    one line of JSON for each map; --pairs lists every pair with no way.
   tools/import_ski.py writes the answer into the page's list of what is missing (no_way()). */
'use strict';
const fs = require('fs'), path = require('path');
const SKI = path.join(__dirname, '..', 'ski'), Route = require(path.join(SKI, 'app', 'js', 'route.js'));

function ask(slug) {
  const data = {};
  for (const k of ['runs', 'lifts', 'places']) data[k] = JSON.parse(fs.readFileSync(path.join(SKI, slug, 'data', k + '.geojson'), 'utf8'));
  const net = Route.build(data);
  function from(list) {                                // everything that can be reached from there, on runs of any color
    const seen = new Set(), todo = list.slice();
    while (todo.length) { const u = todo.pop(); if (seen.has(u)) continue; seen.add(u); net.edges[u].forEach((e) => todo.push(e.to)); }
    return seen;
  }
  // The same menus as in ski/app/js/extras.js
  const reached = from(net.lifts.map((L) => L.bottom)), starts = [], goals = [], runs = {}, food = [], rest = [];
  net.places.forEach((P) => {
    const p = P.f.properties;
    if (p.patrol && !p.food && !p.restrooms) return;
    if (net.edges[P.at].length) starts.push({ kind: 'place', name: p.name, at: [P.at] });
    if (!reached.has(P.at)) return;
    goals.push({ kind: 'place', name: p.name, at: [P.at] });
    if (p.food) food.push(P.at);
    if (p.restrooms) rest.push(P.at);
  });
  net.lifts.forEach((L) => {
    const name = L.f.properties.name;
    starts.push({ kind: 'bottom', name, at: [L.bottom] }, { kind: 'top', name, at: [L.top] });
    goals.push({ kind: 'lift', name, at: [L.bottom] });
  });
  net.runs.forEach((r) => { const n = r.f.properties.name; if (n) (runs[n] = runs[n] || []).push(r); });
  Object.keys(runs).forEach((name) => {
    const all = runs[name].sort((a, b) => net.nodes[b.first][2] - net.nodes[a.first][2]), ok = all.filter((r) => reached.has(r.first));
    starts.push({ kind: 'run', name, at: [all[0].first] });
    if (ok.length) goals.push({ kind: 'run', name, at: [ok[0].first] });
  });
  if (food.length) goals.push({ kind: 'closest', name: 'food', at: food });
  if (rest.length) goals.push({ kind: 'closest', name: 'restrooms', at: rest });

  let pairs = 0;
  const none = [], lost = new Map();
  starts.forEach((s) => {
    const can = from(s.at);
    s.no = goals.filter((g) => {
      if (g.name === s.name && g.kind === (s.kind === 'bottom' ? 'lift' : s.kind) && g.at[0] === s.at[0]) return false;   // where one stands already (two runs can share a name)
      pairs++;
      if (g.at.some((i) => can.has(i))) return false;
      none.push([s.kind + ' ' + s.name, g.kind + ' ' + g.name]);
      return true;
    });
    s.no.forEach((g) => lost.set(g, (lost.get(g) || 0) + 1));
  });
  const names = (list) => [...new Set(list.map((x) => x.name))].sort((a, b) => a.localeCompare(b));
  // Nine tenths of the goals out of reach: what is left is the same small loop (the race runs back to their own lift)
  const stuck = starts.filter((s) => s.no.length >= 0.9 * goals.length), far = goals.filter((g) => g.kind === 'lift' && lost.get(g) >= 0.85 * (starts.length - 1));
  const skip = new Set(goals.filter((g) => lost.get(g) >= 0.85 * (starts.length - 1)));      // said already, or in the page's own list
  return {
    slug, pairs, none,
    runs: names(stuck.filter((s) => s.kind === 'run')),             // from there Directions reach nothing, or only a few spots close by
    tops: names(stuck.filter((s) => s.kind === 'top')),             // the same from the top of a lift
    places: names(stuck.filter((s) => s.kind === 'place')),
    lifts: names(far),                                              // from almost nowhere is there a way to them
    never: Object.keys(runs).filter((n) => !runs[n].some((r) => reached.has(r.first))).sort((a, b) => a.localeCompare(b)),   // no way leads to their start
    parts: starts.filter((s) => stuck.indexOf(s) < 0 && s.no.filter((g) => !skip.has(g)).length > 2).length > 1   // some other parts are not joined
  };
}

const args = process.argv.slice(2), all = args.includes('--pairs');
args.filter((a) => a[0] !== '-').forEach((slug) => { const r = ask(slug); if (!all) r.none = r.none.length; console.log(JSON.stringify(r)); });
