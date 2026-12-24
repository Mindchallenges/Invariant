// The app's packages, where they are missing or older than the lock file: a new
// worktree has none, and another checkout's go stale (ADR-045 I4).
import { spawnSync } from "node:child_process";
import { statSync } from "node:fs";
import { join } from "node:path";

const timeOf = (file) => statSync(file, { throwIfNoEntry: false })?.mtimeMs ?? 0;

/** Whether npm's own note of what it installed is as new as the lock file. */
export const areThere = (app) =>
  timeOf(join(app, "node_modules/.package-lock.json")) >= timeOf(join(app, "package-lock.json"));

/** npm's output goes with the errors: a tool's report is read from the rest. */
function install(app) {
  const flags = ["ci", "--ignore-scripts", "--no-audit", "--no-fund"];
  const { status, error } = spawnSync("npm", flags, { cwd: app, stdio: ["ignore", 2, 2] });
  if (status !== 0) throw new Error(`the packages: ${error?.message ?? `npm ended with ${status}`}`);
}

export function ensurePackages(app, run = install) {
  if (!areThere(app)) run(app);
}
