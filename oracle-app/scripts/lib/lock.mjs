// One command of the app at a time. Two builders in one checkout would write
// the generated files, `.next` and `out` under each other's hands.
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";

/** In a folder git and the digest both leave alone, and no command clears. */
export const lockOf = (app) => join(app, "coverage/running.lock");

/** Longer than any command takes; after it something is wrong. */
const PATIENCE = 30 * 60_000;

/**
 * Waits until nobody else runs a command of this app, and says so once.
 *
 * SQLite's own lock is the system's: it is let go when its holder ends, however
 * that ends, so nothing is ever left behind to be cleared by hand. Node has no
 * file lock of its own.
 *
 * @param {string} app
 * @param {(text: string) => void} say
 * @returns {() => void} lets the next one in
 */
export function takeTurn(app, say = console.error, patience = PATIENCE) {
  const file = lockOf(app);
  mkdirSync(dirname(file), { recursive: true });
  const lock = new DatabaseSync(file);
  const take = (wait) => {
    lock.exec(`PRAGMA busy_timeout = ${wait}`);
    lock.exec("BEGIN EXCLUSIVE");
  };
  try {
    take(0);
  } catch {
    say("another command of the app runs here; waiting until it is done");
    try {
      take(patience);
    } catch {
      lock.close();
      throw new Error("the other command did not end; look what it does");
    }
  }
  return () => lock.close();
}
