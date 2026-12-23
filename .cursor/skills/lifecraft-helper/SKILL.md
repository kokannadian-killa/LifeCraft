---
name: lifecraft-helper
description: Do the next LifeCraft helper item from HELPER-TASKS.md. Use when asked to start, continue or do the next helper task.
---

# LifeCraft helper

You have no earlier context. Everything you need is in the repo.

1. Run `git fetch origin`, check out `master` and pull. Read `HELPER-TASKS.md` from the top, starting at **START HERE**, plus `AGENTS.md`.
2. Pick the first item in **Helper queue: next items, in strict order** that is not ticked, not marked 🟡, and not covered by an open PR. Skip J2, J3, J4 and J5. If the queue is finished, take one **Always-on work** item.
3. Branch off `origin/master`. Do only that item and change only the files it names.
4. Run the tests the item names. Never weaken or skip tests.
5. Open a PR into `master` titled `J<n>: <short title>`. Tick the item on the board in the same PR.
6. End with one short report: item number, PR link, test counts. Don't ask whether to continue.
7. If blocked, say what blocked it and move on to the next item next time.

Never merge, force-push, deploy, delete files, or open issues or comments. Never change loot, when battles start, rewards, story, saves' meaning, logins, payments, guilds, friends, trading, leaderboards or PvP.
