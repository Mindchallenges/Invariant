// ESLint's side of the layer rules: it finds the imports and the browser's
// names in a file, and `layers.mjs` says what is wrong with them.
import { dirname, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { isBelowAdapters, objectionTo } from "./layers.mjs";

const BROWSER = [
  "fetch",
  "navigator",
  "window",
  "document",
  "location",
  "localStorage",
  "sessionStorage",
  "indexedDB",
  "XMLHttpRequest",
  "WebSocket",
  "EventSource",
];
const GLOBAL_OBJECTS = new Set(["globalThis", "self"]);

const APP = resolve(dirname(fileURLToPath(import.meta.url)), "../..");

/** The file's path under src/, or null for one that is not part of the app. */
function inSource(context) {
  const path = relative(APP, context.filename).split(sep).join("/");
  return path.startsWith("src/") ? path.slice("src/".length) : null;
}

/** A test, or what a plug-in's tests share. */
const isTest = (path) => /\.test\.tsx?$|^plugins\/[^/]+\/tests\//.test(path);

const layers = {
  meta: { type: "problem", schema: [], messages: { layer: "{{why}}." } },
  create(context) {
    const from = inSource(context);
    if (from === null) return {};
    const check = (source) => {
      if (typeof source?.value !== "string") return;
      // A test brings its tools and the shared fixtures; the layers hold it otherwise.
      const outside = !source.value.startsWith(".") || /(^|\/)tests\//.test(source.value);
      if (isTest(from) && outside) return;
      const why = objectionTo(from, source.value);
      if (why !== null) context.report({ node: source, messageId: "layer", data: { why } });
    };
    return {
      ImportDeclaration: ({ source }) => check(source),
      ExportNamedDeclaration: ({ source }) => check(source),
      ExportAllDeclaration: ({ source }) => check(source),
      ImportExpression: ({ source }) => check(source),
      TSImportType: ({ argument, source }) => check(source ?? argument?.literal ?? argument),
    };
  },
};

const browser = {
  meta: {
    type: "problem",
    schema: [],
    messages: { browser: "nothing below adapters/ touches the browser: name a port for {{name}}." },
  },
  create(context) {
    const from = inSource(context);
    if (from === null || !isBelowAdapters(from) || isTest(from)) return {};
    const report = (node, name) => context.report({ node, messageId: "browser", data: { name } });
    return {
      "Program:exit"(program) {
        const scope = context.sourceCode.getScope(program);
        const unresolved = [scope, ...scope.childScopes].flatMap((one) => one.through);
        for (const { identifier } of new Set(unresolved)) {
          if (BROWSER.includes(identifier.name)) report(identifier, identifier.name);
        }
      },
      MemberExpression({ object, property, computed }) {
        const name = computed ? property.value : property.name;
        if (GLOBAL_OBJECTS.has(object.name) && BROWSER.includes(name)) report(property, name);
      },
    };
  },
};

export default { rules: { layers, browser } };
