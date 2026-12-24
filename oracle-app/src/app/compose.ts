import { browserHere, createAddress } from "../adapters/address";
import { createApi } from "../adapters/api";
import { browserPage, onReturn } from "../adapters/browser-page";
import { browserClock } from "../adapters/clock";
import { createKept } from "../adapters/kept";
import { browserPasskey } from "../adapters/passkey";
import { DRAWING } from "../entities/drawing";
import { getMeta, type Meta } from "../entities/contract/meta";
import { createActions } from "../use-cases/action";
import { createBusy } from "../use-cases/busy";
import { createPlaces } from "../use-cases/places";
import { type Poll, createPoll } from "../use-cases/poll";
import type { Cancel, Navigation } from "../use-cases/ports";
import { createRenewal } from "../use-cases/renew";
import type { Host, Installed } from "../ui/host";

/** The app put together: what the screens are lent, and what the host reads itself. */
export interface App {
  readonly host: Host;
  readonly meta: Poll<Meta>;
  /** The router stands at this query now. */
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
    moved: address.became,
    run() {
      meta.start();
      actions.resume();
      const leave = onReturn(() => void meta.wake());
      return () => {
        leave();
        meta.stop();
      };
    },
  };
}
