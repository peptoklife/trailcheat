/* Trailcheat app: first line of the trip planner's worker. A worker has no way to the saved files, so it asks the page (web/app.js) for them. */
'use strict';
(function () {
  var waiting = {}, last = 0;
  self.addEventListener('message', function (e) {
    var d = e.data, w = d && d.trailAnswer && waiting[d.trailAnswer];
    if (!d || !d.trailAnswer) return;
    e.stopImmediatePropagation();              // not for the planner
    if (!w) return;
    delete waiting[d.trailAnswer];
    if (d.failed) w.no(new TypeError('no answer')); else w.yes(new Response(d.body, { status: d.status, headers: { 'Content-Type': 'application/json' } }));
  });
  self.fetch = function (url) {
    return new Promise(function (yes, no) {
      waiting[++last] = { yes: yes, no: no };
      self.postMessage({ trailAsk: last, url: String(url) });
    });
  };
})();
