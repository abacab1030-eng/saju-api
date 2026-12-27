/* 사주날씨 v0.5.5.1 서비스 워커 — 오프라인 정적 자산 캐시 + 영상 Range(206) 지원 */
var CACHE = "saju-weather-v0.5.5.1";
var PRECACHE = ["./", "./index.html", "./config.js", "./favicon.svg", "./manifest.json", "./assets/icon-192.png", "./assets/icon-512.png", "./assets/apple-touch-icon.png", "./assets/emperor.webp", "./assets/emperor-loop.mp4", "./assets/zodiac/rat.webp", "./assets/zodiac/ox.webp", "./assets/zodiac/tiger.webp", "./assets/zodiac/rabbit.webp", "./assets/zodiac/dragon.webp", "./assets/zodiac/snake.webp", "./assets/zodiac/horse.webp", "./assets/zodiac/goat.webp", "./assets/zodiac/monkey.webp", "./assets/zodiac/rooster.webp", "./assets/zodiac/dog.webp", "./assets/zodiac/pig.webp", "./assets/seasons/spring.webp", "./assets/seasons/summer.webp", "./assets/seasons/autumn.webp", "./assets/seasons/winter.webp", "./assets/seasons/wx/sun.webp", "./assets/seasons/wx/breeze.webp", "./assets/seasons/wx/dust.webp", "./assets/seasons/wx/snow.webp", "./assets/seasons/wx/fog.webp", "./assets/seasons/wx/frost.webp", "./assets/seasons/wx/rain.webp", "./assets/seasons/wx/sprout.webp", "./assets/seasons/wx/cliff.webp", "./assets/cards/dragon-burst.webp", "./assets/cards/dragon-burst.mp4", "./assets/cards/aquarius-angel.webp", "./assets/cards/aquarius-angel.mp4", "./assets/constellation/aquarius.webp", "./assets/constellation/pisces.webp", "./assets/constellation/aries.webp", "./assets/constellation/taurus.webp", "./assets/constellation/gemini.webp", "./assets/constellation/cancer.webp", "./assets/constellation/leo.webp", "./assets/constellation/virgo.webp", "./assets/constellation/libra.webp", "./assets/constellation/scorpio.webp", "./assets/constellation/sagittarius.webp", "./assets/constellation/capricorn.webp", "./assets/zodiac/loop/rat.mp4", "./assets/zodiac/loop/ox.mp4", "./assets/zodiac/loop/tiger.mp4", "./assets/zodiac/loop/rabbit.mp4", "./assets/zodiac/loop/dragon.mp4", "./assets/zodiac/loop/snake.mp4", "./assets/zodiac/loop/horse.mp4", "./assets/zodiac/loop/goat.mp4", "./assets/zodiac/loop/monkey.mp4", "./assets/zodiac/loop/rooster.mp4", "./assets/zodiac/loop/dog.mp4", "./assets/zodiac/loop/pig.mp4"];

self.addEventListener("install", function(e){
  e.waitUntil(caches.open(CACHE).then(function(c){ return c.addAll(PRECACHE); }).then(function(){ return self.skipWaiting(); }));
});
self.addEventListener("activate", function(e){
  e.waitUntil(caches.keys().then(function(keys){
    return Promise.all(keys.filter(function(k){ return k !== CACHE; }).map(function(k){ return caches.delete(k); }));
  }).then(function(){ return self.clients.claim(); }));
});

/* 영상(특히 iOS Safari)은 byte-range(206) 응답을 요구한다.
   캐시에 있는 온전한 응답(200)을 요청한 구간만 잘라 206 Partial Content 로 돌려준다. */
function partialFromHit(req, hit){
  var range = req.headers && req.headers.get ? req.headers.get("range") : null;
  if (!range || !hit || hit.status !== 200) return hit;
  var m = /bytes=(\d*)-(\d*)/.exec(range);
  if (!m) return hit;
  return hit.arrayBuffer().then(function(buf){
    var size = buf.byteLength;
    var start = m[1] ? parseInt(m[1], 10) : 0;
    var end = m[2] ? parseInt(m[2], 10) : size - 1;
    if (isNaN(start) || start < 0) start = 0;
    if (isNaN(end) || end >= size) end = size - 1;
    if (end < start){ start = 0; end = size - 1; }
    var chunk = buf.slice(start, end + 1);
    var type = hit.headers.get("Content-Type") || "application/octet-stream";
    return new Response(chunk, {
      status: 206, statusText: "Partial Content",
      headers: {
        "Content-Type": type,
        "Content-Range": "bytes " + start + "-" + end + "/" + size,
        "Accept-Ranges": "bytes",
        "Content-Length": String(chunk.byteLength),
        "Cache-Control": hit.headers.get("Cache-Control") || "public, max-age=604800"
      }
    });
  }).catch(function(){ return hit; });
}

self.addEventListener("fetch", function(e){
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return; /* API·CDN 요청은 그대로 통과 */
  if (req.mode === "navigate"){
    e.respondWith(fetch(req).then(function(res){
      var cp = res.clone(); caches.open(CACHE).then(function(c){ c.put("./index.html", cp); });
      return res;
    }).catch(function(){ return caches.match("./index.html"); }));
    return;
  }
  var isRange = !!(req.headers && req.headers.get && req.headers.get("range"));
  e.respondWith(caches.match(req).then(function(hit){
    if (hit) return isRange ? partialFromHit(req, hit) : hit;
    return fetch(req).then(function(res){
      /* 부분 응답(206)·오류는 캐시에 넣지 않는다 */
      if (res && res.status === 200 && res.ok){ var cp = res.clone(); caches.open(CACHE).then(function(c){ c.put(req, cp); }); }
      return res;
    });
  }));
});
