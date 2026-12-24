import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import { frameOf, shippedFrame } from "../scripts/frame.mjs";
import { placesOf } from "../scripts/lib/places.mjs";
import { DRAWING_FRAME } from "../src/ui/generated/frame";

const hashOf = (text: string) => `'sha256-${createHash("sha256").update(text).digest("base64")}'`;

describe("the drawings' frame", () => {
  const { html, policy } = frameOf({
    library: 'const end = "</script><!--";',
    inside: "draw();",
    style: "p{}\n",
    font: Buffer.from("font"),
  });
  const rules = new Map(policy.split("; ").map((rule) => [rule.split(" ")[0], rule.split(" ").slice(1)]));

  it("runs its two scripts and nothing else, each by its hash", () => {
    const scripts = [...html.matchAll(/<script>([^]*?)<\/script>/g)].map(([, text]) => text ?? "");
    expect(scripts).toEqual(['const end = "<\\/script><\\!--";', "draw();"]);
    expect(rules.get("script-src")).toEqual(scripts.map(hashOf));
  });
  it("has no network, no origin of ours, and may stand in our own pages alone", () => {
    expect(rules.get("default-src")).toEqual(["'none'"]);
    expect(rules.get("connect-src")).toEqual(["'none'"]);
    expect(rules.get("font-src")).toEqual(["data:"]);
    expect(rules.get("img-src")).toEqual(["data:"]);
    expect(rules.get("sandbox")).toEqual(["allow-scripts"]);
    expect(rules.get("frame-ancestors")).toEqual(["'self'"]);
    expect(html).not.toMatch(/(src|href)="?(?!data:)[^"]/);
  });
  it("is shipped whole in one file, under the name the app asks for", () => {
    const shipped = shippedFrame(placesOf());
    expect(shipped.name).toBe(DRAWING_FRAME);
    expect(shipped.html.match(/<script>/g)).toHaveLength(2);
    expect(shipped.html).toContain("data:font/woff2;base64,");
    expect(shippedFrame(placesOf()).name).toBe(shipped.name);
  });
});
