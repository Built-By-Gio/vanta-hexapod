// VANTA phone page, served by the camera board at http://<camera ip>/vanta
// Runs MediaPipe pose + hand gestures on the phone, our posture model on top, and sends commands
// back to the camera board, which passes them to the main ESP32 over the UART wire.
const char VANTA_PAGE[] PROGMEM = R"rawhtml(<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>VANTA Vision</title>
<style>
:root{--bg:#0d0f12;--fg:#e8e6e1;--dim:#8a8f98;--line:#262a31;--org:#e8590c;--red:#e5383b;--grn:#2fbf71}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.35 -apple-system,system-ui,sans-serif}
header{display:flex;justify-content:space-between;align-items:baseline;padding:10px 14px;border-bottom:1px solid var(--line)}
h1{margin:0;font-size:18px;letter-spacing:.18em}h1 b{color:var(--org)}
#robot{font:600 13px ui-monospace,monospace;color:var(--dim)}
#view{position:relative;background:#000}canvas{display:block;width:100%;height:auto}
#tag{position:absolute;left:8px;top:8px;font:600 12px ui-monospace,monospace;background:#000a;padding:3px 6px}
#alert{display:none;position:fixed;inset:0;background:var(--red);color:#fff;z-index:9;padding:28px 20px;text-align:center}
#alert h2{font-size:34px;margin:40px 0 10px}#alert p{font-size:17px}
#alert button{margin-top:30px;font-size:20px;padding:16px 28px;border:0;background:#fff;color:var(--red);font-weight:700}
.row{display:flex;gap:8px;padding:10px 14px;flex-wrap:wrap}
button{font:600 15px -apple-system,system-ui;padding:12px 14px;border:1px solid var(--line);background:#171a1f;color:var(--fg);flex:1 1 auto}
button.on{border-color:var(--org);color:var(--org)}
.sec{padding:6px 14px 2px;color:var(--dim);font-size:12px;letter-spacing:.12em;text-transform:uppercase}
table{border-collapse:collapse;margin:0 14px 10px;font-size:14px}td{padding:3px 12px 3px 0}td:first-child{font-size:20px}
#log{font:12px ui-monospace,monospace;color:var(--dim);padding:4px 14px 30px;white-space:pre-wrap}
select{font-size:15px;background:#171a1f;color:var(--fg);border:1px solid var(--line);padding:10px}
</style></head><body>
<header><h1>VAN<b>T</b>A</h1><span id="robot">robot: ?</span></header>
<div id="view"><canvas id="cv" width="640" height="480"></canvas><div id="tag">tap START</div></div>
<div class="row"><button id="start">START</button></div>
<div class="sec">Mode</div>
<div class="row"><button data-m="FOLLOW">Follow</button><button data-m="SEARCH">Search</button><button data-m="OFF">Stop</button></div>
<div class="sec">Hand signals (hold 1 s)</div>
<table>
<tr><td>&#9996;&#65039;</td><td>peace sign: follow me</td></tr>
<tr><td>&#9757;&#65039;</td><td>point up: search</td></tr>
<tr><td>&#9995;</td><td>open palm: stop</td></tr>
<tr><td>&#128077;</td><td>thumbs up: I'm OK (clears an alert)</td></tr>
<tr><td>&#129311;</td><td>rock on: dance</td></tr>
</table>
<div class="sec">Camera</div>
<div class="row"><select id="rot"><option value="0">rotate 0&deg;</option><option value="90">rotate 90&deg;</option><option value="180">rotate 180&deg;</option><option value="270">rotate 270&deg;</option></select><button id="mir">Mirror</button></div>
<div class="sec">Record training data (hold the pose, tap, tap again to stop)</div>
<div class="row"><button data-r="standing">Standing</button><button data-r="sitting">Sitting</button><button data-r="lying">Lying</button><button data-r="arm_up">Arm up</button></div>
<div class="row"><button id="dl">Download recordings (0)</button></div>
<div id="log"></div>
<div id="alert"><h2 id="aT">PERSON DOWN</h2><p id="aP"></p><button id="aOk">I'M OK / CLEAR</button></div>
<script type="module">
import {FilesetResolver, PoseLandmarker, GestureRecognizer} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";
const $ = s => document.querySelector(s), cv = $("#cv"), cx = cv.getContext("2d");
const MP = [0,11,12,13,14,15,16,23,24,25,26,27,28];
const EDGES = [[1,2],[1,3],[3,5],[2,4],[4,6],[1,7],[2,8],[7,8],[7,9],[9,11],[8,10],[10,12]];
const GEST = {Victory:"FOLLOW", Pointing_Up:"SEARCH", Open_Palm:"OFF", Thumb_Up:"OK", ILoveYou:"DANCE"};
let model, pose, hands, running = false, rot = +(localStorage.vRot || 0), mirror = localStorage.vMir == "1";
let robotMode = "?", recLabel = null, recs = [], lastSend = 0, gest = {name: null, t0: 0, fired: 0};
let downT = 0, waveT = 0, alertOn = false, alertSince = 0, lastT = performance.now(), audio;
const wristHist = [];
$("#rot").value = rot; $("#mir").classList.toggle("on", mirror);
const log = m => { const l = $("#log"); l.textContent = (new Date().toLocaleTimeString() + " " + m + "\n" + l.textContent).slice(0, 3000); };
const send = c => fetch("/vanta/cmd?c=" + encodeURIComponent(c)).catch(() => {});

function mlp(x) {
  let h = x.map((v, i) => (v - model.mu[i]) / model.sd[i]);
  model.layers.forEach(([W, b], li) => {
    const o = b.slice();
    for (let i = 0; i < h.length; i++) { const hi = h[i]; if (hi) for (let j = 0; j < o.length; j++) o[j] += hi * W[i][j]; }
    h = li < model.layers.length - 1 ? o.map(v => Math.max(v, 0)) : o;
  });
  const m = Math.max(...h), e = h.map(v => Math.exp(v - m)), s = e.reduce((a, b) => a + b);
  return e.map(v => v / s);
}
// same maths as train/features.py
function feats(k) {
  const hip = [(k[7][0] + k[8][0]) / 2, (k[7][1] + k[8][1]) / 2], sh = [(k[1][0] + k[2][0]) / 2, (k[1][1] + k[2][1]) / 2];
  const xs = k.map(p => p[0]), ys = k.map(p => p[1]);
  const sx = Math.max(Math.max(...xs) - Math.min(...xs), 1e-3), sy = Math.max(Math.max(...ys) - Math.min(...ys), 1e-3), sc = Math.max(sx, sy);
  const f = [];
  k.forEach(p => f.push((p[0] - hip[0]) / sc, (p[1] - hip[1]) / sc));
  let tx = sh[0] - hip[0], ty = sh[1] - hip[1], n = Math.hypot(tx, ty) + 1e-6;
  f.push(tx / n, ty / n, sy / (sx + sy));
  return {f, sx, sy, cx: (Math.max(...xs) + Math.min(...xs)) / 2};
}

async function init() {
  $("#tag").textContent = "loading models...";
  model = await (await fetch("/vanta/model.json")).json();
  const fs = await FilesetResolver.forVisionTasks("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm");
  const mk = async (Cls, url, extra, dev) => Cls.createFromOptions(fs, Object.assign({baseOptions: {modelAssetPath: url, delegate: dev}, runningMode: "VIDEO"}, extra));
  for (const dev of ["GPU", "CPU"]) {
    try {
      pose = await mk(PoseLandmarker, "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task", {numPoses: 3}, dev);
      hands = await mk(GestureRecognizer, "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task", {numHands: 2}, dev);
      log("models ready (" + dev + ")"); break;
    } catch (e) { log(dev + " failed: " + e.message); }
  }
}

async function grab() {
  const r = await fetch("/capture?t=" + Date.now(), {cache: "no-store"});
  const bmp = await createImageBitmap(await r.blob());
  const side = rot % 180 ? [bmp.height, bmp.width] : [bmp.width, bmp.height];
  if (cv.width != side[0] || cv.height != side[1]) { cv.width = side[0]; cv.height = side[1]; }
  cx.save(); cx.translate(cv.width / 2, cv.height / 2); cx.rotate(rot * Math.PI / 180); if (mirror) cx.scale(-1, 1);
  cx.drawImage(bmp, -bmp.width / 2, -bmp.height / 2); cx.restore(); bmp.close();
}

function people(res) {
  const W = cv.width, H = cv.height;
  return (res.landmarks || []).map(lm => {
    const k = MP.map(i => [lm[i].x * W, lm[i].y * H]);
    const vis = [11, 12, 23, 24].reduce((a, i) => a + (lm[i].visibility ?? 1), 0) / 4;
    const {f, sx, sy, cx: mx} = feats(k), p = mlp(f), ci = p.indexOf(Math.max(...p));
    return {k, p, cls: model.classes[ci], conf: p[ci], vis, x: mx / W * 2 - 1, s: Math.max(sx / W, sy / H)};
  }).filter(q => q.vis > 0.4);
}

function waving(q, dt) {
  // a wrist above the shoulders, swinging side to side
  const sc = Math.max(q.s, 0.05), up = [5, 6].filter(i => q.k[i][1] < Math.min(q.k[1][1], q.k[2][1]));
  if (!up.length) { wristHist.length = 0; return false; }
  wristHist.push({t: performance.now(), x: q.k[up[0]][0] / cv.width / sc});
  while (wristHist.length && performance.now() - wristHist[0].t > 1500) wristHist.shift();
  let turns = 0, lo = 1e9, hi = -1e9;
  for (let i = 1; i < wristHist.length; i++) {
    lo = Math.min(lo, wristHist[i].x); hi = Math.max(hi, wristHist[i].x);
    if (i > 1 && Math.sign(wristHist[i].x - wristHist[i - 1].x) != Math.sign(wristHist[i - 1].x - wristHist[i - 2].x)) turns++;
  }
  return turns >= 2 && hi - lo > 0.15;
}

function draw(ps) {
  ps.forEach(q => {
    const c = q.cls == "lying" ? "#e5383b" : q.cls == "arm_up" ? "#f4a261" : "#2fbf71";
    cx.strokeStyle = c; cx.lineWidth = 3;
    EDGES.forEach(([a, b]) => { cx.beginPath(); cx.moveTo(...q.k[a]); cx.lineTo(...q.k[b]); cx.stroke(); });
    cx.fillStyle = c; cx.font = "bold 16px system-ui"; cx.fillText(q.cls + " " + (q.conf * 100 | 0) + "%", q.k[0][0] + 6, q.k[0][1] - 8);
  });
}

function beep() {
  if (!audio) return;
  const o = audio.createOscillator(), g = audio.createGain();
  o.frequency.value = 880; o.connect(g); g.connect(audio.destination); g.gain.value = 0.3;
  o.start(); o.stop(audio.currentTime + 0.25);
}

function raise(kind) {
  if (alertOn) return;
  alertOn = true; alertSince = performance.now();
  $("#aT").textContent = kind == "DOWN" ? "PERSON DOWN" : "SOMEONE WAVING FOR HELP";
  $("#aP").textContent = "VANTA spotted this at " + new Date().toLocaleTimeString() + ". It's within Wi-Fi range of this phone.";
  $("#alert").style.display = "block";
  send("ALERT " + kind);
  log("ALERT " + kind);
  try { speechSynthesis.speak(new SpeechSynthesisUtterance(kind == "DOWN" ? "Person down detected" : "Someone is waving for help")); } catch (e) {}
}
function clearAlert() { alertOn = false; downT = waveT = 0; $("#alert").style.display = "none"; send("OK"); }

function gestures(res) {
  const now = performance.now();
  let best = null;
  (res.gestures || []).forEach(g => { const c = g[0]; if (c && GEST[c.categoryName] && c.score > 0.6 && (!best || c.score > best.score)) best = c; });
  const name = best ? best.categoryName : null;
  if (name != gest.name) { gest.name = name; gest.t0 = now; return; }
  if (!name || now - gest.t0 < 1000 || now - gest.fired < 2500) return;
  gest.fired = now;
  const what = GEST[name];
  log("hand signal: " + name + " -> " + what);
  if (what == "OK") clearAlert();
  else if (what == "DANCE") send("DANCE");
  else send("MODE " + what);
}

async function loop() {
  if (!running) return;
  try {
    await grab();
    const now = performance.now(), dt = (now - lastT) / 1000; lastT = now;
    const ps = people(pose.detectForVideo(cv, now));
    gestures(hands.recognizeForVideo(cv, now));
    draw(ps);
    const lying = ps.filter(q => q.cls == "lying" && q.conf > 0.7);
    const big = ps.slice().sort((a, b) => b.s - a.s)[0];
    downT = lying.length ? downT + dt : Math.max(0, downT - dt * 2);
    waveT = big && waving(big, dt) ? waveT + dt : Math.max(0, waveT - dt);
    if (downT > 3) raise("DOWN"); else if (waveT > 1.5) raise("WAVE");
    if (alertOn && now - alertSince > 1000 && ((now / 1000) | 0) % 2 == 0) beep();
    if (recLabel && big) { recs.push({label: recLabel, k: big.k.map(p => [+p[0].toFixed(1), +p[1].toFixed(1)]), w: cv.width, h: cv.height}); $("#dl").textContent = "Download recordings (" + recs.length + ")"; }
    if (now - lastSend > 200 && robotMode != "OFF" && robotMode != "?") {
      lastSend = now;
      const searching = robotMode == "SEARCH" || robotMode == "APPROACH";
      const t = searching && lying.length ? lying.sort((a, b) => b.s - a.s)[0] : big;
      send(t ? "T " + t.x.toFixed(2) + " " + t.s.toFixed(2) + " " + (t.cls == "lying" ? "D" : "P") : "T LOST");
    }
    $("#tag").textContent = ps.length ? ps.length + " person" + (ps.length > 1 ? "s" : "") + (gest.name ? " · " + gest.name : "") : "no one in view";
  } catch (e) { log("frame error: " + e.message); await new Promise(r => setTimeout(r, 500)); }
  requestAnimationFrame(loop);
}

async function poll() {
  try {
    const s = await (await fetch("/vanta/state", {cache: "no-store"})).json();
    robotMode = s.mode;
    $("#robot").textContent = "robot: " + s.mode + (s.last ? " · " + s.last : "");
    document.querySelectorAll("[data-m]").forEach(b => b.classList.toggle("on", b.dataset.m == s.mode || (b.dataset.m == "SEARCH" && s.mode == "APPROACH")));
    if (s.last == "FOUND" && !alertOn) raise("DOWN");
  } catch (e) { $("#robot").textContent = "robot: no link"; }
  setTimeout(poll, 1000);
}

$("#start").onclick = async () => {
  if (running) { running = false; $("#start").textContent = "START"; return; }
  audio = audio || new (window.AudioContext || window.webkitAudioContext)();   // phones only allow sound after a tap
  if (!pose) await init();
  running = true; $("#start").textContent = "PAUSE"; loop();
};
document.querySelectorAll("[data-m]").forEach(b => b.onclick = () => send("MODE " + b.dataset.m));
document.querySelectorAll("[data-r]").forEach(b => b.onclick = () => {
  recLabel = recLabel == b.dataset.r ? null : b.dataset.r;
  document.querySelectorAll("[data-r]").forEach(x => x.classList.toggle("on", x.dataset.r == recLabel));
});
$("#rot").onchange = e => { rot = +e.target.value; localStorage.vRot = rot; };
$("#mir").onclick = () => { mirror = !mirror; localStorage.vMir = mirror ? "1" : "0"; $("#mir").classList.toggle("on", mirror); };
$("#aOk").onclick = clearAlert;
$("#dl").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(recs)], {type: "application/json"}));
  a.download = "vanta_data_" + Date.now() + ".json"; a.click();
};
poll();
</script></body></html>)rawhtml";
