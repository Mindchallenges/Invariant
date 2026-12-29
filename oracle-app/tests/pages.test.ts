import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import config from "../next.config";
import { policyOf, wrongIn } from "../scripts/lib/pages.mjs";
import { placesOf } from "../scripts/lib/places.mjs";
import { recordOf } from "../scripts/lib/record.mjs";
import { BASE_PATH, TODAY } from "../src/ui/base-path";
import { aFolder } from "./a-copy";

const hashOf = (text: string) => `'sha256-${createHash("sha256").update(text).digest("base64")}'`;

describe("a page's policy", () => {
  it("allows the page's own origin and its inline scripts, each once", () => {
    const html =
      '<script src="/a.js"></script><script>one()</script><script>two("é &amp;")</script>' +
      '<script>one()</script><script type="application/ld+json">{}</script>';
    const scripts = `script-src 'self' ${hashOf("one()")} ${hashOf('two("é &amp;")')}`;
    const parts = policyOf(html).split("; ");
    expect(parts[0]).toBe("default-src 'none'");
    expect(parts[1]).toBe(scripts);
    expect(parts).toContain("style-src 'self'");
    expect(policyOf(html)).not.toMatch(/unsafe|eval|https?:|\*|data:/);
  });
  it("lets the manifest and the worker of the page's own origin in", () => {
    expect(policyOf("<p>").split("; ")).toEqual(expect.arrayContaining(["manifest-src 'self'", "worker-src 'self'"]));
  });
});

/** The pages as they were exported last, without the one a drawing is framed in, which is no screen. */
function shipped() {
  const { target } = placesOf();
  const { pages } = JSON.parse(readFileSync(join(target, "build.json"), "utf8")) as {
    pages: Record<string, { file: string; policy: string; framed?: boolean }>;
  };
  return Object.entries(pages)
    .filter(([, page]) => page.framed !== true)
    .map(([path, { file, policy }]) => ({ path, policy, html: readFileSync(join(target, file), "utf8") }));
}

describe("the pages that are shipped", () => {
  it("are a home-screen app, every one, and their policy lets its manifest in", () => {
    const pages = shipped();
    expect(pages.map(({ path }) => path)).toEqual(expect.arrayContaining(["", "404", "settings"]));
    for (const { path, policy, html } of pages) {
      const { head } = new DOMParser().parseFromString(html, "text/html");
      const all = (selector: string, ...names: string[]) =>
        [...head.querySelectorAll(selector)].map((one) => names.map((name) => one.getAttribute(name)));
      const said = (name: string) => all(`meta[name="${name}"]`, "content");
      expect(all('link[rel="manifest"]', "href", "crossorigin"), path).toEqual([["/manifest.webmanifest", "use-credentials"]]);
      expect(all('link[rel="apple-touch-icon"]', "href", "sizes"), path).toEqual([["/icon-180.png", "180x180"]]);
      expect(said("apple-mobile-web-app-capable"), path).toEqual([["yes"]]);
      expect(said("mobile-web-app-capable"), path).toEqual([["yes"]]);
      expect(said("apple-mobile-web-app-title"), path).toEqual([["Oracle"]]);
      expect(said("apple-mobile-web-app-status-bar-style"), path).toEqual([["default"]]);
      expect(policy, path).toContain("manifest-src 'self'");
      expect(policy, path).toContain("worker-src 'self'");
    }
  });
});

describe("a page that was opened", () => {
  it("is kept by the router for as long as the app is loaded, and not for the five minutes of its own", () => {
    expect(config.experimental?.staleTimes?.static).toBe(Infinity);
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
    expect(wrongIn('<a href="/task/">a</a><img src="/a.png"><div hidden></div>')).toEqual([]);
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
    expect(record).toMatchObject({ format: 2, digest: "d", base: "", plugins: ["oracle-queues"] });
    expect(record.base).toBe(BASE_PATH);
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
  it.each([
    "api/index.html",
    "api/v1/a.txt",
    "app/index.html",
    "app/task/index.html",
    "app.html",
    `${TODAY.slice(1)}/index.html`,
    "pair/index.html",
    "sw.js",
    "manifest.webmanifest",
    "icon-192.png",
  ])("is not written where the web agent has something of its own: %s", (path) => {
    expect(() => recordOf(aFolder({ "index.html": "<p>", [path]: "<p>" }), made)).toThrow(`${path}: the web agent answers there itself`);
  });
  it("is written for what only begins like it", () => {
    const { pages, files } = recordOf(aFolder({ "apple/index.html": "<p>", "older/index.html": "<p>", "icons/icon-1.png": "" }), made);
    expect([Object.keys(pages), Object.keys(files).length]).toEqual([["apple", "older"], 3]);
  });
  it("is not written for a page a browser would refuse, nor for a file of no known type", () => {
    expect(() => recordOf(aFolder({ "a/index.html": '<p style="x">' }), made)).toThrow(
      "a/index.html: <p> carries a style",
    );
    expect(() => recordOf(aFolder({ "a.exe": "" }), made)).toThrow("no content type");
  });
});
