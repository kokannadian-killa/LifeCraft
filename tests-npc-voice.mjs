// NPC voice placeholder (Web Speech API) with a stub synth. No browser, no audio.
import { createRequire } from "node:module";
import fs from "node:fs";
const require = createRequire(import.meta.url);
let pass = 0, fail = 0;
const ok = (name, cond, info = "") => { cond ? pass++ : fail++; console.log((cond ? "PASS " : "FAIL ") + name + (info ? "  " + info : "")); };

function stubSynth() {
  const spoken = [];
  let cancels = 0;
  const voices = [
    { name: "Daniel", lang: "en-GB" }, { name: "Samantha", lang: "en-US" }, { name: "Amelie", lang: "fr-CA" }, { name: "Karen", lang: "en-AU" }
  ];
  globalThis.speechSynthesis = { speak: (u) => spoken.push(u), cancel: () => { cancels++; }, getVoices: () => voices };
  globalThis.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
  return { spoken, cancels: () => cancels };
}
const stub = stubSynth();
const V = require("./npc-voice.js");

ok("supported with stub", V.supported() === true);
ok("default on when pref missing", V.enabled({}) === true && V.enabled({ npcVoice: true }) === true);
ok("off when pref false", V.enabled({ npcVoice: false }) === false);

ok("speak returns true", V.speak("alden", "Hey, traveler.", {}) === true);
const a = stub.spoken[stub.spoken.length - 1];
ok("spoken text is the line", a && a.text === "Hey, traveler.");
const p = V.profileFor("alden");
ok("Alden uses his own pitch and rate", a.pitch === p.pitch && a.rate === p.rate);
const v1 = V.pickVoice("maren"), v2 = V.pickVoice("maren");
ok("voice pick is stable per NPC", v1 && v1 === v2);
ok("voice pick prefers English", v1 && /^en/.test(v1.lang));
ok("same line is not repeated while showing", V.speak("alden", "Hey, traveler.", {}) === false);
ok("unknown NPC still gets a stable profile", JSON.stringify(V.profileFor("someone")) === JSON.stringify(V.profileFor("someone")));
const ids = ["alden", "maren", "dorran", "tamsin", "malvane", "vexa", "corvin", "skarn", "rook", "ixara", "pennywhistle"];
const sig = new Set(ids.map((i) => JSON.stringify(V.profileFor(i))));
ok("story NPCs have distinct pitch/rate profiles", sig.size >= 9, "distinct=" + sig.size);

const before = stub.spoken.length;
ok("toggle off blocks speech", V.speak("maren", "Hello.", { npcVoice: false }) === false && stub.spoken.length === before);
const c0 = stub.cancels();
V.stop();
ok("stop cancels speech", stub.cancels() > c0);

// Dialogue reader
const fakeModal = (hidden, html) => ({ hidden, querySelector(sel) {
  if (sel === ".dialogue") return html.dialogue ? html.dialogue : null;
  return null;
} });
const dlg = {
  getAttribute: (k) => (k === "data-npc" ? "dorran" : null),
  querySelector: (sel) => sel === "h2" ? { textContent: "Dorran Pike" } : sel === "p.note" ? { textContent: "Make one small thing." } : null
};
const info = V.readDialogue(fakeModal(false, { dialogue: dlg }));
ok("reads speaker id and line from an open dialogue", info && info.id === "dorran" && info.text === "Make one small thing.");
ok("closed modal reads nothing", V.readDialogue(fakeModal(true, { dialogue: dlg })) === null);
ok("non-dialogue modal reads nothing", V.readDialogue(fakeModal(false, {})) === null);

// Unsupported: no synth at all
delete globalThis.speechSynthesis;
delete globalThis.SpeechSynthesisUtterance;
delete require.cache[require.resolve("./npc-voice.js")];
const V2 = require("./npc-voice.js");
let threw = false;
try { ok("unsupported: supported() false", V2.supported() === false); ok("unsupported: speak fails silently", V2.speak("alden", "Hi", {}) === false); V2.stop(); V2.sync(); } catch (e) { threw = true; }
ok("unsupported: nothing throws", !threw);

const src = fs.readFileSync(new URL("./npc-voice.js", import.meta.url), "utf8");
ok("no API key or remote voice service in client code", !/api[_-]?key|elevenlabs|pollinations|https?:\/\//i.test(src));
const idx = fs.readFileSync(new URL("./index.html", import.meta.url), "utf8");
ok("index.html loads npc-voice.js", /npc-voice\.js\?v=BUILD/.test(idx));
const app = fs.readFileSync(new URL("./app.js", import.meta.url), "utf8");
ok("Options has the NPC voices toggle, default on", /data-id="npcVoice" \$\{state\.npcVoice !== false \? "checked" : ""\}/.test(app));

console.log(fail ? "FAIL " + fail + " / " + (pass + fail) : "ok " + pass);
process.exit(fail ? 1 : 0);
