/* LifeCraft life story: the player's real life is the main quest.
   Origin interview -> Calling + arcs -> life chapters (beginning, turning point, ending) made of real quests
   -> Chronicle pages, Hall of Deeds relics, Book of Your Year, shareable cards, Legends (JSON).
   Manifesto: no guilt, no streak loss, no penalties. A gap is "a quiet season". Location is optional and opt-in.
   Everything lives in this browser (localStorage key lifecraft.story.v1). Reads the map only through
   window.LifeCraftMap / app globals; the map can call LifeCraftStory.placeVisit({lat,lng,tags,name}). */
window.LifeCraftStory = (function () {
  "use strict";
  var KEY = "lifecraft.story.v1";
  var DAY = 864e5;
  var QUIET_DAYS = 5;          // a gap this long becomes a quiet season (never a penalty)
  var STAGE_DAYS = [0, 7, 14]; // turning point opens a week in, the ending two weeks in: chapters run for weeks
  var LORE_DAYS = 3;           // distinct days at one spot before it earns a name
  var STAGE_NAMES = ["The beginning", "The turning point", "The ending"];

  // ---------- Storyteller (template implementation; an LLM can replace it) ----------
  /* TONE RULES for any storyteller (templates or an LLM):
     1. Plain, warm, humane words. Short sentences. Speak like a kind neighbour, not a quest-giver in a trailer.
     2. Never guilt, shame, compare to others, or mention lost streaks, "failure", "missed", "behind", "lazy".
     3. A gap is a quiet season. A set-aside goal is a choice that was allowed. Rest counts.
     4. Dark-fantasy flavour is set dressing (lanterns, ash, old roads, ravens), never threat aimed at the player.
     5. Use only real facts given in ctx (counts, dates, places, class). Never invent achievements or numbers.
     6. No medical, financial or diagnostic claims. No pressure to buy, share or reveal anything.
     7. Keep pages under ~90 words and NPC lines under ~40 words.
     Interface: writePage(ctx) -> string, npcLine(ctx) -> string. ctx.kind picks the template family. */
  function pick(list, seed) { if (!list.length) return ""; var i = seed == null ? Math.floor(Math.random() * list.length) : Math.abs(seed) % list.length; return list[i]; }
  function fill(t, c) { return String(t).replace(/\{(\w+)\}/g, function (_, k) { return c[k] == null || c[k] === "" ? "" : String(c[k]); }).replace(/\s+([.,])/g, "$1").replace(/\s{2,}/g, " ").trim(); }
  var PAGE_T = {
    origin: [
      "{name} came to the village carrying {leaving}. Sera poured tea and listened. By the time the cup was empty, a Calling had a name: {calling}. The first road was {arc}.",
      "On {date}, {name} the {cls} sat by Sera's fire and said it out loud: {become}. The village wrote it down as {calling}. {arc} begins here.",
      "Some people arrive with a map. {name} arrived with a hope: {become}. That was enough. The Calling was named {calling}, and the first chapter, {arc}, was opened."
    ],
    chapter: [
      "{arc} is finished. Between {start} and {end}, {name} the {cls} kept {count} promises on this road{placeBit}. The turning point came on {turn}. Nobody counted the hard days against it. They were part of the road.",
      "Write it plainly: {name} began {arc} on {start} and closed it on {end}. {count} real deeds, {days} days{placeBit}. {mentor} said it best: \"You did this. I only kept the lantern lit.\"",
      "The last page of {arc}. {count} quests, from the first small step on {start} to the end on {end}{placeBit}. The {cls} who finished it is not the one who started. That is the point."
    ],
    stage: [
      "{stage} of {arc}. {name} has kept {count} promises on this road so far. {mentor} nodded and lit the next lantern.",
      "{arc} turns a page: {stage}. {count} deeds behind, a few ahead. Nothing is due. The road waits at your pace."
    ],
    quiet: [
      "A quiet season. For {days} days the lanterns burned low and {name} was living a life away from the board. That counts. On {date}, {name} came home, and the village was glad.",
      "{days} days passed without a word in the ledger. The village calls that a quiet season, not a gap. Sera kept the kettle warm. {name} came back on {date}.",
      "Seasons turn. This one was quiet: {days} days. Whatever filled them was real life too. The Chronicle picks up again on {date}, with nothing taken."
    ],
    era: [
      "The era of {era} closes. From {start} to {end}, {name} kept {count} promises and finished {chapters} chapter(s){placeBit}. A new era opens: {next}.",
      "Here ends {era}: {days} days, {count} deeds, {chapters} chapter(s) closed. {name} turns toward {next}. What was learned comes along."
    ],
    milestone: [
      "{count} deeds now stand in the Chronicle. The latest: {title}. {name} the {cls} keeps walking.",
      "Ink for deed number {count}: {title}, on {date}. Small things, kept. That is how a life story is written."
    ],
    place: [
      "{name} keeps coming back to one spot. The village has started calling it {place}. {history}",
      "Paths wear in where feet return. After {days} visits, the place got a name: {place}. {history}"
    ]
  };
  var NPC_T = {
    greet: ["Hi {name}. {progress} {placeBit}", "Good to see you, {name}. {progress}", "There you are. {progress} No rush on any of it."],
    mentor: [
      "I'm walking {arc} with you. {progress} Take the next step when it fits your day.",
      "You've kept {count} promises on {arc}. I'm proud of that. The next one can wait for you.",
      "{arc} isn't a race. {progress} I'll be here."
    ],
    rival: [
      "{count} on your road? Huh. I'd better get moving on mine. Friendly race, no prize, no loser.",
      "Saw you at it again. You make me want to keep up. That's a compliment.",
      "I'll be honest, I started my own version of {arc} after watching you. Want to swap notes sometime?"
    ],
    helped: [
      "You helped me, you know. Watching you keep at {arc} got me out the door this week.",
      "I still think about what you said. I tried a small step too. Thank you.",
      "I keep the lantern you gave me on my sill. Whenever I see it I think: one more small thing."
    ],
    aside: [
      "You set {aside} down. That's allowed. Putting a thing down is a choice you get to make. It'll keep.",
      "About {aside}: life moved, so you moved. I'm not disappointed. Pick it up again if you ever want to, or don't.",
      "{aside} is resting on the shelf. Nothing was lost. Everything you did on it still counts."
    ],
    homecoming: [
      "Welcome home, {name}. It's been {days} days. We kept your seat. Nothing's owed, nothing's lost. Tea?",
      "Look who's back! {days} days, a quiet season. We missed you, that's all. Come warm up.",
      "Hi {name}. {days} days away. Whatever you were carrying, you can set it down here. Your road is where you left it."
    ],
    place: [
      "Been out by {place} lately? Folks say the old stones there remember footsteps.",
      "I heard you've been at {place}. Good spot. The ravens like it too.",
      "{place} again? It suits you."
    ]
  };
  var templateStoryteller = {
    tone: "plain, warm, humane; dark-fantasy dressing; no guilt",
    writePage: function (ctx) {
      var c = Object.assign({ name: "the traveler", cls: "traveler" }, ctx);
      c.placeBit = c.places && c.places.length ? ", by way of " + c.places.slice(0, 3).join(", ") : "";
      return fill(pick(PAGE_T[ctx.kind] || PAGE_T.milestone, ctx.seed), c);
    },
    npcLine: function (ctx) {
      var c = Object.assign({ name: "friend" }, ctx);
      c.placeBit = c.place ? "I hear you've found your way to " + c.place + "." : "";
      if (!c.progress) c.progress = c.count ? "You've kept " + c.count + " promises on your road." : "Your road starts whenever you like.";
      return fill(pick(NPC_T[ctx.kind] || NPC_T.greet, ctx.seed), c);
    }
  };

  // ---------- Goal-to-arc templates ----------
  function Q(title, text, effort) { return { title: title, text: text, effort: effort || "Short" }; }
  var ARCS = {
    fit: { goal: "Get fit", title: "The Iron Oath", calling: "Oathbearer of Iron", pillar: "Body", mentor: "brann", relic: "Oath-band of Iron", keys: /fit|gym|strong|run|exercise|weight|health|muscle|lose/i,
      stages: [[Q("Ten minutes of moving", "Walk, stretch, dance, anything. Ten minutes and you're done."), Q("Find your pace", "A short walk or workout at a pace you could talk at. Rest counts too.")],
        [Q("The first hard set", "Pick one thing that feels a bit hard and do it once, safely."), Q("Bring someone along", "Ask a friend to move with you, or tell someone what you're doing.")],
        [Q("The long walk", "A longer walk or session than when you started. Any length that is longer counts."), Q("Swear the oath again", "Write down what moving gives you now. Keep it somewhere you'll see it.")]] },
    career: { goal: "Change careers", title: "The Road Out of Ashford", calling: "Wayfinder", pillar: "Skills", mentor: "warden", relic: "Waymark of Ashford", keys: /career|job|work|promotion|business|hire|resume|cv/i,
      stages: [[Q("Name the road", "Write one sentence about the work you want next. Rough is fine."), Q("Ask one person", "Message someone who does that work and ask one honest question.")],
        [Q("Make one thing", "Build, write or learn one small thing that work needs."), Q("Update your scroll", "Touch up your CV or profile with one true line.", "Small")],
        [Q("Knock on a door", "Apply, pitch or ask for one real chance."), Q("Look back at Ashford", "Write what you'd tell yourself on day one of this road.")]] },
    learn: { goal: "Learn something", title: "The Lantern Library", calling: "Lantern Scholar", pillar: "Mind", mentor: "ilya", relic: "Ilya's brass bookmark", keys: /learn|study|read|language|school|course|skill|degree|guitar|piano/i,
      stages: [[Q("Choose the book", "Pick the one thing you want to learn. Just pick."), Q("Twenty quiet minutes", "Study for twenty minutes. Stop when the time is done.")],
        [Q("Teach it back", "Explain one idea to someone, or write it as if you were."), Q("The hard chapter", "Spend a session on the part you've been avoiding.")],
        [Q("Show your work", "Make or do something with what you learned."), Q("Shelve the book", "Write three things you know now that you didn't before.")]] },
    rest: { goal: "Sleep and rest better", title: "The Long Night's Mending", calling: "Keeper of the Hearth-Night", pillar: "Body", mentor: "sera", relic: "Sera's night candle", keys: /sleep|rest|tired|burnout|energy/i,
      stages: [[Q("Bank the fire", "Pick a wind-down time tonight and keep to it if you can."), Q("A dark, quiet room", "Change one thing to make your room calmer.", "Small")],
        [Q("Screens down early", "Put screens away thirty minutes before bed, once."), Q("A daylight walk", "Get outside in morning light for a few minutes.")],
        [Q("Three good nights", "Notice three nights that went well. They don't need to be in a row."), Q("Write the mending", "Note what helps you rest. Keep the list.")]] },
    calm: { goal: "Feel calmer", title: "The Quiet Well", calling: "Warden of the Quiet Well", pillar: "Mind", mentor: "moss", relic: "Moss's raven feather", keys: /calm|stress|anxiety|peace|mind|mental|meditat|happy/i,
      stages: [[Q("Ten slow breaths", "Ten slow breaths, anywhere. That's the whole quest."), Q("Name the weight", "Write down one thing that's been heavy. Just name it.")],
        [Q("Talk to someone", "Tell one person how you've really been. Or a journal, if that's easier."), Q("A walk without a feed", "Walk for a bit with your phone away.")],
        [Q("Find your well", "Pick one small thing that reliably calms you. Do it on purpose."), Q("Draw from the well", "Write what you'll do next time the weight comes back.")]] },
    money: { goal: "Sort out money", title: "The Copper Ledger", calling: "Keeper of the Copper Ledger", pillar: "Skills", mentor: "jon", relic: "A copper ledger key", keys: /money|save|debt|budget|finance|rent|pay off/i,
      stages: [[Q("Open the ledger", "Write down what came in and went out this week. No judging."), Q("One small leak", "Find one small cost you don't need and cut it, if you want to.", "Small")],
        [Q("A coin set aside", "Put any amount aside on purpose. Any amount counts."), Q("Ask for help", "Talk to someone you trust, or a free advice service, about one money question.")],
        [Q("The plan on paper", "Write a simple plan for the next month."), Q("Close the ledger", "Note how this feels compared to when you started.")]] },
    create: { goal: "Make something creative", title: "The Unfinished Tapestry", calling: "Weaver of Tapestries", pillar: "Skills", mentor: "ilya", relic: "A thread of the tapestry", keys: /creat|art|write|music|paint|draw|novel|song|craft/i,
      stages: [[Q("Twenty ugly minutes", "Make something for twenty minutes. It's allowed to be bad."), Q("Set up a corner", "Make a small space where the work lives.", "Small")],
        [Q("Finish one small piece", "Take one small thing all the way to done."), Q("Show one person", "Share it with someone kind.")],
        [Q("The bigger piece", "Spend a few sessions on something a bit bigger."), Q("Hang the tapestry", "Put your work somewhere you can see it.")]] },
    connect: { goal: "Make friends", title: "The Open Hearth", calling: "Keeper of the Open Hearth", pillar: "Connect", mentor: "sera", relic: "An ember from the open hearth", keys: /friend|lonely|social|people|community|connect|date/i,
      stages: [[Q("One message", "Message someone you'd like to hear from. No reply needed for it to count."), Q("Say yes once", "Accept one invitation, or make one.")],
        [Q("Show up somewhere", "Go to a group, class or gathering once."), Q("Learn a name", "Remember someone's name and use it next time.", "Small")],
        [Q("Host the hearth", "Invite someone for tea, a walk, or a call."), Q("Count your hearth", "Write down the people who made this season warmer.")]] },
    family: { goal: "Be there for family", title: "The Kindred Oath", calling: "Kindred-sworn", pillar: "Connect", mentor: "mara", relic: "A braided kindred cord", keys: /family|kid|child|parent|partner|mom|dad|son|daughter|marriage/i,
      stages: [[Q("One full hour", "Protect one hour for someone you love. Phone away."), Q("Ask a real question", "Ask a family member something you've never asked.")],
        [Q("Keep a small tradition", "Start or keep a small ritual together."), Q("Mend one thread", "Say sorry, thank you, or I miss you to someone.")],
        [Q("The family table", "Share a meal or a call with the people who matter."), Q("Write the oath", "Write what you want your people to remember about this season.")]] },
    quit: { goal: "Break a habit", title: "The Broken Chain", calling: "Chainbreaker", pillar: "Mind", mentor: "moss", relic: "A broken iron link", keys: /quit|stop|habit|smok|drink|phone|scroll|sugar|addict/i,
      stages: [[Q("Name the chain", "Write the habit down and when it shows up. Just notice."), Q("One swap", "Pick one thing to do instead, once.")],
        [Q("Ask for a hand", "Tell someone, or look up a support group. Asking is strength."), Q("A free hour", "Spend one hour without the habit. Slips don't erase anything.")],
        [Q("Mark the change", "Notice what's different now. Write it down."), Q("Forge a new link", "Choose the good habit you're keeping instead.")]] },
    home: { goal: "Fix up my home", title: "The Mended Roof", calling: "Mender of Roofs", pillar: "Skills", mentor: "jon", relic: "Jon's iron nail", keys: /home|house|clean|tidy|declutter|room|organi/i,
      stages: [[Q("One drawer", "Clear one drawer or shelf. Just one."), Q("The fix list", "Write down what needs mending. No need to do it yet.", "Small")],
        [Q("The first repair", "Fix one thing on the list."), Q("Let something go", "Donate or toss three things you don't need.")],
        [Q("A room you like", "Make one room feel good to be in."), Q("Mend the roof", "Finish the biggest fix you can manage, or ask for help with it.")]] },
    outdoors: { goal: "Get outside more", title: "Walker's Way", calling: "Walker of the Old Ways", pillar: "Body", mentor: "mara", relic: "A walker's stone", keys: /outside|outdoor|nature|hike|park|walk|bike/i,
      stages: [[Q("Step outside", "Ten minutes outside, any weather you're safe in."), Q("A new street", "Walk a street you've never walked.")],
        [Q("Find a green place", "Visit a park, ravine or garden."), Q("Walk with someone", "Invite someone along, or join Mara's circle.")],
        [Q("The long way", "Take a longer route than ever before."), Q("Map your ways", "Write down your favourite outdoor spots.")]] },
    generic: { goal: "My own goal", title: "The Unwritten Road", calling: "Walker of the Unwritten Road", pillar: "Skills", mentor: "warden", relic: "A blank waystone", keys: /$^/,
      stages: [[Q("Write the first line", "Write your goal in one plain sentence."), Q("The smallest step", "Do the smallest real step toward it.")],
        [Q("Ask for a lantern", "Ask someone for advice or help with it."), Q("The harder step", "Do one step that stretches you a little.")],
        [Q("Arrive somewhere", "Reach one real milestone, any size."), Q("Read the road back", "Write what changed since the first line.")]] }
  };
  var GOAL_ORDER = ["fit", "career", "learn", "rest", "calm", "money", "create", "connect", "family", "quit", "home", "outdoors"];
  var LEAVING = ["Old habits", "A tired routine", "Feeling stuck", "A rough year", "Being too hard on myself", "Nothing heavy, just curious"];
  var BECOME = ["Stronger", "Calmer", "Braver", "More connected", "More skilled", "Kinder to myself"];
  var ERAS = { job: { label: "A new job", tint: "ember", music: "stonegate", flavour: "New work" }, move: { label: "A move", tint: "road", music: "town", flavour: "New ground" },
    breakup: { label: "A breakup", tint: "dusk", music: "old-hall", flavour: "Mending" }, baby: { label: "A new baby", tint: "dawn", music: "ascension", flavour: "Small hours" },
    custom: { label: "Something else", tint: "iron", music: "iron-sky", flavour: "New season" } };
  var PEOPLE_ROLE = { mentor: "Mentor", rival: "Friendly rival", helped: "Someone you helped" };

  // ---------- State ----------
  function blank() { return { v: 1, origin: null, chapters: [], pages: [], log: [], eras: [], era: null, lore: { on: false, spots: {} }, people: null, lastSeen: 0, homecoming: null, legends: [], offset: 0, seq: 0 }; }
  function load() { try { var s = JSON.parse(localStorage.getItem(KEY) || "null"); return s && s.v === 1 ? Object.assign(blank(), s) : blank(); } catch (x) { return blank(); } }
  var S = load();
  function store() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (x) {} }
  function now() { return Date.now() + (S.offset || 0); }
  function dstr(t) { return new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
  function uid(p) { S.seq = (S.seq || 0) + 1; return p + Date.now().toString(36) + S.seq; }
  function e(s) { return typeof esc === "function" ? esc(s) : String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function player() { return (typeof state !== "undefined" && state) || {}; }
  function ctxBase() { var p = player(); return { name: p.name || "the traveler", cls: p.className || "traveler", date: dstr(now()) }; }
  function npc(id) { var all = (typeof NPCS !== "undefined" ? NPCS : []).concat(typeof FOLK !== "undefined" ? FOLK : []); return all.find(function (n) { return n.id === id; }) || { id: id, name: id, role: "", img: "assets/guild-hearth.jpg" }; }
  function face(n) { try { return typeof figureOf === "function" ? figureOf(n) : n.img; } catch (x) { return n.img; } }
  function arcOf(ch) { return ch.custom || ARCS[ch.arcId] || ARCS.generic; }
  function devOn() { return typeof DEV !== "undefined" && DEV; }
  function persist() { if (typeof save === "function") save(); }
  function rerender() { if (typeof render === "function") render(); }
  function say(t) { if (typeof toast === "function") toast(t); }
  function modal(html, cls) { var m = document.getElementById("modal"); m.hidden = false; m.innerHTML = '<div class="cache story-modal ' + (cls || "") + '">' + html + "</div>"; m.scrollTop = 0; return m; }
  function closeModal() { var m = document.getElementById("modal"); m.hidden = true; m.innerHTML = ""; }
  function cap(s) { s = String(s).trim(); return s.charAt(0).toUpperCase() + s.slice(1); }

  function addPage(kind, title, ctx, extra) {
    var c = Object.assign(ctxBase(), ctx || {}, { kind: kind, seed: S.pages.length * 7 + (S.seq || 0) });
    var text = "";
    try { text = api.storyteller.writePage(c); } catch (x) {}
    if (!text) text = templateStoryteller.writePage(c);
    var page = Object.assign({ id: uid("pg"), kind: kind, title: title, text: text, at: now(), era: S.era ? S.era.label : "" }, extra || {});
    S.pages.unshift(page); store(); return page;
  }

  // ---------- Origin interview ----------
  var iv = null;
  function chips(list, sel, field) {
    return '<div class="story-chips">' + list.map(function (x) { var id = typeof x === "string" ? x : x.id, lab = typeof x === "string" ? x : x.label; return '<button type="button" class="chip-pick ' + (sel.indexOf(id) >= 0 ? "on" : "") + '" data-act="story-chip" data-field="' + field + '" data-id="' + e(id) + '">' + e(lab) + "</button>"; }).join("") + "</div>";
  }
  function openInterview(step) {
    if (step === 0 || !iv) iv = { step: 0, leaving: [], become: [], goals: [], leavingText: "", becomeText: "", goalText: "" };
    if (step != null) iv.step = step;
    var sera = npc("sera"), n = player().name || "friend";
    var nav = '<div class="actions"><button class="ghost" data-act="story-iv-back">Back</button><button class="primary" data-act="story-iv-next">Next</button></div>';
    var head = '<img class="npc-face npc-figure" src="' + face(sera) + '" alt=""><div class="eyebrow">ORIGIN · ' + (iv.step + 1) + " / 5</div><h2>" + e(sera.name) + "</h2>";
    var body = "";
    if (iv.step === 0) body = '<p class="note">Hi ' + e(n) + ". Sit down, the kettle's on. Can I ask you a few things about your real life? It helps the village tell your story. You can skip any of it, and you can change it later.</p><div class=\"actions\"><button class=\"ghost\" data-act=\"close\">Not today</button><button class=\"primary\" data-act=\"story-iv-next\">Okay, ask away</button></div>";
    if (iv.step === 1) body = '<p class="note">What are you leaving behind? Pick any, or write your own. You don\'t have to explain.</p>' + chips(LEAVING, iv.leaving, "leaving") + '<label class="field">In your words (optional)<input data-story-text="leavingText" maxlength="80" value="' + e(iv.leavingText) + '" placeholder="e.g. a job that wore me down"></label>' + nav;
    if (iv.step === 2) body = '<p class="note">And who do you want to become? There\'s no wrong answer.</p>' + chips(BECOME, iv.become, "become") + '<label class="field">In your words (optional)<input data-story-text="becomeText" maxlength="80" value="' + e(iv.becomeText) + '" placeholder="e.g. someone who finishes things"></label>' + nav;
    if (iv.step === 3) body = '<p class="note">What do you most want right now? Pick up to three. Each one becomes a chapter.</p>' + chips(GOAL_ORDER.map(function (k) { return { id: k, label: ARCS[k].goal }; }), iv.goals, "goals") + '<label class="field">Something else (optional)<input data-story-text="goalText" maxlength="60" value="' + e(iv.goalText) + '" placeholder="e.g. run a 5k, learn guitar"></label>' + nav;
    if (iv.step === 4) {
      var plan = planFromInterview();
      body = '<p class="note">Thank you. Here\'s how the village will tell it. Your Calling: <b data-calling>' + e(plan.calling) + '</b>.</p><ul class="story-list">' + plan.arcs.map(function (a, i) { return "<li><b>" + e(a.title) + "</b> · " + e(a.goal) + (i === 0 ? " · first chapter" : " · later") + "</li>"; }).join("") + '</ul><p class="note">The first chapter adds two real-life quests to your board. Chapters run for a few weeks. Nothing expires and nothing is ever taken.</p><div class="actions"><button class="ghost" data-act="story-iv-back">Back</button><button class="primary" data-act="story-iv-done">Begin my story</button></div>';
    }
    modal(head + body, "dialogue story-interview");
  }
  function readIvText() { document.querySelectorAll("[data-story-text]").forEach(function (i) { if (iv) iv[i.dataset.storyText] = i.value.trim(); }); }
  function matchGoal(text) { if (!text) return null; for (var i = 0; i < GOAL_ORDER.length; i++) if (ARCS[GOAL_ORDER[i]].keys.test(text)) return GOAL_ORDER[i]; return "generic"; }
  function planFromInterview() {
    var ids = iv.goals.slice(0, 3), custom = null;
    if (iv.goalText) { var m = matchGoal(iv.goalText); if (m === "generic") custom = iv.goalText; if (ids.indexOf(m) < 0 && ids.length < 3) ids.push(m); }
    if (!ids.length) ids = ["generic"];
    var arcs = ids.map(function (id) { var a = ARCS[id]; return id === "generic" && custom ? { id: id, title: "The Road to " + cap(custom), goal: custom } : { id: id, title: a.title, goal: a.goal }; });
    var become = iv.becomeText || iv.become[0] || "";
    var calling = ARCS[ids[0]].calling + (become ? ", becoming " + become.toLowerCase().replace(/^(to )?(be |become )/, "") : "");
    return { ids: ids, arcs: arcs, calling: calling, custom: custom };
  }
  function finishInterview() {
    var plan = planFromInterview();
    S.origin = { leaving: iv.leavingText || iv.leaving.join(", "), become: iv.becomeText || iv.become.join(", "), goals: plan.ids, free: iv.goalText || "", calling: plan.calling, arc: plan.arcs[0].title, at: now(), queue: plan.arcs.slice(1) };
    var a0 = ARCS[plan.ids[0]];
    S.people = { mentor: a0.mentor, rival: a0.mentor === "mara" ? "brann" : "mara", helped: a0.mentor === "jon" ? "sera" : "jon", seen: {} };
    addPage("origin", "Origin: " + plan.calling, { leaving: (S.origin.leaving || "only themselves").toLowerCase(), become: (S.origin.become || "someone new").toLowerCase(), calling: plan.calling, arc: plan.arcs[0].title });
    var first = plan.arcs[0];
    var ch = startChapter(first.id, first.id === "generic" && plan.custom ? first : null);
    iv = null; closeModal(); persist(); rerender();
    say("Your story begins: " + ch.title + ". Two quests are on your board.");
  }

  // ---------- Chapters ----------
  function genericCustom(meta) { var g = ARCS.generic; return { goal: meta.goal, title: meta.title, calling: g.calling, pillar: g.pillar, mentor: g.mentor, relic: "Waystone of " + cap(meta.goal), stages: g.stages }; }
  function startChapter(arcId, customMeta, legend, user) {
    var arc = legend || (customMeta ? genericCustom(customMeta) : ARCS[arcId] || ARCS.generic);
    var ch = { id: uid("ch"), arcId: legend ? "legend" : arcId, custom: legend || (customMeta ? arc : null), title: arc.title, goal: arc.goal, stage: 0, startAt: now(), stageAt: now(), status: "active", count: 0, places: [], era: S.era ? S.era.label : "", turnAt: 0 };
    S.chapters.unshift(ch); store();
    addStageQuests(ch, user || player());
    return ch;
  }
  function stageQuests(ch) { return arcOf(ch).stages[ch.stage] || []; }
  function addStageQuests(ch, user) {
    user.quests = user.quests || [];
    var arc = arcOf(ch), flav = S.era && ERAS[S.era.kind] ? ERAS[S.era.kind].flavour + ": " : "", mentor = npc(arc.mentor || "warden");
    stageQuests(ch).forEach(function (q, i) {
      user.quests.unshift({ id: uid("sq"), pillar: arc.pillar || "Skills", type: "Main", title: q.title, text: flav + q.text, effort: q.effort, xp: 50 + ch.stage * 15, coins: 15 + ch.stage * 5, status: "active", from: arc.title + " · " + String(mentor.name).split(" ")[0], story: { ch: ch.id, stage: ch.stage, i: i } });
    });
  }
  function stageLeft(ch, user) { return (user.quests || []).filter(function (q) { return q.story && q.story.ch === ch.id && q.story.stage === ch.stage && q.status === "active"; }).length; }
  function opensAt(ch) { return ch.startAt + (STAGE_DAYS[ch.stage + 1] || 0) * DAY; }
  // Advance a chapter whose stage quests are all done, once its weeks have passed. Mutates user.quests.
  function tryAdvance(ch, user) {
    if (ch.status !== "active" || stageLeft(ch, user) > 0) return false;
    if (ch.stage >= 2) { finishChapter(ch, user); return true; }
    if (now() < opensAt(ch)) { ch.waiting = true; return false; }
    ch.waiting = false; ch.stage += 1; ch.stageAt = now(); if (ch.stage === 1) ch.turnAt = now();
    addPage("stage", ch.title + ": " + STAGE_NAMES[ch.stage], { arc: ch.title, stage: STAGE_NAMES[ch.stage], count: ch.count, mentor: npc(arcOf(ch).mentor).name }, { chapter: ch.id });
    addStageQuests(ch, user);
    return true;
  }
  function finishChapter(ch, user) {
    ch.status = "done"; ch.doneAt = now(); ch.waiting = false;
    var arc = arcOf(ch);
    var page = addPage("chapter", "Chapter closed: " + ch.title, { arc: ch.title, start: dstr(ch.startAt), end: dstr(ch.doneAt), turn: dstr(ch.turnAt || ch.stageAt), count: ch.count, days: Math.max(1, Math.round((ch.doneAt - ch.startAt) / DAY)), places: ch.places, mentor: npc(arc.mentor).name }, { chapter: ch.id, relic: arc.relic });
    ch.page = page.id; ch.relic = arc.relic;
    var next = S.origin && S.origin.queue && S.origin.queue.shift();
    if (next) startChapter(next.id, next.id === "generic" && next.goal !== ARCS.generic.goal ? next : null, null, user);
    store();
    setTimeout(function () { say("Chapter finished: " + ch.title + ". A page was written and a relic stands in the Hall of Deeds."); }, 60);
  }
  function setAside(chId) {
    var ch = S.chapters.find(function (c) { return c.id === chId; }); if (!ch) return;
    ch.status = "aside"; ch.asideAt = now();
    (player().quests || []).forEach(function (q) { if (q.story && q.story.ch === ch.id && q.status === "active") q.status = "aside"; });
    store(); persist(); rerender();
    var m = npc((S.people && S.people.mentor) || arcOf(ch).mentor);
    var line = api.storyteller.npcLine(Object.assign(ctxBase(), { kind: "aside", aside: ch.title, seed: S.log.length }));
    modal('<img class="npc-face npc-figure" src="' + face(m) + '" alt=""><div class="eyebrow">' + e(PEOPLE_ROLE.mentor).toUpperCase() + "</div><h2>" + e(m.name) + '</h2><p class="note" data-aside-line>' + e(line) + '</p><p class="stake"><b>WHAT CHANGED</b>The chapter rests on the shelf. Its quests are set aside. Everything you earned stays.</p><div class="actions"><button class="primary" data-act="story-close">Thanks</button></div>', "dialogue");
  }
  function resume(chId) {
    var ch = S.chapters.find(function (c) { return c.id === chId; }); if (!ch) return;
    ch.status = "active";
    var any = false; (player().quests || []).forEach(function (q) { if (q.story && q.story.ch === ch.id && q.status === "aside") { q.status = "active"; any = true; } });
    if (!any) tryAdvance(ch, player());
    store(); persist(); rerender(); say("Welcome back to " + ch.title + ". Everything you did still counts.");
  }

  // ---------- Engine hook: every recorded quest ----------
  function onQuest(quest, user) {
    var place = currentPlaceName();
    S.log.unshift({ title: quest.title, pillar: quest.pillar, at: now(), place: place || "", era: S.era ? S.era.label : "" });
    if (S.log.length > 2000) S.log.length = 2000;
    if (quest.story) {
      var ch = S.chapters.find(function (c) { return c.id === quest.story.ch; });
      if (ch) { ch.count += 1; if (place && ch.places.indexOf(place) < 0) ch.places.push(place); if (ch.status === "aside") ch.status = "active"; tryAdvance(ch, user); }
    }
    var n = S.log.length;
    if (S.origin && (n === 1 || n % 10 === 0)) addPage("milestone", n === 1 ? "The first deed" : n + " deeds", { count: n, title: quest.title });
    store();
  }
  function tick() { // waiting chapters open their next part once their weeks have passed
    if (!player().begun) return;
    var moved = false; S.chapters.forEach(function (ch) { if (ch.status === "active" && ch.waiting && tryAdvance(ch, player())) moved = true; });
    if (moved) { store(); persist(); rerender(); }
  }

  // ---------- Quiet seasons ----------
  function checkQuiet(silent) {
    var t = now(), last = S.lastSeen;
    S.lastSeen = t;
    if (!last || !S.origin) { store(); return null; }
    var days = Math.floor((t - last) / DAY);
    if (days < QUIET_DAYS) { store(); return null; }
    var page = addPage("quiet", "A quiet season", { days: days }, { days: days, from: last });
    S.homecoming = { days: days, at: t, page: page.id };
    store();
    if (!silent) setTimeout(openHomecoming, 900);
    return page;
  }
  function openHomecoming() {
    if (!S.homecoming) return;
    var m = document.getElementById("modal"); if (!m.hidden || !player().toured) return;
    var sera = npc("sera");
    var line = api.storyteller.npcLine(Object.assign(ctxBase(), { kind: "homecoming", days: S.homecoming.days, seed: S.pages.length }));
    modal('<img class="npc-face npc-figure" src="' + face(sera) + '" alt=""><div class="eyebrow">HOMECOMING · A QUIET SEASON</div><h2>' + e(sera.name) + '</h2><p class="note">' + e(line) + '</p><p class="stake"><b>WHAT CHANGED</b>A page called "A quiet season" was added to your Chronicle. Nothing was lost. Your chapters are where you left them.</p><div class="actions"><button class="primary" data-act="story-home-done">Good to be back</button></div>', "dialogue homecoming");
  }

  // ---------- Eras ----------
  function openEra() {
    var kinds = Object.keys(ERAS).map(function (k) { return '<button type="button" class="chip-pick" data-act="story-era-kind" data-id="' + k + '">' + e(ERAS[k].label) + "</button>"; }).join("");
    modal('<div class="eyebrow">A NEW ERA</div><h2>Has life changed?</h2><p class="note">Mark a big change and the current era closes with a recap page. Your new quests take on the new season\'s flavour. Nothing is reset.</p><div class="story-chips era-kinds">' + kinds + '</div><label class="field">Name it (optional)<input data-era-name maxlength="40" placeholder="e.g. The Calgary years"></label><div class="actions"><button class="ghost" data-act="close">Not now</button><button class="primary" data-act="story-era-go">Mark the new era</button></div>');
  }
  function markEra(kind, label) {
    if (!ERAS[kind]) kind = "custom";
    var t = now(), prev = S.era || { kind: "", label: "The first era", start: (S.origin && S.origin.at) || t };
    var deeds = S.log.filter(function (l) { return l.at >= prev.start; });
    var chapters = S.chapters.filter(function (c) { return c.status === "done" && c.doneAt >= prev.start; });
    var places = namedPlaces().filter(function (p) { return p.namedAt >= prev.start; }).map(function (p) { return p.name; });
    var nextLabel = label || ERAS[kind].label;
    addPage("era", "Era closed: " + prev.label, { era: prev.label, start: dstr(prev.start), end: dstr(t), days: Math.max(1, Math.round((t - prev.start) / DAY)), count: deeds.length, chapters: chapters.length, places: places, next: nextLabel }, { eraKind: prev.kind });
    S.eras.push({ kind: prev.kind, label: prev.label, start: prev.start, end: t, count: deeds.length });
    S.era = { kind: kind, label: nextLabel, start: t };
    store(); applyEra(true); closeModal(); rerender(); say("A new era begins: " + nextLabel + ".");
  }
  function applyEra(play) {
    Object.keys(ERAS).forEach(function (k) { document.body.classList.remove("era-" + ERAS[k].tint); });
    if (S.era && ERAS[S.era.kind]) { document.body.classList.add("era-" + ERAS[S.era.kind].tint); if (play) eraMusic(); }
  }
  function eraMusic() { try { if (S.era && ERAS[S.era.kind] && window.LifeCraftSound && LifeCraftSound.music) LifeCraftSound.music(ERAS[S.era.kind].music); } catch (x) {} }

  // ---------- Place lore (opt-in; read-only use of the map) ----------
  var LORE = {
    gym: ["the Forge", "Iron rang here long before the walls went up. Smiths say sweat is just another kind of ore."],
    park: ["the Whispering Grove", "The trees lean together like old friends trading secrets. Ravens keep the minutes."],
    wood: ["the Thornwood", "Older than the roads. People who walk it come out a little quieter."],
    grave: ["the Quiet Acre", "Kept by no one and everyone. Visitors leave stones, not sorrow."],
    water: ["the Black Mere", "Still water that holds the sky. Fishers swear it answers on misty mornings."],
    chapel: ["the Ashen Chapel", "The bell stopped long ago. People still come for the quiet."],
    stall: ["the Lantern Market", "Traders lit lanterns here when the road was dangerous. The habit stayed."],
    hall: ["the Old Hall", "Its doors have opened for scholars, voters and dances. It remembers all of them."],
    library: ["the Lantern Library", "Ilya swears the books rearrange themselves at night."],
    cafe: ["the Kettle House", "Sera claims she learned to brew here. Nobody can prove otherwise."],
    work: ["the Toil-Keep", "Where the days are earned. Even keeps have windows."],
    home: ["Hearthhold", "Your own fire. Every road in the Chronicle starts and ends here."],
    dawn: ["the Dawn Post", "You come here early, when the light is grey and honest."],
    dusk: ["the Lamplit Rest", "An evening place. The lamps seem to know your step."],
    any: ["the Crossroads Stone", "A mossy stone where many paths meet. Yours keeps returning."]
  };
  function tagKind(tags, feat) {
    tags = tags || {};
    if (tags.leisure === "fitness_centre" || tags.leisure === "sports_centre" || tags.amenity === "gym") return "gym";
    if (tags.amenity === "library") return "library";
    if (tags.amenity === "cafe") return "cafe";
    if (tags.leisure === "park" || tags.leisure === "garden") return "park";
    if (tags.natural === "wood" || tags.landuse === "forest") return "wood";
    if (tags.amenity === "place_of_worship") return "chapel";
    if (tags.shop || tags.amenity === "marketplace") return "stall";
    if (tags.office || tags.landuse === "commercial" || tags.landuse === "industrial") return "work";
    if (feat) { if (feat.t === "g") return feat.k === "wood" ? "wood" : feat.k === "grave" ? "grave" : "park"; if (feat.t === "w") return "water"; if (feat.t === "p") return feat.k || "hall"; if (feat.k === "chapel") return "chapel"; }
    return "";
  }
  function cellKey(lat, lng) { return Math.round(lat * 900) + ":" + Math.round(lng * 550); } // ~120 m cells
  function nearestFeature(lat, lng) {
    try {
      var feats = typeof realmFeatures === "function" ? realmFeatures() : [], best = null, bd = 70;
      feats.forEach(function (f) { if (!f.c || f.t === "r" || f.t === "x" || f.t === "t" || f.t === "b") return; var step = Math.max(1, Math.floor(f.c.length / 8)); for (var i = 0; i < f.c.length; i += step) { var c = f.c[i]; var d = Math.hypot((c[0] - lat) * 111320, (c[1] - lng) * 111320 * Math.cos(lat * Math.PI / 180)); if (d < bd) { bd = d; best = f; } } });
      return best;
    } catch (x) { return null; }
  }
  function placeVisit(v) {
    if (!S.lore.on || !v || !isFinite(v.lat) || !isFinite(v.lng)) return null;
    var k = cellKey(v.lat, v.lng), t = new Date(now()), day = t.toISOString().slice(0, 10);
    var spot = S.lore.spots[k] || (S.lore.spots[k] = { lat: v.lat, lng: v.lng, days: [], hours: [], kind: "", osm: "" });
    var feat = v.feature || nearestFeature(v.lat, v.lng);
    var kind = tagKind(v.tags, feat); if (kind) spot.kind = kind; if (v.name || (feat && feat.n)) spot.osm = v.name || feat.n;
    if (spot.days.indexOf(day) < 0) { spot.days.push(day); spot.hours.push(t.getHours()); if (spot.days.length > 60) { spot.days.shift(); spot.hours.shift(); } }
    if (!spot.name && spot.days.length >= LORE_DAYS) nameSpot(k, spot);
    store(); return spot;
  }
  function nameSpot(k, spot) {
    var kind = spot.kind;
    if (!kind) { // by visit pattern
      var avg = spot.hours.reduce(function (a, b) { return a + b; }, 0) / spot.hours.length;
      var most = Object.keys(S.lore.spots).every(function (o) { return o === k || S.lore.spots[o].days.length <= spot.days.length; });
      kind = most && spot.days.length >= 5 ? "home" : avg < 9 ? "dawn" : avg >= 18 ? "dusk" : "any";
    }
    var base = LORE[kind] || LORE.any, name = base[0];
    var taken = namedPlaces().map(function (p) { return p.name; }), n = 2;
    while (taken.indexOf(name) >= 0) name = base[0] + " " + ["II", "III", "IV", "V", "VI"][Math.min(4, (n++) - 2)];
    spot.name = name; spot.history = base[1] + (spot.osm ? " Maps still call it " + spot.osm + "." : ""); spot.namedAt = now();
    addPage("place", "A place gets a name: " + name, { place: name, history: spot.history, days: spot.days.length }, { place: name });
    setTimeout(function () { say("The village has a name for a place you return to: " + name + "."); }, 60);
  }
  function namedPlaces() { return Object.keys(S.lore.spots).map(function (k) { return S.lore.spots[k]; }).filter(function (s) { return s.name; }); }
  function livePos() { try { if (typeof geo !== "undefined" && geo.pos && (geo.gps || devOn())) return geo.pos; } catch (x) {} return null; }
  function currentPlaceName() { if (!S.lore.on) return ""; var p = livePos(); if (!p) return ""; var s = S.lore.spots[cellKey(p.lat, p.lng)]; return s && s.name ? s.name : ""; }
  function sampleLore() { var p = livePos(); if (S.lore.on && p) placeVisit({ lat: p.lat, lng: p.lng }); }

  // ---------- Recurring NPCs ----------
  function deeds() { return S.chapters.reduce(function (a, c) { return a + c.count; }, 0); }
  function tier() { var n = deeds(); return n >= 18 ? 3 : n >= 8 ? 2 : n >= 1 ? 1 : 0; }
  var TIER_WORD = ["just met", "getting to know you", "an old friend now", "family, really"];
  function personLine(role, seed) {
    var active = S.chapters.find(function (c) { return c.status === "active"; }), aside = S.chapters.find(function (c) { return c.status === "aside"; });
    var places = namedPlaces(), place = places.length ? places[(seed || 0) % places.length].name : "";
    var kind = role === "mentor" && aside ? "aside" : role;
    var ctx = Object.assign(ctxBase(), { kind: kind, role: role, arc: active ? active.title : "your road", count: active ? active.count : deeds(), aside: aside ? aside.title : "", progress: active ? "You're on " + STAGE_NAMES[active.stage].toLowerCase() + " of " + active.title + "." : "", place: place, tier: tier(), seed: seed });
    var line = ""; try { line = api.storyteller.npcLine(ctx); } catch (x) {}
    if (!line) line = templateStoryteller.npcLine(ctx);
    if (place && role !== "mentor") line += " " + templateStoryteller.npcLine(Object.assign({}, ctx, { kind: "place" }));
    return line;
  }
  function npcAside(n) { // appended to the normal NPC chat when that NPC is one of your recurring people
    if (!S.people || !n) return "";
    var role = Object.keys(PEOPLE_ROLE).find(function (r) { return S.people[r] === n.id; }), places = namedPlaces();
    if (!role && !places.length) return "";
    var text = role ? personLine(role, S.log.length + n.id.length) : templateStoryteller.npcLine({ kind: "place", place: places[S.log.length % places.length].name, seed: S.log.length });
    return '<p class="stake story-aside"><b>' + (role ? e(PEOPLE_ROLE[role]).toUpperCase() + " · " + e(TIER_WORD[tier()]).toUpperCase() : "PLACE LORE") + "</b>" + e(text) + "</p>";
  }
  function openPerson(role) {
    if (!S.people) return;
    var n = npc(S.people[role]); S.people.seen[role] = now(); store();
    modal('<img class="npc-face npc-figure" src="' + face(n) + '" alt=""><div class="eyebrow">' + e(PEOPLE_ROLE[role]).toUpperCase() + " · " + e(TIER_WORD[tier()]).toUpperCase() + "</div><h2>" + e(n.name) + '</h2><p class="note" data-person-line>' + e(personLine(role, S.log.length + S.pages.length)) + '</p><div class="actions"><button class="primary" data-act="story-close">Bye for now</button></div>', "dialogue");
  }

  // ---------- Cards (canvas + Web Share, download fallback) ----------
  function wrap(g, text, x, y, w, lh) { var words = String(text).split(" "), line = ""; for (var i = 0; i < words.length; i++) { var t = line + words[i] + " "; if (g.measureText(t).width > w && line) { g.fillText(line.trim(), x, y); line = words[i] + " "; y += lh; } else line = t; } g.fillText(line.trim(), x, y); return y + lh; }
  function drawCard(title, eyebrow, text, footer) {
    var c = document.createElement("canvas"); c.width = 1080; c.height = 1350; var g = c.getContext("2d");
    var bg = g.createLinearGradient(0, 0, 0, 1350); bg.addColorStop(0, "#1b130c"); bg.addColorStop(1, "#0b0809"); g.fillStyle = bg; g.fillRect(0, 0, 1080, 1350);
    g.strokeStyle = "#c9a24a"; g.lineWidth = 6; g.strokeRect(40, 40, 1000, 1270); g.lineWidth = 2; g.strokeRect(62, 62, 956, 1226);
    g.textAlign = "center"; g.fillStyle = "#c9a24a"; g.font = "600 34px Outfit, sans-serif"; g.fillText(String(eyebrow).toUpperCase(), 540, 170);
    g.fillStyle = "#f6e7c8"; g.font = "700 64px Cinzel, Georgia, serif"; var y = wrap(g, title, 540, 280, 880, 80);
    g.fillStyle = "#c9a24a"; g.fillRect(440, y, 200, 3);
    g.fillStyle = "#e9dcc0"; g.font = "420 40px Outfit, sans-serif"; wrap(g, text, 540, y + 90, 860, 58);
    g.fillStyle = "#9c8a6a"; g.font = "520 30px Outfit, sans-serif"; g.fillText(footer || "lifecraft.world · a loss takes nothing", 540, 1240);
    return c;
  }
  function download(blob, name) { var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500); api.lastDownload = name; }
  function shareCanvas(c, name, title) {
    return new Promise(function (res) {
      c.toBlob(function (blob) {
        var file = null; try { file = new File([blob], name, { type: "image/png" }); } catch (x) {}
        if (file && navigator.canShare && navigator.canShare({ files: [file] })) navigator.share({ files: [file], title: title, text: title + " · LifeCraft" }).then(function () { res("shared"); }).catch(function () { download(blob, name); res("downloaded"); });
        else { download(blob, name); res("downloaded"); }
      }, "image/png");
    });
  }
  function sharePage(id) {
    var p = S.pages.find(function (x) { return x.id === id; }); if (!p) return;
    return shareCanvas(drawCard(p.title, "Chronicle of " + (player().name || "a traveler"), p.text, dstr(p.at) + " · lifecraft.world"), "lifecraft-" + p.kind + ".png", p.title).then(function (how) { say(how === "shared" ? "Card shared." : "Card saved as an image."); });
  }

  // ---------- Legends (opt-in, anonymised JSON) ----------
  var MENTORS = ["sera", "brann", "warden", "moss", "ilya", "mara", "jon"];
  function legendOf(ch) {
    var arc = arcOf(ch);
    return { format: "lifecraft-legend/1", title: arc.title, goal: arc.goal, pillar: arc.pillar || "Skills", mentor: arc.mentor || "warden", relic: arc.relic || "A waystone",
      stages: arc.stages.map(function (st, i) { return { name: STAGE_NAMES[i], quests: st.map(function (q) { return { title: q.title, text: q.text, effort: q.effort || "Short" }; }) }; }) };
  }
  function exportLegend(chId) {
    var ch = S.chapters.find(function (c) { return c.id === chId && c.status === "done"; }); if (!ch) return null;
    var json = JSON.stringify(legendOf(ch), null, 2);
    try { download(new Blob([json], { type: "application/json" }), "legend-" + ch.title.toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".json"); } catch (x) {}
    modal('<div class="eyebrow">LEGEND · EXPORT</div><h2>' + e(ch.title) + '</h2><p class="note">Only the quest path is shared: no name, dates, places or counts. Give it to anyone who wants to walk the same road.</p><textarea class="story-json" readonly data-legend-out>' + e(json) + '</textarea><div class="actions"><button class="ghost" data-act="story-copy">Copy</button><button class="primary" data-act="story-close">Done</button></div>');
    return json;
  }
  function importLegend(text) {
    var d; try { d = JSON.parse(text); } catch (x) { return { ok: false, error: "That isn't valid legend JSON." }; }
    if (!d || d.format !== "lifecraft-legend/1" || !Array.isArray(d.stages) || d.stages.length !== 3) return { ok: false, error: "That file isn't a LifeCraft legend." };
    var clean = function (s, n) { return String(s || "").replace(/[<>]/g, "").slice(0, n || 120); };
    var arc = { goal: clean(d.goal, 60) || "A legend", title: clean(d.title, 60) || "A Legend", calling: "Legend-walker", pillar: ["Mind", "Body", "Skills", "Connect"].indexOf(d.pillar) >= 0 ? d.pillar : "Skills", mentor: MENTORS.indexOf(d.mentor) >= 0 ? d.mentor : "warden", relic: clean(d.relic, 60) || "A legend's token",
      stages: d.stages.map(function (st) { return ((st && st.quests) || []).slice(0, 4).map(function (q) { return { title: clean(q.title, 60) || "A step", text: clean(q.text, 200) || "One real step.", effort: clean(q.effort, 12) || "Short" }; }); }) };
    if (arc.stages.some(function (s) { return !s.length; })) return { ok: false, error: "Each part of a legend needs at least one quest." };
    var lg = Object.assign({ id: uid("lg"), importedAt: now() }, arc); S.legends.push(lg); store();
    return { ok: true, legend: lg };
  }

  // ---------- Views ----------
  function chapterCard(ch) {
    var arc = arcOf(ch), left = stageLeft(ch, player());
    var status = ch.status === "done" ? "Finished " + dstr(ch.doneAt) : ch.status === "aside" ? "Resting on the shelf. Nothing lost." : ch.waiting ? "This part is done. The next part opens " + dstr(opensAt(ch)) + ". Rest is part of the road." : STAGE_NAMES[ch.stage] + " · " + left + " quest" + (left === 1 ? "" : "s") + " on your board";
    var steps = STAGE_NAMES.map(function (s, i) { return '<i class="' + (ch.status === "done" || i < ch.stage ? "done" : i === ch.stage && ch.status === "active" ? "now" : "") + '" title="' + s + '"></i>'; }).join("");
    var btns = ch.status === "active" ? '<button class="ghost tiny" data-act="story-aside" data-id="' + ch.id + '">Set aside</button>' : ch.status === "aside" ? '<button class="ghost tiny" data-act="story-resume" data-id="' + ch.id + '">Pick it up again</button>' : '<button class="ghost tiny" data-act="story-share" data-id="' + e(ch.page || "") + '">Share card</button><button class="ghost tiny" data-act="story-legend-out" data-id="' + ch.id + '">Export legend</button>';
    return '<article class="story-chapter ' + ch.status + '" data-chapter="' + ch.id + '"><div class="tag">' + e(arc.goal) + " · " + e(arc.pillar || "") + (ch.era ? " · " + e(ch.era) : "") + "</div><h3>" + e(ch.title) + '</h3><div class="story-steps">' + steps + '</div><p class="note">' + e(status) + " · " + ch.count + ' deeds kept</p><div class="actions">' + btns + "</div></article>";
  }
  function pageCard(p) { return '<article class="story-page ' + p.kind + '" data-page="' + p.id + '" data-kind="' + p.kind + '"><div class="tag">' + e(dstr(p.at)) + (p.era ? " · " + e(p.era) : "") + "</div><h3>" + e(p.title) + "</h3><p>" + e(p.text) + '</p><button class="ghost tiny" data-act="story-share" data-id="' + p.id + '">Share card</button></article>'; }
  function legendsBlock() {
    return '<section class="panel story legends"><div class="eyebrow">LEGENDS · OPTIONAL</div><h2>Roads others walked</h2><p class="note">A legend is a finished chapter\'s quest path with nothing personal in it. Export yours from a finished chapter. Import one as JSON to walk it yourself.</p>' +
      (S.legends.length ? '<ul class="story-list">' + S.legends.map(function (l) { return "<li><b>" + e(l.title) + "</b> · " + e(l.goal) + ' <button class="ghost tiny" data-act="story-legend-start" data-id="' + l.id + '">Walk this road</button></li>'; }).join("") + "</ul>" : "") +
      '<textarea class="story-json" data-legend-in placeholder="Paste legend JSON here"></textarea><div class="actions"><label class="ghost file-btn">Choose a file<input type="file" accept="application/json,.json" data-legend-file hidden></label><button class="ghost" data-act="story-legend-in">Import legend</button></div></section>';
  }
  function viewChronicle() {
    setTimeout(eraMusic, 0);
    if (!S.origin) return '<section class="panel story"><div class="eyebrow">CHRONICLE</div><h2>Your story hasn\'t started yet.</h2><p class="note">Sera would like to ask you a few questions about your real life. Your answers become your Calling and your first chapter. It takes two minutes and you can skip anything.</p><div class="actions"><button class="primary" data-act="story-interview">Talk with Sera</button></div></section>' + legendsBlock();
    var open = S.chapters.filter(function (c) { return c.status !== "done"; }), done = S.chapters.filter(function (c) { return c.status === "done"; });
    var ppl = S.people ? Object.keys(PEOPLE_ROLE).map(function (r) { var n = npc(S.people[r]); return '<button class="voice" data-act="story-person" data-id="' + r + '"><img src="' + e(n.img) + '" alt=""><span><b>' + e(n.name) + "</b><small>" + e(PEOPLE_ROLE[r]) + " · " + e(TIER_WORD[tier()]) + "</small></span></button>"; }).join("") : "";
    var places = namedPlaces();
    var dev = devOn() ? '<div class="story-dev"><b>DEV</b><button class="ghost tiny" data-act="story-dev" data-id="days7">+7 days</button><button class="ghost tiny" data-act="story-dev" data-id="stage">Finish this part</button><button class="ghost tiny" data-act="story-dev" data-id="chapter">Finish chapter</button><button class="ghost tiny" data-act="story-dev" data-id="gap">Quiet season (10 days)</button><button class="ghost tiny" data-act="story-dev" data-id="visit">Visit here (+1 day)</button></div>' : "";
    return '<section class="panel story"><div class="eyebrow">CHRONICLE' + (S.era ? " · " + e(S.era.label).toUpperCase() : "") + '</div><h2 data-story-calling>' + e(player().name || "Traveler") + ", " + e(S.origin.calling) + '</h2><p class="note">Begun ' + e(dstr(S.origin.at)) + ". " + S.log.length + " deeds written. " + done.length + " chapter(s) closed.</p>" + dev +
      '<div class="actions story-nav"><button class="ghost" data-act="view" data-id="hall">Hall of Deeds</button><button class="ghost" data-act="view" data-id="book">Book of Your Year</button><button class="ghost" data-act="story-era">Mark a new era</button></div></section>' +
      '<section class="panel story"><div class="eyebrow">LIFE CHAPTERS</div><h2>Your roads</h2><div class="story-chapters">' + (open.concat(done).map(chapterCard).join("") || '<p class="note">No chapters yet.</p>') + '</div><div class="actions"><button class="ghost" data-act="story-new-chapter">Start another chapter</button></div></section>' +
      '<section class="panel story voices"><div class="eyebrow">YOUR PEOPLE</div><h2>They remember</h2><div class="voice-row">' + ppl + "</div></section>" +
      '<section class="panel story"><div class="eyebrow">PLACE LORE · OPTIONAL</div><h2>Places that know you</h2><p class="note">' + (S.lore.on ? "On. Places you return to on " + LORE_DAYS + " different days get a name. Only this browser knows." : "Off. Turn it on and places you return to often get fantasy names that the villagers mention. It uses your location only while the game is open, and it stays in this browser.") + '</p><label class="toggle-row"><input type="checkbox" data-story-lore ' + (S.lore.on ? "checked" : "") + "> Name the places I return to</label>" + (places.length ? '<ul class="story-list places">' + places.map(function (p) { return "<li><b>" + e(p.name) + "</b> · " + e(p.history) + "</li>"; }).join("") + "</ul>" : "") + "</section>" +
      '<section class="panel story story-long"><div class="eyebrow">THE CHRONICLE</div><h2>Pages</h2><div class="story-pages">' + S.pages.map(pageCard).join("") + "</div>" + (S.log.length ? '<details class="story-log"><summary>Every deed (' + S.log.length + ")</summary><ul>" + S.log.slice(0, 200).map(function (l) { return "<li>" + e(dstr(l.at)) + " · " + e(l.title) + (l.place ? " · " + e(l.place) : "") + "</li>"; }).join("") + "</ul></details>" : "") + "</section>" + legendsBlock();
  }
  function viewHall() {
    setTimeout(eraMusic, 0);
    var done = S.chapters.filter(function (c) { return c.status === "done"; }), rooms = {};
    done.forEach(function (c) { var r = c.era || "The first era"; (rooms[r] = rooms[r] || []).push(c); });
    var icon = { Body: "⚒", Mind: "✧", Skills: "◈", Connect: "♥" };
    var html = Object.keys(rooms).map(function (r) { return '<div class="hall-room"><h3>' + e(r) + '</h3><div class="relics">' + rooms[r].map(function (c) { var a = arcOf(c); return '<button class="relic" data-act="story-relic" data-id="' + c.id + '"><span class="relic-ico">' + (icon[a.pillar] || "✦") + "</span><b>" + e(c.relic || a.relic) + "</b><small>" + e(c.title) + " · " + e(dstr(c.doneAt)) + "</small></button>"; }).join("") + "</div></div>"; }).join("");
    return '<section class="panel story story-long hall"><div class="eyebrow">HALL OF DEEDS</div><h2>What you built</h2><p class="note">Every finished chapter leaves a relic here, one room per era. Nothing here can be lost.</p>' + (html || '<div class="empty"><strong>The hall is waiting.</strong><p>Finish a chapter and its relic will stand here.</p></div>') + '<div class="actions"><button class="ghost" data-act="view" data-id="chronicle">Back to the Chronicle</button></div></section>';
  }
  function bookYear() { return api.bookYear || new Date(now()).getFullYear(); }
  function viewBook() {
    var yr = bookYear(), inYr = function (t) { return t && new Date(t).getFullYear() === yr; };
    var ds = S.log.filter(function (l) { return inYr(l.at); }), chs = S.chapters.filter(function (c) { return c.status === "done" && inYr(c.doneAt); });
    var pages = S.pages.filter(function (p) { return inYr(p.at); }).slice().reverse();
    var eras = S.eras.filter(function (x) { return inYr(x.end); }).map(function (x) { return x.label; }).concat(S.era ? [S.era.label + " (now)"] : []);
    var places = namedPlaces().filter(function (p) { return inYr(p.namedAt); }), pillars = {};
    ds.forEach(function (d) { pillars[d.pillar] = (pillars[d.pillar] || 0) + 1; });
    var li = function (arr, empty) { return arr.length ? arr.join("") : "<li>" + empty + "</li>"; };
    return '<section class="panel story story-long book"><div class="eyebrow">BOOK OF YOUR YEAR · ' + yr + "</div><h2>The year of " + e(player().name || "a traveler") + '</h2><p class="book-lede">' + e(S.origin ? S.origin.calling : "A story not yet begun") + ". " + ds.length + " deeds. " + chs.length + " chapter(s) closed. " + places.length + " place(s) named.</p>" +
      '<div class="book-grid"><div><h3>Chapters</h3><ul>' + li(chs.map(function (c) { return "<li><b>" + e(c.title) + "</b> · " + c.count + " deeds · " + e(dstr(c.doneAt)) + "</li>"; }), "Still being written.") + "</ul></div><div><h3>Eras</h3><ul>" + li(eras.map(function (x) { return "<li>" + e(x) + "</li>"; }), "One long era.") + "</ul></div><div><h3>Places</h3><ul>" + li(places.map(function (p) { return "<li>" + e(p.name) + "</li>"; }), "None named yet.") + "</ul></div><div><h3>Where the deeds went</h3><ul>" + li(Object.keys(pillars).map(function (k) { return "<li>" + e(k) + ": " + pillars[k] + "</li>"; }), "Nothing yet, and that's fine.") + "</ul></div></div>" +
      '<div class="book-pages">' + pages.map(function (p) { return "<article><h4>" + e(p.title) + " · " + e(dstr(p.at)) + "</h4><p>" + e(p.text) + "</p></article>"; }).join("") + '</div><div class="actions no-print"><button class="ghost" data-act="story-year" data-id="-1">‹ ' + (yr - 1) + '</button><button class="ghost" data-act="story-book-share">Share card</button><button class="primary" data-act="story-print">Print</button><button class="ghost" data-act="view" data-id="chronicle">Back</button></div></section>';
  }
  function sanctumCard() {
    if (!player().begun || !player().toured) return "";
    if (S.homecoming) return '<div class="forge-card story-card"><header><span>HOMECOMING</span><span>' + S.homecoming.days + ' days</span></header><h3>Welcome home</h3><p class="note">A quiet season, that\'s all. Sera saved your seat.</p><button class="ghost" data-act="story-home">Say hello</button></div>';
    if (!S.origin) return '<div class="forge-card story-card"><header><span>YOUR STORY</span><span>OPTIONAL</span></header><h3>Sera wants a word</h3><p class="note">A few questions about your real life turn into your Calling and your first chapter.</p><button class="ghost" data-act="story-interview">Talk with Sera</button></div>';
    var ch = S.chapters.find(function (c) { return c.status === "active"; });
    return ch ? '<div class="forge-card story-card"><header><span>CHAPTER</span><span>' + e(STAGE_NAMES[ch.stage].toUpperCase()) + "</span></header><h3>" + e(ch.title) + '</h3><p class="note">' + ch.count + ' deeds kept on this road.</p><button class="ghost" data-act="view" data-id="chronicle">Open the Chronicle</button></div>' : "";
  }
  function openNewChapter() {
    var busy = S.chapters.filter(function (c) { return c.status !== "done"; }).map(function (c) { return c.arcId; });
    var opts = GOAL_ORDER.concat("generic").filter(function (k) { return busy.indexOf(k) < 0; }).map(function (k) { return '<button type="button" class="chip-pick" data-act="story-new-arc" data-id="' + k + '">' + e(ARCS[k].goal) + "</button>"; }).join("");
    modal('<div class="eyebrow">A NEW CHAPTER</div><h2>Which road next?</h2><p class="note">Pick one. Its first quests go on your board. Keep as many chapters open as you like, or just one.</p><div class="story-chips">' + opts + '</div><div class="actions"><button class="ghost" data-act="close">Not now</button></div>');
  }

  // ---------- Dev shortcuts (?dev=1) ----------
  function dev(what) {
    if (!devOn()) return;
    var ch = S.chapters.find(function (c) { return c.status === "active"; });
    if (what === "days7") { S.offset = (S.offset || 0) + 7 * DAY; S.chapters.forEach(function (c) { if (c.status === "active") tryAdvance(c, player()); }); say("Dev: 7 days later."); }
    if ((what === "stage" || what === "chapter") && ch) {
      var guard = 0;
      do {
        player().quests.filter(function (q) { return q.story && q.story.ch === ch.id && q.story.stage === ch.stage && q.status === "active"; }).forEach(function (q) { q.status = "done"; ch.count += 1; S.log.unshift({ title: q.title, pillar: q.pillar, at: now(), place: currentPlaceName(), era: S.era ? S.era.label : "" }); });
        if (ch.stage < 2 && now() < opensAt(ch)) S.offset = (S.offset || 0) + (opensAt(ch) - now()) + 1000;
        tryAdvance(ch, player());
      } while (what === "chapter" && ch.status === "active" && ++guard < 5);
      say(what === "chapter" ? "Dev: chapter finished." : "Dev: part finished.");
    }
    if (what === "gap") { S.lastSeen = now() - 10 * DAY; checkQuiet(true); store(); persist(); rerender(); return openHomecoming(); }
    if (what === "visit") { S.lore.on = true; var p = (typeof stand === "function" && stand()) || { lat: 53.46739, lng: -113.44159 }; S.offset = (S.offset || 0) + DAY; placeVisit({ lat: p.lat, lng: p.lng, tags: api.devTags }); }
    store(); persist(); rerender();
  }

  // ---------- Events ----------
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-act]"); if (!b) return;
    var act = b.dataset.act, id = b.dataset.id;
    if (act.indexOf("story-") !== 0) return;
    if (act === "story-interview") return openInterview(0);
    if (act === "story-chip") { readIvText(); var f = b.dataset.field, list = iv[f], at = list.indexOf(id); if (at >= 0) list.splice(at, 1); else { if (f === "goals" && list.length >= 3) return say("Three is plenty. Unpick one first."); list.push(id); } return openInterview(); }
    if (act === "story-iv-next") { readIvText(); return openInterview(iv.step + 1); }
    if (act === "story-iv-back") { readIvText(); return openInterview(Math.max(0, iv.step - 1)); }
    if (act === "story-iv-done") return finishInterview();
    if (act === "story-close") { closeModal(); return rerender(); }
    if (act === "story-home") return openHomecoming();
    if (act === "story-home-done") { S.homecoming = null; store(); closeModal(); return rerender(); }
    if (act === "story-era") return openEra();
    if (act === "story-era-kind") { document.querySelectorAll(".era-kinds .chip-pick").forEach(function (x) { x.classList.toggle("on", x === b); }); return; }
    if (act === "story-era-go") { var on = document.querySelector(".era-kinds .chip-pick.on"); if (!on) return say("Pick what changed first."); var nm = (document.querySelector("[data-era-name]") || {}).value || ""; return markEra(on.dataset.id, nm.trim()); }
    if (act === "story-aside") return setAside(id);
    if (act === "story-resume") return resume(id);
    if (act === "story-person") return openPerson(id);
    if (act === "story-share") return sharePage(id);
    if (act === "story-legend-out") return exportLegend(id);
    if (act === "story-copy") { var t = document.querySelector("[data-legend-out]"); if (t) { t.select(); try { navigator.clipboard.writeText(t.value); } catch (x) {} say("Copied."); } return; }
    if (act === "story-legend-in") { var r = importLegend((document.querySelector("[data-legend-in]") || {}).value || ""); say(r.ok ? "Legend imported: " + r.legend.title + "." : r.error); if (r.ok) rerender(); return; }
    if (act === "story-legend-start") { var lg = S.legends.find(function (l) { return l.id === id; }); if (!lg) return; if (!S.origin) return say("Talk with Sera first, then you can walk legends."); var c1 = startChapter("legend", null, lg); persist(); rerender(); return say("You take up " + c1.title + ". Its first quests are on your board."); }
    if (act === "story-new-chapter") return openNewChapter();
    if (act === "story-new-arc") { var c2 = startChapter(id); closeModal(); persist(); rerender(); return say("New chapter: " + c2.title + "."); }
    if (act === "story-relic") { var rc = S.chapters.find(function (c) { return c.id === id; }), pg = rc && S.pages.find(function (p) { return p.id === rc.page; }); if (!pg) return; return modal('<div class="eyebrow">RELIC · ' + e(rc.title).toUpperCase() + "</div><h2>" + e(rc.relic) + '</h2><p class="note">' + e(pg.text) + '</p><div class="actions"><button class="ghost" data-act="story-share" data-id="' + pg.id + '">Share card</button><button class="primary" data-act="story-close">Close</button></div>'); }
    if (act === "story-print") return window.print();
    if (act === "story-year") { api.bookYear = bookYear() + Number(id); return rerender(); }
    if (act === "story-book-share") { var yr = bookYear(), n = S.log.filter(function (l) { return new Date(l.at).getFullYear() === yr; }).length, cs = S.chapters.filter(function (c) { return c.status === "done" && new Date(c.doneAt).getFullYear() === yr; }); return shareCanvas(drawCard("The year " + yr, "Book of " + (player().name || "a traveler"), n + " deeds. " + cs.length + " chapter(s): " + (cs.map(function (c) { return c.title; }).join(", ") || "still being written") + ". " + namedPlaces().length + " place(s) named.", "lifecraft.world"), "lifecraft-year-" + yr + ".png", "My " + yr).then(function () { say("Year card ready."); }); }
    if (act === "story-dev") return dev(id);
  }, true); // capture: read form fields before app.js re-renders the view
  document.addEventListener("change", function (ev) {
    var t = ev.target;
    if (t.matches && t.matches("[data-story-lore]")) {
      if (t.checked && !devOn() && typeof askSensor === "function" && !(state.sensors && state.sensors.place === "granted")) {
        return askSensor("place", function (ok) { S.lore.on = !!ok; store(); if (ok && typeof startGps === "function") { try { startGps(); } catch (x) {} } rerender(); say(ok ? "Place lore is on." : "Place lore stays off. Nothing changes."); });
      }
      S.lore.on = t.checked; store(); rerender(); say(S.lore.on ? "Place lore is on. Only this browser knows." : "Place lore is off. Named places stay in your Chronicle.");
    }
    if (t.matches && t.matches("[data-legend-file]") && t.files && t.files[0]) t.files[0].text().then(function (txt) { var r = importLegend(txt); say(r.ok ? "Legend imported: " + r.legend.title + "." : r.error); if (r.ok) rerender(); });
  });

  var api = {
    storyteller: templateStoryteller, // swap in { writePage(ctx), npcLine(ctx) } from an LLM; must follow TONE RULES above
    templateStoryteller: templateStoryteller,
    ARCS: ARCS, ERAS: ERAS, STAGE_NAMES: STAGE_NAMES,
    ids: ["chronicle", "hall", "book"],
    views: { chronicle: viewChronicle, hall: viewHall, book: viewBook },
    names: { chronicle: "Chronicle", hall: "Hall of Deeds", book: "Book of Your Year" },
    navItems: [["chronicle", "Chronicle", "Your life story"], ["hall", "Hall of Deeds", "Relics of finished chapters"]],
    icons: { chronicle: "❦", hall: "♜", book: "❧" },
    sanctumCard: sanctumCard, npcAside: npcAside,
    acts: {},
    placeVisit: placeVisit, // map hook: LifeCraftStory.placeVisit({ lat, lng, tags?, name?, feature? })
    openInterview: openInterview, startChapter: startChapter, markEra: markEra, importLegend: importLegend, exportLegend: exportLegend, legendOf: legendOf,
    checkQuiet: checkQuiet, openHomecoming: openHomecoming, dev: dev, drawCard: drawCard, now: now,
    get state() { return S; }, reset: function () { S = blank(); store(); }
  };
  if (typeof LifeCraftEngine !== "undefined" && LifeCraftEngine.onComplete) LifeCraftEngine.onComplete(onQuest);
  applyEra(false);
  checkQuiet(false);
  setInterval(function () { S.lastSeen = now(); store(); tick(); sampleLore(); }, 60000);
  document.addEventListener("visibilitychange", function () { if (document.hidden) { S.lastSeen = now(); store(); } else { checkQuiet(false); tick(); } });
  setTimeout(function () { if (window.LifeCraftMap && !window.LifeCraftMap.onVisit) window.LifeCraftMap.onVisit = placeVisit; rerender(); }, 0);
  return api;
})();
