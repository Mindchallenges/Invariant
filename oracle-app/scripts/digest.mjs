// The digest of everything the app is built from (ADR-045 D1, I4).
//
// The Python test writes the same rule a second time and holds the two to each
// other: change one, change both.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { byBytes, filesUnder } from "./lib/files.mjs";
import { placesOf, startedAs } from "./lib/places.mjs";

/** Folders of the app that are written by a command, or only tests. */
const FOLDERS = new Set([
  "node_modules",
  ".next",
  "out",
  "coverage",
  "tests",
  "src/entities/contract",
  "src/ui/generated",
]);
const NAMES = new Set(["next-env.d.ts", "tsconfig.tsbuildinfo", ".DS_Store"]);
const PLUGIN_CONTRACT = /^src\/plugins\/[^/]+\/entities\/contract\.ts$/;

/** @param {string} path of a file or folder, relative to the app */
export function isNoSource(path) {
  const name = path.slice(path.lastIndexOf("/") + 1);
  return (
    FOLDERS.has(path) || NAMES.has(name) || PLUGIN_CONTRACT.test(path) || /\.test\.tsx?$/.test(name)
  );
}

/** Every input, as its path from the repository's root and where it is. */
export function inputsOf({ app, repo, tokens, fonts }) {
  const named = (file) => relative(repo, file).split(sep).join("/");
  // A copy of the app stands elsewhere and is still the app.
  const ofApp = filesUnder(app, isNoSource).map((path) => [`oracle-app/${path}`, join(app, path)]);
  const ofFonts = filesUnder(fonts, (path) => path.endsWith(".DS_Store")).map((path) => {
    const file = join(fonts, path);
    return [named(file), file];
  });
  return [...ofApp, ...ofFonts, [named(tokens), tokens]].sort(([a], [b]) => byBytes(a, b));
}

export function digestOf(places) {
  const whole = createHash("sha256");
  for (const [path, file] of inputsOf(places)) {
    const one = createHash("sha256").update(readFileSync(file)).digest("hex");
    whole.update(`${path}\0${one}\n`);
  }
  return whole.digest("hex");
}

export function main(argv, print = console.log) {
  if (argv.includes("--inputs")) for (const [path] of inputsOf(placesOf())) print(path);
  else print(digestOf(placesOf()));
}

if (startedAs(import.meta.url)) main(process.argv.slice(2));
