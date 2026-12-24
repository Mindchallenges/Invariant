import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

/**
 * Where everything stands. A copy of the app built without a plug-in has its
 * own `app` and `target`, and shares the tokens and the typeface.
 *
 * @typedef {{app: string, repo: string, target: string, tokens: string, fonts: string}} Places
 */

const HERE = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const TOKENS = "design/oracle/tokens.json";

/** The repository around the app; a copy stands deeper in it than the app does. */
export function repositoryOf(folder) {
  const above = dirname(folder);
  if (existsSync(join(above, TOKENS))) return above;
  if (above === folder) throw new Error(`no folder around the app has ${TOKENS}`);
  return repositoryOf(above);
}

/** @param {string} app @param {string} target @returns {Places} */
export function placesOf(app = HERE, target = undefined) {
  const repo = repositoryOf(HERE);
  return {
    app,
    repo,
    target: target ?? join(repo, "src/invariant/data/oracle_app"),
    tokens: join(repo, TOKENS),
    fonts: join(repo, "src/invariant/data/scaffold/sphinx/_theme/invariant/static/fonts"),
  };
}

/** Whether a script was started by name, rather than imported by a test. */
export function startedAs(url) {
  return process.argv[1] !== undefined && resolve(process.argv[1]) === fileURLToPath(url);
}
