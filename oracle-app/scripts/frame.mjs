// The one file Mermaid's drawings run in (ADR-045 D11, I21): the library, our
// few lines, the typeface as data, and nothing it would have to ask for.
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = join(dirname(fileURLToPath(import.meta.url)), "frame");
const FONT = "overpass-latin.woff2";

/** A script's text can end its own element. In a string or a comment this is the same text. */
const inScript = (text) => text.replaceAll("</script", "<\\/script").replaceAll("<!--", "<\\!--");

const hashOf = (text) => `'sha256-${createHash("sha256").update(text).digest("base64")}'`;

/**
 * The frame's page and its policy. It may run these two scripts, be styled from
 * inside, and be framed by this origin; `sandbox` gives it an origin of its own,
 * with no cookie, no store and no way to the page around it.
 *
 * @param {{library: string, inside: string, style: string, font: Buffer}} parts
 */
export function frameOf({ library, inside, style, font }) {
  const scripts = [library, inside].map(inScript);
  // One file holds every weight, so 400 and 700 are both in it.
  const face =
    `@font-face { font-family: "Overpass"; font-weight: 100 900; ` +
    `src: url("data:font/woff2;base64,${font.toString("base64")}") format("woff2"); }`;
  const html =
    `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Drawing</title>\n` +
    `<style>\n${face}\n${style}</style>\n</head>\n<body>\n<div id="drawing"></div>\n` +
    `${scripts.map((script) => `<script>${script}</script>\n`).join("")}</body>\n</html>\n`;
  const policy = [
    "default-src 'none'",
    `script-src ${scripts.map(hashOf).join(" ")}`,
    "style-src 'unsafe-inline'",
    "font-src data:",
    "img-src data:",
    "connect-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'self'",
    "sandbox allow-scripts",
  ].join("; ");
  return { html, policy };
}

/** The frame as it is shipped, and its name, which comes from its content: it is
 * 2.7 MB, and a phone should fetch it once. */
export function shippedFrame({ fonts }) {
  const read = (name) => readFileSync(join(HERE, name), "utf8");
  const library = createRequire(import.meta.url).resolve("mermaid/dist/mermaid.min.js");
  const { html, policy } = frameOf({
    library: readFileSync(library, "utf8"),
    inside: read("inside.js"),
    style: read("inside.css"),
    font: readFileSync(join(fonts, FONT)),
  });
  const mark = createHash("sha256").update(html).update(policy).digest("hex").slice(0, 16);
  return { name: `drawing/mermaid-${mark}.html`, html, policy };
}

/** Writes it into the exported app and gives back its row for the record. */
export function writeFrame(places, exported) {
  const { name, html, policy } = shippedFrame(places);
  mkdirSync(dirname(join(exported, name)), { recursive: true });
  writeFileSync(join(exported, name), html);
  return { name, policy };
}
