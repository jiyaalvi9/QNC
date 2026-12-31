"""QNC: Hospital Queue and Crowd Detection (Streamlit).

Run with:  streamlit run App.py
"""
import html
import os
import tempfile
import time
from datetime import datetime

import cv2
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import ChatBot
import Config
import Sources
import Status

# ══════════════════════════════════════════════════════════════
# PAGE SETUP
# ══════════════════════════════════════════════════════════════
st.set_page_config(page_title="QNC | Crowd Control HQ", page_icon="🤖", layout="wide")


def raw(markup):
    """Render HTML. Lines are flattened so Markdown never turns indented HTML into a code block."""
    st.markdown(" ".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


ALERT_SOUND_JS = """
<script>
(function(){
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    function beep(freq, start, dur, vol) {
        const o = ctx.createOscillator(); const g = ctx.createGain();
        o.connect(g); g.connect(ctx.destination);
        o.frequency.value = freq; o.type = 'square';
        g.gain.setValueAtTime(vol, ctx.currentTime + start);
        g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + start + dur);
        o.start(ctx.currentTime + start); o.stop(ctx.currentTime + start + dur + 0.1);
    }
    beep(988, 0, 0.12, 0.18); beep(784, 0.14, 0.12, 0.18); beep(988, 0.28, 0.12, 0.18); beep(1319, 0.42, 0.25, 0.18);
})();
</script>
"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&family=Press+Start+2P&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');

:root {
  --red: #ff2a3a; --red-hi: #ff5a66; --red-lo: #9e0b18; --pink: #ff8fa0;
  --ink: #050505; --text: #f7f5f6; --muted: #9b979b; --dim: #5d5a5e; --hair: rgba(255,255,255,.08);
  --fun: 'Fredoka', 'Inter', sans-serif; --pixel: 'Press Start 2P', monospace; --mono: 'JetBrains Mono', monospace;
}
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }

html, body, .stApp { font-family: 'Inter', system-ui, sans-serif; color: var(--text); }
.stApp { background: var(--ink); }
.stApp::before { content: ''; position: fixed; inset: -20%; pointer-events: none; z-index: 0;
  background: radial-gradient(35% 30% at 10% 5%, rgba(255,42,58,.25), transparent 70%),
              radial-gradient(30% 30% at 95% 25%, rgba(255,90,102,.14), transparent 70%),
              radial-gradient(40% 35% at 60% 110%, rgba(255,42,58,.16), transparent 70%);
  animation: drift 16s ease-in-out infinite alternate; }
.stApp::after { content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0; opacity: .5;
  background-image: radial-gradient(rgba(255,255,255,.12) 1px, transparent 1.2px); background-size: 26px 26px;
  mask-image: radial-gradient(ellipse 80% 70% at 50% 0%, #000 10%, transparent 75%); }
@keyframes drift { to { transform: translate3d(3%, 3%, 0) scale(1.08); } }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.2rem; padding-bottom: 5rem; max-width: 1480px; position: relative; z-index: 1; }

/* ── Shared pieces ── */
.card { position: relative; border-radius: 26px; isolation: isolate;
  background: linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.015) 50%, rgba(255,42,58,.05));
  border: 1px solid rgba(255,42,58,.28); backdrop-filter: blur(16px);
  box-shadow: 0 20px 60px -25px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,255,255,.07); }
.pop { animation: pop .6s cubic-bezier(.2,1.6,.4,1) both; }
@keyframes pop { from { opacity: 0; transform: translateY(18px) scale(.94); } }
.d1 { animation-delay: .05s; } .d2 { animation-delay: .12s; } .d3 { animation-delay: .19s; } .d4 { animation-delay: .26s; } .d5 { animation-delay: .33s; }
.count { animation: countup 1.6s cubic-bezier(.2,.8,.2,1) .3s both; counter-reset: n var(--n); }
.count::before { content: counter(n); }
@keyframes countup { from { --n: 0; } to { --n: var(--to); } }
.px { font-family: var(--pixel); font-size: .58rem; letter-spacing: 1px; line-height: 1.6; }
.blink { animation: blink-t 1.1s steps(1) infinite; }
@keyframes blink-t { 50% { opacity: 0; } }
.pulse { width: 8px; height: 8px; border-radius: 50%; background: var(--red); display: inline-block; animation: ping 1.5s infinite; }
@keyframes ping { 0% { box-shadow: 0 0 0 0 rgba(255,42,58,.75); } 100% { box-shadow: 0 0 0 10px rgba(255,42,58,0); } }

/* ── Q-bot mascot ── */
.bot { display: block; filter: drop-shadow(0 12px 30px rgba(255,42,58,.45)); }
.bot.float { animation: float 3.2s ease-in-out infinite; }
.bot.wave .arm { animation: wave 1.4s ease-in-out infinite; transform-origin: 104px 92px; transform-box: view-box; }
.bot.shake { animation: shake .45s linear infinite; }
.bot .eye { animation: eyeblink 4.5s infinite; transform-box: fill-box; transform-origin: center; }
.bot .ant { animation: blink-t 1s steps(1) infinite; }
@keyframes float { 50% { transform: translateY(-10px) rotate(-2deg); } }
@keyframes wave { 50% { transform: rotate(-28deg); } }
@keyframes shake { 25% { transform: translateX(-3px) rotate(-3deg); } 75% { transform: translateX(3px) rotate(3deg); } }
@keyframes eyeblink { 0%, 94%, 100% { transform: scaleY(1); } 97% { transform: scaleY(.1); } }
.bubble { position: relative; display: inline-block; padding: .8rem 1.05rem; border-radius: 18px 18px 18px 4px;
  background: #fff; color: #111; font-family: var(--fun); font-weight: 600; font-size: .98rem; line-height: 1.35;
  box-shadow: 0 10px 30px -8px rgba(255,42,58,.6); animation: pop .5s cubic-bezier(.2,1.6,.4,1) both; }
.bubble.hot { background: var(--red); color: #fff; }

/* ── Nav ── */
.nav { display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
  padding: .7rem 1rem .7rem .8rem; margin-bottom: 1.4rem; border-radius: 22px; }
.brand { display: flex; align-items: center; gap: .75rem; }
.logo { width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center; font-size: 1.4rem;
  background: linear-gradient(145deg, var(--red-hi), var(--red-lo)); box-shadow: 0 0 26px rgba(255,42,58,.6), inset 0 2px 0 rgba(255,255,255,.3);
  animation: float 3s ease-in-out infinite; }
.brand-t { font-family: var(--fun); font-weight: 700; font-size: 1.25rem; letter-spacing: .3px; }
.brand-t span { color: var(--red); }
.brand-s { font-size: .58rem; color: var(--red-hi); font-family: var(--pixel); margin-top: 3px; }
.chips { display: flex; gap: .45rem; flex-wrap: wrap; align-items: center; }
.chip { display: inline-flex; align-items: center; gap: .45rem; padding: .45rem .9rem; border-radius: 999px; font-size: .8rem;
  font-weight: 600; color: var(--muted); background: rgba(255,255,255,.04); border: 1px solid var(--hair); }
.chip b { color: var(--text); }
.chip.on { color: #fff; background: rgba(255,42,58,.14); border-color: rgba(255,42,58,.45); }
.chip.off { color: var(--red); border-color: var(--red); }

/* ── Hero ── */
.hero { display: grid; grid-template-columns: 1.4fr 1fr; gap: 1.2rem; margin-bottom: 1.2rem; }
@media (max-width: 1100px) { .hero { grid-template-columns: 1fr; } }
.hero-main { padding: 2.4rem 2.6rem 2.2rem; overflow: hidden; display: flex; flex-direction: column; justify-content: center; }
.hero-main .tag { align-self: flex-start; }
.hero-main::after { content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; z-index: -1; opacity: .35;
  background: repeating-linear-gradient(0deg, rgba(255,255,255,.035) 0 1px, transparent 1px 4px); }
.tag { display: inline-flex; align-items: center; gap: .6rem; padding: .5rem .85rem; border-radius: 12px;
  background: rgba(255,42,58,.12); border: 1px solid rgba(255,42,58,.4); color: #ffd3d7; }
.glitch { position: relative; display: inline-block; font-family: var(--fun) !important; font-weight: 700 !important;
  font-size: clamp(2.6rem, 5vw, 4.6rem) !important; line-height: 1 !important; letter-spacing: -1px !important;
  margin: 1.2rem 0 0 !important; padding: 0 !important; color: #fff !important; display: block; text-shadow: 0 0 30px rgba(255,42,58,.35); }
.glitch em { font-style: normal; color: var(--red); text-shadow: 0 0 24px rgba(255,42,58,.8); }
.glitch::before, .glitch::after { content: attr(data-t); position: absolute; inset: 0; pointer-events: none; }
.glitch::before { color: var(--red); transform: translate(-3px, 0); animation: glitch 3.5s infinite steps(1); clip-path: inset(0 0 100% 0); }
.glitch::after { color: #fff; transform: translate(3px, 0); animation: glitch 3.5s infinite .15s steps(1); clip-path: inset(0 0 100% 0); }
@keyframes glitch { 0%, 88%, 100% { clip-path: inset(0 0 100% 0); }
  90% { clip-path: inset(15% 0 60% 0); } 92% { clip-path: inset(55% 0 20% 0); } 94% { clip-path: inset(30% 0 45% 0); } 96% { clip-path: inset(70% 0 5% 0); } }
.type { font-family: var(--mono); font-size: .95rem; color: var(--muted); margin-top: 1.1rem; white-space: nowrap; overflow: hidden;
  width: 0; border-right: 2px solid var(--red); animation: typing 2.8s steps(56) .4s forwards, caret .8s step-end infinite; max-width: 100%; }
@keyframes typing { to { width: 56ch; } }
@keyframes caret { 50% { border-color: transparent; } }
.hero-cta { display: flex; align-items: center; gap: 1rem; margin-top: 1.8rem; flex-wrap: wrap; }
.start { color: var(--red-hi); font-size: .7rem; }
.xp { flex: 1; min-width: 220px; }
.xp-top { display: flex; justify-content: space-between; color: var(--muted); margin-bottom: .45rem; }
.xp-bar { height: 14px; border-radius: 8px; background: rgba(255,255,255,.06); border: 1px solid var(--hair); overflow: hidden; padding: 2px; }
.xp-bar i { display: block; height: 100%; border-radius: 6px; width: 79%;
  background: repeating-linear-gradient(90deg, var(--red) 0 10px, var(--red-hi) 10px 20px); animation: fill 1.8s cubic-bezier(.2,.8,.2,1) both, slide 1s linear infinite; }
@keyframes fill { from { width: 0; } }
@keyframes slide { to { background-position: 20px 0; } }

.bot-stage { display: grid; place-items: center; padding: 1.6rem 1.4rem 1.4rem; overflow: hidden; text-align: center; }
.rings { position: relative; width: min(300px, 90%); aspect-ratio: 1; display: grid; place-items: center; }
.rings::before { content: ''; position: absolute; inset: 0; border-radius: 50%;
  background: repeating-radial-gradient(circle, transparent 0 15%, rgba(255,42,58,.25) 15% calc(15% + 1px)),
              conic-gradient(from 0deg, rgba(255,42,58,.4), transparent 22%);
  border: 1px solid rgba(255,42,58,.35); animation: spin 5s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.rings .bot { position: relative; width: 62%; }
.stage-bubble { margin-top: -.4rem; }

/* ── Player stat cards ── */
.kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 1rem; margin-bottom: 2rem; }
@media (max-width: 1100px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.kpi { padding: 1.15rem 1.2rem; border-radius: 22px; transition: transform .3s cubic-bezier(.2,1.6,.4,1); cursor: default; }
.kpi:hover { transform: translateY(-6px) rotate(-1.2deg); }
.kpi-top { display: flex; align-items: center; justify-content: space-between; color: var(--muted); }
.emo { font-size: 1.5rem; display: inline-block; transition: transform .3s; }
.kpi:hover .emo { transform: scale(1.3) rotate(12deg); }
.kpi-v { font-family: var(--fun); font-size: 2rem; font-weight: 700; margin-top: .55rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpi-v small { font-family: 'Inter'; font-size: .8rem; font-weight: 500; color: var(--dim); margin-left: .3rem; }

/* ── Section titles ── */
.sec { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin: .3rem 0 1.1rem; }
.sec h3 { font-family: var(--fun) !important; font-size: 1.35rem !important; font-weight: 600 !important; margin: 0 !important;
  padding: 0 !important; color: #fff !important; }
.sec h3 * { font-family: var(--fun) !important; }
.sec > span { color: var(--red-hi); }

/* ── Live panel ── */
.panel { padding: 1.3rem; }
.panel-top { display: flex; align-items: center; gap: 1rem; }
.panel-top .bot { width: 96px; flex-shrink: 0; }
.lvl-k { color: var(--muted); }
.lvl-v { font-family: var(--fun); font-size: 2.1rem; font-weight: 700; line-height: 1.05; margin: .25rem 0 .2rem; }
.lvl-n { font-family: var(--fun); font-size: .95rem; color: #ddd; }
.meter { margin-top: 1.1rem; }
.meter-top { display: flex; justify-content: space-between; color: var(--muted); margin-bottom: .45rem; }
.segs { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; }
.segs i { height: 16px; border-radius: 4px; background: rgba(255,255,255,.07); }
.segs i.on { background: var(--c); box-shadow: 0 0 10px var(--c); }
.minis { display: grid; grid-template-columns: 1fr 1fr; gap: .7rem; margin-top: 1rem; }
.mini { padding: .9rem 1rem; border-radius: 18px; background: rgba(255,255,255,.04); border: 1px solid var(--hair); }
.mini.wide { grid-column: span 2; display: flex; align-items: center; justify-content: space-between; }
.mini-k { font-size: .8rem; color: var(--muted); font-weight: 500; }
.mini-v { font-family: var(--fun); font-size: 2rem; font-weight: 700; line-height: 1.1; margin-top: .15rem; }
.mini-v small { font-family: 'Inter'; font-size: .85rem; color: var(--dim); margin-left: .25rem; font-weight: 500; }
.hourglass { font-size: 2rem; display: inline-block; animation: flip 2.4s ease-in-out infinite; }
@keyframes flip { 0%, 40% { transform: rotate(0); } 50%, 90% { transform: rotate(180deg); } 100% { transform: rotate(360deg); } }
.panel.High { border-color: var(--red); animation: alarm 1.1s ease-in-out infinite; }
@keyframes alarm { 50% { box-shadow: 0 0 60px -8px rgba(255,42,58,.75), inset 0 1px 0 rgba(255,255,255,.07); } }

.live { display: inline-flex; align-items: center; gap: .65rem; padding: .55rem 1rem; border-radius: 14px; margin-bottom: 1.2rem;
  background: rgba(255,42,58,.14); border: 1px solid rgba(255,42,58,.5); color: #fff; }

/* sci-fi scanlines on the video feed */
[data-testid="stImage"] { position: relative; }
[data-testid="stImage"]::after { content: ''; position: absolute; inset: 0; border-radius: 22px; pointer-events: none;
  background: repeating-linear-gradient(0deg, rgba(0,0,0,.18) 0 1px, transparent 1px 3px),
              linear-gradient(180deg, transparent 0%, rgba(255,42,58,.18) 50%, transparent 52%);
  background-size: 100% 100%, 100% 300%; animation: scan 3.5s linear infinite; }
@keyframes scan { from { background-position: 0 0, 0 100%; } to { background-position: 0 0, 0 -200%; } }

/* ── Results ── */
.verdict { padding: 2rem 2.3rem; display: flex; align-items: center; gap: 1.8rem; flex-wrap: wrap; }
.verdict .bot { width: 120px; }
.verdict-main { flex: 1; min-width: 240px; }
.verdict-k { color: var(--red-hi); }
.verdict-v { font-family: var(--fun); font-size: 3rem; font-weight: 700; line-height: 1; margin: .4rem 0 .5rem; }
.verdict-s { font-family: var(--fun); font-size: 1.05rem; color: #ddd; }
.score { text-align: center; padding: 1rem 1.4rem; border-radius: 20px; background: rgba(255,42,58,.12); border: 1px solid rgba(255,42,58,.45); }
.score b { display: block; font-family: var(--pixel); font-size: 1.6rem; color: #fff; margin-top: .5rem; text-shadow: 0 0 16px var(--red); }
.badges { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .9rem; margin: 1.2rem 0 .4rem; }
@media (max-width: 1000px) { .badges { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.badge { padding: 1.1rem; border-radius: 22px; text-align: center; transition: transform .3s cubic-bezier(.2,1.6,.4,1); }
.badge:hover { transform: translateY(-6px) scale(1.03); }
.badge .emo { font-size: 2.2rem; }
.badge h4 { font-family: var(--fun) !important; font-size: 1.05rem !important; font-weight: 600 !important; margin: .4rem 0 .2rem !important; padding: 0 !important; color: #fff !important; }
.badge p { font-size: .8rem; color: var(--muted); margin: 0; }
.badge.locked { filter: grayscale(1); opacity: .35; }
.alert { display: flex; align-items: center; gap: .9rem; padding: 1rem 1.25rem; border-radius: 18px; margin-bottom: 1rem;
  background: linear-gradient(90deg, rgba(255,42,58,.25), rgba(255,42,58,.05)); border: 1px solid var(--red);
  color: #fff; font-family: var(--fun); font-size: 1.05rem; font-weight: 600; animation: alarm 1.4s infinite; }

/* ── Misc ── */
.steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .9rem; margin-bottom: 1.5rem; }
@media (max-width: 1000px) { .steps { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.step { padding: 1.1rem 1.2rem; border-radius: 22px; font-size: .9rem; color: var(--muted); line-height: 1.55; }
.step b { color: #fff; }
.step .emo { display: block; font-size: 1.8rem; margin-bottom: .4rem; }
.meta { display: flex; gap: .5rem; flex-wrap: wrap; margin: .3rem 0 1.1rem; }
.file { padding: 1.3rem; }
.file-n { font-family: var(--mono); font-size: .9rem; word-break: break-all; margin: .3rem 0 1rem; }
.footer { margin-top: 3rem; padding-top: 1.2rem; border-top: 1px solid var(--hair); display: flex; justify-content: space-between;
  flex-wrap: wrap; gap: 1rem; color: var(--dim); }

/* ── Sidebar ── */
[data-testid="stSidebar"] { background: rgba(7,6,7,.94); border-right: 1px solid rgba(255,42,58,.2); }
[data-testid="stSidebar"] h2 { font-family: var(--pixel) !important; font-size: .55rem !important; font-weight: 400 !important;
  letter-spacing: 1px; color: var(--red-hi) !important; padding: 1.3rem 0 .4rem !important; margin-top: .4rem; border-top: 1px dashed rgba(255,42,58,.25); }
[data-testid="stSidebar"] label p { font-size: .86rem !important; color: #ebe8ea !important; }
.side-brand { display: flex; align-items: center; gap: .75rem; padding: .3rem 0 .8rem; }
.side-brand b { font-family: var(--fun); font-weight: 700; font-size: 1.1rem; color: #fff; }
.side-brand span { display: block; font-size: .75rem; color: var(--muted); }

/* ── Streamlit widgets ── */
div[data-baseweb="tab-list"], [data-testid="stTabs"] [role="tablist"] { gap: .35rem !important; padding: .45rem !important;
  border-radius: 22px !important; flex-wrap: wrap; border: 1px solid rgba(255,42,58,.25) !important;
  background: rgba(255,255,255,.03) !important; box-shadow: none !important; }
button[data-baseweb="tab"], [data-testid="stTabs"] [role="tab"] { border-radius: 16px !important; padding: .6rem 1.1rem !important;
  height: auto !important; background: transparent !important; border: none !important; cursor: pointer;
  transition: transform .25s cubic-bezier(.2,1.6,.4,1), background .2s; }
button[data-baseweb="tab"]:hover, [data-testid="stTabs"] [role="tab"]:hover { background: rgba(255,255,255,.06) !important; transform: translateY(-2px); }
button[data-baseweb="tab"] p, [data-testid="stTabs"] [role="tab"] p { font-family: var(--fun) !important; font-size: .98rem !important;
  font-weight: 600 !important; color: var(--muted) !important; }
button[data-baseweb="tab"][aria-selected="true"], [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  background: linear-gradient(145deg, var(--red-hi), var(--red) 50%, var(--red-lo)) !important;
  box-shadow: 0 8px 24px -6px rgba(255,42,58,.8), inset 0 2px 0 rgba(255,255,255,.3); transform: translateY(-2px); }
button[data-baseweb="tab"][aria-selected="true"] p, [data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color: #fff !important; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display: none !important; }
.stTabs [data-baseweb="tab-panel"], [data-testid="stTabs"] [role="tabpanel"] { padding-top: 1.8rem; }

.stButton > button, .stDownloadButton > button { position: relative; overflow: hidden; width: 100% !important;
  background: linear-gradient(145deg, var(--red-hi), var(--red) 50%, var(--red-lo)) !important; color: #fff !important;
  border: none !important; border-radius: 18px !important; padding: .9rem 1.3rem !important;
  box-shadow: 0 6px 0 #5e0610, 0 16px 30px -10px rgba(255,42,58,.8), inset 0 2px 0 rgba(255,255,255,.3) !important;
  transition: transform .12s, box-shadow .12s !important; }
.stButton > button p, .stDownloadButton > button p { font-family: var(--fun) !important; font-weight: 600 !important; font-size: 1.05rem !important; }
.stButton > button:hover { transform: translateY(-2px); }
.stButton > button:active { transform: translateY(5px); box-shadow: 0 1px 0 #5e0610, 0 6px 16px -8px rgba(255,42,58,.8), inset 0 2px 0 rgba(255,255,255,.3) !important; }

div[data-testid="stFileUploader"] section { border-radius: 26px !important; padding: 2rem !important;
  background: radial-gradient(120% 140% at 50% 0%, rgba(255,42,58,.12), rgba(255,255,255,.015) 60%) !important;
  border: 2px dashed rgba(255,42,58,.5) !important; transition: all .25s; }
div[data-testid="stFileUploader"] section:hover { border-color: var(--red) !important; transform: scale(1.01); box-shadow: 0 0 40px -10px rgba(255,42,58,.7); }

div[data-testid="stMetric"] { border-radius: 22px !important; padding: 1.1rem 1.25rem !important;
  background: linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.015)) !important; border: 1px solid rgba(255,42,58,.25) !important; }
[data-testid="stMetricLabel"] p { color: var(--muted) !important; font-size: .82rem !important; }
[data-testid="stMetricValue"] { font-family: var(--fun) !important; font-weight: 700 !important; color: #fff !important; }

.stTextInput input, .stNumberInput input, div[data-baseweb="select"] > div, div[data-baseweb="input"], div[data-baseweb="base-input"] {
  background: #0f0d0f !important; color: var(--text) !important; border-radius: 14px !important; border-color: var(--hair) !important; }
.stNumberInput button { background: #161316 !important; color: var(--text) !important; }
[data-testid="stCaptionContainer"] { color: var(--muted) !important; }
div[data-testid="stSlider"] div[role="slider"] { background: #fff !important; border: 3px solid var(--red) !important;
  box-shadow: 0 0 0 5px rgba(255,42,58,.22) !important; }
[data-testid="stAlert"] { border-radius: 16px !important; }
[data-testid="stImage"] img, [data-testid="stVideo"] video { border-radius: 22px; border: 2px solid rgba(255,42,58,.4);
  box-shadow: 0 0 50px -15px rgba(255,42,58,.6); }
[data-testid="stChatMessage"] { background: rgba(255,255,255,.035) !important; border: 1px solid var(--hair); border-radius: 22px; }
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] { border-radius: 22px; padding: .8rem;
  background: rgba(255,255,255,.02); border: 1px solid var(--hair); }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# Q-BOT MASCOT
# ══════════════════════════════════════════════════════════════
def bot(mood="hi", cls=""):
    """The little robot. mood: hi, Low, Medium, High."""
    eyes = {
        "hi": '<circle class="eye" cx="46" cy="62" r="6" fill="#ff5a66"/><circle class="eye" cx="74" cy="62" r="6" fill="#ff5a66"/>',
        "Low": '<path d="M39 64q7-10 14 0M67 64q7-10 14 0" stroke="#ff5a66" stroke-width="5" fill="none" stroke-linecap="round"/>',
        "Medium": '<circle class="eye" cx="46" cy="62" r="6" fill="#ff5a66"/><circle class="eye" cx="74" cy="62" r="6" fill="#ff5a66"/>'
                  '<path d="M38 50l14 4M82 50l-14 4" stroke="#ff5a66" stroke-width="3.5" stroke-linecap="round"/>',
        "High": '<circle cx="46" cy="61" r="9" fill="#fff"/><circle cx="74" cy="61" r="9" fill="#fff"/>'
                '<circle cx="46" cy="61" r="4" fill="#ff2a3a"/><circle cx="74" cy="61" r="4" fill="#ff2a3a"/>',
    }[mood]
    mouth = {
        "hi": '<path d="M50 76q10 9 20 0" stroke="#ff5a66" stroke-width="4" fill="none" stroke-linecap="round"/>',
        "Low": '<path d="M47 74q13 13 26 0z" fill="#ff5a66"/>',
        "Medium": '<path d="M50 79h20" stroke="#ff5a66" stroke-width="4" stroke-linecap="round"/>',
        "High": '<ellipse cx="60" cy="80" rx="7" ry="8" fill="#ff2a3a"/>',
    }[mood]
    extra = ('<path d="M96 40q4 8 0 12q-4-4 0-12z" fill="#7cc8ff"/>' if mood == "High" else "")
    arm = ('<g class="arm"><rect x="104" y="70" width="9" height="26" rx="4.5" fill="#1d1a1d" stroke="#ff2a3a" stroke-width="2"/>'
           '<circle cx="108.5" cy="68" r="6" fill="#ff2a3a"/></g>')
    return (f'<svg class="bot {cls}" viewBox="0 0 120 132" xmlns="http://www.w3.org/2000/svg">'
            '<line x1="60" y1="8" x2="60" y2="24" stroke="#ff2a3a" stroke-width="3"/>'
            '<circle class="ant" cx="60" cy="8" r="6" fill="#ff2a3a"/>'
            '<rect x="2" y="52" width="10" height="22" rx="5" fill="#ff2a3a"/>'
            '<rect x="108" y="52" width="10" height="22" rx="5" fill="#ff2a3a"/>'
            '<rect x="10" y="24" width="100" height="80" rx="28" fill="#1a171a" stroke="#ff2a3a" stroke-width="3"/>'
            '<rect x="22" y="38" width="76" height="54" rx="18" fill="#060506"/>'
            f'{eyes}{mouth}'
            '<circle cx="34" cy="78" r="5" fill="#ff8fa0" opacity=".55"/><circle cx="86" cy="78" r="5" fill="#ff8fa0" opacity=".55"/>'
            f'{extra}'
            '<rect x="34" y="106" width="52" height="22" rx="11" fill="#1a171a" stroke="#ff2a3a" stroke-width="3"/>'
            '<circle cx="60" cy="117" r="4" fill="#ff2a3a"/>'
            f'{arm if "wave" in cls else ""}</svg>')


BOT_LINE = {"Low": "All chill here! 😎", "Medium": "Getting busy... 👀", "High": "Boss level! Open more counters! 🚨"}
BOT_MOVE = {"Low": "float", "Medium": "float", "High": "shake"}
LEVEL_CSS = {"Low": "#e9e9ec", "Medium": "#ff8fa0", "High": "#ff2a3a"}
LEVEL_GAME = {"Low": "LV.1 CHILL", "Medium": "LV.2 BUSY", "High": "LV.3 BOSS"}


def section(title, note=""):
    raw(f'<div class="sec"><h3>{title}</h3><span class="px">{note}</span></div>')


def chips(items):
    raw('<div class="meta">' + "".join(
        f'<span class="chip">{k} <b>{html.escape(str(v))}</b></span>' for k, v in items) + "</div>")


def count(n):
    """A number that counts up from zero when it appears."""
    return f'<span class="count" style="--to:{int(n)}"></span>'


# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    raw('<div class="side-brand"><div class="logo">🤖</div><div><b>Control panel</b>'
        '<span>Tune Q-bot\'s settings</span></div></div>')

    st.header("📍 Camera area")
    area = st.selectbox("Area this camera watches", Config.AREAS)

    st.header("🎯 Detection")
    model_path = st.text_input("YOLO model", Config.YOLO_MODEL)
    every_nth = st.slider("Process every Nth frame", 1, 10, 3, help="Higher is faster on a slow computer.")
    blur = st.checkbox("Blur faces", value=True)
    alert_sound = st.checkbox("Alert sound when crowd is High", value=True)

    st.header("🟥 Queue zone")
    st.caption("Only people standing inside the red box count as queueing.")
    zx = st.slider("Left to right", 0, 100, (5, 95))
    zy = st.slider("Top to bottom", 0, 100, (30, 98))
    zone = (zx[0] / 100, zy[0] / 100, zx[1] / 100, zy[1] / 100)

    st.header("⏳ Wait time")
    counters = st.number_input("Open counters", 1, 20, Config.DEFAULT_COUNTERS)
    service_min = st.number_input("Minutes to serve one person", 1, 30, Config.SERVICE_MINUTES_PER_PERSON)

    st.header("💬 Assistant")
    models = ChatBot.list_models()
    if models:
        default = models.index(Config.OLLAMA_MODEL) if Config.OLLAMA_MODEL in models else 0
        chat_model = st.selectbox("Ollama model", models, index=default)
    else:
        chat_model = st.text_input("Ollama model", Config.OLLAMA_MODEL)
        st.caption("Ollama not found. Start it, or check Config.py.")


# ══════════════════════════════════════════════════════════════
# LOAD MODEL
# ══════════════════════════════════════════════════════════════
@st.cache_resource(show_spinner="Waking up Q-bot...")
def load_detector(path):
    from Detector import QueueDetector   # imported here so the page shell appears fast
    return QueueDetector(path)


try:
    detector = load_detector(model_path)
    load_error = None
except Exception as e:
    detector, load_error = None, e

model_name = html.escape(os.path.basename(model_path))
area_h = html.escape(area)
now_txt = datetime.now().strftime("%a %d %b · %H:%M")
status_chip = ('<span class="chip on"><span class="pulse"></span>Q-bot is online</span>' if detector
               else '<span class="chip off">😵 Model offline</span>')
hello = (f"Hi! I'm Q-bot 👋<br>Give me a video and I'll count everyone in {area_h}!" if detector
         else "Uh oh, I can't find my model file 😵")

# ══════════════════════════════════════════════════════════════
# NAV + HERO + PLAYER STATS
# ══════════════════════════════════════════════════════════════
raw(f"""
<div class="nav card pop">
  <div class="brand"><div class="logo">🤖</div>
    <div><div class="brand-t">QNC<span>.</span>HQ</div><div class="brand-s">CROWD CONTROL</div></div></div>
  <div class="chips">{status_chip}<span class="chip">📍 <b>{area_h}</b></span><span class="chip">🕒 {now_txt}</span></div>
</div>
<div class="hero">
  <div class="hero-main card pop d1">
    <span class="tag"><span class="pulse"></span><span class="px">MISSION: {area_h.upper()}</span></span>
    <div class="glitch" data-t="Beat the queue!">Beat the <em>queue!</em></div>
    <div class="type">&gt; detecting people · tracking queues · predicting waits</div>
    <div class="hero-cta">
      <span class="px start blink">▶ INSERT VIDEO TO START</span>
      <div class="xp"><div class="xp-top px"><span>AI POWER</span><span>79/100</span></div><div class="xp-bar"><i></i></div></div>
    </div>
  </div>
  <div class="bot-stage card pop d2">
    <div class="rings">{bot("hi", "float wave")}</div>
    <div class="stage-bubble"><span class="bubble">{hello}</span></div>
  </div>
</div>
<div class="kpis">
  <div class="kpi card pop d1"><div class="kpi-top"><span class="px">MODEL</span><span class="emo">🧠</span></div>
    <div class="kpi-v" style="font-size:1.25rem;">{model_name}</div></div>
  <div class="kpi card pop d2"><div class="kpi-top"><span class="px">ZONE</span><span class="emo">📍</span></div>
    <div class="kpi-v" style="font-size:1.55rem;" title="{area_h}">{area_h}</div></div>
  <div class="kpi card pop d3"><div class="kpi-top"><span class="px">COUNTERS</span><span class="emo">🪑</span></div>
    <div class="kpi-v">{count(counters)}<small>open</small></div></div>
  <div class="kpi card pop d4"><div class="kpi-top"><span class="px">SPEED</span><span class="emo">⚡</span></div>
    <div class="kpi-v">{count(service_min)}<small>min / person</small></div></div>
  <div class="kpi card pop d5"><div class="kpi-top"><span class="px">BOSS AT</span><span class="emo">👾</span></div>
    <div class="kpi-v">{count(Config.MEDIUM_BELOW)}+<small>people</small></div></div>
</div>
""")

if load_error is not None:
    st.error(f"Could not load the YOLO model '{model_path}': {load_error}")
    st.stop()


# ══════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════
LEVEL_RGB = {"Low": (235, 235, 238), "Medium": (255, 143, 160), "High": (255, 42, 58)}


def overlay(img, label, level, pct, footer):
    """Draw the status strip, corner marks and progress bar on an RGB frame."""
    h, w = img.shape[:2]
    s = max(0.6, w / 900)
    bar = int(46 * s)
    top = img[:bar].copy()
    cv2.rectangle(top, (0, 0), (w, bar), (6, 6, 6), -1)
    img[:bar] = cv2.addWeighted(top, 0.8, img[:bar], 0.2, 0)
    cv2.rectangle(img, (0, 0), (int(5 * s), bar), LEVEL_RGB[level], -1)
    cv2.putText(img, label, (int(18 * s), int(bar * 0.68)), cv2.FONT_HERSHEY_DUPLEX, 0.72 * s,
                LEVEL_RGB[level], max(1, int(1.5 * s)), cv2.LINE_AA)
    m = int(24 * s)
    for cx, cy, dx, dy in [(0, bar, 1, 1), (w - 1, bar, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)]:
        cv2.line(img, (cx, cy), (cx + dx * m, cy), (255, 42, 58), 2, cv2.LINE_AA)
        cv2.line(img, (cx, cy), (cx, cy + dy * m), (255, 42, 58), 2, cv2.LINE_AA)
    pb = int(6 * s)
    cv2.rectangle(img, (0, h - pb), (w, h), (15, 15, 15), -1)
    cv2.rectangle(img, (0, h - pb), (int(w * min(pct, 1.0)), h), (255, 42, 58), -1)
    cv2.putText(img, footer, (int(14 * s), h - pb - int(10 * s)), cv2.FONT_HERSHEY_SIMPLEX, 0.5 * s,
                (200, 200, 205), 1, cv2.LINE_AA)
    return img


def panel_html(stats):
    lvl = stats["level"]
    fill = min(100, round(stats["crowd_count"] / max(1, Config.MEDIUM_BELOW) * 100))
    segs = "".join(f'<i class="{"on" if i < round(fill / 10) else ""}"></i>' for i in range(10))
    return (f'<div class="panel card {lvl}">'
            f'<div class="panel-top">{bot(lvl, BOT_MOVE[lvl])}'
            f'<div><div class="lvl-k px">{LEVEL_GAME[lvl]}</div>'
            f'<div class="lvl-v" style="color:{LEVEL_CSS[lvl]};">{stats["crowd_count"]} people</div>'
            f'<div class="lvl-n">{BOT_LINE[lvl]}</div></div></div>'
            f'<div class="meter"><div class="meter-top px"><span>CROWD METER</span><span>{fill}%</span></div>'
            f'<div class="segs" style="--c:{LEVEL_CSS[lvl]};">{segs}</div></div>'
            f'<div class="minis">'
            f'<div class="mini"><div class="mini-k">🚶 In the queue</div><div class="mini-v">{stats["queue_count"]}</div></div>'
            f'<div class="mini"><div class="mini-k">👥 In the frame</div><div class="mini-v">{stats["crowd_count"]}</div></div>'
            f'<div class="mini wide"><div><div class="mini-k">Estimated wait</div>'
            f'<div class="mini-v">{stats["est_wait_min"]}<small>min</small></div></div><span class="hourglass">⏳</span></div>'
            f'</div></div>')


def show_results(samples, source_label):
    if not samples:
        st.warning("No frames were analysed. Try a longer clip or check the camera.")
        return
    df = pd.DataFrame(samples)
    avg = df["crowd"].mean()
    level = Status.crowd_level(round(avg))
    pct_high = (df["level"] == "High").mean() * 100
    peak, peak_q, max_wait = int(df["crowd"].max()), int(df["queue"].max()), int(df["wait"].max())
    hit_high = (df["level"] == "High").any()
    title = {"Low": "Area calm 😎", "Medium": "Area busy 👀", "High": "Area crowded 🚨"}[level]
    line = {"Low": "Smooth sailing. Nice work, team!", "Medium": "A bit busy. Keep an eye on the queue.",
            "High": "That was a boss fight! Think about opening more counters."}[level]

    if hit_high:
        raw('<div class="alert">🚨 The crowd hit boss level during this session!</div>')
    raw(f"""
    <div class="verdict card pop">
      {bot(level, BOT_MOVE[level])}
      <div class="verdict-main"><div class="verdict-k px">SESSION COMPLETE · {html.escape(source_label).upper()}</div>
        <div class="verdict-v" style="color:{LEVEL_CSS[level]};">{title}</div><div class="verdict-s">{line}</div></div>
      <div class="score"><span class="px">PEAK CROWD</span><b>{count(peak)}</b></div>
      <div class="score"><span class="px">AVG</span><b>{avg:.1f}</b></div>
    </div>""")

    badges = [
        ("🏆", "Queue cleared", "Average level stayed Low", level == "Low"),
        ("🛡️", "Survived the rush", "Handled a boss-level crowd", hit_high),
        ("⚡", "Speed run", "Longest wait under 10 min", max_wait < 10),
        ("🦅", "Eagle eye", f"Spotted {peak} people at once", peak >= 10),
    ]
    raw('<div class="badges">' + "".join(
        f'<div class="badge card pop d{i + 1} {"" if got else "locked"}"><span class="emo">{e}</span>'
        f'<h4>{t}</h4><p>{d if got else "Locked"}</p></div>' for i, (e, t, d, got) in enumerate(badges)) + "</div>")
    raw("<div style='height:.8rem'></div>")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("👥 Peak people in frame", peak)
    c2.metric("📊 Average people", f"{avg:.1f}")
    c3.metric("🚶 Peak in queue zone", peak_q)
    c4.metric("⏳ Longest estimated wait", f"{max_wait} min")

    raw("<div style='height:1.6rem'></div>")
    section("📈 Crowd timeline", f"BOSS AT {Config.MEDIUM_BELOW}+ · {pct_high:.0f}% AT HIGH")
    chart = df.rename(columns={"crowd": "People in frame", "queue": "People in queue zone"}) \
              .set_index("t")[["People in frame", "People in queue zone"]]
    st.line_chart(chart, color=["#ff2a3a", "#e9e9ec"])
    st.download_button("💾 Save session report (CSV)", df.to_csv(index=False).encode(),
                       file_name=f"qnc_session_{datetime.now():%Y%m%d_%H%M}.csv", mime="text/csv")
    if level == "Low":
        st.balloons()


def run_session(kind, source, label, duration=None, publish=True):
    """Analyse a camera (for `duration` seconds) or a video file (whole file).

    publish=True sends readings to the mobile API file and the history chart.
    """
    cap = Sources.open_capture(kind, source)
    if cap is None:
        st.error(f"😵 Cannot open {label}. Check the connection and that no other program is using the camera.")
        return
    detector.reset()
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) if duration is None else 0

    raw('<div class="live"><span class="pulse"></span><span class="px">'
        + ('LIVE · Q-BOT IS WATCHING' if duration else 'SCANNING VIDEO...') + '</span></div>')
    col_feed, col_panel = st.columns([2.1, 1], gap="large")
    with col_feed:
        section("📺 Live feed", html.escape(label).upper())
        frame_ph = st.empty()
    with col_panel:
        section("🤖 Q-bot says", area_h.upper())
        panel_ph = st.empty()
        progress_ph = st.empty()
        alert_ph = st.empty()

    samples = []
    start = time.time()
    last_pub = last_hist = last_alert = 0.0
    prev_level = None
    finished = False
    try:
        for frame in Sources.frames(cap, every_nth):
            now = time.time()
            elapsed = now - start
            if duration is not None and elapsed >= duration:
                finished = True
                break
            image, stats = detector.process(frame, zone, area, counters, service_min, blur)

            if duration is not None:
                pct, t = elapsed / duration, elapsed
                footer = f"QNC  |  {label}  |  {max(0, duration - elapsed):.0f}s remaining"
            else:
                pos = cap.get(cv2.CAP_PROP_POS_FRAMES)
                pct = pos / total_frames if total_frames > 0 else 0
                t = pos / fps
                footer = f"QNC  |  {label}  |  {pct * 100:.0f}% analysed"

            text = f"{stats['level'].upper()}   {stats['crowd_count']} PEOPLE   QUEUE {stats['queue_count']}"
            frame_ph.image(overlay(image, text, stats["level"], pct, footer), channels="RGB", width="stretch")
            panel_ph.markdown(panel_html(stats), unsafe_allow_html=True)
            progress_ph.progress(min(pct, 1.0), text=f"⏱ {t:.0f}s" + (f" / {duration}s" if duration else ""))
            samples.append({"t": round(t, 1), "crowd": stats["crowd_count"], "queue": stats["queue_count"],
                            "wait": stats["est_wait_min"], "level": stats["level"]})

            if prev_level is not None and stats["level"] != prev_level:
                st.toast({"High": "Boss level! The crowd is High", "Medium": "Getting busy in " + area,
                          "Low": "Phew, back to chill"}[stats["level"]],
                         icon={"High": "🚨", "Medium": "👀", "Low": "😎"}[stats["level"]])
            prev_level = stats["level"]

            if publish and now - last_pub >= 1:
                Status.write_status(stats)
                last_pub = now
            if publish and now - last_hist >= 10:
                Status.append_history(stats)
                last_hist = now
            if alert_sound and stats["level"] == "High" and now - last_alert > 10:
                with alert_ph.container():
                    components.html(ALERT_SOUND_JS, height=0)
                last_alert = now
        else:
            finished = duration is None   # a file reaching its end is normal; a camera stopping is not
    finally:
        cap.release()

    if not finished:
        st.warning("The feed stopped before the session ended. Check the camera connection.")
    raw("<div style='height:2rem'></div>")
    section("🏁 Session results")
    show_results(samples, label)


def test_connection(url):
    with st.spinner("Q-bot is knocking on the camera's door..."):
        cap = Sources.open_capture(Sources.PHONE, url)
        if cap is None:
            st.error("😵 Cannot connect. Check the address, Wi-Fi and that the camera app or server is running.")
            return
        ok, _ = cap.read()
        cap.release()
        if ok:
            st.success("🎉 Connected successfully!")
        else:
            st.error("🤔 Connected, but no video came through.")


@st.fragment(run_every=3)
def shared_status():
    """Same numbers as the hospital queue app."""
    data = Status.read_status()
    section("🏥 Shared status", "SAME AS THE APP")
    for col, name in zip(st.columns(len(Config.AREAS)), Config.AREAS):
        r = data.get(name)
        if r:
            col.metric(f"{name} · {r['level']}", r["crowd_count"] if name == "Emergency" else r["queue_count"],
                       f"{r['est_wait_min']} min wait", delta_color="off")
            col.caption(f"In room {r['crowd_count']} · in queue {r['queue_count']} · {r['updated']}")
        else:
            col.metric(name, "–")


shared_status()


# ══════════════════════════════════════════════════════════════
# TABS  (the live loop blocks the script, so Assistant and History are filled in first)
# ══════════════════════════════════════════════════════════════
tab_up, tab_web, tab_usb, tab_phone, tab_cctv, tab_chat, tab_hist = st.tabs([
    "🎬 Video", "💻 Webcam", "🔌 USB cam", "📱 Phone", "📡 CCTV", "🤖 Ask Q-bot", "📈 History"])

with tab_chat:
    section("🤖 Ask Q-bot", f"MODEL · {html.escape(str(chat_model)).upper()}")
    if "chat" not in st.session_state:
        st.session_state.chat = []
    if not st.session_state.chat:
        raw(f'<div style="display:flex;align-items:center;gap:1rem;margin-bottom:1rem;">'
            f'<div style="width:70px;">{bot("hi", "float")}</div>'
            f'<span class="bubble">Ask me anything about the queues! 💬</span></div>')
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "🧑‍⚕️"):
            st.write(msg["content"])
    question = st.chat_input("e.g. 'Which area is busiest right now?'")
    if question:
        with st.chat_message("user", avatar="🧑‍⚕️"):
            st.write(question)
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Q-bot is thinking..."):
                answer = ChatBot.ask(question, Status.read_status(), st.session_state.chat, chat_model)
            st.write(answer)
        st.session_state.chat += [{"role": "user", "content": question},
                                  {"role": "assistant", "content": answer}]

with tab_hist:
    section("📈 Readings from live cameras", "SAVED EVERY 10 S")
    hist = None
    if Config.HISTORY_FILE.exists() and Config.HISTORY_FILE.stat().st_size > 0:
        try:
            hist = pd.read_csv(Config.HISTORY_FILE, parse_dates=["time"])
        except (pd.errors.EmptyDataError, pd.errors.ParserError, ValueError):
            hist = None
    if hist is not None and not hist.empty and "area" in hist.columns:
        pick = st.selectbox("Area", sorted(hist["area"].unique()), key="hist_area")
        sub = hist[hist["area"] == pick].set_index("time")
        if not sub.empty:
            h1, h2, h3 = st.columns(3)
            h1.metric("🧾 Readings", len(sub))
            h2.metric("👥 Peak people", int(sub["crowd_count"].max()))
            h3.metric("⏳ Longest wait", f'{int(sub["est_wait_min"].max())} min')
        raw("<div style='height:1.2rem'></div>")
        section("👥 People over time")
        st.line_chart(sub[["crowd_count", "queue_count"]], color=["#ff2a3a", "#e9e9ec"])
        section("⏳ Estimated wait over time")
        st.area_chart(sub[["est_wait_min"]], color=["#ff2a3a"])
    else:
        st.info("🤖 No history yet. Run a live camera and Q-bot will save readings here.")

with tab_up:
    section("🎬 Drop a video", "MP4 · AVI · MOV · MKV")
    uploaded = st.file_uploader("Drop a video file here", type=["mp4", "avi", "mov", "mkv"])
    if uploaded is not None:
        col_vid, col_info = st.columns([2.1, 1], gap="large")
        with col_vid:
            section("👀 Preview")
            st.video(uploaded)
        with col_info:
            section("📦 Loaded")
            raw(f"""
            <div class="file card pop">
              <div class="mini-k">File name</div><div class="file-n">{html.escape(uploaded.name)}</div>
              <div class="minis" style="margin-top:0;">
                <div class="mini"><div class="mini-k">Size</div><div class="mini-v">{uploaded.size / 1024 / 1024:.1f}<small>MB</small></div></div>
                <div class="mini"><div class="mini-k">Status</div><div class="mini-v" style="font-size:1.3rem;color:#ff5a66;">Ready! 🚀</div></div>
              </div>
            </div>""")
        st.caption("Uploaded videos are for testing. Their readings are not sent to the mobile app or the history tab.")
        if st.button("🚀 Start the scan!", key="run_upload"):
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded.name)[1] or ".mp4")
            tmp.write(uploaded.getbuffer())
            tmp.close()
            try:
                run_session(Sources.UPLOAD, tmp.name, uploaded.name, duration=None, publish=False)
            finally:
                try:
                    os.unlink(tmp.name)
                except OSError:
                    pass

with tab_web:
    section("💻 Built-in webcam", "CAMERA 0")
    dur_web = st.slider("Duration (seconds)", 5, 300, 30, step=5, key="dur_web")
    chips([("🎥 Source", "Webcam"), ("⏱ Duration", f"{dur_web}s"), ("📍 Area", area)])
    st.caption("Close other apps that use the camera first.")
    if st.button("▶ Start webcam", key="start_web"):
        run_session(Sources.USB, 0, "WEBCAM", duration=dur_web)

with tab_usb:
    section("🔌 USB camera", "EXTERNAL")
    c1, c2 = st.columns(2)
    with c1:
        usb_index = st.selectbox("Select camera", [1, 2, 3], format_func=lambda x: f"Camera {x} (USB / external)")
    with c2:
        dur_usb = st.slider("Duration (seconds)", 5, 300, 30, step=5, key="dur_usb")
    chips([("🎥 Source", f"Camera {usb_index}"), ("⏱ Duration", f"{dur_usb}s"), ("📍 Area", area)])
    st.caption("If camera 1 does not open, try 2 or 3. Camera 0 is usually the built-in webcam.")
    if st.button("▶ Start USB camera", key="start_usb"):
        run_session(Sources.USB, usb_index, f"CAM {usb_index}", duration=dur_usb)

with tab_phone:
    section("📱 Phone camera", "IP WEBCAM APP")
    raw("""
    <div class="steps">
      <div class="step card pop d1"><span class="emo">📲</span>Install <b>IP Webcam</b> on your Android phone</div>
      <div class="step card pop d2"><span class="emo">▶️</span>Open it, scroll down and tap <b>Start server</b></div>
      <div class="step card pop d3"><span class="emo">📶</span>Phone and PC must be on the <b>same Wi-Fi</b></div>
      <div class="step card pop d4"><span class="emo">🔗</span>Type the address it shows, ending in <b>/video</b></div>
    </div>""")
    c1, c2 = st.columns(2)
    with c1:
        phone_url = st.text_input("Phone stream address", value=os.environ.get("QNC_PHONE_URL", "http://192.168.1.21:8080/video"))
    with c2:
        dur_phone = st.slider("Duration (seconds)", 5, 300, 30, step=5, key="dur_phone")
    chips([("🎥 Source", "Phone"), ("⏱ Duration", f"{dur_phone}s"), ("📍 Area", area)])
    b1, b2 = st.columns(2)
    with b1:
        if st.button("🔍 Test connection", key="test_phone"):
            test_connection(phone_url.strip())
    with b2:
        if st.button("▶ Start phone camera", key="start_phone"):
            run_session(Sources.PHONE, phone_url.strip(), "PHONE CAM", duration=dur_phone)

with tab_cctv:
    section("📡 CCTV camera", "RTSP STREAM")
    c1, c2 = st.columns(2)
    with c1:
        rtsp_url = st.text_input("RTSP address", placeholder="rtsp://user:password@192.168.1.64:554/stream1")
    with c2:
        dur_cctv = st.slider("Duration (seconds)", 5, 300, 30, step=5, key="dur_cctv")
    st.caption("Find the address in the camera's manual or app. The PC must be on the same network as the camera.")
    chips([("🎥 Source", "CCTV"), ("⏱ Duration", f"{dur_cctv}s"), ("📍 Area", area)])
    b1, b2 = st.columns(2)
    with b1:
        if st.button("🔍 Test connection", key="test_cctv"):
            if rtsp_url.strip():
                test_connection(rtsp_url.strip())
            else:
                st.warning("Enter the RTSP address first.")
    with b2:
        if st.button("▶ Start CCTV", key="start_cctv"):
            if rtsp_url.strip():
                run_session(Sources.CCTV, rtsp_url.strip(), "CCTV", duration=dur_cctv)
            else:
                st.warning("Enter the RTSP address first.")

raw(f'<div class="footer"><span class="px">QNC.HQ · MADE WITH ❤ AND YOLO</span>'
    f'<span class="px">{model_name.upper()} · {now_txt.upper()}</span></div>')