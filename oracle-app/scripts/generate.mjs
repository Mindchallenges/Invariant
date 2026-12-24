// Writes what the app is made from and nobody writes by hand: the contract's
// types, the tokens' style sheet, the typeface beside it, and the build's name.
//
// All but the typeface is kept in the repository. The head of each file names
// what it was made from and those bytes' SHA-256; tests/test_oracle_app_fresh.py
// reads it, so a kept file cannot fall behind unseen.
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { digestOf } from "./digest.mjs";
import { shippedFrame } from "./frame.mjs";
import { moduleOf } from "./lib/schema.mjs";
import { lookModuleOf, styleSheetOf } from "./lib/tokens.mjs";
import { folderOf } from "./registry.mjs";

const SCHEMA = ".schema.json";
const FONT = "overpass-latin.woff2";

const readJson = (file) => JSON.parse(readFileSync(file, "utf8"));

function write(file, text) {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, text);
}

/** The scripts that shape a file count as much as what it is made from. */
const SHAPES = join(dirname(fileURLToPath(import.meta.url)), "lib");

/** @param {[string, string][]} sources each one's path from the repository, and where it is */
function headOf(sources) {
  const lines = sources.map(([name, file]) => {
    const sum = createHash("sha256").update(readFileSync(file)).digest("hex");
    return ` * ${name} ${sum}\n`;
  });
  return `/*\n * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:\n${lines.join("")} */\n`;
}

/**
 * Where a schema's types go: the host's own, or in the folder of the plug-in
 * that owns it; null where that folder is not there. The folder and not the
 * registry decides: a plug-in's types come before its first screen.
 */
export function placeOfTypes(app, feature, owner) {
  if (owner === null) return { file: join(app, "src/entities/contract", `${feature}.ts`), route: "../route" };
  const plugin = join(app, "src/plugins", folderOf(owner));
  if (!existsSync(plugin)) return null;
  const file = join(plugin, "entities/contract.ts");
  return { file, route: "../../../sdk/entities" };
}

export function generateTypes({ app }) {
  rmSync(join(app, "src/entities/contract"), { recursive: true, force: true });
  // A schema that is gone takes its types with it.
  for (const plugin of readdirSync(join(app, "src/plugins"), { withFileTypes: true })) {
    if (!plugin.isDirectory()) continue;
    rmSync(join(app, "src/plugins", plugin.name, "entities/contract.ts"), { force: true });
  }
  const folder = join(app, "contract");
  const names = readdirSync(folder).filter((name) => name.endsWith(SCHEMA)).sort();
  if (names.length === 0) throw new Error("the contract is empty: write it with python -m invariant.oracle.contract");
  for (const name of names) {
    const schema = readJson(join(folder, name));
    const place = placeOfTypes(app, name.slice(0, -SCHEMA.length), schema["x-owner"]);
    if (place === null) continue;
    const head = headOf([
      [`oracle-app/contract/${name}`, join(folder, name)],
      ["oracle-app/scripts/lib/schema.mjs", join(SHAPES, "schema.mjs")],
    ]);
    write(place.file, `${head}${moduleOf(schema, place.route)}`);
  }
}

export function generateLook({ app, tokens, fonts }) {
  const folder = join(app, "src/ui/generated");
  rmSync(folder, { recursive: true, force: true });
  const design = readJson(tokens);
  const head = headOf([
    ["design/oracle/tokens.json", tokens],
    ["oracle-app/scripts/lib/tokens.mjs", join(SHAPES, "tokens.mjs")],
  ]);
  // Named by its content; the lock file pins the library in it.
  const frame = headOf([
    ["oracle-app/package-lock.json", join(app, "package-lock.json")],
    ["oracle-app/scripts/frame.mjs", join(SHAPES, "../frame.mjs")],
    ["oracle-app/scripts/frame/inside.js", join(SHAPES, "../frame/inside.js")],
    ["oracle-app/scripts/frame/inside.css", join(SHAPES, "../frame/inside.css")],
  ]);
  write(
    join(folder, "frame.ts"),
    `${frame}export const DRAWING_FRAME = ${JSON.stringify(shippedFrame({ fonts }).name)};\n`,
  );
  write(join(folder, "tokens.css"), `${head}${styleSheetOf(design, FONT)}`);
  write(join(folder, "look.ts"), `${head}${lookModuleOf(design)}`);
  copyFileSync(join(fonts, FONT), join(folder, FONT));
}

/** The app's own name for itself, which it compares with the Mac's (ADR-045 D2). */
export function generateBuild(places) {
  const digest = digestOf(places);
  write(
    join(places.app, "src/ui/generated/build.ts"),
    "// Written by scripts/generate.mjs, never by hand: the digest of the app's sources.\n" +
      `export const BUILD = ${JSON.stringify(digest)};\n`,
  );
  return digest;
}

export function generate(places) {
  generateTypes(places);
  generateLook(places);
  return generateBuild(places);
}
