import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { filesUnder } from "../scripts/lib/files.mjs";
import { placesOf } from "../scripts/lib/places.mjs";
import { lookModuleOf, styleSheetOf } from "../scripts/lib/tokens.mjs";

const { app, tokens, fonts } = placesOf();
const design = JSON.parse(readFileSync(tokens, "utf8"));
const sheet: string = styleSheetOf(design, "overpass.woff2");
const [plain = "", dark = "", mac = ""] = sheet.split(/@media[^{]+\{/);

describe("the tokens as a style sheet", () => {
  it("has every colour twice, and the device chooses", () => {
    expect(sheet).toContain("@media (prefers-color-scheme: dark)");
    for (const { name, value } of design.color.tokens) {
      expect(plain).toContain(`--color-${name}: ${value.light};`);
      expect(dark).toContain(`--color-${name}: ${value.dark};`);
    }
  });
  it("gives what stands on a sheet a ground that shows in both", () => {
    expect(plain).toContain("--sheet-inset: var(--color-panel);");
    expect(dark).toContain("--sheet-inset: var(--color-bg);");
  });
  it("has the phone's sizes, and the Mac's only where they differ", () => {
    expect(plain).toContain("--type-title: 27px;");
    expect(plain).toContain("--margin-side: 18px;");
    expect(mac).toContain("--type-title: 36px;");
    expect(mac).toContain("--margin-side: 44px;");
    expect(mac).not.toContain("--radius-card");
  });
  it("has the typeface from beside it, and what belongs to a style", () => {
    expect(plain).toContain('url("./overpass.woff2")');
    expect(plain).toContain("--type-reading-line: 29px;");
    expect(plain).toContain("--type-row-least: 16px;");
    expect(plain).toContain("--type-row-most: 17px;");
    expect(plain).toContain("--type-button-weight: 700;");
  });
  it("puts capitals in the middle of a line, as measured on this very typeface", () => {
    const share = (name: string) => Number(new RegExp(`${name}: ([\\d.]+)%`).exec(plain)?.[1]);
    const [above, below] = [share("ascent-override"), share("descent-override")];
    expect(above - below).toBeCloseTo(70);
    expect(above + below).toBeCloseTo(126.6);
    const font = readFileSync(join(fonts, "overpass-latin.woff2"));
    expect(createHash("sha256").update(font).digest("hex"), "measure the new typeface first").toBe(
      "29217ef8adef5f6c059feb461bdb029348205fc233dc9b6ca8604b0d068ac086",
    );
  });
  it("gives the page's head the ground of both palettes", () => {
    expect(lookModuleOf(design)).toContain('{"light":"#FFFFFF","dark":"#0F2A43"}');
  });
});

describe("every other style sheet", () => {
  const sheets = filesUnder(join(app, "src"), (path) => path === "ui/generated").filter((path) =>
    path.endsWith(".css"),
  );
  it.each(sheets)("%s writes no colour, size or font of its own", (path) => {
    const text = readFileSync(join(app, "src", path), "utf8").replace(/\/\*[^]*?\*\//g, "");
    expect(text).not.toMatch(/#[0-9a-f]{3,8}\b|\b(rgb|hsl|oklch|lab)a?\(/i);
    expect(text).not.toMatch(/\d(px|rem|em|pt|vw|vh|ch)\b/);
    expect(text).not.toMatch(/font-family:(?!\s*(var|inherit))/);
    expect(text).not.toContain("@media");
  });
  it.each(sheets)("%s names only tokens there are", (path) => {
    const all = `${sheet}${readFileSync(join(app, "src/ui/base.css"), "utf8")}`;
    const text = readFileSync(join(app, "src", path), "utf8");
    for (const [, name] of text.matchAll(/var\((--[\w-]+)/g)) expect(all).toContain(`${name}:`);
  });
});

describe("the ring of what has the keyboard", () => {
  const base = readFileSync(join(app, "src/ui/base.css"), "utf8").replace(/\/\*[^]*?\*\//g, "");
  const rules = [...base.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selector = "", body = ""]) => ({ selector: selector.trim(), body: body.trim() }));
  /** Classes, attributes and pseudo-classes. Between two rules without a name of an element, this alone decides. */
  const weightOf = (selector: string) => (selector.match(/\.[\w-]+|\[[^\]]*\]|(?<!:):[\w-]+/g) ?? []).length;
  const placeOf = (selector: string) => rules.findIndex((rule) => rule.selector === selector);

  it("is not drawn around what only a script gives it to, wherever the build puts the rules", () => {
    const [ring, none] = [":focus-visible", '[tabindex="-1"]:focus-visible'];
    expect(rules[placeOf(ring)]?.body).toContain("outline: medium solid");
    expect(rules[placeOf(none)]?.body).toBe("outline: none;");
    // Stronger, and not only later: the build may write this sheet a second time, after a screen's own.
    expect(weightOf(none)).toBeGreaterThan(weightOf(ring));
    expect(placeOf(none)).toBeGreaterThan(placeOf(ring));
  });
});
