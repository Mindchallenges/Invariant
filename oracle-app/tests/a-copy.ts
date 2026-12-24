import { cpSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { onTestFinished } from "vitest";
import { isNoSource } from "../scripts/digest.mjs";
import { filesUnder } from "../scripts/lib/files.mjs";
import { type Places, placesOf } from "../scripts/lib/places.mjs";

export function writeTo(folder: string, files: Readonly<Record<string, string>>): void {
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(dirname(join(folder, path)), { recursive: true });
    writeFileSync(join(folder, path), text);
  }
}

/** A folder of its own for one test, gone after it. */
export function aFolder(files: Readonly<Record<string, string>> = {}): string {
  const folder = mkdtempSync(join(tmpdir(), "oracle-app-"));
  onTestFinished(() => rmSync(folder, { recursive: true, force: true }));
  writeTo(folder, files);
  return folder;
}

/** The app's own sources in a folder of their own, to generate and build in. */
export function aCopy(): Places {
  const here = placesOf();
  const folder = aFolder();
  const copy = placesOf(join(folder, "app"), join(folder, "built"));
  for (const path of filesUnder(here.app, isNoSource)) {
    mkdirSync(dirname(join(copy.app, path)), { recursive: true });
    cpSync(join(here.app, path), join(copy.app, path));
  }
  return copy;
}
