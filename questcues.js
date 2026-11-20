/* LifeCraft quest cues (Map Bot r10, 2026-11-19). Map-side layer on top of Lily's questguide.js (read-only use of
   window.LCQuestGuide, state.quests, NPCS and sensorPlan; no placement, quest rules or tracker changes).
   Ko's ask: "different cues per quest type". Board quests carry no kill/collect/visit field, so each quest gets the
   cue for what it actually asks the player to do at its mark:
     meet  - given by a villager (q.from) or a story chapter (q.story): lantern cross, "Meet Sera"
     trek  - Body (motion seal): ember chevrons, "Trek · 20 steps"
     vigil - Mind (stillness seal): candle ring, "Vigil · 60 s still"
     craft - Skills (hold seal): runic diamond, "Craft · 30 s"
     bond  - Connect (hold seal): twin rings, "Bond · 30 s"
     hunt  - a horde quest (id "horde-*", battle.js) if one is ever on the board: blood-red spiked ring, "Hunt"
   Each beacon gets a cue badge + a ground sigil in its cue style, edge arrows get the cue glyph, and beacon labels are
   counter-scaled so the text stays >= ~11 px on a phone at any range. DOM/CSS only: 0 draw calls, 0 textures, no fetch. */
(function () {
  "use strict";
  const CUES = {
    hunt: { g: "\u2694\uFE0E", verb: "Hunt" }, meet: { g: "\u2720", verb: "Meet" }, trek: { g: "\u27EB", verb: "Trek" },
    vigil: { g: "\u2727", verb: "Vigil" }, craft: { g: "\u25C8", verb: "Craft" }, bond: { g: "\u2665\uFE0E", verb: "Bond" }
  };
  const PILLAR = { Body: "trek", Mind: "vigil", Skills: "craft", Connect: "bond" };
  function who(q) {
    try { if (typeof NPCS !== "undefined") { const n = NPCS.find((x) => x.name === q.from); if (n) return String(n.name).split(" ")[0]; } } catch (e) {}
    const s = String(q.from || ""); const i = s.lastIndexOf("\u00B7"); return (i >= 0 ? s.slice(i + 1) : s).trim().split(" ")[0] || "";
  }
  function cueOf(q) {
    if (!q) return null;
    let kind = /^horde-/.test(String(q.id)) ? "hunt" : (q.from || q.story) ? "meet" : PILLAR[q.pillar] || "craft";
    const c = CUES[kind]; let line = c.verb;
    if (kind === "meet") { const w = who(q); if (w) line += " " + w; }
    else if (kind === "hunt") line += " the horde";
    else { try { const p = typeof sensorPlan === "function" ? sensorPlan(q) : null; if (p) line += " \u00B7 " + p.need + (p.kind === "motion" ? " steps" : kind === "vigil" ? " s still" : " s"); } catch (e) {} }
    return { kind, glyph: c.g, line };
  }
  const CSS = `
.qg-beacon .qc-sigil{position:absolute;left:-40px;top:-15px;width:80px;height:30px;border-radius:50%;pointer-events:none;filter:hue-rotate(var(--qh,0deg))}
.qg-beacon .qc-badge{font:800 11px/1 var(--serif,serif);letter-spacing:.08em;text-transform:uppercase;color:#f6e7b2;padding:3px 8px 2px;border-radius:3px;
  background:linear-gradient(#1c1310,#0b0806);border:1px solid var(--qc);box-shadow:0 0 0 1px #000,0 0 10px color-mix(in srgb,var(--qc) 55%,transparent);text-shadow:0 0 4px #000;white-space:nowrap}
.qg-beacon .qc-badge i{font-style:normal;color:var(--qc);margin-right:5px;filter:hue-rotate(var(--qh,0deg))}
.qg-beacon[data-cue] small{transform:translateX(-50%) translate(var(--dodge-x,0px),var(--dodge-y,0px)) translateX(var(--qcx,0px)) scale(var(--qcs,1));transform-origin:50% 100%}
.qg-beacon.dodge-hud[data-cue] small{transform:translate(var(--dodge-x,0px),var(--dodge-y,0px)) translateX(var(--qcx,0px)) scale(var(--qcs,1));transform-origin:100% 100%}
.qg-beacon:not(.on) .qc-badge{font-size:10px;padding:2px 6px 1px}
.qg-edge .qc-g{position:absolute;left:-30px;top:-10px;font:800 13px/1 sans-serif;font-style:normal;color:var(--qc);text-shadow:0 0 3px #000,0 0 6px #000;filter:hue-rotate(var(--qh,0deg))}
.qg-beacon[data-cue=hunt],.qg-edge[data-cue=hunt]{--qc:#d23a2a !important}
.qg-beacon[data-cue=hunt] .qc-sigil{border:3px solid #d23a2a;background:repeating-conic-gradient(from 0deg,rgba(210,58,42,.55) 0 8deg,transparent 8deg 30deg);box-shadow:0 0 18px #8a120a,inset 0 0 12px #8a120a;animation:qc-flick 1.4s ease-in-out infinite}
.qg-beacon[data-cue=meet] .qc-sigil{border:2px solid #ffcf7a;background:radial-gradient(closest-side,rgba(255,190,90,.55),rgba(255,140,40,.15) 60%,transparent);box-shadow:0 0 22px rgba(255,170,60,.7);animation:qc-flick 2.6s ease-in-out infinite}
.qg-beacon[data-cue=trek] .qc-sigil{border:2px dashed var(--qc);background:repeating-linear-gradient(90deg,transparent 0 9px,color-mix(in srgb,var(--qc) 55%,transparent) 9px 13px);box-shadow:0 0 14px color-mix(in srgb,var(--qc) 60%,transparent);animation:qc-march 1.2s linear infinite}
.qg-beacon[data-cue=vigil] .qc-sigil{border:1px solid var(--qc);background:radial-gradient(circle at 50% 0,#ffe3a0 0 2px,transparent 3px),radial-gradient(circle at 0 50%,#ffe3a0 0 2px,transparent 3px),radial-gradient(circle at 100% 50%,#ffe3a0 0 2px,transparent 3px),radial-gradient(circle at 50% 100%,#ffe3a0 0 2px,transparent 3px);box-shadow:0 0 0 6px color-mix(in srgb,var(--qc) 25%,transparent),0 0 16px var(--qc);animation:qc-flick 3.2s ease-in-out infinite}
.qg-beacon[data-cue=craft] .qc-sigil{border:2px solid var(--qc);border-radius:4px;transform:scaleY(.38) rotate(45deg);width:46px;height:46px;left:-23px;top:-23px;box-shadow:0 0 14px var(--qc),inset 0 0 10px var(--qc)}
.qg-beacon[data-cue=bond] .qc-sigil{border:2px solid var(--qc);box-shadow:0 0 0 5px rgba(0,0,0,.35),0 0 0 7px var(--qc),0 0 18px var(--qc)}
@keyframes qc-flick{0%,100%{opacity:.75}40%{opacity:1}55%{opacity:.6}}
@keyframes qc-march{to{background-position:13px 0}}
body.reduce .qc-sigil{animation:none!important}`;
  function css() { if (document.getElementById("lc-qcues-css")) return; const s = document.createElement("style"); s.id = "lc-qcues-css"; s.textContent = CSS; document.head.appendChild(s); }
  const SCALE = /scale\(([\d.]+)\)/, TR = /translate\((-?[\d.]+)px/;
  let VW = 0; const vw = () => { if (!VW) { const w = document.getElementById("world"); VW = (w && w.clientWidth) || window.innerWidth; } return VW; };
  window.addEventListener("resize", () => { VW = 0; });
  function paint() {
    const G = window.LCQuestGuide; if (!G || !G._ || !G._.beacons.size || typeof state === "undefined") return;
    css();
    const byId = new Map((state.quests || []).map((q) => [q.id, q]));
    for (const [id, b] of G._.beacons) {
      const q = byId.get(id); if (!q) continue;
      const cue = cueOf(q), key = cue.kind + "|" + cue.line;
      if (b.qcKey !== key) {
        b.qcKey = key; b.beacon.dataset.cue = b.edge.dataset.cue = cue.kind;
        const sm = b.beacon.querySelector("small");
        let bd = b.beacon.querySelector(".qc-badge"); if (!bd && sm) { bd = document.createElement("span"); bd.className = "qc-badge"; sm.insertBefore(bd, sm.firstChild); }
        if (bd) bd.innerHTML = "<i>" + cue.glyph + "</i>" + cue.line.replace(/[<&]/g, "");
        if (!b.beacon.querySelector(".qc-sigil")) { const sg = document.createElement("i"); sg.className = "qc-sigil"; b.beacon.insertBefore(sg, b.beacon.firstChild); }
        let eg = b.edge.querySelector(".qc-g"); if (!eg) { eg = document.createElement("i"); eg.className = "qc-g"; b.edge.appendChild(eg); } eg.textContent = cue.glyph;
      }
      // keep labels at native size whatever the beacon's distance scale (questguide shrinks beacons to 0.46-0.6 at range)
      if (b.beacon.style.display !== "none") {
        const m = SCALE.exec(b.beacon.style.transform), k = m ? +m[1] : 1, s = Math.max(1, Math.min(2.2, 1 / Math.max(0.3, k)));
        if (b.qcS !== s.toFixed(2)) { b.qcS = s.toFixed(2); b.beacon.style.setProperty("--qcs", b.qcS); }
        // keep the label on screen (phones: a mark near the side cut its title in half). Width is measured only when the
        // text or the tracked state changes, so no per-frame layout read.
        const on = b.beacon.classList.contains("on"), sm = b.beacon.querySelector("small");
        if (sm && (b.qcOn !== on || b.qcWKey !== key)) { b.qcOn = on; b.qcWKey = key; b.qcW = sm.offsetWidth; }
        const t = TR.exec(b.beacon.style.transform), x = t ? +t[1] : 0, half = (b.qcW || 0) * k * s / 2, W = vw();
        let dx = 0; if (half && W) { if (x - half < 6) dx = 6 - (x - half); else if (x + half > W - 6) dx = (W - 6) - (x + half); }
        const lx = (dx / Math.max(0.05, k)).toFixed(1) + "px";
        if (b.qcX !== lx) { b.qcX = lx; b.beacon.style.setProperty("--qcx", lx); }
      }
    }
    // --qcx is applied after questguide's frame(), so rerun the tracker/edge dodge now.
    try { if (typeof G.dodgeLabels === "function") G.dodgeLabels(); } catch (e) {}
  }
  function install() {
    if (typeof applyCamera !== "function" || !window.LCQuestGuide) return false;
    if (applyCamera.qc) return true;
    const base = applyCamera;
    applyCamera = function () { const r = base.apply(this, arguments); try { paint(); } catch (e) {} return r; }; // eslint-disable-line no-global-assign
    applyCamera.qc = true; applyCamera.qg = base.qg;
    setInterval(() => { try { if (!document.hidden) paint(); } catch (e) {} }, 1000);
    return true;
  }
  if (!install()) { document.addEventListener("DOMContentLoaded", install); window.addEventListener("load", install); }
  window.LCQuestCues = { cueOf, paint, CUES };
})();
