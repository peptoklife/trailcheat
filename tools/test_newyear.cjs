// Hour by hour over New Year in the American time zones: ride view, planner, popup, orders and saved files must name the same day.
// node tools/test_newyear.cjs   (reads js/ here; a commit id as argument reads that commit, since the one verdict of Dec 28, 2026)
const fs=require('fs'),cp=require('child_process'),vm=require('vm'),assert=require('node:assert/strict');
const tz=['America/New_York','America/Denver','Pacific/Honolulu','Europe/Zurich'];
const root=process.argv[2]||'local';
const file=k=>root==='local'?fs.readFileSync('js/'+k+'.js','utf8'):cp.execFileSync('git',['show',root+':js/'+k+'.js'],{encoding:'utf8'});
const js=Object.fromEntries('ride vehicles plan-worker plan closures forest-orders county-closures files place-alerts weather'.split(' ').map(k=>[k,file(k)]));
const part=(k,a,b)=>{const s=js[k],i=s.indexOf(a),j=s.indexOf(b,i);if(i<0||j<0)throw Error(k+' missing '+a+' / '+b);return s.slice(i,j)};
const unit=(s,obj={})=>{let ctx=vm.createContext({Date:Clock,Intl,console,window:{BCM:{BY_NAME:'by its name'}},...obj});vm.runInContext(s,ctx);return ctx};
let time=0;
class Clock extends Date{constructor(...args){super(...(args.length?args:[time]))}static now(){return time}}
let next,change;
const v=unit(js.vehicles,{setTimeout:(fn,d)=>next=[fn,d],document:{addEventListener:(event,fn)=>change=fn}}).VEHICLES;
const center={toArray:()=>[-116,43.6]},westPoint={toArray:()=>[-120,44]},map={getCenter:()=>center,getBounds:()=>({getNorthWest:()=>westPoint,getSouthEast:()=>center})};
const B={statesAt:pt=>[{code:pt[0]<-118?'OR':'ID'}]};
const r=unit(part('ride','  var checkedDays','  var SOURCES'),{day:{value:''},on:true,B,map,VEHICLES:v});
const w=unit(js['plan-worker'].replace(/var LISTS = [^;]+;/,'var LISTS = VEHICLES;'),{VEHICLES:v,self:{},atob,importScripts:()=>{}});
const f=unit(part('files','  var RIDES','  function from_('),{VEHICLES:v,LEGEND:{roadOpen:{label:'road'},roadOther:{label:'road'},trailMotor:{label:'trail'},trailOther:{label:'trail'}},B:{...r.B,VIA:{},useFits:p=>p.use,utvWidth:()=>'',doubted:()=>'',width50:[],isRubicon:()=>false}});
const p=unit(part('plan','  function tripPoints(','  function clean('),{VEHICLES:v,B,map,cur:{pts:[{lng:-116,lat:43.6},{lng:-120,lat:44}]},land:()=> 'US'});
const h=unit(part('closures','  function parse(s)','  function known('));
const forest=unit(part('forest-orders','  function iso(t)','  function later(')+part('forest-orders','  function force(p, day)','  function closing('),{VEHICLES:v,kit:{today:h.today0,holds:h.holds}});
const county=unit(part('county-closures','  var ZONES','  var read ='),{kit:{today:h.today0}});
const cases=[['wrap','12/15-01/15','Closed December 15 - January 15','12-15/01-15'],['end','12/15-12/31','Closed December 15 - December 31','12-15/12-31'],['start','01/01-01/15','Closed January 1 - January 15','01-01/01-15']];
const checks={};const fail=(key,zone,c,day,local)=>{let x=checks[key]??={count:0,example:[zone,c,new Date(time).toISOString(),day,local]};x.count++};
const number=d=>+d.slice(5).replace('-','');
const regional=(d,c)=>c==='wrap'||(c==='end'?d==='2026-12-31':d>='2027-01-01');
const arr=['America/Denver','America/Los_Angeles'];
const first=Date.UTC(2026,11,31),last=Date.UTC(2027,0,2,12);
for(const zone of tz){process.env.TZ=zone;
for(time=first;time<=last;time+=3600000){
const today=p.dayOf(p.cur),east=h.today0(arr[0]),west=h.today0(arr[1]);
r.day.value='';const days=[].concat(r.dayNumbers?r.dayNumbers():r.dayNumber());
assert.equal(r.today(),east);
assert.deepEqual(Array.from(B.daysAt([center.toArray()])),[east]);
assert.deepEqual(Array.from(B.daysAt([westPoint.toArray()])),[west]);
assert.deepEqual(Array.from(B.daysAt([center.toArray(),westPoint.toArray()])),[...new Set([west,east])]);
assert.deepEqual(Array.from(B.daysAt([center.toArray()],'2026-12-31')),['2026-12-31']);
assert.deepEqual(Array.from(B.daysAt([center.toArray()],'2027-01-01')),['2027-01-01']);
for(const [c,dates,note,weeks] of cases){
const expected=regional(east,c)||regional(west,c);
const road={kind:'open',open:true,note},shut=(...a)=>r.B.vehicleRows('roads_added',road,...a).some(x=>/^closed/.test(x[2]));
const closed=v.verdict('roads_added',road,'atv',days).v==='closed';      // the one verdict (js/vehicles.js), and the places that take it
assert.equal(closed,w.onDays(['track',{}],['B','','open',note],1,'atv',days)===null);
assert.equal(closed,shut());
assert.equal(closed,/closed on/.test(f.rules('roads_added',road,{kind:'atv'},days.map(d=>({d,text:'day '+d}))).flag));
assert.equal(days.some(d=>w.openOn(dates,d)),closed);
if(expected&&!closed)fail('visitor day: ride, trip, file',zone,c,today,[east,west]);
if(regional(east,c)&&!county.holds({weeks}))fail('county',zone,c,today,east);
if(regional(west,c)&&!county.holds({weeks}))fail('county west',zone,c,today,west);
const from=c==='start'?'2027-01-01':'2026-12-15',to=c==='end'?'2026-12-31':'2027-01-15';
if(expected&&!h.holds(from,to,undefined,arr))fail('Idaho',zone,c,today,[east,west]);
const order={startdate:Date.parse(from),enddate:Date.parse(to),forestname:'Unknown',temporaltype:'Seasonal'};
if(expected&&!forest.force(order))fail('forest',zone,c,today,[east,west]);
const lastYear={...order,startdate:Date.parse(from.replace('2026','2025').replace('2027','2026')),enddate:Date.parse(to.replace('2026','2025').replace('2027','2026'))};
if(expected&&!forest.force(lastYear,today))fail('forest repeated season',zone,c,today,[east,west]);
const trip=p.routeDays?p.routeDays():[number(p.dayOf({}))];
if(expected&&!trip.some(d=>w.openOn(dates,d)))fail('worker',zone,c,today,[east,west]);
if(expected&&w.onDays){
  const row=['track',{motor_vehicle:'yes'}], rec=['B',0,'open',note];
  if(w.onDays(row,rec,0,'atv',trip)!==null)fail('worker judge',zone,c,today,trip);
  const tag={'access:conditional':'no @ ('+note.slice(7)+')',vehicle:'permit'};
  if(w.onDays(['primary',tag],null,0,'car',trip)!==null)fail('worker conditional',zone,c,today,trip);
  const saved=B.daysAt([center.toArray(),westPoint.toArray()]).map(date=>f.rules('roads_added',{kind:'open',open:true,note},{kind:'atv'},[{d:v.number(date),text:date}]).flag);
  if(!saved.some(text=>/closed on/.test(text)))fail('file flag',zone,c,today,saved);
  const mvum=B.daysAt([center.toArray(),westPoint.toArray()]).map(date=>f.rules('mvum_roads',{atv:dates==='12/15-12/31'?'01/01-12/14':dates==='01/01-01/15'?'01/16-12/31':'01/16-12/14'},{kind:'atv'},[{d:v.number(date),text:date}]).flag);
  if(!mvum.some(text=>/closed/.test(text)))fail('file mvum',zone,c,today,mvum);
}
const old=r.day.value;r.day.value='2026-12-31';if(regional(east,c)&&!shut()&&today>'2026-12-31')fail('ride left open',zone,c,today,east);r.day.value=old;
}
}}
// OpenStreetMap's day rules for side-by-sides: read or not, a rule that shuts them out never lets one through on its days, and one that cannot be read keeps them out all year.
for(const [rule,shutDays,openDays] of [['private @ (Nov-May)',[115,1201],[715]],['no @ (November to May)',[115],[715]],['private @ (November to May)',[115],[715]],['private @ (Dec 1 - spring)',[115,715],[]],['no @ (winter)',[115,715],[]]]){
  for(const d of shutDays)assert.equal(w.shutTo({'utv:conditional':rule},'utv',d),true,rule+' on '+d);
  for(const d of openDays)assert.equal(w.shutTo({'utv:conditional':rule},'utv',d),false,rule+' on '+d);
  assert.equal(w.shutTo({'utv:conditional':rule},'atv',115),false,rule+' says nothing about ATVs');
}
time=Date.UTC(2026,5,16,6,30);
const point={lng:-116.30,lat:45.42},note='Closed June 1 - June 15';
const june={kind:'open',open:true,note},tapped=()=>r.B.vehicleRows('roads_added',june,null,point).length;
assert.equal(tapped(),0);
assert.equal(r.B.vehicleRows('roads_added',june)[0][2].startsWith('closed'),true);
map.getBounds=()=>({getNorthWest:()=>center,getSouthEast:()=>center});
assert.equal(tapped(),0);
const saved=f.rules('roads_added',june,{kind:'atv'},[{d:616,text:'June 16, 2026'}]);
assert.equal(saved.flag,'');
// What the map and the planner leave out is never called "listed", in the popup or in a saved file; and "to February 28" is the end of the month
for(const [words,day,shut] of [['BLM: Closed part of the year, dates not listed',616,1],['BLM: Closed in summer and in severe winter drought',616,1],['BLM: Closed December 1 - February 28',229,2],['BLM: Closed December 1 - February 28',301,0],['BLM: Closed March 2026 - November 2026',1201,1],['BLM: Closed March 35 - June 15',1201,1],['BLM: Motorcycles only',616,0],['BLM: only vehicles 50 inches wide or less',616,0],['BLM: Street-legal vehicles only',616,0]]){
  const kind=/Street/.test(words)?'car':'motorcycle',trail={motor:true,use:'All vehicles',note:words},days=[{d:day,text:'that day'}];
  // A closure whose days nobody can read is a doubt, never "listed": dashed on the map, and the planner goes there last and says so. shut: 1 for that, 2 for days that can be read.
  const got=v.verdict('trails',trail,kind,[day]),plan=w.onDays(['track',{}],['B','','All vehicles',words],1,kind,[day]);
  assert.equal(got.v==='closed',shut===2,words+' '+day+' '+got.v);
  assert.equal(plan===null,shut===2,words+' planner');
  if(shut===1){assert.equal(got.draw,'dashed',words);assert.ok(plan.say&w.F.unread&&!(plan.say&w.F.listed),words+' planner')}
  const file=f.rules('trails',trail,{kind},days).say.join(' ');
  if(shut)assert.equal(/(Motorcycles|ATVs|UTVs|trucks): listed(?!, with a limit)/.test(file),false,file);
}
console.log('Idaho tap: same status in wide and local views, saved file agrees');
if(v.watchDay){
  let n=0; time=Date.UTC(2027,0,1,4,59,59);
  v.watchDay(()=>n++); assert.equal(next[1],1000);
  time+=1000; next[0](); assert.equal(n,1); assert.equal(next[1],60000);
  change();assert.equal(n,2);
  assert.deepEqual(Array.from(v.days('2027-01-22')),['2027-01-22']);
  console.log('hour and visibility refresh passed');
}
console.log(JSON.stringify(checks,null,2));assert.deepEqual(checks,{});
