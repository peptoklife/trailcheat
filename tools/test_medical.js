// The red medical cross (js/medical.js): which places keep it, what Search keeps, what a tap says. node tools/test_medical.js [names.json: prints a kind for each, for test_medical.py]
const M = require('../js/medical.js'), fs = require('fs'), C = require('./medical_cases.json');
if (process.argv[2]) { fs.writeFileSync(1, JSON.stringify(JSON.parse(fs.readFileSync(process.argv[2])).map(M.kind))); process.exit(0); }
let bad = 0, n = 0;
const ok = (what, good, x) => { n++; if (!good) { bad++; console.log('WRONG', what, JSON.stringify(x)); } };
for (const k in C.kinds) C.kinds[k].forEach(name => ok(`${k}: ${name}`, M.kind(name) === k, M.kind(name)));
const site = (name, at, more) => ({ properties: { name, icon: 'siteMedical', ...more }, geometry: { coordinates: at } }), names = l => l.map(f => f.properties.name);
const camp = { properties: { name: 'Heart Lake Campground', icon: 'siteCamp' }, geometry: { coordinates: [-115, 36] } };
let r = names(M.sites([camp, site('General Hospital', [-115, 36]), site('Kalologie IV Therapy', [-115, 36]), site('Pinnacle Orthopedics', [-115.05, 36]), site('Mesa Orthopedics', [-116, 36]), site('Blue Mesa', [-115, 36])]));
ok('in town a special practice goes, 55 miles out it stays; an unsure one and a campground stay', r.join() === 'Heart Lake Campground,General Hospital,Mesa Orthopedics,Blue Mesa', r);
ok('what the build wrote counts for more than the name', M.sites([site('Valley Heart', [0, 0], { med: 'hospital' }), site('X Orthopedics', [0, 0])]).length === 1);
const S = 'Campground, trailhead or site', rows = [...C.names_that_stay, 'General Hospital', ...C.names_that_go].map(x => [x, S, -115, 36]).concat([['Dental Clinic Road', 'Road or street', -115, 36]]);
const same = rows, left = M.search(rows).map(x => x[0]);
ok('Search keeps the campgrounds and roads', C.names_that_stay.concat('General Hospital', 'Dental Clinic Road').every(x => left.includes(x)), left);
ok('Search loses the practices, in the same list', !C.names_that_go.some(x => left.includes(x)) && same.length === left.length, left);
M.learn({ places: { 'h+': '-1150000,400000 -1150100,400000', x: '-1150200,400000', '-': '-1150300,400000' } });
r = M.sites([site('Harris Pain Center', [-115, 40]), site('Sound', [-115.02, 40]), site('General Hospital', [-115.03, 40]), site('Harris Pain Center', [-115.01, 40], { med: 'special' })]);
ok('the records of older squares: a hospital with an odd name stays, a practice goes, yes and no are told; a file with its own word needs none',
  r.map(f => f.properties.name + f.properties.med + (f.properties.er || '')).join() === 'Harris Pain Centerhospitalyes,General Hospitalhospitalno', r.map(f => f.properties));
ok('and Search', M.search([['Sound', S, -115.02, 40], ['Harris Pain Center', S, -115, 40], ['General Hospital', S, -115.03, 40]]).length === 2);
const say = p => M.says(p).map(x => x.join(': ')).join(' | ');
ok('emergency room: yes', /Emergency room: Yes, says OpenStreetMap/.test(say({ name: 'General Hospital', er: 'yes' })));
ok('an emergency room by its name, not by the record: both told', /by its name.*No, says OpenStreetMap: call first/.test(say({ name: 'Lake ER', er: 'no' })), say({ name: 'Lake ER', er: 'no' }));
ok('emergency room: no', /Emergency room: No, says OpenStreetMap/.test(say({ name: 'General Hospital', er: 'no' })));
ok('a hospital with nothing on record', /Emergency room: Not known here: call first/.test(say({ name: 'General Hospital' })));
ok('an unsure one says so', /does not say/.test(say({ name: 'Blue Mesa' })) && /call first/.test(say({ name: 'Blue Mesa' })));
ok('a special one says so', /one kind of illness/.test(say({ name: 'Mesa Orthopedics' })));
C.kinds.hospital.concat(C.kinds.unsure, C.kinds.now).forEach(x => ok('911: ' + x, /Call 911/.test(say({ name: x }))));
console.log(`medical: ${n - bad} of ${n} right`);
process.exit(bad ? 1 : 0);
