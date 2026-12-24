import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { digestOf, inputsOf, isNoSource, main } from "../scripts/digest.mjs";
import { filesUnder, steadyJson } from "../scripts/lib/files.mjs";
import { placesOf } from "../scripts/lib/places.mjs";
import { aFolder, writeTo } from "./a-copy";

const FONTS = "src/invariant/data/scaffold/sphinx/_theme/invariant/static/fonts";
const TOKENS = "design/oracle/tokens.json";

const tree = () => {
  const repo = aFolder({
    "oracle-app/package.json": "{}",
    "oracle-app/src/app/page.tsx": "page",
    "oracle-app/contract/meta.schema.json": "{}",
    "oracle-app/src/plugins/queues/entities/line.ts": "line",
    [TOKENS]: "{}",
    [`${FONTS}/overpass.woff2`]: "font",
    [`${FONTS}/OFL.txt`]: "licence",
  });
  const at = (path: string) => join(repo, path);
  return { app: at("oracle-app"), repo, target: at("built"), tokens: at(TOKENS), fonts: at(FONTS) };
};

describe("the digest", () => {
  it("is the sum of each path and its content, in the order of the paths' bytes", () => {
    const places = tree();
    const names = [
      TOKENS,
      "oracle-app/contract/meta.schema.json",
      "oracle-app/package.json",
      "oracle-app/src/app/page.tsx",
      "oracle-app/src/plugins/queues/entities/line.ts",
      `${FONTS}/OFL.txt`,
      `${FONTS}/overpass.woff2`,
    ];
    expect(inputsOf(places).map(([path]) => path)).toEqual(names);
    const hex = (bytes: Buffer | string) => createHash("sha256").update(bytes).digest("hex");
    const fed = names.map((name) => `${name}\0${hex(readFileSync(join(places.repo, name)))}\n`);
    expect(digestOf(places)).toBe(hex(fed.join("")));
    // The Python test has the same tree and the same figure (tests/test_oracle_app_fresh.py).
    expect(digestOf(places)).toBe("4e4da017ed3abaa18cc171443c35024d1f9088e99af835c4c6e8dfc09125b24a");
  });
  it("leaves out what is made and what only tests, and nothing else", () => {
    const places = tree();
    const before = digestOf(places);
    const left = [
      "node_modules/a.js",
      ".next/a.js",
      "out/a.js",
      "coverage/a.json",
      "tests/a.ts",
      "src/entities/contract/meta.ts",
      "src/plugins/queues/entities/contract.ts",
      "src/ui/generated/a.css",
      "src/ui/card.test.tsx",
      "src/a.test.ts",
      "next-env.d.ts",
      "tsconfig.tsbuildinfo",
      "src/.DS_Store",
    ];
    writeTo(places.app, Object.fromEntries(left.map((path) => [path, "changed"])));
    writeTo(places.fonts, { ".DS_Store": "changed" });
    expect(digestOf(places)).toBe(before);
    for (const path of ["src/out/a.ts", "src/tests/a.ts", "src/plugins/queues/ui/contract.ts", ".npmrc"]) {
      expect(isNoSource(path)).toBe(false);
    }
  });
  it("is printed, or what goes into it is", () => {
    const print = vi.fn();
    main(["--print"], print);
    main(["--inputs"], print);
    expect(print.mock.calls[0]).toEqual([digestOf(placesOf())]);
    expect(print.mock.calls.flat()).toContain("oracle-app/package.json");
  });
});

describe("the files", () => {
  it("are in the order of their bytes, not of a language", () => {
    expect(filesUnder(aFolder({ "b/a": "", "ä": "", Z: "", a: "" }))).toEqual(["Z", "a", "b/a", "ä"]);
  });
  it("are written with their keys in order, those that look like numbers too", () => {
    const text = steadyJson({ b: [1, { z: null, a: "x" }], "404": {}, "": [] });
    expect(Object.keys(JSON.parse(text)).sort()).toEqual(["", "404", "b"]);
    expect(text).toBe('{\n "": [],\n "404": {},\n "b": [\n  1,\n  {\n   "a": "x",\n   "z": null\n  }\n ]\n}\n');
  });
});
