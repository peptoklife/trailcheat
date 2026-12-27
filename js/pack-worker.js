'use strict';

// Adler-32 of the ASCII JSON up to the comma before the checksum.
function checksum(text, end) {
  var a = 1, b = 0;
  for (var i = 0; i < end; i++) {
    a += text.charCodeAt(i);
    b += a;
    // Even with 16-bit characters, 4096 additions keep b below 2^40.
    if ((i & 4095) === 4095) {
      a %= 65521;
      b %= 65521;
    }
  }
  return (b % 65521) * 65536 + a % 65521;
}

self.onmessage = function (event) {
  var text = event.data[0], name = event.data[1], digest = event.data[2];
  var data = JSON.parse(text);
  if (data.length !== 9 || data[0] !== 2 || data[1] !== name || !(data[2] > 0) ||
      !Array.isArray(data[6]) || !digest || data[7] !== digest ||
      checksum(text, text.lastIndexOf(',')) !== data[8]) {
    self.postMessage(null);
    return;
  }
  self.postMessage(data);
};
