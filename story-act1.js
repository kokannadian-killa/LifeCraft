/* LifeCraft Act 1 story pack (levels 1–24, Broken Village overlay). Text only — no voice-overs and no sound playback.
 *
 * REQUIRED FORMAT for this pack and later acts / JackieSaid side-quest PRs
 * ----------------------------------------------------------------------
 * window.LifeCraftAct1 / LifeCraftStory.acts[N]:
 *   npcs[]: { id, name, role, lane: "good"|"evil"|"both", art, dialogue: { good: {greeting,...}, evil: {...} } }
 *   quests[]: {
 *     id, title, kind: "main"|"side", lane, npc, km (travel km for main), pillar, karma: <finite integer REQUIRED>,
 *     objective: { type: "reach"|"talk"|"defeat"|"chests"|"manual", n?, kind?, npc? },
 *     choices?: [{ id, label, karma: <finite integer REQUIRED, 0 allowed if written>, next: "accept"|"decline"|"complete"|node }]
 *   }
 * Every quest MUST declare completion karma. Every choice MUST declare karma. validateStoryPack(pack) throws/reports if missing.
 * applyChoice() is the ONLY way a choice resolves (it applies the delta and animates the meter).
 * Real-place rules: OSM park/library/chapel/school/cafe/shop keep their real name and gain a story alias
 * (park→Whispering Grove, library→Lantern Library, chapel→Ashen Chapel, school→Old Hall, cafe/shop→Kettle House / Lantern Market).
 * GPS off or nothing within 2 km → labelled fallback "the Broken Village lantern" 180 m from the player. No new backend.
 * Multiplayer / chat / market cash: local-only labels. Nothing here takes XP, gold, levels, skills or gear.
 */
(function (g) {
  "use strict";
  function L(greeting, offer, accept, decline, progress, complete, extra) {
    extra = extra || {};
    return Object.assign({ greeting: greeting, offer: offer, accept: accept, decline: decline, progress: progress, complete: complete }, extra);
  }

  var npcs = [
    { id: "alden", name: "Alden Reed", role: "Quest giver", lane: "good", art: "assets/npc-warden.webp", token: "Road chalk",
      dialogue: {
        good: L("Hey, traveler. I'm Alden Reed. I look after the roads, the lights... and the GOSSIP. Mostly the gossip.",
          "Got a job for you. Walk a road you already know. ANY safe route. ANY speed. Slowly counts. Dramatically... also counts.",
          "Good. It's on your board. No deadline. The road isn't going anywhere... believe me, I've CHECKED.",
          "No walk today? Fair. Roads are patient. Nothing lost, nothing owed. Go put your feet up, traveler.",
          "Still out there, are you? Your walk's on the board. Take your time. The road has all day... and so do I.",
          "Walk done! Look at you... a person who WALKS. Here, take your reward. You EARNED every step.",
          { idle: "Gold chests are good. Pink crowds are monsters. Little lights are friendly. It's simple... but then, I WROTE the sign.",
            flavor: "Lost? Everybody's lost. Some of us just carry LANTERNS about it.",
            serious: "One serious word, traveler. Quests may point you to real places, like parks and streets. Only go where it is SAFE and open. Watch for traffic. No quest is worth getting hurt.",
            goodbye: "Walk well, traveler. Or don't. Both are allowed." }),
        evil: L("Easy on the lantern, traveler. I still look after the road, even when your boots lean toward ash.",
          "Walk a road you already know. Stay on the safe bits. The Dimmer loves a shortcut through traffic, and I do not.",
          "On the board. Nothing is due. Even Ember Court types get to rest.",
          "Not today? Fine. Nothing lost. Come back when the gossip is better.",
          "Still walking? Good. Villains who remember sidewalks live longer.",
          "Done. You kept the road. Keep the reward. I don't repossess.",
          { idle: "Weather's turning. Quests wait. I'll find a new thing to complain about.",
            flavor: "Monsters getting too close? Walk away. It costs you nothing. I've done it twice. Okay... five times.",
            serious: "Before I can count your steps, the game will ask to use your phone's location and motion sensors. It's YOUR choice. You can turn them off any time in Settings.",
            goodbye: "Back already? Your road's right where you left it." })
      }
    },
    { id: "maren", name: "Maren Quill", role: "Mentor and guide", lane: "good", art: "assets/npc-sera.webp", token: "Hearth ember",
      dialogue: {
        good: L("Come in, come in. Sit. The fire's lit and the tea is... mostly tea.",
          "Tell me about one kind thing you saw someone do. Say it once, out loud or on a page. Nobody has to answer.",
          "Lovely. It's on your board. No deadline. Kindness keeps. It's like soup that way.",
          "Not today? That's alright, dear. Sit a while instead. The reward will wait... and so will I.",
          "Found your kindness yet? Look close. It's usually hiding in something small... like a held door.",
          "There. Said out loud. Now it's REAL. The village just got a little warmer. Here's your reward.",
          { idle: "Mind your boots, love. Ash on the rug. Every adventurer brings it in. Every. ONE.",
            flavor: "You don't OWE anyone. Not me, not the road, not the quest board. It's the one rule I enforce.",
            serious: "A serious note, dear. Your story lives on this DEVICE. Make a backup in Options now and then, so it stays safe if your phone ever isn't.",
            story: "There's been something snuffing lanterns on the east road lately. Don't fret yet. Warm up first... then we'll talk.",
            goodbye: "Go on, then. The fire will be here." }),
        evil: L("Come in anyway. The fire does not check your alignment at the door.",
          "Even Ember Court guests can name one kind thing. Villainy is a story. Kindness is still real.",
          "On the board. Soup rules apply. No deadline.",
          "Not today? Sit. I will not audit your soul.",
          "Still looking? Check the small things. They survive both roads.",
          "Named. Real. Warm. Reward. I keep the same kettle for both lanes.",
          { idle: "The kettle never stops. Neither do I. But I sit down when I WANT to.",
            flavor: "I've heard every tale at this fire. Dragons, curses, ex-husbands... the ex-husbands are the scariest.",
            serious: "A serious note, dear. Your story lives on this DEVICE. Make a backup in Options now and then, so it stays safe if your phone ever isn't.",
            goodbye: "You're back! Your seat's still warm. I may have sat in it. Briefly." })
      }
    },
    { id: "dorran", name: "Dorran Pike", role: "Gear vendor (blacksmith)", lane: "good", art: "assets/npc-brann.webp", token: "Warm rivet",
      dialogue: {
        good: L("Hey. Forge is hot. Don't touch anything glowing. That's the whole safety talk.",
          "Make one small thing. A note. A sketch. A meal. A mend. Ugly's fine. FINISHED is the point.",
          "Good. On your board. Rough work counts.",
          "Not today? Fine. Forge'll be here. So will I. I'm not good at leaving.",
          "Made your thing yet? Rough is fine. I once built a chair that was mostly an opinion.",
          "...Nice. Ugly, even. I like it. Here, your reward.",
          { idle: "Hammering. Don't mind me. It's therapy. Cheaper than a healer.",
            flavor: "Armor's like a good friend. Heavy, loyal, and it never asks where you've been.",
            vendor: "I make gear. Helmets, plate, boots. If a piece is too high a level for you, it waits in your armory. It stays YOURS. Always.",
            goodbye: "Mind the door. It's heavy. Like me." }),
        evil: L("Forge is still hot. Ember Court or not, don't touch the glowing bit.",
          "Make one small thing. Villains who finish a mend are rarer than good steel.",
          "On the board. Rough work counts on both roads.",
          "Not today? Fine. Gear stays yours. I'm a smith, not a repo man.",
          "Still shaping? Ugly's honest. Honest is rare in Cinderhold, I hear.",
          "Finished. Ugly. Good. Take the reward. I don't do morality surcharges.",
          { idle: "Sparks fly. That's the IDEA. It's the idea in a lot of things, I hear.",
            flavor: "Size isn't everything. My hammer's average. My craftsmanship is NOT.",
            vendor: "Too high a level for this piece. That's fine. It's yours when you're ready. I'll polish it in the meantime.",
            goodbye: "Back. Good. Forge's warm." })
      }
    },
    { id: "tamsin", name: "Tamsin \"Tam\" Finch", role: "Friendly rival", lane: "good", art: "assets/npc-mara.webp", token: "Rival ribbon",
      dialogue: {
        good: L("Oh, hi! You must be the new traveler. I'm Tam. I'm the best around here. The SECOND best, if you're any good.",
          "Here's my DARE. Take any walk or stretch today. Short or long. Whoever does it wins. Which is... both of us. I'm bad at dares.",
          "Ha! You're ON! Wait, we're on the same team. We're... both on. Great.",
          "No worries! I'll just win by myself. Which counts as... nothing. Nobody loses here. Come back whenever.",
          "How's the dare? I did mine already. Okay, I did the stretching part. Okay, I thought about stretching.",
          "WOO! You did it! Okay, fine, you WIN the round. I'm... actually proud. Don't tell anyone.",
          { idle: "I've been practicing my victory pose. Want to see? ...It needs work.",
            flavor: "Honestly? I like having someone to race. It makes the road less lonely.",
            goodbye: "See you out there! Try to keep up. Kidding! Try to enjoy it!" }),
        evil: L("You must be the Ember one. I'm still Tam. I will still race you. Fair is fair, even in capes.",
          "Dare still stands. Walk or stretch. Nobody loses. I wrote that part bigger this time.",
          "You're on. Both of us. I am not keeping a villain scorecard.",
          "Skip it. Nobody loses. I'll stretch for two and complain for four.",
          "How's the dare, shadow-boots? I thought about stretching. That counts as strategy.",
          "You did it. Fine, you win. I am proud. That stays between us and the hedge.",
          { idle: "I'm not saying I'm fast, but I've never had a single complaint about my stamina.",
            flavor: "The baker says I owe her for six buns. I say they were research. ...Delicious research.",
            goodbye: "There you are! I was just winning something." })
      }
    },
    { id: "malvane", name: "Malvane the Dimmer", role: "Villain (antagonist)", lane: "good", art: "assets/char-necro-40.png", token: "Snuffed wick",
      dialogue: {
        good: L("Such a lovely lantern. It would be a shame if it... went out.",
          "I don't offer tasks. I offer patience. The dark does patience very well.",
          "Another lantern lit. How... adorable. I'll be along to see to it.",
          "Rest, little flame. I take NOTHING from you. I'm not that kind of monster. I'm the PATIENT kind.",
          "Patience. It's what the dark does best.",
          "Hm. You burn... brighter than expected. ...Noted.",
          { idle: "Don't mind me. I'm only here for the... ambiance.",
            flavor: "They call me the Dimmer. I prefer \"interior designer of the evening.\"",
            fight: "Come, little flame. Let's see how long you can... GLOW.",
            goodbye: "Until the next dusk, flame." }),
        evil: L("A fellow who likes the dark. How... convenient. I still prefer my own.",
          "No task. Ambition is already loud enough in Cinderhold.",
          "Do continue. I enjoy being almost impressed.",
          "I take NOTHING. Even rivals keep their coin. I collect evenings, not inventories.",
          "The dark is patient. You are... less so.",
          "Noted. You burn. I remember.",
          { idle: "I put out lights for a living. I'm told I'm very good at ending an evening early.",
            flavor: "Three centuries, and never one complaint. At least... none that lasted.",
            goodbye: "This is not the end. It's merely... a short intermission." })
      }
    },
    { id: "vexa", name: "Vexa Dray", role: "Quest giver (Taskmistress of the Ember Court)", lane: "evil", art: "assets/char-sorc-f-30.png", token: "Ember seal",
      dialogue: {
        good: L("Lantern Road, in my Court? Bold. I'm Vexa Dray. I collect ambition... and the occasional ugly hat.",
          "If you insist on visiting: take a street you already know. Stay safe. The villain stuff is just for the STORY.",
          "On the board. Even saints get a lie-in.",
          "Not today? A schedule is just a suggestion with better lighting. Nothing lost.",
          "Still conquering that street? I don't judge. Much.",
          "Done. I felt that. Your reward, visitor.",
          { idle: "I'd say it's quiet, but I can hear someone plotting in the corner. Good for them.",
            flavor: "Rule one of the Court: be bold. Rule two: be home by dinner.",
            serious: "One real-world note. When a quest sends you outside, stay safe. Watch traffic, stay in open, well-lit places, and skip anything that feels unsafe. The villain stuff is just for the STORY.",
            goodbye: "Go and be magnificent. Or at least punctual." }),
        evil: L("Well, well. A new face in the Ember Court. I'm Vexa Dray. I collect ambition... and the occasional ugly hat.",
          "Your first conquest: take a street you already know. Any safe route, any pace. Walk it like you OWN it. Then maybe you will.",
          "Ooh. Good instincts. It's on your board. No deadline. Even villains need a lie-in.",
          "Not today? Pity. Take your time. A schedule is just a suggestion with better lighting. Nothing lost.",
          "Still conquering that street? It's a big street. Or a small walk. I don't judge. Much.",
          "Conquered! A whole street, brought to its knees. I felt that. Your reward, villain.",
          { idle: "Everyone here has a dramatic backstory. Mine has a second act and a catering budget.",
            flavor: "We don't do \"evil\" cheaply. We do it STYLISH. Capes are mandatory. Cloaks are... also acceptable.",
            serious: "One real-world note. When a quest sends you outside, stay safe. Watch traffic, stay in open, well-lit places, and skip anything that feels unsafe. The villain stuff is just for the STORY.",
            goodbye: "Back in the Court. How lovely." })
      }
    },
    { id: "corvin", name: "Corvin Ashgrave", role: "Mentor and guide (Grave-Tutor)", lane: "evil", art: "assets/npc-ilya.webp", token: "Grave bookmark",
      dialogue: {
        good: L("A lantern student in my tower. I'm Corvin Ashgrave. I teach villainy by bad example. You may take notes.",
          "Read six pages. Any book. We call them forbidden tomes. They're mostly cookbooks. Stop at six.",
          "On the board. Six is enough. Knowledge, like soup, is best in small bowls.",
          "Not tonight? Wise. Even the living need rest.",
          "How are the six pages? Have the words begun to bite?",
          "Six pages. Honest ones. Scholar or menace: the reward is the same.",
          { idle: "Hm? I wasn't sleeping. I was resting my eyes. Archivally.",
            flavor: "If you want rest, rest. A good villain knows when to nap. A good guest, too.",
            intro: "Here is the first lesson. In Cinderhold, we play the bad guys in the STORY. In REAL life, be decent. No XP, gold or gear is ever taken from you.",
            goodbye: "Go on. Try not to take over anything before supper." }),
        evil: L("Ah. A student. I'm Corvin Ashgrave, Grave-Tutor. I teach villainy, mostly by example. Mostly... bad examples.",
          "Read six pages. Any book. We call them... forbidden tomes. They're mostly cookbooks. Stop at six.",
          "Good. It's on your board. Six is enough. Knowledge, like soup, is best in small bowls.",
          "Not tonight? Wise. Even the dead need rest. Some of them need it more than most.",
          "How are the six pages? Have the words begun to bite? They should. That's how you know it's a good book.",
          "Six pages. Honest ones. You have the makings of a scholar... or a very well-read menace. Your reward.",
          { idle: "The books bite. Not the good ones. The good ones just give you a paper cut.",
            flavor: "I was a necromancer once. Did it for years. The hours were terrible and the customers never complained.",
            intro: "Here is the first lesson. In Cinderhold, we play the bad guys in the STORY. In REAL life, be decent. No XP, gold or gear is ever taken from you. Even villains need a safety net.",
            goodbye: "Back for more? That's the spirit." })
      }
    },
    { id: "skarn", name: "Skarn the Bargainer", role: "Gear vendor (black-market fence)", lane: "evil", art: "assets/npc-jon.webp", token: "Plain sack",
      dialogue: {
        good: L("Psst. Friend. Yes, even the shiny ones. You look like someone who appreciates a... BARGAIN.",
          "Vexa has work up at the Court. Tell her I sent you. She'll hate that. It's wonderful.",
          "Excellent! I'll wrap it. Very discreet. Plain sack.",
          "Not buying? No shame. It'll be here. I'll even keep it near a candle.",
          "Still browsing? Everything's one of a kind. Mostly because I keep losing the other half.",
          "A fine choice. Gold only. I'm a rogue, not a monster. Too high a level stays YOURS in the armory.",
          { idle: "Antiques! Curios! Things that may or may not be cursed!",
            flavor: "I never ask what you want it for. It's a policy. It keeps the cheques clearing. Local-only stall, traveler.",
            vendor: "Gear for every build. Gently used by dragons. Mostly gently. If a piece is too high a level, it stays in your armory. Still YOURS.",
            goodbye: "Come back soon! Bring friends. Or gold. Gold is a friend." }),
        evil: L("Psst. Friend. Yes, you. You look like someone who appreciates a... BARGAIN.",
          "Vexa has work for you up at the Court. Tell her I sent you. She'll hate that. It's wonderful.",
          "Excellent! A fine choice. I'll wrap it. Very discreet. Plain sack. Nobody has to know what you're wearing.",
          "Ah, a little short on gold? No shame. Go earn some. It'll be here.",
          "Still hunting a deal? I handle only the finest goods. Rare. Hand-sewn. Easy to... tuck away.",
          "Fair price, in gold. I'm losing money. I'm... smiling through it.",
          { idle: "Everything's one of a kind. Mostly because I keep losing the other half.",
            flavor: "Between us, I'd never sell you anything I wouldn't wear. I wear it all. Layers. So many layers.",
            vendor: "Too high a level for that one. That's alright. It's yours, I'm just... holding it for you. Like a friend. A friend with a very nice stall.",
            goodbye: "My favourite customer! Don't tell the others. They all think they're my favourite." })
      }
    },
    { id: "rook", name: "Rook Thorne", role: "Friendly rival", lane: "evil", art: "assets/char-assassin-40.png", token: "Courtyard cape pin",
      dialogue: {
        good: L("I am ROOK THORNE. Terror of the courtyard. Lord of the shadows... of the shady corner, by the well. Okay, it's a bench.",
          "A wager! Do one small thing today. Whoever does it wins. We both win. Lantern guests included.",
          "Ha! Deal. The stars are... mildly interested.",
          "Not today? That's fine. I'll be here, brooding. It's honestly the best part of my day.",
          "How's the wager? I've done mine. It was dramatic. There were no witnesses.",
          "YES! You did it! Fine, FINE, you win the round. ...I'm actually a bit proud. Don't put that in the legend.",
          { idle: "I'm not saying I'm mysterious, but my own mother needs a map to find my feelings.",
            flavor: "Honestly? Rivals are just friends who haven't admitted it yet.",
            goodbye: "See you in the shadows! The corner by the well. Bring snacks." }),
        evil: L("I am ROOK THORNE. Terror of the courtyard. Lord of the shadows... (cough) ...of the shady corner, by the well. Okay, it's a bench.",
          "A wager! Do one small thing today. A walk, a sketch, a snack made with intent. Whoever does it wins. We both win. I don't make the rules. I just forgot them.",
          "Ha! Deal. The wager is struck. The stars are... mildly interested.",
          "Not today? That's fine. I'll be here, brooding. It's honestly the best part of my day.",
          "How's the wager? I've done mine. It was dramatic. There were no witnesses.",
          "YES! You did it! Fine, FINE, you win the round. ...I'm actually a bit proud. Don't put that in the legend.",
          { idle: "The night calls to me... Okay it's just my sister. She wants the dishes done.",
            flavor: "I write my own entrance music. It's four notes. It needs more... drums.",
            goodbye: "The prodigal rival returns!" })
      }
    },
    { id: "ixara", name: "Sovereign Ixara Vane", role: "Villain (antagonist, the Ashen Throne)", lane: "evil", art: "assets/char-knight-f-30.png", token: "Ashen sigil",
      dialogue: {
        good: L("So... a lantern in my kingdom. A small fire in a very large room. How... brave, little challenger.",
          "Approach. Do not kneel. Kneeling is dull. I would rather be... impressed.",
          "AMBITION is delicious. Even borrowed ambition.",
          "Rest, ember. I take NOTHING from you. A queen needs rivals... or she gets bored.",
          "The throne is cold. It remembers every ambition that sat in it.",
          "Hm. You are... stubborn. I find that unsettling. And rather inconvenient. For me.",
          { idle: "My court calls me ruthless. I prefer \"decisive, with excellent posture.\"",
            flavor: "They say it's lonely at the top. It isn't. It's just very well staffed.",
            goodbye: "Until the next dusk... ember." }),
        evil: L("So... a new spark in my kingdom. A small fire in a very large room. How... brave, little challenger.",
          "Approach. Do not kneel. Kneeling is dull. I would rather be... impressed. It is RARE.",
          "AMBITION is delicious. I eat three meals a day of it. Breakfast is usually someone else's.",
          "Rest, ember. I take NOTHING from you. A queen needs rivals... or she gets bored. And a bored queen is... untidy.",
          "Do keep going. I have a seat for you. It is a high one. Enjoy the view... while you can hold the rope.",
          "This is not the end. It is merely... an intermission. Do enjoy the applause. It is only the warm-up.",
          { idle: "Do you hear that? That's the sound of a kingdom... waiting for me to speak.",
            flavor: "Another deed done. Hm. Do continue. I enjoy being surprised. I'm out of practice.",
            fight: "Come, little ember. Let's see how bright you can... BURN.",
            goodbye: "Until the next dusk... ember." })
      }
    },
    { id: "pennywhistle", name: "Pennywhistle the Crier", role: "Town crier (in-game news voice)", lane: "both", art: "assets/npc-moss.webp", token: "Crier's bell",
      dialogue: {
        good: L("Heeeear yeee... heeeear yeee... This is the Daily Raven... the only paper still delivered... by hand. Well. By... wing.",
          "The quest boards are fuuull, citizens... New tasks have been posted. I'd call them beginner friendly... though some of us prefer a little... experience.",
          "Posted. No deadline. REST counts. So do snacks.",
          "Not today? I'll wait. I'm excellent at... lingering.",
          "Still on the board? Good. I counted it twice.",
          "Done! Let me just... write that down. In my private little ledger. Of impressive people.",
          { idle: "Today's weaatheer... sunny, with a chance of... lingering.",
            flavor: "Reports from the two roooads... The Lantern Road says \"Be kind.\" The Ember Road says \"Be fabulous.\" Both are accepting... mature applicants.",
            serious: "A friendly reminder, traveler. Your game saves on THIS device. Make a backup in Options so your story stays safe.",
            news: "The map couldn't load. Check your connection, then try again. Your progress is safe.",
            goodbye: "That's aaaall the news that's fit to flutter... Be kind... be bold. This has been the Daily Raven." }),
        evil: L("Heeeear yeee... Ember edition. Same paper. Same walker. Same lingering vowels.",
          "New tasks, citizens. Beginner friendly. Experience optional. Capes encouraged.",
          "On the board. Even villains get snacks. I recommend something you can nibble... slowly.",
          "Skip it. Nothing taken. I'll be at the inn, relaying the news.",
          "Still lingering on the task? Good. Lingering is my brand.",
          "Finished. I always liked a person with... stamina.",
          { idle: "Late niiight news... The moon says goodnight. The editors suggest you do the same.",
            flavor: "The market says the melons are riiipe today. And the inn says the evening trade is... equally plump. I merely... relay the news.",
            serious: "A friendly reminder, traveler. Your game saves on THIS device. Make a backup in Options so your story stays safe.",
            news: "The map couldn't load. Check your connection, then try again. Your progress is safe.",
            goodbye: "Be kind... be bold... and if you're heading to the inn, tell the barmaid old Pennywhistle says... hello." })
      }
    }
  ];

  function ch(id, label, karma, next, extra) {
    return Object.assign({ id: id, label: label, karma: karma, next: next }, extra || {});
  }
  function Q(o) { return o; }

  var quests = [
    Q({ id: "g-m1", title: "First lantern at a real place", kind: "main", lane: "good", npc: "pennywhistle", km: 4.5, pillar: "Body", xp: 50, coins: 12, karma: 6,
      text: "Walk to the nearest park, library, chapel, school or cafe on your map. Real name, story alias. Only go if it is safe and open.",
      objective: { type: "reach", radiusM: 80 },
      next: "g-m2",
      choices: [ch("g-m1-go", "I'll walk there (any safe pace)", 8, "accept"), ch("g-m1-skip", "Not today — nothing lost", 0, "decline")] }),
    Q({ id: "g-m2", title: "Walk the road you already know", kind: "main", lane: "good", npc: "alden", km: 9, pillar: "Body", xp: 55, coins: 14, karma: 8,
      text: "Any safe route you already know. Any speed. Slowly counts. Dramatically also counts.",
      objective: { type: "manual" },
      next: "g-m3",
      choices: [ch("g-m2-go", "Put it on my board", 6, "accept"), ch("g-m2-skip", "Roads are patient", 0, "decline")] }),
    Q({ id: "g-m3", title: "Name one kindness", kind: "main", lane: "good", npc: "maren", km: 6.5, pillar: "Connect", xp: 50, coins: 12, karma: 10,
      text: "Tell Maren about one kind thing you saw. Say it out loud or on a page. Nobody has to answer.",
      objective: { type: "manual" },
      next: "g-m4",
      choices: [ch("g-m3-kind", "I'll name a kindness", 10, "accept"), ch("g-m3-sit", "I'll just sit by the fire", 4, "accept"), ch("g-m3-skip", "Not today", 0, "decline")] }),
    Q({ id: "g-m4", title: "Shape one rough thing", kind: "main", lane: "good", npc: "dorran", km: 8, pillar: "Skills", xp: 55, coins: 14, karma: 6,
      text: "Make one small thing: a note, a sketch, a meal, a mend. Ugly is fine. Finished is the point.",
      objective: { type: "manual" },
      next: "g-m5",
      choices: [ch("g-m4-go", "I'll make something rough", 6, "accept"), ch("g-m4-skip", "Forge'll be here", 0, "decline")] }),
    Q({ id: "g-m5", title: "Tam's dare", kind: "main", lane: "good", npc: "tamsin", km: 11, pillar: "Body", xp: 60, coins: 16, karma: 5,
      text: "Any short walk or stretch today. Whoever does it wins. Which is both of you. Nobody loses.",
      objective: { type: "manual" },
      next: "g-m6",
      choices: [ch("g-m5-go", "You're on", 5, "accept"), ch("g-m5-skip", "Nobody loses if I skip", 0, "decline")] }),
    Q({ id: "g-m6", title: "Keep a lantern on the east road", kind: "main", lane: "good", npc: "malvane", km: 11, pillar: "Mind", xp: 70, coins: 18, karma: 12,
      text: "The Dimmer is snuffing lights toward the Broken Village. Walk a safe public road at dusk-or-daylight, then mark it done. He takes nothing if you leave.",
      objective: { type: "manual" },
      choices: [ch("g-m6-glow", "Keep the lantern lit", 12, "accept"), ch("g-m6-wait", "Patience is allowed. Nothing lost", 0, "decline")] }),

    Q({ id: "e-m1", title: "First spark at a real place", kind: "main", lane: "evil", npc: "pennywhistle", km: 4.5, pillar: "Body", xp: 50, coins: 12, karma: -6,
      text: "Walk to the nearest park, library, chapel, school or cafe. Real place, story alias. Stay safe. Villainy is the STORY.",
      objective: { type: "reach", radiusM: 80 },
      next: "e-m2",
      choices: [ch("e-m1-go", "I'll take the street", -8, "accept"), ch("e-m1-skip", "Not today — nothing lost", 0, "decline")] }),
    Q({ id: "e-m2", title: "Conquer a street you know", kind: "main", lane: "evil", npc: "vexa", km: 9, pillar: "Body", xp: 55, coins: 14, karma: -8,
      text: "Any safe route you already know. Walk it like you own it. Then maybe you will. No deadline.",
      objective: { type: "manual" },
      next: "e-m3",
      choices: [ch("e-m2-go", "Put it on my board", -6, "accept"), ch("e-m2-skip", "Even villains need a lie-in", 0, "decline")] }),
    Q({ id: "e-m3", title: "Six honest pages", kind: "main", lane: "evil", npc: "corvin", km: 6.5, pillar: "Mind", xp: 50, coins: 12, karma: -4,
      text: "Read six pages of any book. Stop at six. Forbidden tomes are mostly cookbooks.",
      objective: { type: "manual" },
      next: "e-m4",
      choices: [ch("e-m3-go", "Six pages it is", -4, "accept"), ch("e-m3-skip", "Even the dead need rest", 0, "decline")] }),
    Q({ id: "e-m4", title: "Rook's wager", kind: "main", lane: "evil", npc: "rook", km: 8, pillar: "Skills", xp: 55, coins: 14, karma: -5,
      text: "Do one small thing today: a walk, a sketch, a snack made with intent. You both win. Nobody loses.",
      objective: { type: "manual" },
      next: "e-m5",
      choices: [ch("e-m4-go", "The wager is struck", -5, "accept"), ch("e-m4-skip", "I'll let him brood", 0, "decline")] }),
    Q({ id: "e-m5", title: "A bargain with a candle", kind: "main", lane: "evil", npc: "skarn", km: 11, pillar: "Skills", xp: 60, coins: 16, karma: -6,
      text: "Talk to Skarn, then do one real errand (a message, a mend, a market trip). Gold only. Local-only stall. Gear that is too high a level stays yours.",
      objective: { type: "talk", npc: "skarn" },
      next: "e-m6",
      choices: [ch("e-m5-go", "Psst. I'll take the bargain", -6, "accept"), ch("e-m5-skip", "Keep it near the candle", 0, "decline")] }),
    Q({ id: "e-m6", title: "Audience at the Ashen Throne", kind: "main", lane: "evil", npc: "ixara", km: 11, pillar: "Mind", xp: 70, coins: 18, karma: -12,
      text: "Face Sovereign Ixara in story. Do not kneel. Be impressive, or rest. She takes NOTHING if you leave.",
      objective: { type: "talk", npc: "ixara" },
      choices: [ch("e-m6-burn", "Approach. Do not kneel", -12, "accept"), ch("e-m6-wait", "Intermission. Nothing lost", 0, "decline")] }),

    Q({ id: "g-s1", title: "Open three caches", kind: "side", lane: "good", npc: "alden", km: 2, pillar: "Skills", xp: 35, coins: 10, karma: 3,
      text: "Gold chests are good. Open three when you like. Skipping keeps the same worth.",
      objective: { type: "chests", n: 3 },
      choices: [ch("g-s1-go", "I'll look for chests", 3, "accept"), ch("g-s1-skip", "Not today", 0, "decline")] }),
    Q({ id: "g-s2", title: "Walk away or win twice", kind: "side", lane: "good", npc: "tamsin", km: 2, pillar: "Body", xp: 40, coins: 12, karma: 2,
      text: "Defeat two monster groups, or walk away — leaving costs nothing. Mark it when two fights end however they end.",
      objective: { type: "defeat", n: 2, kind: "any" },
      choices: [ch("g-s2-go", "I'll take two", 2, "accept"), ch("g-s2-skip", "Walking away is allowed", 0, "decline")] }),
    Q({ id: "g-s3", title: "Hear the Daily Raven", kind: "side", lane: "both", npc: "pennywhistle", km: 1, pillar: "Connect", xp: 25, coins: 8, karma: 1,
      text: "Talk to Pennywhistle. Jokes in the news; safety and saves stay straight. Local-only crier.",
      objective: { type: "talk", npc: "pennywhistle" },
      choices: [ch("g-s3-go", "Heeeear yeee", 1, "accept"), ch("g-s3-skip", "I'll linger later", 0, "decline")] }),
    Q({ id: "g-s4", title: "Sit with no task", kind: "side", lane: "good", npc: "maren", km: 1, pillar: "Mind", xp: 30, coins: 8, karma: 8,
      text: "Sit with Maren. No list. Rest counts. Use I did it · record when you have.",
      objective: { type: "manual" },
      choices: [ch("g-s4-go", "I'll sit", 8, "accept"), ch("g-s4-skip", "The fire will be here", 0, "decline")] }),
    Q({ id: "g-s5", title: "Find a named hall or library", kind: "side", lane: "good", npc: "dorran", km: 3, pillar: "Mind", xp: 35, coins: 10, karma: 4,
      text: "Reach a library, school or hall on the map, or the Broken Village lantern if none is near.",
      objective: { type: "reach", radiusM: 80 },
      choices: [ch("g-s5-go", "I'll find the hall", 4, "accept"), ch("g-s5-skip", "Another night", 0, "decline")] }),

    Q({ id: "e-s1", title: "Open three discreet chests", kind: "side", lane: "evil", npc: "skarn", km: 2, pillar: "Skills", xp: 35, coins: 10, karma: -3,
      text: "Open three caches. Skarn will admire the haul from a polite distance. Local-only.",
      objective: { type: "chests", n: 3 },
      choices: [ch("e-s1-go", "I do love it when things open", -3, "accept"), ch("e-s1-skip", "Keep it near the candle", 0, "decline")] }),
    Q({ id: "e-s2", title: "Two courtyard trophies", kind: "side", lane: "evil", npc: "rook", km: 2, pillar: "Body", xp: 40, coins: 12, karma: -2,
      text: "Defeat two monster groups. Leave if you want — you lose NOTHING. Unlimited lives.",
      objective: { type: "defeat", n: 2, kind: "any" },
      choices: [ch("e-s2-go", "Gently defeated, then", -2, "accept"), ch("e-s2-skip", "Brooding instead", 0, "decline")] }),
    Q({ id: "e-s3", title: "A lesson in the tower", kind: "side", lane: "evil", npc: "corvin", km: 1, pillar: "Mind", xp: 30, coins: 8, karma: -2,
      text: "Talk to Corvin. Story villainy; real life stays decent. No XP is ever taken.",
      objective: { type: "talk", npc: "corvin" },
      choices: [ch("e-s3-go", "I'll take the lesson", -2, "accept"), ch("e-s3-skip", "Archivally resting", 0, "decline")] }),
    Q({ id: "e-s4", title: "Home by dinner", kind: "side", lane: "evil", npc: "vexa", km: 1, pillar: "Connect", xp: 30, coins: 8, karma: -4,
      text: "Do one real thing before dinner, or rest. Rule two of the Court. Record it when you like.",
      objective: { type: "manual" },
      choices: [ch("e-s4-go", "Be bold, then be home", -4, "accept"), ch("e-s4-skip", "Punctuality can wait", 0, "decline")] }),
    Q({ id: "e-s5", title: "The shady corner by the well", kind: "side", lane: "both", npc: "rook", km: 2, pillar: "Connect", xp: 28, coins: 8, karma: 0,
      text: "Talk to Rook at his bench. Shared for both roads. Snacks encouraged. Local-only rival.",
      objective: { type: "talk", npc: "rook" },
      choices: [ch("e-s5-go", "See you in the shadows", 0, "accept"), ch("e-s5-skip", "Another dusk", 0, "decline")] })
  ];

  var pack = {
    act: 1,
    levels: [1, 24],
    overlay: "broken-village",
    title: "Act 1 · Broken Village",
    firstByLane: { good: "g-m1", evil: "e-m1", both: "g-m1" },
    npcs: npcs,
    quests: quests
  };

  function boot() {
    var E = g.LifeCraftStoryEngine;
    if (!E) return;
    if (g.LifeCraftStory) {
      g.LifeCraftStory.acts = g.LifeCraftStory.acts || {};
      g.LifeCraftStory.acts[1] = pack;
    }
    if (typeof document === "undefined") return;
    var lastStage = null;
    function user() { return (typeof state !== "undefined" && state) || {}; }
    function saveU() { if (typeof save === "function") save(); }
    function poisFromMap() {
      var list = [];
      try {
        if (typeof realmFeatures === "function") {
          realmFeatures().forEach(function (f) {
            if (!f || f.syn) return;
            var k = E.collectPois([f]);
            if (k[0]) list.push(Object.assign({ n: f.n, c: f.c, t: f.t, k: f.k, am: f.am }, k[0]));
          });
        }
      } catch (x) {}
      return list;
    }
    function here() {
      try { if (typeof stand === "function") return stand(); } catch (x) {}
      return { lat: 53.46739, lng: -113.44159 };
    }
    function origin() {
      try { if (g.LifeCraftStory && LifeCraftStory.state) return LifeCraftStory.state.origin; } catch (x) {}
      return user().storyOrigin || null;
    }
    function ready() {
      var u = user();
      if (!u.begun) return;
      E.ensureAct(u, origin());
      if (u.karma == null) u.karma = u.act1.karma;
      if (!u.act1.started && u.toured) {
        var gpsOff = !(u.sensors && u.sensors.place === "granted");
        E.startAct(u, pack, { here: here(), pois: poisFromMap(), gpsOff: gpsOff, origin: origin() });
        saveU();
      }
      E.applyLook(u);
      lastStage = E.stageOf(u.act1.karma).id;
      placeMarks();
    }
    function placeMarks() {
      var u = user();
      E.ensureAct(u);
      // J21: anchor Act 1 NPCs once (story start spot), saved in act1.npcAnchor, so they don't move with the player or on reload.
      var anchor = u.act1.npcAnchor;
      if (!anchor) {
        var fp = u.act1.firstPoi, h0 = here();
        anchor = fp && isFinite(Number(fp.lat)) && isFinite(Number(fp.lng)) ? { lat: Number(fp.lat), lng: Number(fp.lng) } : { lat: h0.lat, lng: h0.lng };
        u.act1.npcAnchor = anchor;
        saveU();
      }
      var placed = E.placeNpcs(pack, anchor, u.act1.karma);
      try {
        var M = g.LifeCraftMap;
        if (M && typeof M.addMarker === "function") {
          placed.forEach(function (n) {
            M.addMarker({ id: "act1-" + n.id, kind: "npc", lat: n.lat, lng: n.lng, className: "act1-npc" });
          });
        }
      } catch (x) {}
      g.__act1Npcs = placed;
    }
    function esc(s) {
      return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]; });
    }
    function openTalk(id) {
      var npc = E.npcById(pack, id);
      if (!npc) return false;
      var u = user();
      E.ensureAct(u);
      if (!E.visibleNpc(npc, u.act1.karma) && npc.lane !== "both") {
        if (typeof toast === "function") toast(npc.name + " is on the other road today. Nothing is taken.");
        return true;
      }
      E.talkProgress(u, pack, id);
      var lane = E.laneFromKarma(u.act1.karma) === "evil" ? "evil" : "good";
      var d = E.dialogueFor(npc, lane);
      var lines = [d.greeting, d.offer, d.serious, d.flavor, d.idle].filter(Boolean);
      var qlist = pack.quests.filter(function (q) { return q.npc === id && E.visibleQuest(q, E.laneFromKarma(u.act1.karma), u.act1.karma); });
      var active = qlist.filter(function (q) { return E.questRow(u, q).status === "active"; })[0];
      var offer = qlist.filter(function (q) { var s = E.questRow(u, q).status; return s === "idle" || s === "aside"; })[0];
      var q = active || offer;
      var text = d.greeting;
      if (active) text = d.progress || text;
      else if (offer) text = d.offer || text;
      else if (qlist.some(function (x) { return E.questRow(u, x).status === "done"; })) text = d.complete || d.greeting;
      var choices = (q && q.choices) ? q.choices : [{ id: "bye", label: "Bye for now", karma: 0, next: "leave" }];
      var poi = u.act1.firstPoi;
      var where = poi && poi.label ? '<p class="note">Nearest story place · ' + esc(poi.label) + (poi.real ? " (real map)" : " (labelled fallback)") + "</p>" : "";
      var modal = document.getElementById("modal");
      if (!modal) return true;
      var btns = choices.map(function (c, i) {
        return '<button type="button" class="' + (i === 0 ? "primary" : "ghost") + '" data-act="act1-choice" data-qid="' + esc(q ? q.id : "") + '" data-cid="' + esc(c.id) + '"><b>' + esc(c.label) + "</b><small>What happens · karma " + (c.karma > 0 ? "+" : "") + c.karma + ". You lose nothing.</small></button>";
      }).join("");
      modal.hidden = false;
      modal.innerHTML = '<div class="cache dialogue act1-dialogue" data-npc="' + esc(npc.id) + '"><img class="npc-face npc-figure" src="' + esc(npc.art || "assets/figure.jpg") + '" alt=""><div class="eyebrow">' + esc(npc.role) + " · " + esc(npc.lane) + ' · LOCAL STORY</div><h2>' + esc(npc.name) + "</h2><p class=\"note\">" + esc(text) + "</p>" + where + (d.serious && !active ? '<p class="stake"><b>STRAIGHT TALK</b>' + esc(d.serious) + "</p>" : "") + '<div class="actions talk-choices">' + btns + '<button type="button" class="ghost" data-act="close"><b>Bye for now</b><small>What happens · You leave. You lose nothing.</small></button></div></div>';
      saveU();
      return true;
    }
    function onChoice(qid, cid) {
      var u = user();
      var before = E.stageOf(u.act1 && u.act1.karma).id;
      var r = E.applyChoice(u, pack, qid, cid);
      if (!r.ok) return;
      E.applyLook(u);
      var dlt = r.karma && r.karma.delta;
      if (dlt) E.pulseDelta(dlt);
      var after = E.stageOf(u.act1.karma).id;
      if (after !== before) lastStage = after;
      saveU();
      if (typeof render === "function") render();
      if (typeof toast === "function") toast("Choice noted. Flavour only. XP and gear stay.");
      var modal = document.getElementById("modal");
      if (modal) { modal.hidden = true; modal.innerHTML = ""; }
    }
    document.addEventListener("click", function (ev) {
      var b = ev.target.closest && ev.target.closest("[data-act=act1-choice]");
      if (!b) return;
      ev.preventDefault();
      onChoice(b.getAttribute("data-qid"), b.getAttribute("data-cid"));
    }, true);
    g.addEventListener("lifecraft:karma-stage", function () { E.applyLook(user()); placeMarks(); }, false);
    g.addEventListener("lifecraft:chestopened", function () { E.bumpObjective(user(), pack, "chests", 1); saveU(); }, false);
    g.addEventListener("lifecraft:cacheopened", function () { E.bumpObjective(user(), pack, "chests", 1); saveU(); }, false);
    if (typeof LifeCraftEngine !== "undefined" && LifeCraftEngine.onComplete) {
      LifeCraftEngine.onComplete(function (quest, nextUser) {
        if (quest && quest.act1Id) E.recordManual(nextUser, pack, quest.id);
      });
    }
    function purposeHtml(u) {
      var pm = E.purposeModel(u || user(), pack);
      var goal = pm.complete ? '<p class="stake"><b>ACT 1 COMPLETE</b>' + esc(pm.ending) + "</p>"
        : pm.goal ? '<p class="stake"><b>YOUR GOAL · ' + pm.goal.step + " of " + pm.goal.total + '</b>' + esc(pm.goal.title) + (pm.goal.npc ? " · talk to " + esc(pm.goal.npc) : "") + (pm.goal.status === "aside" ? " (set aside; talk to them to pick it up)" : "") + "<br>" + esc(pm.goal.text) + "</p>" : "";
      var beats = pm.beats.length ? '<ol class="act1-beats">' + pm.beats.map(function (b) { return "<li>" + esc(b.text) + "</li>"; }).join("") + "</ol>" : "";
      return '<div class="act1-purpose"><h3>Your purpose</h3><p class="note">' + esc(pm.opening) + "</p>" + goal + (beats ? "<h4>Story so far</h4>" + beats : "") + "</div>";
    }
    // Purpose, goal and story-so-far live on the Story board (no automatic popup, so play is never blocked).
    g.LifeCraftAct1Runtime = {
      openTalk: openTalk, ready: ready, purposeHtml: purposeHtml, pack: pack, placeMarks: placeMarks,
      logHtml: function (u) {
        var log = E.logModel(u || user(), pack);
        function items(arr, cls) {
          if (!arr.length) return "<p class=\"note\">None yet.</p>";
          return "<ul class=\"act1-log\">" + arr.map(function (it) {
            return "<li class=\"" + cls + (it.done ? " done" : "") + "\">" + esc(it.title) + (it.km ? " · " + it.km + " km" : "") + "</li>";
          }).join("") + "</ul>";
        }
        return '<section class="panel act1-board"><div class="board-head"><div><div class="eyebrow">ACT 1 · ' + esc(log.stage.label) + '</div><h2>Story board</h2></div><p class="note">Km of story travelled · ' + (Math.round(log.km * 10) / 10) + " / ~50. Local-only story. Declining never takes XP, gold, levels or gear.</p></div>" +
          purposeHtml(u) + "<h3>Story</h3>" + items(log.groups.story, "story") + "<h3>Side</h3>" + items(log.groups.side, "side") + "<h3>Done</h3>" + items(log.groups.done, "done") + "</section>";
      }
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready);
    else setTimeout(ready, 0);
    g.addEventListener("lifecraft:intro-done", function () { setTimeout(ready, 400); });
    g.addEventListener("lifecraft:tour-done", function () { setTimeout(ready, 0); });
  }

  if (typeof module !== "undefined" && module.exports) module.exports = pack;
  g.LifeCraftAct1 = pack;
  if (g.LifeCraftStory) {
    g.LifeCraftStory.acts = g.LifeCraftStory.acts || {};
    g.LifeCraftStory.acts[1] = pack;
  }
  try { boot(); } catch (x) { try { console.error("Act1 boot failed", x); } catch (y) {} }
})(typeof globalThis !== "undefined" ? globalThis : this);
