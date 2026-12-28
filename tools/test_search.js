// Ski areas in Search: "Mount" and "Mt." are one word, and a state's letters still work.   node tools/test_search.js
const fs = require('fs'), path = require('path'), src = fs.readFileSync(path.join(__dirname, '..', 'js', 'map.js'), 'utf8');
const take = name => src.match(new RegExp('\\n  function ' + name + '\\([^]*?\\n(?=  (function|var|//))'))[0];
const hasAll = new Function(take('bare') + take('hasAll') + 'return hasAll;')();
const cases = [['Mount Shasta Ski Park', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['Mt Shasta', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['mt. shasta ski', 'Mt. Shasta Ski Park', 'California', 'CA', true],
  ['big sky mt', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, MT', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, Montana', 'Big Sky', 'Montana', 'MT', true], ['mount', 'Big Sky', 'Montana', 'MT', false], ['Mount Shasta', 'Mt. Baldy', 'California', 'CA', false]];
cases.forEach(([text, name, state, code, want]) => { if (hasAll(text, name + ' ski area resort lift skiing ' + state, code) !== want) throw new Error(text + ' / ' + name); });
if (!src.includes("hasAll(text, s.name + ' ski area")) throw new Error('the search for ski areas does not use it');
console.log(`search: ${cases.length} of ${cases.length} cases right`);
