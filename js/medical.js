/* Which places may carry the red medical cross, and what a tap says about them. Someone hurt follows that cross, so it stands only for
   hospitals, emergency rooms, urgent care and ordinary clinics. OpenStreetMap calls a spa with IV drips a "clinic" too.
   One rule for the whole site: the map and Search use it here, tools/medical.py reads the same WORDS for the build. So no lookbehind,
   no accents (they are taken off first) and only what JavaScript and Python read alike. Test: tools/test_medical.py, tools/test_medical.js */
(function (root) {
  'use strict';
  var WORDS = /*WORDS*/{
    "beasts": "\\b(veterinar\\w*|animals?|pets?|equine|spay)\\b",
    "animals": "\\b(veterinar\\w*|vet (clinic|hospital|center)|vets clinic|animals?|pets?|equine|spay)\\b",
    "rescue": "\\bcommunity health clinic\\b|\\bhealth (and|&) counsell?ing\\b|\\binternal medicine\\b|\\bdavita medical group\\b|\\bmedical\\b.{1,14}\\bdental\\b|\\bdental\\b.{1,14}\\bmedical\\b|\\bhealth (and|&) dental\\b|\\bear infirmary\\b|\\bprimary care\\b|\\bfamily (medicine|practice|health center)\\b|\\bstudent (health|medical)\\b|\\bmedical (and|&) behavioral\\b",
    "never": "\\b(option care|psychiatric|anxiety|mental health urgent|healing (arts?|hands|studios?|rooms)|hyper wellness|flawless|ever young|skinwise|energy medicine|braille|corporate wellness|research building|dent(al|ists?|istry|ures?)|orthodont\\w*|endodont\\w*|periodont\\w*|braces|implants?|dds|dmd|oral (and|&|surg\\w*|maxillo\\w*)|maxillofacial|eyes?|eye ?(care|health)|eyesthetics|visions?|visionworks|visual|optic(al|s|ians?)?|optometr\\w*|ophthalm\\w*|retinal?|lasik\\w*|cataracts?|glaucoma|nvision|hearing\\w*|hearusa|hearsf|audiolog\\w*|ivs|i\\.v\\.|iv (medics|vitamin|therapy|hydration|drips?|lounge|bar|infusions?|nutrition|(and|&) \\w+)|ivx|hydrat\\w*|drip|infus\\w*|injections?|injectability|med(i|ical)?[ -]?spas?|spas?|aesthet\\w*|esthet\\w*|cosmet\\w*|beauty|botox|lasers?|laseraway|facials?|skin ?care|skinspirit|skinovative|ideal image|sculpt\\w*|novasculpting|lipo\\w*|coolsculpting|tattoo\\w*|pigmentation|electrolog\\w*|electrolysis|weight|slim\\w*|bariatrics?|lindora|md diet|diet\\w*|chiropra\\w*|chriropractic|upper cervical|rolfing|osteostrong|massage|reflexology|bodywork|acupunct\\w*|naturopath\\w*|homeopath\\w*|ayurved\\w*|holistic|reiki|yoga|meditation|oriental medicine|chinese medicine|cryo\\w*|float|oxygen studio|hydrotherapy|fertility|ivf|egg|eggs|sperm|vasectomy|lactation|breastfeeding|plasma\\w*|blood ?(bank|donat\\w*|cent\\w*|works)|bloodworks|vitalant|bio ?life|biomat|bright bioservices|csl|octapharma|imaging|imagery|images|radiolog\\w*|radnet|simon ?med|mri|x.?rays?|ultrasound|fetal|mammogra\\w*|bodyspec|labs?|lifelabs|laborator\\w*|labcorp|sonora quest|pathology|dermatopathology|billing|medical records|medicare exchange|blue (cross|shield)|health plan|drug testing|covid\\w*|vaccination|examination review|dialysis|davita|da vita|fresen?ius|kidney|renal|satellite health? ?care|satellite heathcare|hormones?|testosterone|low t|trt|hair|scalp|lice|nit noggins|cannabis|marijuana|mmj|ketamine|methadone|suboxone|medication assisted|substance|naloxone|passport hea\\w*|prosthetics?|orthotics?|hanger|homecare equipment|lincare|counsel\\w*|psycholog\\w*|psychotherap\\w*|psychiatrists?|mindfulness|tms|physc?ical therapy|physiotherapy|occupational (and speech )?therapy|speech|therapists?|wic|adhd|ocd|aba|kalologie|club studio|athletics|brewing|cpr|insurance|professional (building|bldg)|gameday|rejuven\\w*|reyouvenate|anti.?aging|nutrition\\w*|adult day health|nami|baby care|body ?works|c\\.h\\.i\\.r\\.o\\.?|men'?s (health|clinics?|center)|man clinics?)\\b",
    "rescue_now": "\\b(urgent ?care|walk.?in|emergency|er|trauma cent(er|re))\\b",
    "teeth_eyes": "\\b(psychiatric|anxiety|mental health urgent|dent(al|ists?|istry)|orthodont\\w*|eyes?|vision|optic\\w*|optometr\\w*|chiropra\\w*|hearing|massage)\\b",
    "now": "\\b(emergency|emeregency|urgent ?\\w*|\\w+urgent|ugent care|urgency care|urgi ?care|immediate (care|clinc|clinic)|trauma|walk.?in|express ?care|quick ?care\\w*|qui?wi?c?k care|insta ?care|prompt care|care now|carenow|now ?care|convenient ?(care|md)|same.day care|minor (care|injur\\w*)|minute ?clinic|after hours|zoom ?\\+? ?care|er)\\b",
    "weak": "^(?!.*\\bclinic\\b).*\\b(pharmacy|research|diagnostics?)\\b",
    "rehab_hospital": "\\brehab\\w*( \\w+)? (hospital|institute)\\b|\\bhospital (of|for) rehab\\w*|\\bencompass health\\b",
    "rehab": "\\brehab\\w*\\b",
    "hospital": "\\b(harris pain center|ut md anderson northwest houston surgical & specialty care|sacred heart (campus|medical)|hospitals?|hopsital|hopital|medical cent(er|re)|infirmary|spital|kantonsspital|ospedale|krankenhaus)\\b",
    "department": "(ology|surgery|surgical|care|services?|cent(er|re)|clinic|institute|department|medicine|imaging|laboratory|lab|rehab(ilitation)?|therapy|treatment|associates|unit|pharmacy|building|dialysis|counseling)\\b",
    "joined": "^\\W*(and|&|\\+)(\\W|$)|^\\s*[&+]",
    "emergency_room": "\\b(emergency (room|department)|trauma cent(er|re)|er)\\b",
    "named_for": "^\\W*(for|of|at)\\b",
    "mind": "\\b(psychiatric|anxiety|mental health)\\b",
    "part": "\\b(sleep (center|clinic|lab)|surgery center|therapy (care|services)|outpatient (rehab|therapy)\\w*|pulmonary rehab\\w*|anticoagulation|cardiology|day treatment|orthop(a)?edic care)\\b",
    "outpatient": "^(?!.*(\\band\\b|&) (medical )?clinics?$).*\\bclinics?$|^(adult )?primary care\\b|\\b(outpatient|family (clinic|physicians|medicine|health)|physicians)\\b",
    "no_clinic": "^(5\\.11|iv boulder|twin rivers iv|bei run pu|bright path|ciao grasso|club studio.*|dana elise solutions|effin relax|elizabeth taylor.s aquatic center|frost fit|golden bowl|hands of soleil|healtmart|human capital select.*|kindbody|light touch|live lean rx|mirrorrx.*|mole removal.*|nenergy boost|safetrac.*|seres therapeutics|softwave|starna cells.*|strut|success on the spectrum|the art of healing touch|the shape shack|true life canvas|youreggs)$",
    "in_search": "\\b(nose surgery|joint preservation|diabetes|twin rivers iv|lumbar|flap|electrolysis|(kidney|renal) (consultants|associates)|rejuven\\w*|reyouvenate|balance (and|&)|bone (and|&)|heart (health|failure|rhythm)|breast (health|reduction)|skin (centre|renewal|spa)|derm(a|fx)\\b|facial plastics|hand center|lung (and|&)|life ?labs|quest|lincare|laboratorio|ivs|ivx|vein restoration|sports care|plastics|brain (health|mapping|injury)|disc center|adhd|ocd|wic|c\\.h\\.i\\.r\\.o\\.?|adult day health|baby care|holistic|rolfing|heart (and|&)|good feet|cancercare|eyes$|bone & joint|continence|(and|&) sleep|hearing coordination|da vita|endocentre|encompass health|md diet|virginia heart|ultrasound|head lice|bioservices|nephron|genetic\\w*|sinus|hemorrhoid|ideal image|mole removal|veterinar\\w*|dent(al|ists?|istry|ures?)|dds|orthodont\\w*|endodont\\w*|periodont\\w*|maxillofacial|oral (and|&|surgery)|braces|eye ?(care|clinics?|cent(er|re)s?|institute|associates|surg\\w*|group|physicians|specialists|doctors)|vision (care|cent(er|re)|clinic|source)|optic(al|ians?)|optometr\\w*|ophthalm\\w*|retinal? (cent(er|re)|consultants|specialists|group|associates)|lasik\\w*|cataract (and|&)|hearing (aid|cent(er|re)|clinic|group|life)|hearinglife|audiolog\\w*|iv (medics|vitamin|therapy|hydration|drips?|lounge|bar|infusions?)|hydration|infusions?|med(i|ical)?[ -]?spas?|aesthet\\w*|esthet\\w*|cosmet\\w*|botox|laser\\w*|skin ?care|weight loss|weight clinic|bariatrics?|chiropra\\w*|massage|reflexology|acupunct\\w*|naturopath\\w*|homeopath\\w*|holistic (health|medic\\w*)|cryo|fertility|ivf|plasma|imaging (cent(er|re)|services|associates)|(medical|diagnostic) imaging|radiolog\\w*|simon ?med|mri|ultrasound|mammogra\\w*|diagnostics?|laborator(y|ies)|labcorp|dialysis|davita|fresenius|(kidney|renal) (care|cent(er|re)s?|clinic|institute)|hormone|testosterone|low t|ketamine|methadone|passport health|prosthetics?|orthotics?|hanger clinic|counseling|psycho\\w*|physical therapy|physiotherapy|speech|rehabilitation|rehab|kalologie|men'?s health|dermatolog\\w*|cardio\\w*|vascular|vein (clinic|cent(er|re))|heart (institute|cent(er|re)|clinic|group|doctor)|cancer (cent(er|re)|care|institute|clinic)|oncolog\\w*|breast (cent(er|re)|care)|orthopa?edics?|(bone|spine|joint) (and|&|cent(er|re)|institute|clinic|care)|pain (clinic|cent(er|re)|management|relief|care|specialists|solutions|institute|consultants)|podiatr\\w*|(foot|ankle) (and|&|clinic|specialists?|cent(er|re)|care)|neurolog\\w*|neurosurg\\w*|urolog\\w*|gastro\\w*|endoscopy|surgery|surgical|allergy|asthma|ear,? nose|pulmon\\w*|nephrolog\\w*|rheumat\\w*|arthritis|endocrin\\w*|wound (care|clinic|cent(er|re))|sleep (cent(er|re)|clinic|medicine|institute)|sports medicine|sports (and|&) spine|regen\\w* (medicine|center)|regeneration|travel clinic|imaging(?! public)|imagery|therapy|therapies|therapists?|anticoagulation|obstetrics|gynecology|maternal.fetal|perinatal|dpm|stem cells?|lice (clinics?|charmers)|lactation|breastfeeding|breastnet|vasectomy|sperm|donation|therapeutics|neuro\\w*|spine|skin (clinic|center|specialists|institute|and|by|synthesis|code|vibe)|haute skin|skin(spirit|wise|ovative)|foot (doctor|support)|ankle|eyehealth|nvision|vision(works| first)?$|premier vision|hearusa|hearsf|upper cervical|chriropractic|chiropratic|colon and|hemorrhoid|liver health|migraine|headache|insomnia|snoring (and|&)|sleep better|clinics?|institute|medical|digestive|cancer|pain(?! wall)|nutrition\\w*|dietitians|associates|hormones?|wellness|hearing (and|&|institute)|glaucoma|abas?|nami|labs?|x.?rays?|ent|gi|mmj|rejuven\\w*|anti.?aging|beauty (rn|md|llc)|surgeons?|restoration (cent|of)|respiratory|eyesthetics|retinal?$|rehab\\w*|sleep disorders|radiation|research (cent(er|re)|and)|cpr|aba|perio|hand (health|institute)|electrology|lipo|bodyspec|sleep wake|omnisleep|osteoporosis|covid\\w*|vaccination|drug testing|medicare exchange|blue cross|wic (clinic|program)|tms|bloodworks|biolife|lab (services|test)|clinical (lab|research)|weight control|body sculpture|novasculpting|osteostrong|injections?|men'?s (clinic|center)|man clinics|professional (building|bldg)|foot spa|float spa|cheery spa|izbushka spa|satellite health ?care|lindora|medication assisted|substance|methadone|naloxone|mindfulness|yoga clinic|oriental medicine|chinese medicine|hydrotherapy|kidney\\b.*\\b(physicians|disease|stone)|transplant|homecare|pathology|dermatopathology|billing office|lasikplus|infusecare|hyperbaric|proton center|ent (associates|clinic|center|specialty|and)|surgicenter|orthoarizona|heart (and|&)|cardiac)\\b",
    "special": "\\b(derm\\w*|skin|cardi\\w*|heart(?! butte)|vascular|veins?|cancer\\w*|oncolog\\w*|ha?ematolog\\w*|hemorrhoid|breast\\w*|radiation|proton|orthop\\w*|ortho\\w*|arthro\\w*|bone|joints?|spine\\w*|spinal|back|lumbar|disc|pain(?! wall)|podiatr\\w*|dpm|foot|feet|ankle|hand|neuro\\w*|brain|urolog\\w*|gastro\\w*|gi|digestive|endoscopy|endocentre|colon|colonics|colono\\w*|colo.?rectal|liver|surgery|surgical|surgeons?|surgicenter|plastic|allergy|asthma\\w*|ear|ent|nose|sinus|voice|pulmon\\w*|lung|respiratory|nephro\\w*|rheumat\\w*|arthritis|osteoporosis|endocrin\\w*|diabetes|wounds?|hyperbaric|sleep|omnisleep|insomnia|snoring|sports?|genetics?|transplant|stem cells?|regen\\w*|therapy|therapies|travel|memory|headache|migraine|anticoagulation|continence|obstetrics|gynecology|perinatal|maternal.fetal)\\b",
    "clinic": "\\b(family|primary|community|communities|rural|tribal|tribe|indian health|ihs|veterans?|va|internal medicine|general practice|public health|health (department|district|unit|station)|county|physicians?|doctors?|clinicas?|centro (medico|de salud)|salud|patient first|first ?aid|ski patrol|nurses?|nursing station|nurse practitioner.*|students?|p(a)?ediatric\\w*|children'?s|medical (clinic|group|associates|offices?|plaza|building|arts)|health (clinic|cent(er|re)s?|services)|healthcare|medical care|open door|free clinic|air force base|health (and|&) wellness)\\b"
  }/*END*/;
  var RE = {};
  Object.keys(WORDS).forEach(function (k) { RE[k] = new RegExp(WORDS[k], 'i'); });
  RE.hospital_cut = new RegExp(WORDS.hospital.replace(/\((?!\?)/g, '(?:'), 'i');      // no groups: split() would hand them back
  function plain(name) { return String(name || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[\u2018\u2019]/g, "'"); }

  // 'now' (emergency room, urgent care, walk-in), 'hospital', 'clinic', 'unsure' (its name does not say), 'special' (one kind of illness), 'never' (no cross).
  // A hospital or an emergency room never goes because of another word in its name: "Mercy Hospital & Weight Loss Center" is a hospital, "Desert Eye Hospital"
  // stays and is said to be unsure. Only what stands under a hospital's name as one of its departments ("Mercy Hospital Sleep Center") is judged by that.
  function kind(name) {
    var n = plain(name), is = function (k) { return RE[k].test(n); };
    if (!n || n === 'Hospital or clinic') return 'unsure';      // no name on record
    if (is('animals')) return 'never';
    var odd = strange(n), house = is('hospital');
    if (is('now') && (!odd || is('rescue_now')) && (house || !is('teeth_eyes'))) return is('mind') ? 'unsure' : 'now';      // a psychiatric emergency room is one: it stays, and the tap says it may not treat injuries
    if (house) {
      var after = n.replace(/sacred heart/i, '').split(RE.hospital_cut).pop();
      if (!RE.joined.test(after) && !RE.named_for.test(after) && RE.department.test(after) && (RE.part.test(after) || RE.never.test(after) || RE.special.test(after))) return 'special';
      if (is('rehab_hospital') && !RE.joined.test(after)) return 'special';
      if (is('outpatient')) return 'clinic';      // a hospital's doctors' offices are not where the emergency room is
      return odd && !RE.joined.test(after) ? 'unsure' : 'hospital';
    }
    if (is('emergency_room')) return 'unsure';      // "Vision Emergency Room": Vision can be a town
    if (odd || is('rehab_hospital') || is('rehab')) return is('mind') && is('now') ? 'unsure' : 'never';
    if (is('rescue')) return 'clinic';
    if (is('special')) return 'special';
    if (is('clinic')) return 'clinic';
    return is('weak') ? 'never' : 'unsure';
  }
  function strange(n) { return RE.no_clinic.test(n) || RE.never.test(n) && !RE.rescue.test(n); }
  // In a town with a hospital, an urgent care or an ordinary clinic, a practice for one kind of illness gets no cross. In the country, with none of them
  // within NEAR miles, it keeps it, and a tap says what it is: it may be the only doctor for an hour.
  var NEAR = 10;
  function miles(a, b) { return Math.hypot((a[0] - b[0]) * 69.17 * Math.cos((a[1] + b[1]) * Math.PI / 360), (a[1] - b[1]) * 69.05); }
  // rows: {name, at: [lng, lat], kind: as the build wrote it from more than the name, or nothing}. Back: a kind for each, '' for no cross
  function sort(rows) {
    var kinds = rows.map(function (r) { return r.kind || kind(r.name); });
    var sure = rows.filter(function (r, i) { return /^(now|hospital|clinic)$/.test(kinds[i]); });
    return kinds.map(function (k, i) {
      if (k === 'never') return '';
      return k === 'special' && sure.some(function (r) { return miles(r.at, rows[i].at) <= NEAR; }) ? '' : k;
    });
  }
  // Squares built before their files kept "med" and "er" (28 Dec 2026): what OpenStreetMap's tags say of their places, js/medical-records.json.
  // It comes with the first badges. If it does not come, the names decide alone, and nothing is said about an emergency room.
  var records = null, asking = null, SAYS = { n: 'now', h: 'hospital', c: 'clinic', s: 'special', u: 'unsure', x: 'never' };
  function learn(d) {
    var all = new Map();
    Object.keys(d.places).forEach(function (v) { d.places[v].split(' ').forEach(function (at) { all.set(at, v); }); });
    records = all;
  }
  function ready(readJSON) {
    if (records) return Promise.resolve();
    if (!asking) asking = readJSON('js/medical-records.json').then(learn).catch(function () { asking = null; });
    return Promise.race([asking, new Promise(function (go) { setTimeout(go, 4000); })]);
  }
  // For what was drawn before the file came: once, when it is here
  function late(then) { if (asking && !records) asking.then(function () { if (records) then(); }); }
  function record(at) { return records && records.get(Math.round(at[0] * 1e4) + ',' + Math.round(at[1] * 1e4)) || ''; }
  // The badges of one area, as its file arrives (js/map.js): those with no business under a red cross go
  function sites(features) {
    var ours = features.filter(function (f) { return f.properties.icon === 'siteMedical'; });
    if (!ours.length) return features;
    ours.forEach(function (f) {
      var p = f.properties, r = p.med ? '' : record(f.geometry.coordinates);
      if (SAYS[r[0]]) p.med = SAYS[r[0]];
      if (/[+-]$/.test(r)) p.er = r.slice(-1) === '+' ? 'yes' : 'no';
    });
    var said = sort(ours.map(function (f) { return { name: f.properties.name, at: f.geometry.coordinates, kind: f.properties.med }; })), gone = new Set();
    ours.forEach(function (f, i) { if (said[i]) f.properties.med = said[i]; else gone.add(f); });
    return gone.size ? features.filter(function (f) { return !gone.has(f); }) : features;
  }
  // The same for Search. Its rows ([name, what, lng, lat]) have one word for every kind of site, and "Heart Lake", "Cataract Creek" and
  // "Travel Center" must stay: so only names with a word that no campground, trailhead or lake has (in_search), measured on all 48,857 of them.
  var SITE = 'Campground, trailhead or site';
  function search(rows) {
    var out = function (r) { return record([r[2], r[3]])[0] === 'x'; };      // the tags say so, and the place is that very one
    var ours = rows.filter(function (r) { return r[1] === SITE && (out(r) || (RE.in_search.test(plain(r[0])) || RE.no_clinic.test(plain(r[0]))) && /^(never|special)$/.test(kind(r[0])) && !/^[nhcu]/.test(record([r[2], r[3]]))); });
    if (!ours.length) return rows;
    var near = ours.concat(rows.filter(function (r) { return r[1] === SITE && (/^(now|hospital)$/.test(kind(r[0])) || /clinic|medic|health|physician|doctor|family (practice|care)|pediatric|salud/i.test(plain(r[0])) && kind(r[0]) === 'clinic'); }));
    var said = sort(near.map(function (r) { return { name: r[0], at: [r[2], r[3]], kind: out(r) ? 'never' : '' }; })), gone = new Set(near.filter(function (r, i) { return !said[i]; }));
    for (var i = rows.length - 1; i >= 0; i--) if (gone.has(rows[i])) rows.splice(i, 1);      // the same list: js/map.js counts its rows
    return rows;
  }
  // What a tap says: rows of [label, text]. er: "yes" or "no" where OpenStreetMap has it, always as its word, never as ours; anything else is "not known here",
  // also when js/medical-records.json is missing. The number to call always stands right under it. country: "ON", "CH" or anything else (regionAt() in js/map.js)
  function says(p, country) {
    var name = plain(p.name), k = p.med || kind(p.name) || 'unsure', out = [];
    out.push(['What', k === 'hospital' ? (p.er !== 'yes' && /medical cent/i.test(name) && !/hosp/i.test(name) ? 'Medical center: a hospital or a group of doctors' : 'Hospital') :
      k === 'now' ? (kind(name) !== 'now' ? 'Clinic with urgent care, says OpenStreetMap' : /\b(emergency|er|trauma)\b/i.test(name) && !/urgent/i.test(name) ? 'Emergency room, by its name' : 'Urgent care or walk-in clinic') : k === 'clinic' ? 'Clinic' :
      k === 'special' ? 'A place for one kind of illness' : name && name !== 'Hospital or clinic' ? 'Hospital or clinic: the record does not say which care it gives' : 'Hospital or clinic with no name on record']);
    out.push(['Emergency room', p.er === 'yes' ? 'Yes, says OpenStreetMap' : p.er === 'no' ? 'No, says OpenStreetMap' + (k === 'now' || k === 'unsure' ? ': call first' : '') : 'Not known here: call first']);
    out.push(['In an emergency', country === 'CH' ? 'Call 112, or 144 for an ambulance' : country === 'ON' ? 'Call 911 (or 112 from a mobile phone)' : 'Call 911']);
    if (k === 'special') out.push(['Care', 'It may not treat injuries. It is marked because no hospital, urgent care or ordinary clinic was found near it.']);
    else if (k === 'unsure') out.push(['Care', 'It may not treat injuries.']);
    out.push(['Hours', 'Not on record here']);
    return out;
  }
  root.MEDICAL = { WORDS: WORDS, NEAR: NEAR, kind: kind, strange: function (name) { return strange(plain(name)); }, sort: sort, sites: sites, search: search, says: says, ready: ready, late: late, learn: learn };
  if (typeof module === 'object') module.exports = root.MEDICAL;
})(typeof window === 'object' ? window : this);
