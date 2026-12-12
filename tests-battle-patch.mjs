// J3: battle screen patches in place, one rAF clock, one queued tap. Node, no browser.
import fs from "node:fs";
import vm from "node:vm";

const VOID = new Set(["img", "br", "input", "meta", "link"]);
class ClassList {
  constructor(el) { this.el = el; }
  add(...xs) { for (const x of xs) if (x) this.el.classes.add(x); }
  remove(...xs) { for (const x of xs) this.el.classes.delete(x); }
  contains(x) { return this.el.classes.has(x); }
  forEach(fn) { [...this.el.classes].forEach((c) => fn(c)); }
}
class El {
  constructor(tag) {
    this.tag = (tag || "div").toLowerCase();
    this.classes = new Set();
    this.classList = new ClassList(this);
    this.attrs = {};
    this.dataset = {};
    this.style = {};
    this.children = [];
    this.parent = null;
    this.hidden = false;
    this.disabled = false;
    this._text = "";
    this.inserts = 0;
    this.connected = false;
  }
  get isConnected() { let n = this; while (n) { if (n.connected) return true; n = n.parent; } return false; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || "").join(""); }
  set textContent(v) { this._text = String(v); this.children = []; }
  set innerHTML(html) { this._htmlSets = (this._htmlSets || 0) + 1; this.children = []; this._text = ""; parseInto(String(html), this); }
  appendChild(n) { n.parent = this; this.children.push(n); return n; }
  remove() { if (!this.parent) return; this.parent.children = this.parent.children.filter((c) => c !== this); this.parent = null; }
  insertAdjacentHTML(where, html) {
    this.inserts++;
    const box = new El("div"); parseInto(html, box);
    const nodes = box.children.splice(0);
    const kids = this.parent ? this.parent.children : this.children;
    const at = this.parent ? kids.indexOf(this) : 0;
    const put = (n) => { n.parent = where === "afterbegin" || where === "beforeend" ? this : this.parent; };
    if (where === "afterbegin") { nodes.forEach(put); this.children.unshift(...nodes); }
    else if (where === "beforeend") { nodes.forEach(put); this.children.push(...nodes); }
    else if (where === "beforebegin") { nodes.forEach(put); kids.splice(at, 0, ...nodes); }
    else { nodes.forEach(put); kids.splice(at + 1, 0, ...nodes); }
  }
  querySelector(sel) { return query(this, sel)[0] || null; }
  querySelectorAll(sel) { return query(this, sel); }
}
function parseInto(html, parent) {
  const root = parent, stack = [parent];
  const re = /<!--[\s\S]*?-->|<\/([a-zA-Z0-9]+)>|<([a-zA-Z0-9]+)([^>]*?)(\/?)>|([^<]+)/g;
  let m;
  while ((m = re.exec(html))) {
    if (m[1]) { while (stack.length > 1 && stack[stack.length - 1].tag !== m[1].toLowerCase()) stack.pop(); if (stack.length > 1) stack.pop(); continue; }
    if (m[2]) {
      const el = new El(m[2]);
      const attrs = m[3] || "";
      attrs.replace(/([:@\w-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|(\S+)))?/g, (_, k, a, b, c) => {
        const v = a ?? b ?? c ?? "";
        el.attrs[k] = v;
        if (k === "class") v.split(/\s+/).filter(Boolean).forEach((cl) => el.classes.add(cl));
        else if (k.startsWith("data-")) el.dataset[k.slice(5).replace(/-([a-z])/g, (x, ch) => ch.toUpperCase())] = v;
        else if (k === "style") { const w = /width\s*:\s*([^;]+)/.exec(v); if (w) el.style.width = w[1].trim(); }
        return "";
      });
      stack[stack.length - 1].appendChild(el);
      if (!VOID.has(el.tag) && !m[4]) stack.push(el);
      continue;
    }
    if (m[5] && m[5].trim()) stack[stack.length - 1]._text += m[5];
  }
  return root;
}
function matchSimple(el, s) {
  let rest = s.trim();
  const nots = [];
  rest = rest.replace(/:not\(([^)]+)\)/g, (_, n) => { nots.push(n); return ""; });
  let tag = "";
  const tm = /^([a-zA-Z][\w-]*)/.exec(rest);
  if (tm) { tag = tm[1].toLowerCase(); rest = rest.slice(tm[0].length); }
  const classes = [];
  rest = rest.replace(/\.([\w-]+)/g, (_, c) => { classes.push(c); return ""; });
  const attrs = [];
  rest = rest.replace(/\[([^\]=\s]+)(?:\s*=\s*"([^"]*)")?\]/g, (_, k, v) => { attrs.push([k, v]); return ""; });
  if (rest.trim()) return false;
  if (tag && el.tag !== tag) return false;
  if (!classes.every((c) => el.classes.has(c))) return false;
  if (nots.some((n) => matchSimple(el, n))) return false;
  for (const [k, v] of attrs) { if (!(k in el.attrs)) return false; if (v !== undefined && el.attrs[k] !== v) return false; }
  return true;
}
function matchSel(el, sel) {
  sel = sel.trim();
  const child = /^(.*)>\s*([^>]+)$/.exec(sel);
  if (child) return matchSimple(el, child[2].trim()) && !!el.parent && matchSel(el.parent, child[1].trim());
  const desc = /^(.*\S)\s+([^\s>]+)$/.exec(sel);
  if (desc && matchSimple(el, desc[2])) { let p = el.parent; while (p) { if (matchSel(p, desc[1])) return true; p = p.parent; } return false; }
  return matchSimple(el, sel);
}
function query(root, sel) {
  const parts = sel.split(",").map((s) => s.trim());
  const out = [];
  (function walk(n) { for (const c of n.children || []) { if (parts.some((p) => matchSel(c, p))) out.push(c); walk(c); } })(root);
  return out;
}

const modal = new El("div"); modal.id = "modal"; modal.hidden = true; modal.connected = true;
const store = {};
let now = 1000, timeouts = 0;
const rafQ = [];
const sandbox = {
  console, Math, Date, Promise, JSON, Number, String, Object, Array, Set, Map, parseInt, parseFloat, isFinite, isNaN,
  localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: (k) => { delete store[k]; } },
  location: { search: "" },
  navigator: {},
  performance: { now: () => now },
  requestAnimationFrame: (fn) => { rafQ.push(fn); return rafQ.length; },
  cancelAnimationFrame() {},
  setTimeout: () => { timeouts++; return 0; },
  clearTimeout() {},
  setInterval: () => 1,
  clearInterval() {},
  matchMedia: () => ({ matches: false }),
  fetch: () => Promise.resolve({ ok: false, json: () => Promise.resolve(null) }),
  document: {
    addEventListener() {}, removeEventListener() {},
    getElementById: (id) => (id === "modal" ? modal : null),
    createElement: (t) => new El(t),
    body: new El("body")
  },
  esc: (s) => String(s ?? ""),
  charArt: () => "assets/hero.png",
  state: { className: "Barbarian", gender: "male", level: 5, skills: [], coins: 0, potions: { heal: 1, fury: 0 }, hp: 80, sound: false },
  paintWorld() { sandbox.mapPaints = (sandbox.mapPaints || 0) + 1; },
  addEventListener() {},
  removeEventListener() {}
};
sandbox.globalThis = sandbox;
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(new URL("./combat-sim.js", import.meta.url), "utf8"), sandbox, { filename: "combat-sim.js" });
const src = fs.readFileSync(new URL("./battle.js", import.meta.url), "utf8") + `
globalThis.__btl = { get battle(){return battle;}, set battle(v){battle=v;}, clock: BCLK, frame: battleClockFrame, animMs: HORDE_CONFIG.animMs };
`;
vm.runInContext(src, sandbox, { filename: "battle.js" });
const { battleAct, paintBattle, spriteSheet, revalidateHordes, CombatSim, __btl } = sandbox;
const paintWorld = () => sandbox.paintWorld();

let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };
function advance(ms) {
  const end = now + ms; let guard = 0;
  while (now < end && guard++ < 800) {
    now = Math.min(end, now + 16);
    const batch = rafQ.splice(0);
    if (!batch.length) break;
    for (const fn of batch) fn(now);
  }
}

const b = CombatSim.makeTestBattle({ playerLevel: 5, foeLevel: 5 });
Object.assign(b, { id: "h1", name: "Ash Walkers", log: "Ready.", phase: "open", count: 3, img: "assets/horde-ash.png", struck: false, crit: false, lastHit: 0, healed: 0, potion: "", gear: null, boss: false, focus: false, fury: 0, cd: 0, queued: null, busy: false });
__btl.battle = b;
const you0 = b.you;
timeouts = 0;
battleAct("idle");
ok("idle before first attack deals no damage", b.you === you0 && b.playerAttacked === false, "you=" + b.you);
ok("idle before first attack schedules no turn beat", __btl.clock.jobs.length === 0 && timeouts === 0, "jobs=" + __btl.clock.jobs.length + " timeouts=" + timeouts);

paintBattle();
const horde = modal.querySelector(".lc-horde");
const youHp = modal.querySelector("[data-you-hp]");
const built = modal._htmlSets;
ok("battle screen built once", built === 1 && !!horde && !!youHp);
paintBattle();
ok("second paint patches in place", modal._htmlSets === 1 && modal.querySelector(".lc-horde") === horde && modal.querySelector("[data-you-hp]") === youHp);

const foe0 = b.foe;
timeouts = 0;
battleAct("strike");
ok("strike paints without rebuilding the screen", modal._htmlSets === 1 && modal.querySelector(".lc-horde") === horde);
ok("strike updates HP text in place", modal.querySelector("[data-foe-hp]").textContent.startsWith(String(Math.max(0, b.foe))) && b.foe < foe0);
ok("turn beat is on the rAF clock, not setTimeout", __btl.clock.jobs.length === 1 && timeouts === 0, "jobs=" + __btl.clock.jobs.length + " timeouts=" + timeouts);
battleAct("guard");
ok("tap during the animation is queued", b.queued === "guard" && b.busy === true);
advance(__btl.animMs + 32);
ok("queued guard runs when the beat ends", b.phase === "guard" && b.queued == null, "phase=" + b.phase + " q=" + b.queued);
ok("log updated in place", (modal.querySelector("p.note").textContent || "").includes("guard"));
ok("horde node survived the turn", modal.querySelector(".lc-horde") === horde && modal._htmlSets === 1);

sandbox.mapPaints = 0;
paintWorld();
ok("map repaint is held while a battle is open", sandbox.mapPaints === 0, "n=" + sandbox.mapPaints);
ok("horde revalidation waits out the fight", revalidateHordes() === 0 && revalidateHordes.defer === true);
__btl.battle = null;
paintWorld();
ok("map repaint resumes after the fight", sandbox.mapPaints === 1, "n=" + sandbox.mapPaints);

const sheet = new El("i"); sheet.connected = true;
const frames = { cols: 4, rows: 1, clips: { idle: { start: 0, count: 4, fps: 10, loop: true } } };
sandbox.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(frames) });
spriteSheet(sheet, { dir: "assets/sprites/x/", frames: "assets/sprites/x/frames.json", atlas: "a.webp" }, ["idle"]);
await new Promise((r) => setTimeout(r, 0));
const pos0 = sheet.style.backgroundPosition;
ok("sprite clip joined the one clock", __btl.clock.clips.length === 1 && sheet._btlSheet === "on", "clips=" + __btl.clock.clips.length);
spriteSheet(sheet, { dir: "assets/sprites/x/", frames: "assets/sprites/x/frames.json" }, ["idle"]);
advance(120);
ok("second spriteSheet does not add another clip", __btl.clock.clips.length === 1);
ok("clock advances the clip frame", sheet.style.backgroundPosition !== pos0, pos0 + " -> " + sheet.style.backgroundPosition);

console.log(pass + "/" + (pass + fail) + " passed");
if (fail) process.exit(1);
