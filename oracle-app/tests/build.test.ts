import { spawn } from "node:child_process";
import { chmodSync, existsSync, readFileSync, rmSync, utimesSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { build } from "../scripts/build.mjs";
import { shippedFrame } from "../scripts/frame.mjs";
import { generate, generateTypes } from "../scripts/generate.mjs";
import { takeTurn } from "../scripts/lib/lock.mjs";
import { ensurePackages } from "../scripts/lib/packages.mjs";
import { type Places, placesOf, repositoryOf } from "../scripts/lib/places.mjs";
import { runTool } from "../scripts/lib/tools.mjs";
import { REGISTRY, folderOf, idsOf, installedIn, main as writeRegistry, registryOf } from "../scripts/registry.mjs";
import { main as run } from "../scripts/run.mjs";
import { copyWithout, main as without } from "../scripts/without.mjs";
import { aCopy, aFolder, writeTo } from "./a-copy";

// Each copies the whole app, and a Mac under load takes its time.
vi.setConfig({ testTimeout: 60_000 });

/** Two features nobody ships, so these tests hold with any plug-in taken out. */
function aCopyWithFeatures(): Places {
  const copy = aCopy();
  rmSync(join(copy.app, "src/plugins"), { recursive: true });
  writeTo(copy.app, { "src/plugins/lines/index.ts": "", "src/plugins/books/index.ts": "" });
  writeRegistry(["oracle-lines", "oracle-books"], copy);
  return copy;
}

const read = (...path: string[]) => readFileSync(join(...path), "utf8");

/** In place of the tools: an export with a page, and every check passes. */
const tools = (page = "<p>front") =>
  vi.fn((name: string, { app }: Places) => {
    const export_ = { "index.html": page, "404.html": "<p>none", "404/index.html": "", "_not-found/index.html": "" };
    if (name === "export") writeTo(join(app, "out"), export_);
    return 0;
  });

describe("the registry", () => {
  const ids = ["oracle-queues", "oracle-big-books"];
  it("gives its ids back in the order of their tabs", () => {
    expect(idsOf(registryOf(ids))).toEqual(ids);
    expect(registryOf(ids)).toContain('import bigBooks from "./big-books";');
    expect(idsOf(registryOf([]))).toEqual([]);
  });
  it("is kept as it is written", () => {
    const kept = read(placesOf().app, REGISTRY);
    expect(registryOf(idsOf(kept))).toBe(kept);
  });
  it("takes no id that is a command's", () => {
    expect(folderOf("oracle-queues")).toBe("queues");
    expect(() => registryOf(["queue"])).toThrow('"queue" is no plug-in');
  });
});

describe("what is generated", () => {
  it("is the types, the look and the build's name", () => {
    const copy = aCopy();
    const digest = generate(copy);
    expect(read(copy.app, "src/ui/generated/build.ts")).toContain(digest);
    expect(read(copy.app, "src/entities/contract/meta.ts")).toContain("export const getMeta");
    expect(existsSync(join(copy.app, "src/ui/generated/overpass-latin.woff2"))).toBe(true);
    const written = () =>
      ["src/ui/generated/tokens.css", "src/ui/generated/look.ts", "src/entities/contract/meta.ts"].map((path) =>
        read(copy.app, path),
      );
    const first = written();
    for (const text of first) expect(text).toMatch(/ \* \S+ [0-9a-f]{64}\n/);
    expect(generate(copy)).toBe(digest);
    expect(written()).toEqual(first);
  });
  it("puts a plug-in's types beside it, and none for one that is not there", () => {
    const copy = aCopy();
    const owned = (owner: string) => JSON.stringify({ $defs: { Line: { type: "string" } }, "x-owner": owner });
    writeTo(copy.app, {
      "src/plugins/lines/index.ts": "",
      "contract/lines.schema.json": owned("oracle-lines"),
      "contract/books.schema.json": owned("oracle-books"),
    });
    generateTypes(copy);
    expect(read(copy.app, "src/plugins/lines/entities/contract.ts")).toContain("export type Line = string;");
    expect(existsSync(join(copy.app, "src/plugins/books"))).toBe(false);
    rmSync(join(copy.app, "contract/lines.schema.json"));
    generateTypes(copy);
    expect(existsSync(join(copy.app, "src/plugins/lines/entities/contract.ts"))).toBe(false);
  });
  it("is an error without a contract", () => {
    expect(() => generateTypes({ app: aFolder({ "contract/README": "", "src/plugins/registry.ts": "" }) } as Places)).toThrow("contract is empty");
  });
});

describe("the build", () => {
  it("checks, exports, and replaces what was built before", () => {
    const copy = aCopy();
    writeTo(copy.target, { "old.js": "" });
    writeTo(copy.app, { "out/old.html": "", ".next/old": "" });
    const run = tools();
    build(copy, run);
    expect(run.mock.calls.map(([name]) => name)).toEqual(["types", "export"]);
    const record = JSON.parse(read(copy.target, "build.json"));
    const { name, policy } = shippedFrame(copy);
    expect(Object.keys(record.pages).sort()).toEqual(["", "404", name.replace(".html", "")]);
    expect(record.pages[name.replace(".html", "")]).toEqual({ file: name, policy, framed: true });
    expect(Object.keys(record.files).sort()).toEqual(["404.html", name, "index.html"]);
    expect(record.files[name].keep).toBe(true);
    expect(read(copy.app, "src/ui/generated/frame.ts")).toContain(JSON.stringify(name));
    expect(record.plugins).toEqual(installedIn(copy));
    expect(existsSync(join(copy.target, "old.js"))).toBe(false);
  });
  it("leaves the built files alone when anything is wrong", () => {
    const copy = aCopy();
    writeTo(copy.target, { "old.js": "" });
    expect(() => build(copy, () => 2)).toThrow("types ended with 2");
    expect(() => build(copy, () => 0)).toThrow("the export wrote nothing");
    expect(() => build(copy, tools('<p style="x">'))).toThrow("carries a style");
    const meddling = tools();
    expect(() =>
      build(copy, (name: string, places: Places) => {
        writeTo(places.app, { "tsconfig.json": "{}" });
        return meddling(name, places);
      }),
    ).toThrow("changed its own source");
    expect(existsSync(join(copy.target, "old.js"))).toBe(true);
  });
});

describe("the app without a plug-in", () => {
  it("is a copy in which nothing of it is left, and the app is untouched", () => {
    const copy = aCopyWithFeatures();
    const kept = read(copy.app, REGISTRY);
    writeTo(copy.app, { "tests/a.ts": "", "src/a.test.ts": "", "node_modules/a.js": "" });
    const less = copyWithout(["oracle-lines"], copy);
    expect(installedIn(less)).toEqual(["oracle-books"]);
    expect(existsSync(join(less.app, "src/plugins/lines"))).toBe(false);
    expect(existsSync(join(less.app, "src/a.test.ts")) && existsSync(join(less.app, "tests/a.ts"))).toBe(true);
    expect(existsSync(join(less.app, "node_modules"))).toBe(false);
    expect(read(copy.app, REGISTRY)).toBe(kept);
  });
  it("is built and, when asked, tested, without one or without any", () => {
    const copy = aCopyWithFeatures();
    const run = tools();
    expect(without(["--all", "--tests"], copy, run)).toMatchObject({ plugins: [] });
    expect(run.mock.calls.map(([name]) => name)).toEqual(["types", "tests", "export"]);
    expect(without(["oracle-books"], copy, tools()).plugins).toEqual(["oracle-lines"]);
    expect(existsSync(copy.target)).toBe(false);
  });
  it("must be told which, and by a name there is", () => {
    const copy = aCopyWithFeatures();
    expect(() => without([], copy)).toThrow("name a plug-in");
    expect(() => without(["oracle-notes"], copy)).toThrow("no plug-in of the app: oracle-notes");
  });
});

describe("the packages", () => {
  const install = vi.fn();
  const at = (app: string, path: string, time: number) => utimesSync(join(app, path), time, time);
  it("are installed where they are missing or older than the lock file, and only there", () => {
    const app = aFolder({ "package-lock.json": "{}" });
    ensurePackages(app, install);
    expect(install).toHaveBeenCalledTimes(1);
    writeTo(app, { "node_modules/.package-lock.json": "{}" });
    at(app, "package-lock.json", 1000);
    ensurePackages(app, install);
    expect(install).toHaveBeenCalledTimes(1);
    at(app, "node_modules/.package-lock.json", 900);
    ensurePackages(app, install);
    expect(install).toHaveBeenCalledTimes(2);
  });
  it("come from npm with no script of theirs run, and a failure says so", () => {
    const bin = aFolder({ npm: '#!/bin/sh\necho "$@" > asked\nexit $NPM_STATUS\n' });
    chmodSync(join(bin, "npm"), 0o755);
    vi.stubEnv("PATH", `${bin}:/bin:/usr/bin`);
    vi.stubEnv("NPM_STATUS", "0");
    const app = aFolder({ "package-lock.json": "{}" });
    ensurePackages(app);
    expect(read(app, "asked")).toBe("ci --ignore-scripts --no-audit --no-fund\n");
    vi.stubEnv("NPM_STATUS", "3");
    expect(() => ensurePackages(app)).toThrow("npm ended with 3");
    vi.unstubAllEnvs();
  });
});

describe("a turn", () => {
  it("is one command's at a time, and the next one says that it waits", () => {
    const app = aFolder();
    const say = vi.fn();
    const leave = takeTurn(app, say);
    expect(say).not.toHaveBeenCalled();
    expect(() => takeTurn(app, say, 50)).toThrow("the other command did not end");
    expect(say).toHaveBeenCalledExactlyOnceWith("another command of the app runs here; waiting until it is done");
    leave();
    takeTurn(app, say)();
    expect(say).toHaveBeenCalledTimes(1);
  });
  it("ends with its holder, however that ends", async () => {
    const app = aFolder();
    const lock = join(placesOf().app, "scripts/lib/lock.mjs");
    const code = `const { takeTurn } = await import(${JSON.stringify(lock)});
      takeTurn(${JSON.stringify(app)}); console.log("mine"); setInterval(() => {}, 1000);`;
    const holder = spawn(process.execPath, ["--input-type=module", "-e", code]);
    await new Promise((there) => holder.stdout.once("data", there));
    expect(() => takeTurn(app, () => undefined, 50)).toThrow("did not end");
    const ended = new Promise((done) => holder.once("exit", done));
    holder.kill("SIGKILL");
    await ended;
    const say = vi.fn();
    takeTurn(app, say)();
    expect(say).not.toHaveBeenCalled();
  });
});

describe("a command", () => {
  const start = async (words: string[], statuses: Record<string, number> = {}) => {
    const copy = aCopy();
    const run_ = vi.fn((name: string, _places: Places, _more?: string[]) => statuses[name] ?? 0);
    const status = await run(words, copy, run_, () => undefined);
    return { copy, status, calls: run_.mock.calls.map(([name, , more]) => [name, more]) };
  };
  it("generates first, then hands its words to the tool", async () => {
    const { copy, status, calls } = await start(["test", "oracle-app/src/a.test.ts"]);
    expect(existsSync(join(copy.app, "src/ui/generated/tokens.css"))).toBe(true);
    expect([status, calls]).toEqual([0, [["tests", ["oracle-app/src/a.test.ts"]]]]);
    expect((await start(["coverage", "x"])).calls).toEqual([["tests", ["--coverage", "x"]]]);
    expect((await start(["generate"])).calls).toEqual([]);
  });
  it("ends as its tool ended, the type check before ESLint", async () => {
    expect(await start(["lint"])).toMatchObject({ status: 0, calls: [["types", undefined], ["eslint", []]] });
    expect(await start(["lint"], { types: 2 })).toMatchObject({ status: 2, calls: [["types", undefined]] });
    expect((await start(["lint"], { eslint: 1 })).status).toBe(1);
  });
  it("builds, whole or without a plug-in", async () => {
    const copy = aCopyWithFeatures();
    const print = vi.spyOn(console, "log").mockImplementation(() => undefined);
    expect(await run(["build"], copy, tools(), () => undefined)).toBe(0);
    expect(existsSync(join(copy.target, "build.json"))).toBe(true);
    expect(await run(["without", "oracle-lines"], copy, tools(), () => undefined)).toBe(0);
    expect(print).toHaveBeenCalledWith(expect.stringMatching(/^{"pages":\[.*"plugins":\["oracle-books"\]}$/));
    print.mockRestore();
  });
  it("is one of those there are", async () => {
    await expect(run([])).rejects.toThrow("name a command");
  });
});

it("finds the repository around the app, however deep a copy of it stands", () => {
  const repo = aFolder({ "design/oracle/tokens.json": "{}" });
  expect(repositoryOf(join(repo, "oracle-app"))).toBe(repo);
  expect(repositoryOf(join(repo, "oracle-app/out/without/app"))).toBe(repo);
  expect(() => repositoryOf(aFolder())).toThrow("no folder around the app");
});

it("starts a tool from the repository's root and gives its status back", () => {
  const places = placesOf();
  expect(runTool("types", places, ["--version"])).toBe(0);
  expect(runTool("types", places, ["--no-such-word"])).not.toBe(0);
});
