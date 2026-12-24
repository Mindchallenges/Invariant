import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import { policyOf, wrongIn } from "../scripts/lib/pages.mjs";
import { recordOf } from "../scripts/lib/record.mjs";
import { BASE_PATH } from "../src/ui/base-path";
import { aFolder } from "./a-copy";

const hashOf = (text: string) => `'sha256-${createHash("sha256").update(text).digest("base64")}'`;

describe("a page's policy", () => {
  it("allows the page's own origin and its inline scripts, each once", () => {
    const html =
      '<script src="/app/a.js"></script><script>one()</script><script>two("é &amp;")</script>' +
      '<script>one()</script><script type="application/ld+json">{}</script>';
    const scripts = `script-src 'self' ${hashOf("one()")} ${hashOf('two("é &amp;")')}`;
    const parts = policyOf(html).split("; ");
    expect(parts[0]).toBe("default-src 'none'");
    expect(parts[1]).toBe(scripts);
    expect(parts).toContain("style-src 'self'");
    expect(policyOf(html)).not.toMatch(/unsafe|eval|https?:|\*|data:/);
  });
});

describe("what a page may not hold", () => {
  it.each([
    ['<p style="color:red">', "<p> carries a style in its markup"],
    ['<div style="">', "<div> carries a style in its markup"],
    ["<style>p{}</style>", "a <style> element stands in the page"],
    ['<style id="__________cytoscape_stylesheet"></style>', "a <style> element stands in the page"],
    ['<button onclick="go()">', "<button> carries the handler onclick"],
    ['<img src="https://example.org/a.png">', "<img> leads to another origin: https://example.org/a.png"],
    ['<script src="//example.org/a.js"></script>', "<script> leads to another origin: //example.org/a.js"],
    ['<a href="javascript:go()">', "<a> leads to another origin: javascript:go()"],
    ['<base href="/other/">', "a <base> element moves every address"],
  ])("%s", (html, says) => {
    expect(wrongIn(html)).toEqual([says]);
  });
  it("is nothing in a page of plain markup", () => {
    expect(wrongIn('<a href="/app/">a</a><img src="/a.png"><div hidden></div>')).toEqual([]);
  });
});

describe("the build's record", () => {
  const made = { digest: "d", plugins: ["oracle-queues"] };
  it("has every page with its policy and every file with its type", () => {
    const folder = aFolder({
      "index.html": "<p>front",
      "index.txt": "",
      "404.html": "<p>none",
      "documents/index.html": "<p>documents",
      "_next/static/chunks/0a.js": "",
      "_next/static/oracle/_buildManifest.js": "",
      "build.json": "{}",
    });
    const record = recordOf(folder, made);
    expect(record).toMatchObject({ format: 1, digest: "d", base: BASE_PATH, plugins: ["oracle-queues"] });
    expect(Object.entries(record.pages).map(([path, page]) => [path, page.file])).toEqual([
      ["404", "404.html"],
      ["documents", "documents/index.html"],
      ["", "index.html"],
    ]);
    expect(record.files).toEqual({
      "404.html": { type: "text/html; charset=utf-8", keep: false },
      "_next/static/chunks/0a.js": { type: "text/javascript; charset=utf-8", keep: true },
      "_next/static/oracle/_buildManifest.js": { type: "text/javascript; charset=utf-8", keep: false },
      "documents/index.html": { type: "text/html; charset=utf-8", keep: false },
      "index.html": { type: "text/html; charset=utf-8", keep: false },
      "index.txt": { type: "text/plain; charset=utf-8", keep: false },
    });
  });
  it("is not written for a page a browser would refuse, nor for a file of no known type", () => {
    expect(() => recordOf(aFolder({ "a/index.html": '<p style="x">' }), made)).toThrow(
      "a/index.html: <p> carries a style",
    );
    expect(() => recordOf(aFolder({ "a.exe": "" }), made)).toThrow("no content type");
  });
});
