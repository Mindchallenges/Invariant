import { defineConfig } from "vitest/config";

export default defineConfig({
  // Next.js leaves the JSX in tsconfig.json to itself; here it is compiled.
  oxc: { jsx: { runtime: "automatic" } },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}", "tests/**/*.test.ts"],
    setupFiles: ["tests/setup.ts"],
    coverage: {
      provider: "v8",
      reporter: ["text", "json-summary"],
      include: ["src/**/*.{ts,tsx}", "scripts/**/*.{mjs,js}"],
      exclude: ["**/*.test.{ts,tsx}", "src/ui/generated/**", "src/entities/contract/**", "src/plugins/*/entities/contract.ts"],
      // The figures of a red run are figures too. The folder is the run's own:
      // what else is in it is not this tool's to clear away.
      reportOnFailure: true,
      clean: false,
    },
  },
});
