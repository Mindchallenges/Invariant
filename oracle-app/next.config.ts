import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import type { NextConfig } from "next";
import { BASE_PATH } from "./src/ui/base-path";

// The folder that holds node_modules. A copy of the app built without a
// plug-in stands deeper than the app does and borrows its packages.
const packages = dirname(createRequire(import.meta.url).resolve("next/package.json"));

const config: NextConfig = {
  output: "export",
  basePath: BASE_PATH,
  trailingSlash: true,
  // Fixed, so the same source gives the same bytes (ADR-045 D1).
  generateBuildId: () => "oracle",
  images: { unoptimized: true },
  poweredByHeader: false,
  reactStrictMode: true,
  turbopack: { root: resolve(packages, "..", "..") },
  // The build runs the type check itself, before the export. TypeScript 7 has
  // no compiler interface in JavaScript, so Next.js is told to use its command.
  typescript: { ignoreBuildErrors: true },
  // A page fetched ahead is kept for as long as the app is loaded: it is a file with nothing of the
  // Mac's in it, and another build loads the app again (DEC_ADR_050_I4).
  experimental: { useTypeScriptCli: true, staleTimes: { static: Infinity } },
};

export default config;
