#!/usr/bin/env node
// Optional personal stop hook for the LifeCraft helper.
// Install it in ~/.cursor/hooks.json (see HELPER-SETUP.md). It is not enabled by the repo.
// When the agent finishes in a LifeCraft folder, it sends the next "continue" automatically.
import fs from "node:fs";
import path from "node:path";

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let input = {};
  try { input = JSON.parse(raw || "{}"); } catch { input = {}; }
  const out = {};
  const roots = Array.isArray(input.workspace_roots) ? input.workspace_roots : [];
  const isLifeCraft = roots.some((r) => { try { return fs.existsSync(path.join(r, "HELPER-TASKS.md")); } catch { return false; } });
  const status = input.status || "completed";
  if (isLifeCraft && status === "completed") {
    out.followup_message =
      "continue: do the next open LifeCraft helper item. Read HELPER-TASKS.md from the top and follow its START HERE section. " +
      "Do one item only, open a pull request into master, tick it on the board, and finish with one short report (item number, PR link, test counts). " +
      "If every queued item is done or blocked, do one Always-on work item.";
  }
  process.stdout.write(JSON.stringify(out) + "\n");
});
