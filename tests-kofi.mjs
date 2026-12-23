// tests-kofi.mjs: static check that the Ko-fi support link stays in Options and privacy.html.
// J27. Does not change the link. Fails if the href, target="_blank", or rel noopener is missing.
import fs from "node:fs";
import assert from "node:assert/strict";

export const KOFI_HREF = "https://ko-fi.com/ko_kannadian";

function attr(attrs, name) {
  const m = String(attrs).match(new RegExp("\\b" + name + "\\s*=\\s*(\"([^\"]*)\"|'([^']*)')", "i"));
  return m ? (m[2] ?? m[3]) : null;
}

/** True when markup has an <a> to KOFI_HREF with target="_blank" and rel containing noopener. */
export function hasKofiSupportLink(markup) {
  const re = /<a\b([^>]*)>/gi;
  let m;
  while ((m = re.exec(String(markup)))) {
    const href = attr(m[1], "href");
    const target = attr(m[1], "target");
    const rel = attr(m[1], "rel") || "";
    if (href === KOFI_HREF && target === "_blank" && rel.split(/\s+/).includes("noopener")) return true;
  }
  return false;
}

export function optionsMarkup(appSrc) {
  const start = String(appSrc).indexOf("function viewOptions()");
  if (start < 0) return "";
  const next = String(appSrc).indexOf("\nfunction ", start + 1);
  return String(appSrc).slice(start, next < 0 ? undefined : next);
}

/** Rewrite only the Ko-fi <a ...> open tag, leaving other links alone. */
export function rewriteKofiAnchor(markup, rewrite) {
  return String(markup).replace(/<a\b[^>]*>/gi, (tag) => (tag.includes(KOFI_HREF) ? rewrite(tag) : tag));
}

let pass = 0;
const ok = (name, fn) => { fn(); pass++; console.log("ok", name); };

const privacy = fs.readFileSync(new URL("./privacy.html", import.meta.url), "utf8");
const app = fs.readFileSync(new URL("./app.js", import.meta.url), "utf8");
const options = optionsMarkup(app);

ok("privacy.html has the Ko-fi support link", () => {
  assert.equal(hasKofiSupportLink(privacy), true);
});
ok("Options markup in app.js has the Ko-fi support link", () => {
  assert.ok(options.includes("function viewOptions()"), "viewOptions() missing from app.js");
  assert.equal(hasKofiSupportLink(options), true);
});
ok("checker fails if the Ko-fi href is removed", () => {
  const dropHref = (tag) => tag.replace(KOFI_HREF, "");
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(privacy, dropHref)), false);
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(options, dropHref)), false);
});
ok("checker fails without target=_blank", () => {
  const dropTarget = (tag) => tag.replace(/\s*target="_blank"/, "");
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(privacy, dropTarget)), false);
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(options, dropTarget)), false);
});
ok("checker fails without noopener in rel", () => {
  const dropNoopener = (tag) => tag.replace(/\bnoopener\b\s*/, "");
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(privacy, dropNoopener)), false);
  assert.equal(hasKofiSupportLink(rewriteKofiAnchor(options, dropNoopener)), false);
});

console.log("kofi: " + pass + " passed");
