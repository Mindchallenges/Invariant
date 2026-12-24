// The packages' own commands, each started from the repository's root: a path
// it is given or prints is then the repository's (ADR-045 I2, I4).
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { dirname, join, relative } from "node:path";

const packages = createRequire(import.meta.url);

/** Each package's command, and its words up to the app's folder. */
const TOOLS = {
  types: ["typescript", "bin/tsc", "--noEmit", "-p"],
  eslint: ["eslint", "bin/eslint.js", "--max-warnings=0"],
  tests: ["vitest", "vitest.mjs", "run", "--root"],
  export: ["next", "dist/bin/next", "build"],
};

/**
 * @typedef {import("./places.mjs").Places} Places
 * @typedef {(tool: string, places: Places, more?: string[]) => number} Run the
 *   status the tool ended with
 */

/** @type {Run} */
export function runTool(name, { app, repo }, more = []) {
  const [home, path, ...words] = TOOLS[name];
  const file = join(dirname(packages.resolve(`${home}/package.json`)), path);
  const { status, error } = spawnSync(process.execPath, [file, ...words, relative(repo, app), ...more], {
    cwd: repo,
    stdio: "inherit",
    env: {
      ...process.env,
      NEXT_TELEMETRY_DISABLED: "1",
      NODE_ENV: name === "tests" ? "test" : "production",
    },
  });
  if (error !== undefined) throw error;
  return status ?? 1;
}
