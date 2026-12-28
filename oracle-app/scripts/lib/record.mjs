// `build.json`: the one thing the Python side reads to serve the app.
import { readFileSync } from "node:fs";
import { extname, join } from "node:path";
import { filesUnder } from "./files.mjs";
import { policyOf, wrongIn } from "./pages.mjs";

export const RECORD = "build.json";

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  // Next.js reads the exported data of a page only where it comes as plain text.
  ".txt": "text/plain; charset=utf-8",
  ".woff2": "font/woff2",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

function typeOf(path) {
  const type = TYPES[extname(path)];
  if (type === undefined) throw new Error(`no content type is known for ${path}`);
  return type;
}

/**
 * Whether a browser may keep a file for good: only where its name comes from
 * its content. Next.js puts a few files under the build's own name, which is
 * always the same, so those are never kept.
 */
const isNamedByContent = (path) =>
  path.startsWith("_next/static/") && !path.startsWith("_next/static/oracle/");

/**
 * What the web agent answers by itself, by the first part of a path: its interfaces, the app's
 * first address, today's page (`TODAY` in `src/ui/base-path.ts`), the page that asks for the code,
 * the worker, the manifest and the icons. A file of the app there would never be served.
 */
const TAKEN = /^(api|app|old|pair|sw\.js|manifest\.webmanifest|icon-[^/]*\.png)$/;

/** Whether a file or the page it is would stand there. */
const isTaken = (path) => [path, addressOf(path)].some((at) => TAKEN.test(at.split("/")[0]));

/** The address of an exported page: its folder, or its name where it has none. */
const addressOf = (path) => path.replace(/(^|\/)index\.html$/, "").replace(/\.html$/, "");

/**
 * @param {string} folder the exported app
 * @param {{digest: string, plugins: string[], framed?: {name: string, policy: string}[]}} made
 *   `framed`: files that may stand in a frame of the app's own pages, each under
 *   the policy made for it. They are no pages of the export, so its rules for
 *   markup are not theirs: a drawing needs styles, and has an origin of its own.
 * @returns {{format: 2, digest: string, base: string, plugins: string[],
 *   pages: Record<string, {file: string, policy: string, framed?: true}>,
 *   files: Record<string, {type: string, keep: boolean}>}}
 */
export function recordOf(folder, { digest, plugins, framed = [] }) {
  const frames = new Map(framed.map(({ name, policy }) => [name, policy]));
  const files = {};
  const pages = {};
  const wrong = [];
  for (const path of filesUnder(folder, (at) => at === RECORD)) {
    if (isTaken(path)) throw new Error(`${path}: the web agent answers there itself`);
    files[path] = { type: typeOf(path), keep: isNamedByContent(path) || frames.has(path) };
    if (!path.endsWith(".html")) continue;
    if (frames.has(path)) {
      pages[addressOf(path)] = { file: path, policy: frames.get(path), framed: true };
      continue;
    }
    const html = readFileSync(join(folder, path), "utf8");
    wrong.push(...wrongIn(html).map((what) => `${path}: ${what}`));
    pages[addressOf(path)] = { file: path, policy: policyOf(html) };
  }
  if (wrong.length > 0) throw new Error(`pages no browser would draw:\n${wrong.join("\n")}`);
  return { format: 2, digest, base: "", plugins, pages, files };
}
