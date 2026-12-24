// The registry's text, from the ids of the plug-ins it names, and those ids
// back from the text. A test holds the kept file to it; a build without a
// plug-in writes its own with it.
//
//   node scripts/registry.mjs oracle-queues oracle-documents oracle-settings
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { placesOf, startedAs } from "./lib/places.mjs";

export const REGISTRY = "src/plugins/registry.ts";

/** An id is its folder's name after this: the bare word is a command's id already. */
const PREFIX = "oracle-";

const HEAD = `// The features this app is built with, in the order of their tabs. The one file
// that imports a plug-in's entry. Written by scripts/registry.mjs, which also
// writes it with a plug-in left out.
import type { Plugin } from "../sdk";
`;

/** The folder of a plug-in, under src/plugins/. */
export function folderOf(id) {
  if (!id.startsWith(PREFIX)) throw new Error(`"${id}" is no plug-in's id: it starts with ${PREFIX}`);
  return id.slice(PREFIX.length);
}

const nameOf = (id) => folderOf(id).replace(/-(\w)/g, (_dash, letter) => letter.toUpperCase());

/** @param {readonly string[]} ids in the order of their tabs */
export function registryOf(ids) {
  const imports = [...ids].sort().map((id) => `import ${nameOf(id)} from "./${folderOf(id)}";\n`);
  const lines = ids.map((id) => `  "${id}": ${nameOf(id)},\n`);
  const body = lines.length === 0 ? "{}" : `{\n${lines.join("")}}`;
  return `${HEAD}${imports.join("")}\nexport const registry: Readonly<Record<string, Plugin>> = ${body};\n`;
}

/** The ids a registry names, in the order of their tabs. */
export const idsOf = (text) => [...text.matchAll(/^ {2}"([\w-]+)": \w+,$/gm)].map(([, id]) => id);

export const installedIn = ({ app }) => idsOf(readFileSync(join(app, REGISTRY), "utf8"));

export function main(ids, places = placesOf()) {
  writeFileSync(join(places.app, REGISTRY), registryOf(ids));
}

if (startedAs(import.meta.url)) main(process.argv.slice(2));
