import { join } from "node:path";
import { ESLint, type Linter } from "eslint";
import { describe, expect, it } from "vitest";
import config from "../eslint.config.mjs";
import { placesOf } from "../scripts/lib/places.mjs";

const { app } = placesOf();
// The app's own settings, handed over rather than found, so that what they load is measured.
const eslint = new ESLint({ cwd: app, overrideConfigFile: true, overrideConfig: config as Linter.Config[] });

async function says(path: string, code: string): Promise<string[]> {
  const [result] = await eslint.lintText(code, { filePath: join(app, "src", path) });
  return (result?.messages ?? []).map((one) => `${one.ruleId ?? "?"}: ${one.message}`);
}

const layer = (why: string) => [`oracle/layers: ${why}.`];
const INNER = "an inner layer never imports an outer one";
const SDK = "a plug-in imports the host only through src/sdk";

describe("who may import whom", () => {
  it.each([
    ["entities/a.ts", 'import { b } from "../use-cases/b";', `${INNER}: entities imports use-cases`],
    ["use-cases/a.ts", 'import type { B } from "../adapters/b";', `${INNER}: use-cases imports adapters`],
    ["adapters/a.ts", 'export { b } from "../ui/b";', `${INNER}: adapters imports ui`],
    ["adapters/a.ts", 'export * from "../app/b";', `${INNER}: adapters imports ui`],
    ["entities/a.ts", 'const b = import("../ui/b");', `${INNER}: entities imports ui`],
    ["entities/a.ts", 'type B = import("../ui/b").B;', `${INNER}: entities imports ui`],
    ["entities/a.ts", 'import "react";', "entities imports no package: react belongs to ui/ or app/"],
    ["sdk/entities.ts", 'export { b } from "../ui/b";', `${INNER}: entities imports ui`],
    ["plugins/lines/entities/a.ts", 'import { b } from "../ui/b";', `${INNER}: entities imports ui`],
    ["plugins/lines/entities/a.ts", 'import { b } from "../../../sdk";', `${INNER}: entities imports ui`],
    ["plugins/lines/use-cases/a.ts", 'import { b } from "../../../sdk/index";', `${INNER}: use-cases imports ui`],
    ["plugins/lines/use-cases/a.ts", 'import { b } from "../../../sdk/adapters";', `${INNER}: use-cases imports adapters`],
    ["plugins/lines/ui/a.tsx", 'import Link from "next/link";', "a plug-in moves by src/sdk: the router is the host's"],
    ["plugins/lines/index.ts", 'import { b } from "next";', "a plug-in moves by src/sdk: the router is the host's"],
    ["plugins/lines/ui/a.tsx", 'import { b } from "../../../ui/b";', SDK],
    ["plugins/lines/entities/a.ts", 'import { b } from "../../../entities/b";', SDK],
    ["plugins/lines/index.ts", 'import { b } from "../registry";', SDK],
    ["plugins/lines/ui/a.tsx", 'import { b } from "../../books";', "a plug-in never imports another one"],
    ["app/a.tsx", 'import b from "../plugins/lines";', "only plugins/registry.ts imports a plug-in"],
    ["sdk/a.ts", 'import b from "../plugins/lines";', "only plugins/registry.ts imports a plug-in"],
    [
      "plugins/registry.ts",
      'import { b } from "./lines/ui/b";',
      "the registry imports a plug-in's entry, never what is behind it",
    ],
    ["ui/a.tsx", 'import { b } from "../plugins/registry";', "only app/ takes the registry: it puts the app together"],
    ["ui/a.tsx", 'import b from "../../scripts/b.mjs";', "the app's source ends at src/: nothing outside it is imported"],
  ])("%s: %s", async (path, code, why) => {
    expect(await says(path, code)).toEqual(layer(why));
  });

  it.each([
    ["use-cases/a.ts", 'import { b } from "../entities/b";'],
    ["app/a.tsx", 'import { b } from "../plugins/registry"; import "react"; import { c } from "../ui/c";'],
    ["sdk/index.ts", 'export * from "../ui/b"; export * from "./use-cases";'],
    ["plugins/registry.ts", 'import b from "./lines"; import type { P } from "../sdk";'],
    ["plugins/lines/index.ts", 'import { b } from "../../sdk"; import { c } from "./ui/c";'],
    ["plugins/lines/ui/a.tsx", 'import { b } from "../../../sdk"; import c from "cytoscape"; import "./a.css";'],
    ["plugins/lines/adapters/a.ts", 'import { b } from "../../../sdk/use-cases";'],
    ["plugins/lines/adapters/a.ts", 'import { b } from "../../../sdk/adapters";'],
    ["plugins/lines/entities/a.ts", 'import { b } from "../../../sdk/entities";'],
    ["plugins/lines/tests/a.ts", 'import { b } from "../../../../tests/b"; import { c } from "vitest";'],
    ["ui/a.tsx", 'import Link from "next/link";'],
    ["entities/a.test.ts", 'import { it } from "vitest"; import { c } from "../../tests/c";'],
    ["../next.config.ts", 'import { b } from "./src/app/b";'],
  ])("%s may: %s", async (path, code) => {
    expect(await says(path, code)).toEqual([]);
  });

  it("holds a test to its layer all the same", async () => {
    expect(await says("entities/a.test.ts", 'import { b } from "../ui/b";')).toEqual(
      layer(`${INNER}: entities imports ui`),
    );
  });
});

describe("the browser below the adapters", () => {
  const report = (name: string) => [
    `oracle/browser: nothing below adapters/ touches the browser: name a port for ${name}.`,
  ];
  it.each([
    ["entities/a.ts", 'fetch("/api");', "fetch"],
    ["use-cases/a.ts", "export const a = () => navigator.language;", "navigator"],
    ["use-cases/a.ts", 'globalThis.fetch("/api");', "fetch"],
    ["use-cases/a.ts", 'self["localStorage"].clear();', "localStorage"],
    ["plugins/lines/use-cases/a.ts", "window.close();", "window"],
    ["sdk/entities.ts", "export const a = document.title;", "document"],
  ])("%s: %s", async (path, code, name) => {
    expect(await says(path, code)).toEqual(report(name));
  });
  it.each([
    ["adapters/a.ts", 'fetch("/api");'],
    ["plugins/lines/adapters/a.ts", "navigator.vibrate(1);"],
    ["use-cases/a.ts", "export const a = (fetch: () => void) => fetch();"],
    ["use-cases/a.ts", "export const a = (page: { document: string }) => page.document;"],
  ])("%s may: %s", async (path, code) => {
    expect(await says(path, code)).toEqual([]);
  });
});
