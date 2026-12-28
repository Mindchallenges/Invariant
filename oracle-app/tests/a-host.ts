import { vi } from "vitest";
import type { Answer } from "../src/entities/answer";
import { browserHere, createAddress } from "../src/adapters/address";
import { createRecordedApi } from "../src/adapters/recorded-api";
import type { Host, Installed } from "../src/ui/host";
import { createActions } from "../src/use-cases/action";
import { createBusy } from "../src/use-cases/busy";
import { createPlaces } from "../src/use-cases/places";
import type { Here, Kept, Passkey } from "../src/use-cases/ports";
import { createHandClock } from "./hand-clock";

/** Something kept, without a browser. */
export function createHandKept(first: string | null = null): Kept {
  let text = first;
  return { read: () => text, write: (next) => ((text = next), true) };
}

/** The browser's history, and after each step of it the address it leads to, as the router tells it. */
function hereWith(moved: () => void): Here {
  const then = (step: () => void) => (step(), moved());
  return {
    push: (query) => then(() => browserHere.push(query)),
    replace: (query) => then(() => browserHere.replace(query)),
    back: browserHere.back,
  };
}

const ALONE: Installed = { screens: [], documentBlocks: [], projectSheets: [] };

/** The path of the one screen a test draws, on both sides: it stands alone, so none needs a name. */
export const ALONE_AT = "";

/** An address that is told its query alone. */
function addressAlone() {
  const address = createAddress();
  return { ...address, became: (query: string) => address.became(ALONE_AT, query) };
}

/** A host with nothing real behind it: recorded answers, and a clock moved by hand. */
export function aHost(recorded: Readonly<Record<string, Answer<unknown>>> = {}, running: string | null = null) {
  const { reader, files, sender, sent } = createRecordedApi(recorded);
  const [clock, busy, address] = [createHandClock(), createBusy(), addressAlone()];
  const kept = createHandKept(running);
  const backs = new Set<() => void>();
  return {
    reader,
    files,
    sender,
    sent,
    kept,
    clock,
    busy,
    address,
    here: hereWith(() => address.became(location.search.slice(1))),
    navigation: { go: vi.fn(), instead: vi.fn() },
    passkey: { can: (): boolean => false, assert: vi.fn<Passkey["assert"]>(), create: vi.fn<Passkey["create"]>() },
    actions: createActions({ reader, sender, clock, busy, kept }),
    drawings: createPlaces(3),
    installed: ALONE,
    onReturn: (back) => (backs.add(back), () => void backs.delete(back)),
    /** Somebody looks at the page again. */
    returned: () => backs.forEach((back) => back()),
  } satisfies Host & { sent: unknown; kept: Kept; returned: () => void };
}
