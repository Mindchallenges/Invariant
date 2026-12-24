import { readdirSync } from "node:fs";
import { join } from "node:path";

/**
 * Every file under a folder, as paths relative to it with "/" between the
 * parts, sorted by their bytes so no machine's language changes the order.
 *
 * @param {string} folder
 * @param {(path: string) => boolean} skip a file or folder left out
 * @returns {string[]}
 */
export function filesUnder(folder, skip = () => false) {
  const found = [];
  const walk = (at) => {
    for (const entry of readdirSync(join(folder, at), { withFileTypes: true })) {
      const path = at === "" ? entry.name : `${at}/${entry.name}`;
      if (skip(path)) continue;
      if (entry.isDirectory()) walk(path);
      else found.push(path);
    }
  };
  walk("");
  return found.sort(byBytes);
}

/** @param {string} a @param {string} b */
export function byBytes(a, b) {
  return Buffer.compare(Buffer.from(a), Buffer.from(b));
}

/**
 * JSON with its keys in order at every depth, so the same facts give the same
 * bytes. Written out here because an object puts keys that look like numbers
 * first, whatever order they are given in.
 */
export function steadyJson(value) {
  return `${steadyPart(value, "\n")}\n`;
}

function steadyPart(value, margin) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  const inner = `${margin} `;
  const [open, close] = Array.isArray(value) ? "[]" : "{}";
  const parts = Array.isArray(value)
    ? value.map((part) => steadyPart(part, inner))
    : Object.keys(value)
        .sort(byBytes)
        .map((key) => `${JSON.stringify(key)}: ${steadyPart(value[key], inner)}`);
  if (parts.length === 0) return open + close;
  return open + inner + parts.join(`,${inner}`) + margin + close;
}
