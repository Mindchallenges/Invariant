// The one way into every command, from any folder:
//
//   node oracle-app/scripts/run.mjs generate | build | test | coverage | lint | without
//
// It waits until no other command runs here, installs the packages where they
// are missing or old, then writes what is generated, so neither can be stale;
// then it runs the command. Words after the command go to its tool.
import { generate } from "./generate.mjs";
import { takeTurn } from "./lib/lock.mjs";
import { ensurePackages } from "./lib/packages.mjs";
import { placesOf, startedAs } from "./lib/places.mjs";
import { runTool } from "./lib/tools.mjs";

/** Each answers with a status. A module that needs a package is loaded only here. */
const COMMANDS = {
  generate: () => 0,
  async build(places, _words, run) {
    (await import("./build.mjs")).build(places, run);
    return 0;
  },
  test: (places, words, run) => run("tests", places, words),
  coverage: (places, words, run) => run("tests", places, ["--coverage", ...words]),
  // The type check first: the engine reads both reports, one after the other.
  lint: (places, words, run) => run("types", places) || run("eslint", places, words),
  async without(places, words, run) {
    const { main: without } = await import("./without.mjs");
    console.log(JSON.stringify(without(words, places, run)));
    return 0;
  },
};

/**
 * @param {string[]} words the command, then its tool's words
 * @param {import("./lib/places.mjs").Places} places
 * @param {import("./lib/tools.mjs").Run} run
 * @param {(app: string) => void} [install]
 */
export async function main([name, ...words], places = placesOf(), run = runTool, install = undefined) {
  if (!Object.hasOwn(COMMANDS, name ?? "")) {
    throw new Error(`name a command: ${Object.keys(COMMANDS).join(", ")}`);
  }
  const leave = takeTurn(places.app);
  try {
    ensurePackages(places.app, install);
    generate(places);
    return await COMMANDS[name](places, words, run);
  } finally {
    leave();
  }
}

if (startedAs(import.meta.url)) process.exitCode = await main(process.argv.slice(2));
