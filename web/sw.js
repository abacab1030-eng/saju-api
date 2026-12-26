/* 사주날씨 v0.5.5 서비스 워커 — 오프라인 정적 자산 캐시 */
var CACHE = "saju-weather-v0.5.5";
var PRECACHE = ["./", "./index.html", "./config.js", "./favicon.svg", "./manifest.json", "./assets/icon-192.png", "./assets/icon-512.png", "./assets/apple-touch-icon.png", "./assets/emperor.webp", "./assets/emperor-loop.mp4", "./assets/zodiac/rat.webp", "./assets/zodiac/ox.webp", "./assets/zodiac/tiger.webp", "./assets/zodiac/rabbit.webp", "./assets/zodiac/dragon.webp", "./assets/zodiac/snake.webp", "./assets/zodiac/horse.webp", "./assets/zodiac/goat.webp", "./assets/zodiac/monkey.webp", "./assets/zodiac/rooster.webp", "./assets/zodiac/dog.webp", "./assets/zodiac/pig.webp", "./assets/seasons/spring.webp", "./assets/seasons/summer.webp", "./assets/seasons/autumn.webp", "./assets/seasons/winter.webp", "./assets/zodiac/loop/rat.mp4", "./assets/zodiac/loop/ox.mp4", "./assets/zodiac/loop/tiger.mp4", "./assets/zodiac/loop/rabbit.mp4", "./assets/zodiac/loop/dragon.mp4", "./assets/zodiac/loop/snake.mp4", "./assets/zodiac/loop/horse.mp4", "./assets/zodiac/loop/goat.mp4", "./assets/zodiac/loop/monkey.mp4", "./assets/zodiac/loop/rooster.mp4", "./assets/zodiac/loop/dog.mp4", "./assets/zodiac/loop/pig.mp4"];
self.addEventListener("install", function(e){
  e.waitUntil(caches.open(CACHE).then(function(c){ return c.addAll(PRECACHE); }).then(function(){ return self.skipWaiting(); }));
});
self.addEventListener("activate", function(e){
  e.waitUntil(caches.keys().then(function(keys){
    return Promise.all(keys.filter(function(k){ return k !== CACHE; }).map(function(k){ return caches.delete(k); }));
  }).then(function(){ return self.clients.claim(); }));
});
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
  e.respondWith(caches.match(req).then(function(hit){
    if (hit) return hit;
    return fetch(req).then(function(res){
      if (res && res.ok){ var cp = res.clone(); caches.open(CACHE).then(function(c){ c.put(req, cp); }); }
      return res;
    });
  }));
});
