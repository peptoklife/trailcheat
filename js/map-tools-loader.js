/* Start optional tools after the first map frame. Their script tags remain
   in map.html so the offline saver and the size estimator see every file. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var sources = document.querySelectorAll('script[type="application/x-trailcheat-tool"][src]');
  var loading = null, requested = null;
  var buttons = '#tool-plan, #tool-weather, #tool-radar, #tool-sun';
  function load() {
    if (loading) return loading;
    var tasks = Array.from(sources, function (tag) {
      return new Promise(function (resolve) {
        var script = document.createElement('script');
        script.async = false;
        script.onload = function () { resolve(true); };
        script.onerror = function () { resolve(false); };
        script.src = tag.src;
        document.head.appendChild(script);
      });
    });
    loading = Promise.all(tasks).then(function (results) {
      B.toolsReady = results.every(Boolean);
      document.removeEventListener('click', early, true);
      if (!B.toolsReady) B.toast('Some tools did not load. Check your signal and reload the map.', true);
      if (requested && requested.isConnected && B.toolsReady) requested.click();
      return B.toolsReady;
    });
    return loading;
  }
  function early(event) {
    var button = event.target.closest(buttons);
    if (!button) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    requested = button;
    B.toast('Loading map tools…');
    load();
  }
  B.loadTools = load;
  document.addEventListener('click', early, true);
  if (/^#trip=/.test(location.hash) || B.map.isStyleLoaded()) load();
  else B.map.once('render', load);
})();
