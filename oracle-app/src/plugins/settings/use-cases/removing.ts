import { type DevicePlanning, type TrustedDevice, postDevicesPlan } from "../entities/contract";
import {
  type Busy,
  type Cancel,
  type ChangeState,
  type Clock,
  type Passkey,
  type Reader,
  type Sender,
  createChange,
  isDone,
} from "../../../sdk/use-cases";
import { stepsAfter } from "./steps";

/** One device taken out, with no passkey: it makes things safer. */
export interface Removing {
  state(): ChangeState;
  watch(changed: () => void): Cancel;
  /** Asks the Mac what it would do. Nothing is taken out by it. */
  start(): void;
  stop(): void;
  /** The yes, and again after it came to nothing. */
  remove(): Promise<void>;
}

export interface RemovingParts {
  readonly device: Pick<TrustedDevice, "id" | "here">;
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  /** It is out, or could not be taken out: what lists them should look again. */
  readonly onChanged: () => void;
  /** The device in the hand is out: the Mac does not answer it any more. */
  readonly onOut: () => void;
}

export function createRemoving({ device, reader, sender, clock, passkey, busy, onChanged, onOut }: RemovingParts): Removing {
  const change = createChange<DevicePlanning>({
    steps: { plan: (wanted) => sender.send(postDevicesPlan, wanted, { changes: [] }), ...stepsAfter(reader, sender) },
    clock,
    passkey,
    busy,
    before: null,
  });

  let was = change.state();
  let isOut = false;
  change.watch(() => {
    const now = change.state();
    const before = was;
    was = now;
    // The one in the hand is out before its run is over, and the next look says so. That is its end, and no failure.
    if (device.here && !isOut && [now.why, now.unplanned].some((why) => why?.kind === "unpaired")) {
      isOut = true;
      change.stop();
      onOut();
    } else if ((isDone(now.change) && !isDone(before.change)) || (now.why !== null && now.why !== before.why)) onChanged();
  });

  return {
    state: change.state,
    watch: change.watch,
    start() {
      change.start();
      change.plan({ act: "remove", device: device.id });
    },
    stop: change.stop,
    remove: change.apply,
  };
}
