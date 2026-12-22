#pragma once
#include <pgmspace.h>

static const char WEB_DASHBOARD_HTML[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html lang="da">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1"/>
<title>Hama Farvesorterer — Live Dashboard</title>
<style>
:root{--bg:#0e1116;--surf:#161b22;--surf2:#1d242e;--brd:#2c3543;--txt:#e6edf3;--mut:#9aa7b8;--acc:#38bdf8;--ok:#22c55e;--warn:#f59e0b;--err:#ef4444;--mono:ui-monospace,Menlo,Consolas,monospace;--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}
body{margin:0;font-family:var(--sans);background:var(--bg);color:var(--txt);line-height:1.4;-webkit-tap-highlight-color:transparent}
.wrap{max-width:1040px;margin:0 auto;padding:12px}
header{position:sticky;top:0;z-index:20;background:rgba(14,17,22,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--brd)}
.hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:10px 12px;max-width:1040px;margin:0 auto}
.brand{font-weight:700;font-size:1rem;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.pill-status{font-family:var(--mono);font-size:.72rem;padding:3px 9px;border-radius:999px;border:1px solid var(--brd);background:var(--surf2);color:var(--mut)}
.pill-status.ok{color:#4ade80;border-color:rgba(34,197,94,.45);background:rgba(34,197,94,.12)}
.pill-status.warn{color:#fbbf24;border-color:rgba(245,158,11,.45);background:rgba(245,158,11,.12)}
.wifi-sub{font-size:.74rem;color:var(--mut);font-family:var(--mono)}
.card{background:var(--surf);border:1px solid var(--brd);border-radius:12px;padding:14px;margin-bottom:12px}
.card h2{margin:0 0 10px;font-size:.98rem;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:12px}
@media(max-width:600px){.stats{grid-template-columns:repeat(2,1fr)}}
.stat{background:var(--surf);border:1px solid var(--brd);border-radius:10px;padding:10px 12px}
.stat-lbl{font-size:.74rem;color:var(--mut)}
.stat-val{font-size:1.35rem;font-weight:700;font-family:var(--mono);margin-top:2px}
.stat-val[data-state="FEEDING"],.stat-val[data-state="MEASURING"],.stat-val[data-state="MOVING_XY"],.stat-val[data-state="DROPPING"]{color:var(--ok)}
.stat-val[data-state="PAUSED_JAM"],.stat-val[data-state="ERROR"],.stat-val[data-state="FEED_STARVED"],.stat-val[data-state="FEED_BLOCKED"]{color:var(--err)}
.stat-val[data-state="HOMING"]{color:var(--warn)}
.alarm{display:none;background:rgba(239,68,68,.16);border:1px solid rgba(239,68,68,.55);color:#fecaca;border-radius:10px;padding:10px 12px;margin-bottom:12px;font-weight:700}
.alarm.show{display:block}
.btns{display:flex;flex-wrap:wrap;gap:8px}
button{font-family:inherit;font-size:.86rem;font-weight:600;border-radius:9px;border:1px solid var(--brd);background:var(--surf2);color:var(--txt);padding:9px 13px;cursor:pointer;transition:.12s}
button:active{transform:scale(.97)}
button:hover{border-color:var(--acc)}
.btn-start{background:#16a34a;border-color:#22c55e;color:#fff}
.btn-stop{background:#dc2626;border-color:#ef4444;color:#fff}
.btn-acc{background:#0284c7;border-color:#38bdf8;color:#fff}
.btn-on{background:rgba(245,158,11,.2);border-color:var(--warn);color:#fde68a}
.btn-sm{padding:6px 10px;font-size:.78rem}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:780px){.grid2{grid-template-columns:1fr}}
.slider-row{margin-bottom:10px}
.slider-top{display:flex;justify-content:space-between;font-size:.84rem;margin-bottom:4px}
.slider-top span:last-child{font-family:var(--mono);color:var(--acc)}
input[type=range]{width:100%;accent-color:var(--acc)}
.spec-wrap{display:grid;grid-template-columns:repeat(8,1fr);gap:6px;height:132px;align-items:end;margin:8px 0 10px}
.bar-col{display:flex;flex-direction:column;align-items:center;height:100%}
.bar-val{font-family:var(--mono);font-size:.66rem;color:var(--mut);margin-bottom:3px}
.bar-track{flex:1;width:100%;background:#0b0e13;border:1px solid var(--brd);border-radius:6px;display:flex;align-items:flex-end;overflow:hidden}
.bar-fill{width:100%;border-radius:4px 4px 0 0;transition:height .2s ease}
.bar-lbl{font-family:var(--mono);font-size:.68rem;margin-top:4px;text-align:center}
.bar-lbl span{display:block;font-size:.6rem;color:var(--mut)}
.match-row{display:flex;align-items:center;gap:10px;background:var(--surf2);border:1px solid var(--brd);border-radius:9px;padding:8px 10px}
.big-swatch{width:34px;height:34px;border-radius:8px;border:1px solid rgba(255,255,255,.2);flex-shrink:0;background:#334155}
.match-title{font-weight:700;font-size:.9rem}
.match-meta{font-family:var(--mono);font-size:.73rem;color:var(--mut)}
.bin-grid{display:grid;grid-template-columns:repeat(6,1fr);gap:6px}
@media(max-width:640px){.bin-grid{grid-template-columns:repeat(3,1fr)}}
.bin-cell{padding:7px;text-align:left;display:flex;flex-direction:column;gap:4px;background:#12171f;border:1px solid var(--brd);border-radius:8px}
.bin-cell.bin-unk{border-style:dashed;border-color:rgba(245,158,11,.55)}
.bin-cell.bin-sel{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc);background:#162230}
.bin-top{display:flex;justify-content:space-between;align-items:center;font-family:var(--mono);font-size:.72rem}
.bin-id{color:var(--mut)}
.bin-cnt{font-weight:700;color:var(--txt);background:rgba(255,255,255,.07);padding:1px 5px;border-radius:5px}
.bin-mid{display:flex;align-items:center;gap:5px;min-width:0}
.swatch{width:13px;height:13px;border-radius:4px;border:1px solid rgba(255,255,255,.25);flex-shrink:0}
.bin-name{font-size:.74rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--txt)}
@keyframes dropPulse{0%{box-shadow:0 0 0 0 rgba(56,189,248,.85);background:#1d354d}100%{box-shadow:0 0 0 10px rgba(56,189,248,0)}}
.bin-cell.pulse{animation:dropPulse .75s ease-out}
.sel-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:10px;padding-top:10px;border-top:1px solid var(--brd)}
input[type=text],input[type=password]{background:#0b0e13;border:1px solid var(--brd);color:var(--txt);border-radius:8px;padding:8px 10px;font-size:.86rem}
.log-box{background:#0b0e13;border:1px solid var(--brd);border-radius:8px;height:170px;overflow-y:auto;padding:8px;font-family:var(--mono);font-size:.75rem;margin-bottom:8px}
.log-line.tx{color:#7dd3fc}.log-line.rx{color:#cbd5e1}.log-line.err{color:#fca5a5}
.cli-form{display:flex;gap:8px}.cli-form input{flex:1}
.modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:50;align-items:center;justify-content:center;padding:16px}
.modal.open{display:flex}
.modal-box{background:var(--surf);border:1px solid var(--brd);border-radius:14px;padding:18px;width:100%;max-width:380px}
.modal-box h3{margin:0 0 8px;font-size:1.05rem}
.field{margin-bottom:10px}.field label{display:block;font-size:.8rem;color:var(--mut);margin-bottom:4px}.field input{width:100%}
</style>
</head>
<body>
<header>
  <div class="hdr">
    <div class="brand">
      <span>Hama Farvesorterer</span>
      <span class="pill-status" id="connBadge">Forbinder...</span>
    </div>
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
      <span class="wifi-sub" id="wifiInfo">AP: HamaSorter · 192.168.4.1</span>
      <button type="button" class="btn-sm" onclick="openWifiModal()">Wi-Fi opsætning</button>
    </div>
  </div>
</header>

<div class="wrap">
  <div class="stats">
    <div class="stat"><div class="stat-lbl">Sorterede i alt</div><div class="stat-val" id="stTotal">0</div></div>
    <div class="stat"><div class="stat-lbl">Perler / min</div><div class="stat-val" id="stBpm">0</div></div>
    <div class="stat"><div class="stat-lbl">Ukendte (#35)</div><div class="stat-val" id="stUnk">0</div></div>
    <div class="stat"><div class="stat-lbl">Aktuel tilstand</div><div class="stat-val" id="stState" data-state="IDLE">Idle</div></div>
  </div>

  <div class="alarm" id="feedAlarm">Føder tom/blokeret</div>

  <div class="card">
    <h2>Hurtig styring</h2>
    <div class="btns">
      <button type="button" class="btn-start" onclick="sendCmd('start')">Start sortering</button>
      <button type="button" class="btn-stop" onclick="sendCmd('stop')">Stop</button>
      <button type="button" class="btn-acc" onclick="sendCmd('home')">Home X/Y</button>
      <button type="button" onclick="sendCmd('diag')">Kør Diagnostik</button>
      <button type="button" onclick="sendCmd('read')">Læs sensor</button>
      <button type="button" onclick="sendCmd('wheel unjam')">Unjam hjul</button>
      <button type="button" id="btnLed" onclick="toggleLed()">LED: FRA</button>
    </div>
  </div>

  <div class="grid2">
    <div class="card">
      <h2><span>Skålføder (Modul 1)</span><span class="wifi-sub" id="bowlState">SLUKKET</span></h2>
      <div class="slider-row">
        <div class="slider-top"><span>Frekvens (50–120 Hz)</span><span id="bowlHzVal">80.0 Hz</span></div>
        <input type="range" id="bowlHz" min="50" max="120" step="0.5" value="80"/>
      </div>
      <div class="slider-row">
        <div class="slider-top"><span>Amplitude (0–100 %)</span><span id="bowlAmpVal">55 %</span></div>
        <input type="range" id="bowlAmp" min="0" max="100" step="1" value="55"/>
      </div>
      <div class="btns">
        <button type="button" class="btn-acc" onclick="applyBowl()">Anvend (bowl)</button>
        <button type="button" onclick="sendCmd('bowl off')">Sluk skål</button>
      </div>
      <div style="font-size:.74rem;color:var(--mut);margin-top:8px">Firmware klemmer automatisk til 60–120 Hz og maks 90 % amplitude for spolebeskyttelse.</div>
      <div class="match-meta" id="feedMeta" style="margin-top:8px">Føder-sensor: afventer...</div>
      <div class="btns" style="margin-top:8px">
        <button type="button" class="btn-sm" onclick="sendCmd('feed sensor')">Læs føder-sensor</button>
        <button type="button" class="btn-sm" onclick="sendCmd('feed shake')">Ryst (shake)</button>
        <button type="button" class="btn-sm" onclick="sendCmd('feed sweep')">Sweep 60–120 Hz</button>
      </div>
    </div>

    <div class="card">
      <h2><span>Live AS7341 8-Kanals Spektrum</span><button type="button" class="btn-sm" onclick="sendCmd('read')">Mål nu</button></h2>
      <div class="spec-wrap" id="specBars"></div>
      <div class="match-row">
        <div class="big-swatch" id="curSwatch"></div>
        <div>
          <div class="match-title" id="curMatch">Afventer måling...</div>
          <div class="match-meta" id="curMeta">Tryk "Læs sensor" eller start sortering</div>
        </div>
      </div>
    </div>
  </div>

  <div class="card">
    <h2><span>6×6 Farvebakke-gitter (36 bakker · #35 = Ukendt)</span><span class="wifi-sub">Tryk på en bakke for styring/kalibrering</span></h2>
    <div class="bin-grid" id="binGrid"></div>
    <div class="sel-bar">
      <span class="swatch" id="selSwatch" style="width:18px;height:18px"></span>
      <strong id="selTitle">Bakke #0</strong>
      <button type="button" class="btn-acc btn-sm" onclick="sendCmd('bin '+selectedBin)">Kør XY til bakke</button>
      <input type="text" id="calName" placeholder="Farvenavn (fx Rød)" style="max-width:160px"/>
      <button type="button" class="btn-start btn-sm" onclick="calSelected()">Kalibrér bakke</button>
    </div>
  </div>

  <details class="card">
    <summary style="cursor:pointer;font-weight:700;font-size:.95rem">Kommandolog &amp; manuel CLI</summary>
    <div style="margin-top:10px">
      <div class="log-box" id="logBox"></div>
      <form class="cli-form" id="cliForm">
        <input type="text" id="cliIn" placeholder="Skriv CLI-kommando (fx status, diag, cal list, bin 5)..."/>
        <button type="submit" class="btn-acc">Send</button>
        <button type="button" onclick="$('logBox').innerHTML=''">Ryd</button>
      </form>
    </div>
  </details>
</div>

<div class="modal" id="wifiModal" onclick="if(event.target===this)closeWifiModal()">
  <div class="modal-box">
    <h3>Wi-Fi opsætning</h3>
    <p style="font-size:.82rem;color:var(--mut);margin:0 0 12px">Forbind til dit hjemme-Wi-Fi (<code>http://hamasorter.local</code>), eller nulstil til lokalt AP <code>HamaSorter</code> (<code>192.168.4.1</code>).</p>
    <div class="field"><label>Wi-Fi navn (SSID)</label><input type="text" id="wfSsid" placeholder="Dit Wi-Fi netværk"/></div>
    <div class="field"><label>Adgangskode</label><input type="password" id="wfPass" placeholder="Adgangskode"/></div>
    <div class="btns" style="justify-content:space-between;margin-top:12px">
      <button type="button" class="btn-start" onclick="saveWifi(false)">Gem &amp; forbind</button>
      <button type="button" onclick="saveWifi(true)">Glem Wi-Fi (AP)</button>
      <button type="button" onclick="closeWifiModal()">Luk</button>
    </div>
  </div>
</div>

<script>

const HAMA_DEFAULTS = [
  ["Hvid","#f8fafc"],["Creme","#fef3c7"],["Gul","#facc15"],["Orange","#f97316"],["Rød","#dc2626"],["Pink","#f472b6"],
  ["Lilla","#9333ea"],["Mørk blå","#1d4ed8"],["Lyseblå","#38bdf8"],["Grøn","#16a34a"],["Lysegrøn","#84cc16"],["Brun","#92400e"],
  ["Grå","#64748b"],["Sort","#1e293b"],["Bordeaux","#881337"],["Pastel gul","#fde68a"],["Pastel rød","#fca5a5"],["Pastel lilla","#d8b4fe"],
  ["Pastel blå","#93c5fd"],["Pastel grøn","#86efac"],["Pastel pink","#fbcfe8"],["Turkis","#14b8a6"],["Petrol","#0f766e"],["Oliven","#65a30d"],
  ["Sand","#d6c29f"],["Karamel","#b45309"],["Fersken","#fdba74"],["Koral","#fb7185"],["Magenta","#db2777"],["Lavendel","#a78bfa"],
  ["Kongeblå","#2563eb"],["Mint","#34d399"],["Lime","#a3e635"],["Neon gul","#eaff00"],["Neon orange","#ff6b00"],["Ukendt","#475569"]
];
const CHANNELS = [
  {k:"F1",nm:"415",c:"#7c3aed"},{k:"F2",nm:"445",c:"#3b82f6"},{k:"F3",nm:"480",c:"#06b6d4"},{k:"F4",nm:"515",c:"#10b981"},
  {k:"F5",nm:"555",c:"#84cc16"},{k:"F6",nm:"590",c:"#eab308"},{k:"F7",nm:"630",c:"#f97316"},{k:"F8",nm:"680",c:"#ef4444"}
];
const STATE_DA = {
  IDLE:"Idle", HOMING:"Homing", FEEDING:"Kører", MEASURING:"Måler",
  MOVING_XY:"Flytter XY", DROPPING:"Dropper", PAUSED_JAM:"Jam-pause",
  FEED_STARVED:"Føder tom/blokeret", FEED_BLOCKED:"Blokering M1→M2", ERROR:"Fejl"
};

let selectedBin = 0;
let lastDropSeq = 0;
let ledOn = false;
let polling = false;
let sliderDirty = false;
const bins = HAMA_DEFAULTS.map((d, i) => ({ id: i, name: d[0], color: d[1], count: 0, cal: false }));

const $ = (id) => document.getElementById(id);

function normToRgb(n) {
  if (!n || n.length < 8) return "#334155";
  const r = Math.min(1, n[5]*0.35 + n[6]*0.85 + n[7]*0.95);
  const g = Math.min(1, n[2]*0.25 + n[3]*0.80 + n[4]*0.95 + n[5]*0.45);
  const b = Math.min(1, n[0]*0.80 + n[1]*0.95 + n[2]*0.55);
  const mx = Math.max(r, g, b, 0.001);
  const s = (v) => Math.round(Math.pow(v / mx, 0.85) * 235);
  return "rgb(" + s(r) + "," + s(g) + "," + s(b) + ")";
}

function addLog(prefix, text, cls) {
  const el = $("logBox");
  const t = new Date().toTimeString().slice(0, 8);
  const line = document.createElement("div");
  line.className = "log-line " + (cls || "");
  line.textContent = "[" + t + "] " + prefix + " " + text;
  el.appendChild(line);
  while (el.children.length > 120) el.removeChild(el.firstChild);
  el.scrollTop = el.scrollHeight;
}

function initSpectrum() {
  const box = $("specBars");
  box.innerHTML = CHANNELS.map((ch, i) =>
    '<div class="bar-col">' +
      '<div class="bar-val" id="bv'+i+'">0.00</div>' +
      '<div class="bar-track"><div class="bar-fill" id="bf'+i+'" style="background:'+ch.c+';height:2%"></div></div>' +
      '<div class="bar-lbl">'+ch.k+'<span>'+ch.nm+'</span></div>' +
    '</div>'
  ).join("");
}

function renderGrid() {
  const g = $("binGrid");
  g.innerHTML = bins.map((b) =>
    '<button type="button" class="bin-cell' +
      (b.id === 35 ? ' bin-unk' : '') +
      (b.id === selectedBin ? ' bin-sel' : '') +
      '" id="bin'+b.id+'" onclick="selectBin('+b.id+')">' +
      '<div class="bin-top"><span class="bin-id">#'+b.id+'</span><span class="bin-cnt" id="bc'+b.id+'">'+b.count+'</span></div>' +
      '<div class="bin-mid"><span class="swatch" id="bs'+b.id+'" style="background:'+b.color+'"></span><span class="bin-name" id="bn'+b.id+'">'+b.name+'</span></div>' +
    '</button>'
  ).join("");
  updateSelectedPanel();
}

function selectBin(id) {
  const prev = $("bin" + selectedBin);
  if (prev) prev.classList.remove("bin-sel");
  selectedBin = id;
  const cur = $("bin" + selectedBin);
  if (cur) cur.classList.add("bin-sel");
  updateSelectedPanel();
}

function updateSelectedPanel() {
  const b = bins[selectedBin];
  $("selTitle").textContent = "Bakke #" + b.id + (b.id === 35 ? " (Ukendt)" : "");
  $("selSwatch").style.background = b.color;
  $("calName").value = b.name;
}

function pulseBin(id) {
  const el = $("bin" + id);
  if (!el) return;
  el.classList.remove("pulse");
  void el.offsetWidth;
  el.classList.add("pulse");
}

function updateSpectrum(meas) {
  if (!meas || !meas.has) return;
  const norm = meas.norm || [0,0,0,0,0,0,0,0];
  const maxV = Math.max(0.25, ...norm);
  for (let i = 0; i < 8; i++) {
    const v = Number(norm[i] || 0);
    $("bv" + i).textContent = v.toFixed(2);
    $("bf" + i).style.height = Math.max(3, Math.round((v / maxV) * 100)) + "%";
  }
  const rgb = normToRgb(norm);
  $("curSwatch").style.background = rgb;
  $("curMatch").textContent = "#" + meas.bin + " — " + (meas.name || "Ukendt");
  const conf = Math.max(0, Math.min(100, Math.round((1 - (meas.dist || 0) / 0.35) * 100)));
  $("curMeta").textContent = "dist=" + Number(meas.dist||0).toFixed(3) + " · cos=" + Number(meas.cos||0).toFixed(3) + " · CLR=" + (meas.clr||0) + " (" + conf + "%)";
}

async function sendCmd(cmd) {
  if (!cmd || !cmd.trim()) return;
  addLog("TX>", cmd, "tx");
  try {
    const r = await fetch("/api/cmd", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: "c=" + encodeURIComponent(cmd.trim())
    });
    const j = await r.json();
    if (j.output) {
      j.output.trim().split("\n").forEach((l) => addLog("RX<", l, "rx"));
    }
    pollStatus();
  } catch (e) {
    addLog("ERR", String(e), "err");
  }
}

function toggleLed() {
  sendCmd(ledOn ? "led off" : "led on");
}

function applyBowl() {
  sliderDirty = false;
  sendCmd("bowl " + $("bowlHz").value + " " + $("bowlAmp").value);
}

function calSelected() {
  const raw = ($("calName").value || ("Farve_" + selectedBin)).trim().replace(/\s+/g, "_");
  sendCmd("cal " + selectedBin + " " + raw);
}

async function pollStatus() {
  if (polling) return;
  polling = true;
  try {
    const r = await fetch("/api/status", { cache: "no-store" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    const d = await r.json();
    $("connBadge").textContent = "Forbundet · " + (d.ip || "Wi-Fi");
    $("connBadge").className = "pill-status ok";
    $("wifiInfo").textContent = (d.wifi_mode === "STA" ? "Wi-Fi: " : "AP: ") + d.wifi_ssid + " · " + d.ip + (d.mdns ? " (" + d.mdns + ")" : "");

    $("stTotal").textContent = d.total;
    $("stBpm").textContent = Math.round(d.bpm || 0);
    $("stUnk").textContent = d.unknown;
    $("stState").textContent = STATE_DA[d.state] || d.state;
    $("stState").dataset.state = d.state;

    const alarm = $("feedAlarm");
    if (d.state === "FEED_STARVED" || d.feed_starved) {
      alarm.textContent = "Føder tom/blokeret";
      alarm.classList.add("show");
    } else if (d.state === "FEED_BLOCKED" || d.feed_blocked) {
      alarm.textContent = "Blokering M1→M2 — føder ser perler, hjulet ser ingen";
      alarm.classList.add("show");
    } else {
      alarm.classList.remove("show");
    }
    $("feedMeta").textContent = "Føder-sensor: " + Number(d.feed_rate||0).toFixed(1) +
      " perler/s · idle " + (d.feed_idle_ms||0) + " ms · esc " + (d.feed_esc_level||0) +
      " · raw " + (d.feed_raw||0) + " · baseline " + (d.feed_baseline||0);

    ledOn = !!d.led_on;
    $("btnLed").textContent = ledOn ? "LED: TIL" : "LED: FRA";
    $("btnLed").classList.toggle("btn-on", ledOn);

    $("bowlState").textContent = d.bowl_on
      ? ("TÆNDT · " + Number(d.bowl_hz).toFixed(1) + " Hz @ " + Math.round(d.bowl_amp) + "% (eff " + Math.round(d.bowl_eff) + "%)" + (d.bowl_throttled ? " [DROSLET]" : ""))
      : "SLUKKET";
    if (!sliderDirty) {
      $("bowlHz").value = d.bowl_hz;
      $("bowlHzVal").textContent = Number(d.bowl_hz).toFixed(1) + " Hz";
      $("bowlAmp").value = Math.round(d.bowl_amp);
      $("bowlAmpVal").textContent = Math.round(d.bowl_amp) + " %";
    }

    if (d.meas && d.meas.has) updateSpectrum(d.meas);

    if (Array.isArray(d.bins)) {
      for (let i = 0; i < d.bins.length && i < 36; i++) {
        const sb = d.bins[i];
        bins[i].count = sb.c;
        $("bc" + i).textContent = sb.c;
        if (sb.v && sb.n) {
          bins[i].name = sb.n;
          bins[i].cal = true;
          $("bn" + i).textContent = sb.n;
          if (sb.rgb) {
            bins[i].color = sb.rgb;
            $("bs" + i).style.background = sb.rgb;
          }
        }
      }
    }

    if (d.drop_seq && d.drop_seq !== lastDropSeq) {
      lastDropSeq = d.drop_seq;
      if (d.last_drop_bin >= 0 && d.last_drop_bin < 36) pulseBin(d.last_drop_bin);
    }
  } catch (e) {
    $("connBadge").textContent = "Ingen forbindelse";
    $("connBadge").className = "pill-status warn";
  } finally {
    polling = false;
  }
}

function openWifiModal() { $("wifiModal").classList.add("open"); }
function closeWifiModal() { $("wifiModal").classList.remove("open"); }

async function saveWifi(clear) {
  const ssid = $("wfSsid").value.trim();
  const pass = $("wfPass").value;
  if (!clear && !ssid) { alert("Indtast Wi-Fi navn (SSID)."); return; }
  const body = clear ? "clear=1" : ("ssid=" + encodeURIComponent(ssid) + "&pass=" + encodeURIComponent(pass));
  try {
    const r = await fetch("/api/wifi", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body
    });
    const j = await r.json();
    addLog("WIFI", j.msg || "Opdateret", "rx");
    alert(j.msg || "Wi-Fi opdateret. Enheden genforbinder nu.");
    closeWifiModal();
  } catch (e) {
    alert("Fejl: " + e);
  }
}

window.addEventListener("DOMContentLoaded", () => {
  initSpectrum();
  renderGrid();
  $("bowlHz").addEventListener("input", () => { sliderDirty = true; $("bowlHzVal").textContent = Number($("bowlHz").value).toFixed(1) + " Hz"; });
  $("bowlAmp").addEventListener("input", () => { sliderDirty = true; $("bowlAmpVal").textContent = $("bowlAmp").value + " %"; });
  $("cliForm").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const inp = $("cliIn");
    if (inp.value.trim()) { sendCmd(inp.value); inp.value = ""; }
  });
  pollStatus();
  setInterval(pollStatus, 500);
});

</script>
</body>
</html>)rawliteral";
