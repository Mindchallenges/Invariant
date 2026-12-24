import parser from "@babel/eslint-parser";
import oracle from "./scripts/lint/rules.mjs";

// typescript-eslint needs TypeScript's compiler interface, which version 7 does
// not have, so the types are read by Babel. What a rule would need types for,
// the type check says (tsconfig.json: unused names, falling through).
const typescript = (...plugins) => ({
  parser,
  parserOptions: {
    requireConfigFile: false,
    babelOptions: {
      babelrc: false,
      configFile: false,
      parserOpts: { plugins: ["typescript", ...plugins] },
    },
  },
});

export default [
  { ignores: [".next/", "out/", "coverage/", "next-env.d.ts", "src/ui/generated/"] },
  {
    files: ["**/*.{ts,tsx,mjs}"],
    rules: {
      eqeqeq: "error",
      "no-console": "error",
      "no-constant-condition": "error",
      "no-debugger": "error",
      "no-dupe-keys": "error",
      "no-eval": "error",
      "no-implied-eval": "error",
      "no-new-func": "error",
      "no-unreachable": "error",
      "no-var": "error",
      "prefer-const": "error",
    },
  },
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: typescript(),
    plugins: { oracle },
    rules: { "oracle/layers": "error", "oracle/browser": "error" },
  },
  // Only here: in a plain .ts file `<T>(` begins a function and no element.
  { files: ["**/*.tsx"], languageOptions: typescript("jsx") },
  { files: ["scripts/**"], rules: { "no-console": "off" } },
  // It runs in the frame, as a plain script after Mermaid.
  { files: ["scripts/frame/*.js"], languageOptions: { sourceType: "script" } },
];
