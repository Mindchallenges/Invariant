// Who may import whom (ADR-045 D14), as pure functions of two paths. The rules
// in `rules.mjs` only find the imports and ask here.
import { posix } from "node:path";

/** Inner to outer. A file imports its own layer and those before it. */
const LAYERS = ["entities", "use-cases", "adapters", "ui"];
const OUTERMOST = LAYERS.length - 1;

/** A plug-in's doors into the host, and the layer each of them stands in. */
const DOORS = { "sdk/entities": 0, "sdk/use-cases": 1, "sdk/adapters": 2 };

const REGISTRY = "plugins/registry";

const withoutSuffix = (path) => path.replace(/\.(d\.ts|tsx?|mjs|js)$/, "").replace(/\/index$/, "");

/**
 * What a file is: whose, in which layer, and whether it is a plug-in's entry.
 *
 * @param {string} path relative to src/
 */
export function placeOf(path) {
  const at = withoutSuffix(path);
  const parts = at.split("/");
  if (at === REGISTRY) return { owner: "registry", layer: OUTERMOST, entry: false };
  if (parts[0] === "plugins") {
    const layer = LAYERS.indexOf(parts[2]);
    // What stands beside the layers is the entry and its helpers: outermost.
    return { owner: parts[1], layer: layer < 0 ? OUTERMOST : layer, entry: parts.length === 2 };
  }
  if (parts[0] === "sdk") return { owner: "sdk", layer: DOORS[at] ?? OUTERMOST, entry: false };
  const layer = LAYERS.indexOf(parts[0]);
  // app/ composes, so it stands with ui/ and is the one that may take the registry.
  return { owner: "host", layer: layer < 0 ? OUTERMOST : layer, entry: false };
}

const isPlugin = ({ owner }) => !["host", "sdk", "registry"].includes(owner);

/**
 * Why a file may not import another, or null where it may.
 *
 * @param {string} from relative to src/
 * @param {string} specifier as written in the import
 */
export function objectionTo(from, specifier) {
  const here = placeOf(from);
  if (!specifier.startsWith(".")) return objectionToPackage(here, specifier);
  const target = posix.normalize(posix.join(posix.dirname(from), specifier));
  if (target.startsWith("..")) return "the app's source ends at src/: nothing outside it is imported";
  const there = placeOf(target);
  if (isPlugin(here)) {
    if (there.owner !== here.owner && there.owner !== "sdk") {
      return isPlugin(there)
        ? "a plug-in never imports another one"
        : "a plug-in imports the host only through src/sdk";
    }
  } else if (isPlugin(there)) {
    if (here.owner !== "registry") return "only plugins/registry.ts imports a plug-in";
    if (!there.entry) return "the registry imports a plug-in's entry, never what is behind it";
  } else if (there.owner === "registry" && !from.startsWith("app/")) {
    return "only app/ takes the registry: it puts the app together";
  }
  if (there.layer > here.layer) {
    return `an inner layer never imports an outer one: ${LAYERS[here.layer]} imports ${LAYERS[there.layer]}`;
  }
  return null;
}

/** Packages are frameworks: React, Next.js and Cytoscape.js stay in the outermost layer. */
function objectionToPackage(here, name) {
  const { layer } = here;
  if (isPlugin(here) && /^next(\/|$)/.test(name)) return "a plug-in moves by src/sdk: the router is the host's";
  return layer < OUTERMOST ? `${LAYERS[layer]} imports no package: ${name} belongs to ui/ or app/` : null;
}

/** Whether a file stands below the adapters, where the browser is not to be touched. */
export const isBelowAdapters = (path) => placeOf(path).layer < LAYERS.indexOf("adapters");
