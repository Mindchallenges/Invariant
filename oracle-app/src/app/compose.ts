import { browserHere, browserPlace, createAddress } from "../adapters/address";
import { createApi } from "../adapters/api";
import { browserPage, onReturn } from "../adapters/browser-page";
import { browserClock } from "../adapters/clock";
import { createKept } from "../adapters/kept";
import { browserPasskey } from "../adapters/passkey";
import { onCalled } from "../adapters/worker";
import { DRAWING } from "../entities/drawing";
import { getMeta, type Meta } from "../entities/contract/meta";
import { pathOf } from "../entities/screens";
import { createActions } from "../use-cases/action";
import { type Ageing, createAgeing } from "../use-cases/ageing";
import { createBusy } from "../use-cases/busy";
import { type Calls, createCalls } from "../use-cases/calls";
import { createTelling } from "../use-cases/deeds";
import { createMemory } from "../use-cases/memory";
import { createPlaces } from "../use-cases/places";
import { createPoll } from "../use-cases/poll";
import type { Cancel, Navigation } from "../use-cases/ports";
import { createRenewal } from "../use-cases/renew";
import { createHearing } from "../use-cases/shut";
import type { Host, Installed } from "../ui/host";

/** The app put together: what the screens are lent, and what the host reads itself. */
export interface App {
  readonly host: Host;
  /** What the Mac says of itself, as old as the open page. */
  readonly meta: Ageing<Meta>;
  /** What a tapped notice asks for. */
  readonly calls: Calls;
  /** The router stands somewhere else now: at this screen's path, with this query. */
  moved(path: string, query: string): void;
  /** Starts reading, until what it gives back is called. */
  run(): Cancel;
}

/** The composition root's one step: every port gets its adapter here. */
export function compose(build: string, navigation: Navigation, installed: Installed): App {
  const busy = createBusy();
  const renewal = createRenewal(build, browserPage, busy);
  const address = createAddress();
  const mac = createApi({
    fetch: (...asked) => globalThis.fetch(...asked),
    onSeen: (seen) => renewal.saw(seen.build),
    onMoved: () => renewal.moved(),
  });
  const [reader, sender, files] = [createMemory(mac.reader, browserClock), createTelling(mac.sender), createHearing(mac.files)];
  const own = createPoll(() => reader.read(getMeta), browserClock);
  const meta = createAgeing(own);
  const actions = createActions({
    reader,
    sender,
    clock: browserClock,
    busy,
    kept: createKept("oracle.action"),
  });
  const calls = createCalls({
    busy,
    page: browserPage,
    screens: installed.screens,
    at() {
      const { path, query } = browserPlace();
      return { screen: pathOf(path), query };
    },
    go: navigation.go,
  });
  return {
    host: {
      reader,
      files,
      sender,
      clock: browserClock,
      navigation,
      busy,
      address,
      here: browserHere,
      passkey: browserPasskey,
      actions,
      drawings: createPlaces(DRAWING.alive),
      installed,
      onReturn,
    },
    meta,
    calls,
    moved(path, query) {
      address.became(path, query);
      // Whatever way led here: what asked for this screen asks no more.
      calls.moved();
    },
    run() {
      own.start();
      actions.resume();
      const leaves = [onReturn(() => void own.wake()), onCalled(calls.came)];
      return () => {
        for (const leave of leaves) leave();
        own.stop();
      };
    },
  };
}
