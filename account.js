/* LifeCraft accounts and cloud saves (Supabase). Optional: guest play is unchanged.
   Loaded lazily after boot (see index.html), so it never slows the first load.
   Uses Supabase's REST API directly (no SDK download). Only the publishable key is here. */
(function () {
  "use strict";
  if (window.LCAccount) return;
  var CFG = window.LC_ACCOUNT_CONFIG || {};
  var URL_ = CFG.url || "https://uefeiyormazjkezkvldj.supabase.co";
  var KEY_ = CFG.key || "sb_publishable_NTUgy043Q03sb5EwxJHS_A_aDX7MPPT";
  var GOOGLE = CFG.google === true;            // stays hidden until Ko supplies a Google OAuth client
  var EMAIL_LINKS = CFG.emailLinks === true;   // magic-link sign-in; needs a mail sender that reaches players
  // Sign-in is on for dev3 only (dev3 hosts, or a dev3 build on localhost). The live site keeps "Sign-in coming soon".
  var DEV3_LOGIN_HOST = /^(dev3\.lifecraft\.world|([a-z0-9-]+\.)?lifecraft-dev3\.pages\.dev|localhost|127\.0\.0\.1)$/i.test(location.hostname);
  var AUTH_ENABLED = CFG.enabled === true || (CFG.enabled !== false && DEV3_LOGIN_HOST && (window.LC_DEV3 === true || /dev3/i.test(location.hostname)));
  var SESSION = "lifecraft.account.session";
  var STAY = "lifecraft.account.stay";          // "0" = don't stay signed in (session ends when the browser closes)
  var META = "lifecraft.account.meta";
  var BACKUP = "lifecraft.account.backup";
  var SAVE_KEYS = ["lifecraft.v1.sanctum", "lifecraft.story.v1", "lifecraft.commons", "lifecraft.worldextras.v1"];
  var MAIN = "lifecraft.v1.sanctum";
  var SYNC_EVERY = 45000, CHECK_EVERY = 15000;

  function ls(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); return true; } catch (e) { return false; } }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function jparse(s) { try { return JSON.parse(s); } catch (e) { return null; } }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // ---------- session ----------
  function ss(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function staySignedIn() { return ls(STAY) !== "0"; }
  function session() { return jparse(ls(SESSION)) || jparse(ss(SESSION)); }
  function setSession(s) {
    if (!s) { lsDel(SESSION); try { sessionStorage.removeItem(SESSION); } catch (e) {} return; }
    if (staySignedIn()) { lsSet(SESSION, JSON.stringify(s)); try { sessionStorage.removeItem(SESSION); } catch (e) {} }
    else { try { sessionStorage.setItem(SESSION, JSON.stringify(s)); } catch (e) {} lsDel(SESSION); }
  }
  function meta() { return jparse(ls(META)) || {}; }
  function setMeta(m) { lsSet(META, JSON.stringify(m)); }
  function signedIn() { var s = session(); return !!(s && s.access_token && s.user && s.user.id); }

  function req(path, opts) {
    opts = opts || {};
    var h = { apikey: KEY_, "Content-Type": "application/json" };
    if (opts.token) h.Authorization = "Bearer " + opts.token;
    if (opts.prefer) h.Prefer = opts.prefer;
    return fetch(URL_ + path, { method: opts.method || "GET", headers: h, body: opts.body ? JSON.stringify(opts.body) : undefined })
      .then(function (r) {
        return r.text().then(function (t) {
          var data = t ? jparse(t) : null;
          if (!r.ok) { var e = new Error((data && (data.msg || data.message || data.error_description || data.error)) || ("HTTP " + r.status)); e.status = r.status; e.code = data && (data.error_code || data.code); throw e; }
          return data;
        });
      });
  }
  function keepSession(d) {
    if (!d || !d.access_token) return null;
    var s = { access_token: d.access_token, refresh_token: d.refresh_token, expires_at: Math.floor(Date.now() / 1000) + (d.expires_in || 3600), user: { id: d.user && d.user.id, email: d.user && d.user.email } };
    setSession(s); return s;
  }
  var refreshing = null;
  function token() {
    var s = session();
    if (!s) return Promise.reject(new Error("not signed in"));
    if (s.expires_at - 60 > Date.now() / 1000) return Promise.resolve(s.access_token);
    if (!refreshing) refreshing = req("/auth/v1/token?grant_type=refresh_token", { method: "POST", body: { refresh_token: s.refresh_token } })
      .then(function (d) { refreshing = null; var n = keepSession(d); return n.access_token; })
      .catch(function (e) { refreshing = null; if (e.status === 400 || e.status === 401) { setSession(null); } throw e; });
    return refreshing;
  }
  function authed(path, opts) { return token().then(function (t) { opts = opts || {}; opts.token = t; return req(path, opts); }); }

  // ---------- save snapshot ----------
  function stripSamples(raw) {
    var c = jparse(raw);
    if (!c || typeof c !== "object") return raw;
    if (c.players) Object.keys(c.players).forEach(function (id) { if (c.players[id] && c.players[id].sample) delete c.players[id]; });
    return JSON.stringify(c);
  }
  function snapshot() {
    var keys = {};
    SAVE_KEYS.forEach(function (k) { var v = ls(k); if (v != null) keys[k] = k === "lifecraft.commons" ? stripSamples(v) : v; });
    return { format: 1, keys: keys, savedAt: Date.now() };
  }
  function stable(o) {
    if (o === null || typeof o !== "object") return JSON.stringify(o);
    if (Array.isArray(o)) return "[" + o.map(stable).join(",") + "]";
    return "{" + Object.keys(o).sort().map(function (k) { return JSON.stringify(k) + ":" + stable(o[k]); }).join(",") + "}";
  }
  function fingerprint(snap) {
    if (!snap || !snap.keys) return "";
    var out = {};
    Object.keys(snap.keys).forEach(function (k) {
      var v = jparse(snap.keys[k]);
      if (k === "lifecraft.commons" && v && v.players) { v = JSON.parse(JSON.stringify(v)); Object.keys(v.players).forEach(function (id) { if (v.players[id]) delete v.players[id].seen; }); }
      out[k] = v == null ? snap.keys[k] : v;
    });
    var s = stable(out), h = 5381;
    for (var i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
    return (h >>> 0).toString(36) + ":" + s.length;
  }
  function mainOf(snap) { return snap && snap.keys ? jparse(snap.keys[MAIN]) : null; }
  function hasProgress(snap) {
    var m = mainOf(snap);
    if (!m || typeof m !== "object") return false;
    // a freshly created character (begun, level 1, nothing earned) counts as no progress
    if ((m.history || []).length) return true;
    if ((Number(m.xp) || 0) > 0 || (Number(m.coins) || 0) > 0 || (Number(m.level) || 0) > 1) return true;
    return false; // starter gear is owned from the start, so it doesn't count as progress
  }
  function summary(snap, when) {
    var m = mainOf(snap) || {};
    var last = when || (snap && snap.savedAt) || null;
    return { name: m.name || "Traveler", level: Number(m.level) || 0, gold: Number(m.coins) || 0, xp: Number(m.xp) || 0,
      last: last ? new Date(last).toLocaleString() : "unknown" };
  }
  function backup(label, snap) {
    var list = jparse(ls(BACKUP)) || [];
    list.unshift({ label: label, at: Date.now(), snap: snap });
    list = list.slice(0, 3);
    if (!lsSet(BACKUP, JSON.stringify(list))) { list = list.slice(0, 1); lsSet(BACKUP, JSON.stringify(list)); }
  }
  // The game writes its in-memory state on beforeunload/visibilitychange, which would undo a replaced save.
  // While a chosen save is being loaded, ignore writes to the synced keys.
  var holdWrites = false;
  var protoSet = Storage.prototype.setItem, protoRemove = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { if (holdWrites && this === window.localStorage && SAVE_KEYS.indexOf(k) >= 0) return; return protoSet.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { if (holdWrites && this === window.localStorage && SAVE_KEYS.indexOf(k) >= 0) return; return protoRemove.call(this, k); };
  function applySnapshot(snap) {
    // Keep whatever is on this phone first, then write the chosen save and reload so the game loads it normally.
    backup("Before loading the account save", snapshot());
    SAVE_KEYS.forEach(function (k) {
      if (snap.keys && snap.keys[k] != null) {
        var v = snap.keys[k];
        if (k === "lifecraft.commons") { // keep this phone's sample players; they are never part of an account
          var local = jparse(ls(k)), cloud = jparse(v);
          if (local && cloud && local.players && cloud.players) { Object.keys(local.players).forEach(function (id) { if (local.players[id] && local.players[id].sample) cloud.players[id] = local.players[id]; }); v = JSON.stringify(cloud); }
        }
        lsSet(k, v);
      }
    });
    holdWrites = true;
    window.__lcAccountReloading = true;
    setTimeout(function () { location.reload(); }, 300);
  }

  // ---------- cloud ----------
  function getCloud() {
    var uid = session().user.id;
    return authed("/rest/v1/saves?select=data,version,updated_at&user_id=eq." + encodeURIComponent(uid))
      .then(function (rows) { return rows && rows[0] ? rows[0] : null; });
  }
  function putCloud(snap, expected) {
    return authed("/rest/v1/rpc/put_save", { method: "POST", body: { p_data: snap, p_expected_version: expected || 0 } })
      .then(function (rows) { return rows && rows[0] ? rows[0] : null; });
  }
  function upsertProfile() {
    var s = session(); if (!s) return Promise.resolve();
    var m = jparse(ls(MAIN)) || {};
    var row = { user_id: s.user.id, display_name: String(m.name || "").slice(0, 24), class_name: String(m.className || "").slice(0, 32), level: Math.max(0, Math.min(100, Number(m.level) || 0)) };
    return authed("/rest/v1/profiles?on_conflict=user_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: row }).catch(function () {});
  }

  var status = "", busy = false, conflict = null;
  function setStatus(t) { status = t; paint(); }

  // After sign-in (or on load while signed in): decide upload / download / ask.
  function reconcile() {
    if (!signedIn()) return Promise.resolve();
    var uid = session().user.id, m = meta(), phone = snapshot();
    return getCloud().then(function (cloud) {
      if (m.userId && m.userId !== uid) m = {};            // a different account used this phone before
      if (!cloud) {
        if (!hasProgress(phone) && m.userId !== uid) { setMeta({ userId: uid, version: 0, fp: fingerprint(phone) }); setStatus("Signed in. Your progress will be saved to your account."); return; }
        return putCloud(phone, 0).then(function (r) { setMeta({ userId: uid, version: r.version, fp: fingerprint(phone) }); upsertProfile(); setStatus("Signed in. This phone's progress is now saved to your account."); });
      }
      var cloudSnap = cloud.data, same = fingerprint(phone) === fingerprint(cloudSnap);
      if (same) { setMeta({ userId: uid, version: cloud.version, fp: fingerprint(cloudSnap) }); setStatus("Signed in. Your account save is up to date."); return; }
      if (m.userId === uid && m.version === cloud.version) {
        // Cloud unchanged since our last sync: the phone moved on, upload it.
        return upload(true);
      }
      if (m.userId === uid && m.fp === fingerprint(phone)) {
        // Phone unchanged since our last sync: another device moved on, take the cloud copy (phone copy kept as backup).
        setMeta({ userId: uid, version: cloud.version, fp: fingerprint(cloudSnap) });
        setStatus("Loading your account save. This phone's copy is kept as a backup.");
        applySnapshot(cloudSnap); return;
      }
      if (!hasProgress(phone)) {
        setMeta({ userId: uid, version: cloud.version, fp: fingerprint(cloudSnap) });
        setStatus("Loading your account save.");
        applySnapshot(cloudSnap); return;
      }
      // Both sides have progress and differ: ask. Nothing is overwritten until the player picks.
      conflict = { phone: phone, cloud: cloudSnap, version: cloud.version, updated: cloud.updated_at };
      setStatus("Choose which save to keep.");
      showConflict();
    }).catch(function (e) {
      if (!navigator.onLine || !e.status) setStatus("Offline. Your progress stays on this phone and will sync when you're back online.");
      else setStatus("Could not reach your account right now. Your progress stays on this phone.");
    });
  }

  function upload(quiet) {
    if (!signedIn() || conflict || busy) return Promise.resolve();
    var m = meta(), phone = snapshot(), fp = fingerprint(phone);
    if (m.userId === session().user.id && m.fp === fp) return Promise.resolve();
    if (!navigator.onLine) { setStatus("Offline. Your progress stays on this phone and will sync when you're back online."); return Promise.resolve(); }
    busy = true;
    return putCloud(phone, m.userId === session().user.id ? (m.version || 0) : 0).then(function (r) {
      busy = false;
      if (r && r.conflict) return reconcile();
      setMeta({ userId: session().user.id, version: r.version, fp: fp });
      upsertProfile();
      setStatus("Saved to your account at " + new Date().toLocaleTimeString() + ".");
    }).catch(function (e) {
      busy = false;
      setStatus(!navigator.onLine || !e.status ? "Offline. Your progress stays on this phone and will sync when you're back online." : "Could not save to your account right now. Your progress stays on this phone.");
    });
  }

  function choose(which) {
    if (!conflict) return;
    var c = conflict, uid = session().user.id;
    conflict = null;
    if (which === "phone") {
      backup("Account save, replaced by this phone's save", c.cloud);
      busy = true;
      putCloud(c.phone, c.version).then(function (r) {
        busy = false;
        if (r && r.conflict) return reconcile();
        setMeta({ userId: uid, version: r.version, fp: fingerprint(c.phone) });
        upsertProfile();
        setStatus("Kept this phone's save. The account save is kept as a backup on this phone.");
        closeModal();
      }).catch(function () { busy = false; conflict = c; setStatus("Could not save your choice. Nothing was changed."); });
    } else {
      setMeta({ userId: uid, version: c.version, fp: fingerprint(c.cloud) });
      setStatus("Loading the account save. This phone's save is kept as a backup.");
      closeModal();
      applySnapshot(c.cloud);
    }
  }

  // ---------- auth actions ----------
  function friendly(e) {
    var msg = String(e && e.message || e);
    if (!navigator.onLine || !e.status) return "You seem to be offline. Try again when you're connected.";
    if (/invalid login credentials/i.test(msg)) return "That email and password don't match.";
    if (/already registered|already exists/i.test(msg)) return "That email already has an account. Try signing in.";
    if (/password/i.test(msg) && /least|short|weak/i.test(msg)) return "Please use a password with at least 6 characters.";
    if (/not confirmed/i.test(msg)) return "Check your email to confirm, then sign in here.";
    if (/rate limit/i.test(msg)) return "Too many tries. Please wait a little and try again.";
    if (/valid email|invalid.*email/i.test(msg)) return "Please enter a valid email address.";
    return "Something went wrong: " + msg;
  }
  function signUp(email, password) {
    setStatus("Creating your account...");
    return req("/auth/v1/signup?redirect_to=" + encodeURIComponent(location.origin + location.pathname), { method: "POST", body: { email: email, password: password } }).then(function (d) {
      if (keepSession(d)) return afterSignIn();          // autoconfirm on: signed in right away
      form.mode = "in"; form.email = email;
      setStatus("Check your email to confirm, then sign in here.");   // confirmation required: not an error
      paint();
      var em2 = document.getElementById("lc-acc-email"); if (em2) em2.value = email;
    }).catch(function (e) { setStatus(friendly(e)); });
  }
  function signIn(email, password) {
    setStatus("Signing in...");
    return req("/auth/v1/token?grant_type=password", { method: "POST", body: { email: email, password: password } })
      .then(function (d) { keepSession(d); return afterSignIn(); })
      .catch(function (e) { setStatus(friendly(e)); });
  }
  function afterSignIn() { paint(); return reconcile(); }
  function signOut() {
    var m = meta(), dirty = signedIn() && m.fp !== fingerprint(snapshot());
    var go = function () {
      var s = session();
      var done = function () { setSession(null); setMeta({}); conflict = null; setStatus("Signed out. Your progress stays on this phone."); };
      if (s && navigator.onLine) return req("/auth/v1/logout?scope=local", { method: "POST", token: s.access_token }).catch(function () {}).then(done);
      done();
    };
    if (dirty && navigator.onLine && !conflict) {
      setStatus("Saving to your account before signing out...");
      return upload(true).then(function () {
        var m2 = meta();
        if (signedIn() && m2.fp !== fingerprint(snapshot()) && !conflict) return askSignOut(go);
        if (conflict) { setStatus("Choose which save to keep before signing out."); return; }
        return go();
      });
    }
    if (dirty || conflict) return askSignOut(go);
    return go();
  }
  function deleteAccount() {
    setStatus("Deleting your account...");
    return authed("/rest/v1/rpc/delete_own_account", { method: "POST", body: {} }).then(function () {
      setSession(null); setMeta({}); conflict = null;
      setStatus("Your account and its cloud save are deleted. The progress on this phone is still here.");
    }).catch(function (e) { setStatus(friendly(e)); });
  }
  function restoreBackup(i) {
    var list = jparse(ls(BACKUP)) || [];
    if (!list[i]) return;
    var snap = list[i].snap;
    backup("Before restoring a backup", snapshot());
    SAVE_KEYS.forEach(function (k) { if (snap.keys && snap.keys[k] != null) lsSet(k, snap.keys[k]); });
    var m = meta(); m.fp = ""; setMeta(m);   // next sync compares again instead of silently uploading
    holdWrites = true;
    window.__lcAccountReloading = true;
    location.reload();
  }

  // ---------- UI ----------
  function css() {
    if (document.getElementById("lc-account-css")) return;
    var s = document.createElement("style"); s.id = "lc-account-css";
    s.textContent = "#lc-account{margin:10px 0;color:#f6e7c8}#lc-account p,#lc-account label,#lc-account b,#lc-account .eyebrow{color:#f6e7c8 !important}#lc-account .note{color:#e6d3ad !important}#lc-account .lc-acc-box{border:1px solid #8a6420;background:#1a140e;padding:12px;border-radius:6px}" +
      "#lc-account button,#lc-acc-modal button{min-height:48px;min-width:48px}" +
      "#lc-account input{min-height:48px;width:100%;box-sizing:border-box;font-size:16px;margin:4px 0 10px;padding:6px 10px}" +
      "#lc-account .lc-acc-status{min-height:1.4em}#lc-account .actions{display:flex;flex-wrap:wrap;gap:8px}" +
      "#lc-acc-modal{position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:9999;display:flex;align-items:center;justify-content:center;padding:14px}" +
      "#lc-acc-modal .lc-acc-card{background:#1a140e;color:#f6e7c8;border:1px solid #c9a24a;max-width:420px;width:100%;max-height:92vh;overflow:auto;padding:16px;border-radius:8px;font-size:16px}" +
      "#lc-acc-modal .lc-acc-pick{border:1px solid #8a6420;padding:10px;margin:10px 0}#lc-acc-modal button{width:100%;margin-top:6px}";
    document.head.appendChild(s);
  }
  var form = { mode: "in", email: "" };
  function panel() {
    var s = session();
    var html = '<div class="eyebrow">ACCOUNT AND CLOUD SAVE</div><div class="lc-acc-box">';
    if (signedIn()) {
      html += "<p>Signed in as <b>" + esc(s.user.email || "your account") + "</b>. Your progress is saved to your account as you play.</p>" +
        '<div class="actions"><button class="ghost" data-lc-acc="sync">Save to account now</button><button class="ghost" data-lc-acc="signout">Sign out</button></div>' +
        '<p class="note">Signing out keeps the progress on this phone.</p>' +
        '<div class="actions"><button class="ghost" data-lc-acc="delete">Delete my account</button></div>' +
        '<p class="note">Deleting removes your account and its cloud save. The progress on this phone stays.</p>';
    } else if (!AUTH_ENABLED) {
      html += "<p>Your progress is saved on this device automatically. Playing without an account works as usual.</p>" +
        '<div class="actions"><button class="ghost" type="button" disabled aria-disabled="true">Sign-in coming soon</button></div>';
    } else {
      html += "<p>Optional. Sign in to keep your progress safe and continue on another phone. Playing without an account works exactly as before.</p>" +
        '<label class="field">Email<input id="lc-acc-email" type="email" autocomplete="email" inputmode="email" value="' + esc(form.email) + '"></label>' +
        '<label class="field">Password<input id="lc-acc-pass" type="password" autocomplete="' + (form.mode === "up" ? "new-password" : "current-password") + '"></label>' +
        '<div class="actions">' + (form.mode === "up"
          ? '<button class="primary" data-lc-acc="signup">Create account</button><button class="ghost" data-lc-acc="mode-in">I already have an account</button>'
          : '<button class="primary" data-lc-acc="signin">Sign in</button><button class="ghost" data-lc-acc="mode-up">Create an account</button>') + "</div>" +
        '<label class="field" style="display:flex;align-items:center;gap:8px"><input id="lc-acc-stay" type="checkbox" style="width:auto;min-height:24px;margin:0"' + (staySignedIn() ? " checked" : "") + "> Stay signed in on this device</label>";
      if (EMAIL_LINKS) html += '<div class="actions"><button class="ghost" data-lc-acc="magic">Email me a sign-in link</button></div>';
      if (GOOGLE) html += '<div class="actions"><button class="ghost" data-lc-acc="google">Sign in with Google</button></div>';
      html += '<p class="note">If you forget your password, it can\'t be reset by email yet. Keep it somewhere safe.</p>';
    }
    var bk = jparse(ls(BACKUP)) || [];
    if (bk.length) {
      html += '<p class="note">Backups kept on this phone:</p><div class="actions">';
      bk.forEach(function (b, i) { html += '<button class="ghost" data-lc-acc="restore" data-i="' + i + '">Restore: ' + esc(b.label) + " (" + esc(new Date(b.at).toLocaleString()) + ")</button>"; });
      html += "</div>";
    }
    html += '<p class="note lc-acc-status" role="status" aria-live="polite">' + esc(status) + '</p><p class="note"><a href="privacy.html" target="_blank" rel="noopener">What an account stores</a></p></div>';
    return html;
  }
  function paint() {
    var host = document.getElementById("lc-account");
    if (!host) return;
    var em = host.querySelector("#lc-acc-email"), pw = host.querySelector("#lc-acc-pass");
    var focused = document.activeElement && host.contains(document.activeElement) ? document.activeElement.id : "";
    var vals = em ? { e: em.value, p: pw ? pw.value : "" } : null;
    host.innerHTML = panel();
    if (vals) { em = host.querySelector("#lc-acc-email"); pw = host.querySelector("#lc-acc-pass"); if (em) em.value = vals.e; if (pw) pw.value = vals.p; }
    if (focused) { var f = document.getElementById(focused); if (f) f.focus(); }
  }
  function mount() {
    if (location.hash.replace("#", "") !== "options") return;
    var view = document.getElementById("view");
    if (!view || document.getElementById("lc-account")) return;
    var anchor = null, ebs = view.querySelectorAll(".eyebrow");
    for (var i = 0; i < ebs.length; i++) if (ebs[i].textContent.trim() === "ACCOUNT TOOLS") anchor = ebs[i];
    var host = document.createElement("div"); host.id = "lc-account";
    if (anchor) anchor.parentNode.insertBefore(host, anchor); else view.appendChild(host);
    paint();
  }
  function modal(html) {
    closeModal();
    var d = document.createElement("div"); d.id = "lc-acc-modal"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
    d.innerHTML = '<div class="lc-acc-card">' + html + "</div>";
    document.body.appendChild(d);
  }
  function closeModal() { var d = document.getElementById("lc-acc-modal"); if (d) d.remove(); }
  function card(sum, title) {
    return '<div class="lc-acc-pick"><b>' + esc(title) + "</b><br>" + esc(sum.name) + " · Level " + sum.level + "<br>Gold: " + sum.gold + " · XP: " + sum.xp + "<br>Last played: " + esc(sum.last) + "</div>";
  }
  function showConflict() {
    if (!conflict) return;
    modal('<h2>Which save do you want to keep?</h2><p>This phone and your account both have progress, and they are different. Pick one. The other is kept as a backup on this phone, so nothing is lost.</p>' +
      card(summary(conflict.phone), "This phone") + '<button class="primary" data-lc-acc="keep-phone">Keep this phone\'s save</button>' +
      card(summary(conflict.cloud, conflict.updated), "Your account") + '<button class="primary" data-lc-acc="keep-cloud">Keep the account save</button>');
  }
  function askSignOut(go) {
    modal('<h2>Sign out?</h2><p>Some progress on this phone is not saved to your account yet' + (navigator.onLine ? "" : " (you are offline)") + '. It stays on this phone after you sign out, but your account won\'t have it.</p>' +
      '<button class="primary" data-lc-acc="signout-cancel">Stay signed in</button><button class="ghost" data-lc-acc="signout-confirm">Sign out anyway</button>');
    askSignOut.go = go;
  }
  function askDelete() {
    modal('<h2>Delete your account?</h2><p>This permanently deletes your account and the save stored in it. The progress on this phone stays, and you can keep playing as a guest.</p>' +
      '<button class="primary" data-lc-acc="delete-cancel">Keep my account</button><button class="ghost" data-lc-acc="delete-confirm">Delete my account</button>');
  }

  document.addEventListener("change", function (ev) {
    var t = ev.target;
    if (!t || t.id !== "lc-acc-stay") return;
    if (t.checked) lsDel(STAY); else lsSet(STAY, "0");
    var s = session(); if (s) setSession(s);   // move a live session to the chosen storage
  });
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-lc-acc]");
    if (!b) return;
    ev.preventDefault();
    var a = b.getAttribute("data-lc-acc");
    var em = document.getElementById("lc-acc-email"), pw = document.getElementById("lc-acc-pass");
    var email = em ? em.value.trim() : "", pass = pw ? pw.value : "";
    if (em) form.email = email;
    if (!AUTH_ENABLED && (a === "mode-up" || a === "mode-in" || a === "signup" || a === "signin" || a === "google" || a === "magic")) return;
    if (a === "mode-up") { form.mode = "up"; paint(); }
    else if (a === "mode-in") { form.mode = "in"; paint(); }
    else if (a === "signup" || a === "signin") {
      if (!email || !pass) return setStatus("Please enter your email and password.");
      if (a === "signup" && pass.length < 6) return setStatus("Please use a password with at least 6 characters.");
      (a === "signup" ? signUp : signIn)(email, pass);
    }
    else if (a === "google") { location.href = URL_ + "/auth/v1/authorize?provider=google&redirect_to=" + encodeURIComponent(location.origin + location.pathname); }
    else if (a === "sync") { if (conflict) showConflict(); else { setStatus("Saving..."); reconcile(); } }
    else if (a === "signout") signOut();
    else if (a === "signout-confirm") { closeModal(); if (askSignOut.go) askSignOut.go(); }
    else if (a === "signout-cancel") closeModal();
    else if (a === "delete") askDelete();
    else if (a === "delete-cancel") closeModal();
    else if (a === "delete-confirm") { closeModal(); deleteAccount(); }
    else if (a === "keep-phone") choose("phone");
    else if (a === "keep-cloud") choose("cloud");
    else if (a === "restore") restoreBackup(+b.getAttribute("data-i"));
  });

  // ---------- sync loop (modest: only uploads when the save changed) ----------
  var lastSeen = "";
  setInterval(function () {
    mount();
    if (!signedIn() || conflict || window.__lcAccountReloading) return;
    var fp = fingerprint(snapshot());
    if (fp !== lastSeen) { lastSeen = fp; upload(true); }
  }, CHECK_EVERY);
  setInterval(function () { if (signedIn() && !conflict) upload(true); }, SYNC_EVERY);
  window.addEventListener("online", function () { if (signedIn()) reconcile(); });
  document.addEventListener("visibilitychange", function () { if (document.hidden && signedIn() && !conflict) upload(true); });
  window.addEventListener("hashchange", function () { setTimeout(mount, 0); });
  new MutationObserver(function () { mount(); }).observe(document.getElementById("view") || document.body, { childList: true, subtree: false });

  // Google / magic-link return: tokens arrive in the URL fragment.
  function fromFragment() {
    if (!/access_token=/.test(location.hash)) return false;
    var p = new URLSearchParams(location.hash.slice(1));
    keepSession({ access_token: p.get("access_token"), refresh_token: p.get("refresh_token"), expires_in: +p.get("expires_in") || 3600, user: {} });
    history.replaceState(null, "", location.pathname + location.search + "#options");
    return authed("/auth/v1/user").then(function (u) { var s = session(); s.user = { id: u.id, email: u.email }; setSession(s); return true; });
  }

  css();
  window.LCAccount = { reconcile: reconcile, upload: upload, snapshot: snapshot, signedIn: signedIn, fingerprint: fingerprint, state: function () { return { status: status, conflict: !!conflict, meta: meta() }; } };
  Promise.resolve(fromFragment()).then(function () {
    mount();
    if (signedIn()) return reconcile().then(function () { if (conflict) showConflict(); });
  }).catch(function () {});
})();
