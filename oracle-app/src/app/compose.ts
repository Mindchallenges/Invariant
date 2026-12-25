import { browserHere, createAddress, placeUnder } from "../adapters/address";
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
import { createBusy } from "../use-cases/busy";
import { type Calls, createCalls } from "../use-cases/calls";
import { createPlaces } from "../use-cases/places";
import { type Poll, createPoll } from "../use-cases/poll";
import type { Cancel, Navigation } from "../use-cases/ports";
import { createRenewal } from "../use-cases/renew";
import { BASE_PATH } from "../ui/base-path";
import type { Host, Installed } from "../ui/host";

/** The app put together: what the screens are lent, and what the host reads itself. */
export interface App {
  readonly host: Host;
  readonly meta: Poll<Meta>;
  /** What a tapped notice asks for. */
  readonly calls: Calls;
  /** The router stands somewhere else now, at this query. */
  moved(query: string): void;
  /** Starts reading, until what it gives back is called. */
  run(): Cancel;
}

/** The composition root's one step: every port gets its adapter here. */
export function compose(build: string, navigation: Navigation, installed: Installed): App {
  const busy = createBusy();
  const renewal = createRenewal(build, browserPage, busy);
  const address = createAddress();
  const { reader, files, sender } = createApi({
    fetch: (...asked) => globalThis.fetch(...asked),
    onSeen: (seen) => renewal.saw(seen.build),
    onMoved: () => renewal.moved(),
  });
  const meta = createPoll(() => reader.read(getMeta), browserClock);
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
    base: BASE_PATH,
    at() {
      const { path, query } = placeUnder(BASE_PATH);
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
    moved(query) {
      address.became(query);
      // Whatever way led here: what asked for this screen asks no more.
      calls.moved();
    },
    run() {
      meta.start();
      actions.resume();
      const leaves = [onReturn(() => void meta.wake()), onCalled(calls.came)];
      return () => {
        for (const leave of leaves) leave();
        meta.stop();
      };
    },
  };
}
