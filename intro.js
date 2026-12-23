// Intro film: plays fullscreen before the game ONCE per browser (lifecraft.introSeen, set when it ends, is skipped or
// fails; ?intro=1 replays it). Autoplay with sound is tried first; if the browser blocks it, a "Tap to begin" button
// starts it with sound. Skip is shown to everyone (QA nov19). Automated browsers skip it unless ?intro=1 (test hook).
// preload="metadata": the 5 MB film only downloads once it plays (after Tap to begin), so it does not starve the map on slow connections.
// The film is the 720p re-encode assets/intro-720.mp4 (5.0 MB; the 1080p original assets/intro.mp4 is kept).
(function () {
  var q = new URLSearchParams(location.search);
  var dev = q.get("dev") === "1";
  try { dev = dev || localStorage.getItem("lifecraft.devUnlocked") === "1"; } catch (e) {}
  if (q.get("intro") === "0" || (navigator.webdriver && q.get("intro") !== "1")) return;
  var SEEN = "lifecraft.introSeen";
  try { if (localStorage.getItem(SEEN) === "1" && q.get("intro") !== "1") return; } catch (e) {}
  var root = document.createElement("div");
  root.id = "intro"; root.setAttribute("role", "dialog"); root.setAttribute("aria-label", "LifeCraft intro");
  root.innerHTML = '<video playsinline preload="metadata" poster="assets/intro-poster.jpg?v=bf012cd"><source src="assets/intro-720.mp4?v=nov19a" type="video/mp4"></video>' +
    '<button type="button" class="intro-begin" hidden><span>Tap to begin</span><small>Sound on</small></button>' +
    '<button type="button" class="intro-skip">Skip</button>';
  document.documentElement.classList.add("intro-on");
  document.body.appendChild(root);
  var v = root.querySelector("video"), begin = root.querySelector(".intro-begin"), done = false;
  function finish(why) {
    if (done) return; done = true; root.dataset.end = why;
    try { localStorage.setItem(SEEN, "1"); } catch (e) {}
    try { v.pause(); } catch (e) {}
    root.classList.add("out");
    // Keep the shell hidden until the film is gone. Removing intro-on during the fade
    // let the side menu and a leftover character card flash through the title.
    setTimeout(function () {
      root.remove();
      document.documentElement.classList.remove("intro-on");
      window.dispatchEvent(new Event("lifecraft:intro-done"));
    }, 280);
  }
  window.lifecraftIntro = { finish: finish, root: root };
  // Sound option (Ko: "all playback respects the in-game sound option, never force audio"): a returning player who turned
  // Sound and music off gets the film muted (muted autoplay is allowed, so no Tap to begin either). QA nov19.
  var soundOff = false;
  try { var sv = JSON.parse(localStorage.getItem("lifecraft.v1.sanctum") || "null"); soundOff = !!(sv && sv.sound === false); } catch (e) {}
  if (soundOff) { var sm = begin.querySelector("small"); if (sm) sm.textContent = "Sound off"; }
  function play() {
    v.muted = soundOff; v.volume = soundOff ? 0 : 1;
    var p = v.play();
    if (p && p.then) p.then(function () { begin.hidden = true; root.dataset.state = "playing"; }, function (err) {
      if (err && err.name === "NotAllowedError") { begin.hidden = false; root.dataset.state = "blocked"; } else finish("error");
    });
  }
  begin.addEventListener("click", function () { begin.hidden = true; play(); });
  var skip = root.querySelector(".intro-skip");
  if (skip) skip.addEventListener("click", function () { finish("skip"); });
  window.addEventListener("keydown", function (e) {
    if (done) return;
    if (e.key === "Escape") { e.preventDefault(); finish("skip"); }
  });
  v.addEventListener("ended", function () { finish("ended"); });
  v.addEventListener("error", function () { finish("error"); }, true);
  v.querySelector("source").addEventListener("error", function () { finish("error"); });
  // Stalled network for too long before the first frame: don't trap the player.
  setTimeout(function () { if (!done && v.readyState < 2 && root.dataset.state !== "blocked") finish("timeout"); }, 15000);
  play();
})();
