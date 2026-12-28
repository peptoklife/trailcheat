// A trip's notice names only the road that the trip is on, not every road of the place (js/permits.js, tread()). Run by tools/check_shut.js
const fs=require('fs'),vm=require('vm'),path=require('path'),ROOT=path.join(__dirname,'..'),R=ROOT+'/js/',assert=require('node:assert/strict');
const all=JSON.parse(fs.readFileSync(ROOT+'/layers/permits.json')),h=Object.assign({},all.hikes.find(x=>x.id==='river-road-works'),{names:['Lower Road','Upper Road','Way Nine'],box:[-110.1,39.9,-109.9,40.1],roads:['Lower Road','Upper Road'],way:[[[-110.02,40],[-109.98,40]],[[-110.02,40.0003],[-109.98,40.0003]]]});delete h.parts;delete h.clear;
const el=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':el(),apply:()=>el(),set:()=>true});
const w={BCM:{actions:[],bars:{}},addEventListener(){},setTimeout,location:{}},c=vm.createContext({window:w,document:{addEventListener(){},getElementById:el,createElement:el,dispatchEvent(){}},navigator:{},Intl,Date,console,setTimeout,clearTimeout,AbortController,Event,Promise,fetch:async()=>({ok:true,headers:{get:()=>null},json:async()=>({v:1,count:1,states:JSON.parse(fs.readFileSync(ROOT+'/layers/permits.json')).states,hikes:[h]})})});
vm.runInContext(fs.readFileSync(R+'vehicles.js','utf8')+';window.VEHICLES=VEHICLES',c);vm.runInContext(fs.readFileSync(R+'permits.js','utf8'),c);
(async()=>{const P=w.BCM.permits;if(P.load)await P.load();await new Promise(r=>setTimeout(r,300));const l=[[-110.015,40],[-109.985,40]];
const said=n=>(/\. (On|If you go on) (.*?): /.exec(P.trip([l],'foot','2027-01-10',[{name:n,line:l}]).join(' '))||[]).slice(1).join(' ');
assert.ok(P.ready());
for(const [n,want] of [['Lower Road','On Lower Road'],['Lower Rd','On Lower Road'],['Upper Rd (FR 9)','On Upper Road'],['','If you go on Lower Road']])assert.equal(said(n),want,n||'no name');
console.log('notice: right')})();
