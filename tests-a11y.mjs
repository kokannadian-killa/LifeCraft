// tests-a11y.mjs: static checks for always-on accessibility (labels, 48 px targets, focus-visible).
// Does not cover world-extras.js area controls (J28 / PR #23).
import fs from "node:fs";
import assert from "node:assert/strict";

const read = (name) => fs.readFileSync(new URL("./" + name, import.meta.url), "utf8");
const app = read("app.js");
const styles = read("styles.css");
const battle = read("battle.js");
const battleCss = read("battle.css");
const quest = read("questguide.js");
const features = read("features.css");
const storyCss = read("story.css");
const worldfx = read("worldfx.js");

let pass = 0;
const ok = (name, fn) => { fn(); pass++; console.log("ok", name); };

ok("world chrome icon buttons keep aria-labels", () => {
  for (const lab of ["Zoom in", "Zoom out", "Center on you", "Follow my real location", "Show or hide street names"]) {
    assert.ok(app.includes('aria-label="' + lab + '"'), "missing " + lab);
  }
});
ok("compass, pane close, dock and map marks have accessible names", () => {
  assert.ok(app.includes('aria-label="Nordic compass, magnetic north"'));
  assert.ok(app.includes('aria-label="Close panel and show the map"'));
  assert.ok(app.includes('aria-label="${label}"'));
  assert.ok(app.includes('data-act="field-cache"') && app.includes('aria-label="${esc(i.data.name)}"'));
  assert.ok(app.includes('data-act="horde"') && app.includes('aria-label="${esc(i.data.name)} · ${i.data.count}"'));
  assert.ok(app.includes('data-act="talk"') && app.includes('aria-label="${esc(i.data.name)}"'));
});
ok("quest tracker collapse, seal and minimap are named", () => {
  assert.ok(quest.includes('aria-label="Minimap: tap for the full map"'));
  assert.ok(quest.includes('aria-label="Collapse or expand quests"'));
  assert.ok(quest.includes('aria-label="${pr.kind === "reached" ? "Record" : "Seal"} ${h(q.title)}"'));
});
ok("satchel, battle help and bestiary cards are named", () => {
  assert.ok(battle.includes('setAttribute("aria-label", "Open satchel")'));
  assert.ok(battle.includes('aria-label="How battles work"'));
  assert.ok(battle.includes('role="button" aria-label="${esc(e.name)}"'));
  assert.ok(battle.includes('e.key !== "Enter" && e.key !== " "'));
});
ok("worldfx tap buttons set aria-label from their visible name", () => {
  assert.ok(worldfx.includes('b.setAttribute("aria-label", lab)'));
});
ok("world chrome buttons are 48x48", () => {
  assert.match(styles, /#world \.world-chrome button \{ width: 48px; height: 48px;/);
  assert.doesNotMatch(styles, /#world \.world-chrome button \{ width: 46px; height: 46px;/);
});
ok("phone CSS keeps 48 px targets on main controls", () => {
  assert.match(styles, /@media \(max-width: 980px\) \{[\s\S]*min-height: 48px;/);
  assert.ok(styles.includes("#lc-satchel"));
  assert.match(battleCss, /#lc-satchel \{[^}]*min-height: 48px;/);
  assert.match(battleCss, /\.lc-tut-btn \{ min-width: 48px; min-height: 48px; \}/);
  assert.match(features, /\.qg-rec \{[^}]*min-height: 48px;/);
  assert.match(features, /\.gi-tip-actions button \{ flex: 1; min-height: 48px;/);
  assert.match(storyCss, /\.chip-pick \{[^}]*min-height: 48px;/);
});
ok("focus-visible outlines stay in the main stylesheet", () => {
  assert.match(styles, /:focus-visible \{ outline: 2px solid var\(--ember\); outline-offset: 2px; \}/);
  assert.match(styles, /\.qg-mini:focus-visible, \.gi-slot:focus-visible, \.lc-bx-card\.met:focus-visible, #lc-satchel:focus-visible/);
});
ok("world-extras area controls are left to PR #23", () => {
  const extras = read("world-extras.js");
  assert.ok(extras.includes('aria-label", "Your territory color"') || extras.includes('aria-label="Your territory color"') || extras.includes("Your territory color"));
});

console.log("a11y: " + pass + " passed");
