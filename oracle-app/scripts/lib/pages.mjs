// What the exported pages may hold, and the policy each is served under
// (ADR-045 D1). The browser would refuse all of this at the reader; here it
// stops the build.
import { createHash } from "node:crypto";
import { JSDOM } from "jsdom";

const ADDRESSES = ["src", "href", "srcset", "action", "poster", "data"];

const scriptsOf = (document) =>
  [...document.querySelectorAll("script")].filter((script) => !script.hasAttribute("src"));

/** A script that is only data is never run, so it needs no hash. */
const runs = (script) => !/json/i.test(script.type);

const elsewhere = (value) => /(^|[\s,])([a-z][\w+.-]*:)?\/\//i.test(value) || /^javascript:/i.test(value);

/** What is wrong with a page, as sentences; none where it may be served. */
export function wrongIn(html) {
  const { document } = new JSDOM(html).window;
  const wrong = [];
  for (const element of document.querySelectorAll("*")) {
    const name = element.localName;
    for (const { name: attribute, value } of element.attributes) {
      if (attribute === "style") wrong.push(`<${name}> carries a style in its markup`);
      if (attribute.startsWith("on")) wrong.push(`<${name}> carries the handler ${attribute}`);
      if (ADDRESSES.includes(attribute) && elsewhere(value)) {
        wrong.push(`<${name}> leads to another origin: ${value}`);
      }
    }
    // An empty one too: the browser checks it and reports the hash of nothing.
    if (name === "style") wrong.push("a <style> element stands in the page");
    if (name === "base") wrong.push("a <base> element moves every address");
  }
  return wrong;
}

/** The whole Content-Security-Policy of one page. */
export function policyOf(html) {
  const { document } = new JSDOM(html).window;
  const hashes = scriptsOf(document)
    .filter(runs)
    .map((script) => createHash("sha256").update(script.textContent).digest("base64"))
    .map((hash) => `'sha256-${hash}'`);
  return [
    "default-src 'none'",
    ["script-src 'self'", ...new Set(hashes)].join(" "),
    "style-src 'self'",
    "font-src 'self'",
    "img-src 'self'",
    "connect-src 'self'",
    "frame-src 'self'",
    "manifest-src 'self'",
    "worker-src 'self'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
  ].join("; ");
}
