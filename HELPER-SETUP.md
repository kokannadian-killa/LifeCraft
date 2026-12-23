# HELPER-SETUP.md: hands-off helper setup for LifeCraft

For the helper (JackieSaid) and her Cursor. Goal: start once, and Cursor keeps working through `HELPER-TASKS.md` one item at a time without needing "continue" taps. Every item is self-contained, and the **START HERE** section of `HELPER-TASKS.md` explains the steps from zero.

Files in this repo that support it:
- `HELPER-TASKS.md`: the START HERE steps and the ordered queue (J25–J35, then always-on work).
- `.cursor/rules/lifecraft.mdc`: always-on rule. If the message is only "continue", "start" or "next", it follows START HERE.
- `.cursor/skills/lifecraft-helper/SKILL.md`: the same steps as a skill.
- `tools/helper/lifecraft-continue.mjs`: an optional stop hook that sends the next "continue" automatically. It is **not** switched on by the repo. Each person turns it on only on their own computer (below), so it never affects anyone else's agents or cloud agents.

## Option A (recommended for local Cursor): automatic follow-up on your own computer

One-time setup, about 3 minutes. Needs Node.js (Cursor agents already use it; check with `node --version`).

1. Clone or open the LifeCraft repo and copy the hook script into your personal Cursor folder:
   - macOS / Linux: `mkdir -p ~/.cursor/hooks && cp tools/helper/lifecraft-continue.mjs ~/.cursor/hooks/`
   - Windows (PowerShell): `mkdir $HOME\.cursor\hooks -Force; copy tools\helper\lifecraft-continue.mjs $HOME\.cursor\hooks\`
2. Create (or edit) your **personal** hooks file, `~/.cursor/hooks.json` (Windows: `%USERPROFILE%\.cursor\hooks.json`), so it contains:

```json
{
  "version": 1,
  "hooks": {
    "stop": [
      { "command": "node ./hooks/lifecraft-continue.mjs", "loop_limit": 10 }
    ]
  }
}
```

   If the file already exists, add the `stop` entry inside its existing `"hooks"` block and keep what's there.
3. Restart Cursor.
4. Open the LifeCraft folder in Cursor, open Agent chat, and paste the start message below.

How it works: when the agent finishes an item, the hook checks that the folder is LifeCraft (it has `HELPER-TASKS.md`) and sends the next "continue" by itself, up to 10 times per chat (`loop_limit`). It does nothing in other projects, and it stops if the run was stopped or hit an error. Personal hooks only run in the Cursor app on that computer; cloud agents don't load them.

To turn it off: remove that `stop` entry from `~/.cursor/hooks.json`.

## Option B (no setup): type "continue"

Paste the start message once. After that, typing just `continue` does the next item, because the always-on rule explains what "continue" means.

## Option C (fully scheduled): Cursor Automation, only if the plan includes Cloud Agents

Cloud Agents (and so Automations) need a **Premium or higher, Teams, Enterprise, or legacy paid plan**; Free and Plus don't include them. Each run uses that plan's usage at the chosen model's rate. An Automation runs a cloud agent on a schedule and opens pull requests through the connected GitHub account.

1. Open Automations (in the Agents window or at the Cursor web app's Automations page) and create a new automation.
2. Trigger: **Scheduled**, for example once a day.
3. Repository: `kokannadian-killa/LifeCraft`, branch `master`.
4. Paste the automation instructions below.
5. Save and activate. Check the first run's PR before leaving it on.

## Start message (paste into Cursor Agent chat)

```text
Start the LifeCraft helper queue. Read HELPER-TASKS.md from the top, follow its START HERE section, and do the next open item in order. Make a branch, do only that item, run its tests, open a pull request into master, tick the item on the board, and finish with one short report: item number, PR link, test counts. Don't ask me whether to continue.
```

## Automation instructions (paste into the Automation prompt)

```text
You are the LifeCraft helper. You have no earlier context; everything you need is in the repo.
1. Read AGENTS.md, CONTRIBUTING.md, ROADMAP.md and HELPER-TASKS.md (start at its START HERE section). docs/FEATURES.md is the full feature list.
2. Update from master. Find the first item in the "Helper queue: next items, in strict order" section that is not ticked, not marked with a yellow waiting tag, and not already covered by an open pull request. Skip J2, J3, J4 and J5.
3. Do only that one item on a new branch off master. Change only the files it names.
4. Run the tests it names. Never weaken or skip tests.
5. Open one pull request into master titled "J<n>: <short title>" with what changed, files touched and test counts. Tick the item in HELPER-TASKS.md in the same pull request.
6. If the item is blocked, explain why in the pull request description and stop.
Never merge, force-push, deploy, delete files, or open issues or comments. Never change loot, when battles start, rewards, story, saves' meaning, logins, payments, guilds, friends, trading, leaderboards or PvP.
```
