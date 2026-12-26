import { type Alerts, getAlerts, postAlerts, postAlertsOff, postAlertsTest } from "../entities/contract";
import {
  type Answer,
  type Busy,
  type Cancel,
  type Clock,
  type Problem,
  type Reader,
  type Sender,
  createPoll,
  createWatched,
} from "../../../sdk/use-cases";
import type { AlertsHere, BrowserAlerts, NoAlerts } from "./ports";

/** Why something did not go: the Mac's reason, or the browser's. */
export type AlertFault = Problem | { readonly kind: "not-allowed" } | { readonly kind: "failed" };

export interface AlertingState {
  /** As the Mac last said it; null before that. */
  readonly alerts: Alerts | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  /** As this browser last said it; null before that. */
  readonly here: AlertsHere | null;
  readonly doing: "on" | "off" | "test" | null;
  readonly fault: AlertFault | null;
  /** A test went out, and nothing was done since. */
  readonly sent: boolean;
}

/** How they stand for the reader. `let-go`: the Mac sends them, and this browser has none any more. */
export type StandingHere =
  | { readonly step: "unread" | "on" | "off" | "let-go" }
  | { readonly step: "cannot"; readonly says: string }
  | { readonly step: "cannot"; readonly why: NoAlerts };

/** What the Mac knows and what the browser knows, as one. */
export function standingHere({ alerts, here }: Pick<AlertingState, "alerts" | "here">): StandingHere {
  if (alerts === null || here === null) return { step: "unread" };
  if (alerts.on && here.endpoint !== null) return { step: "on" };
  if (!alerts.can && alerts.why_not !== null) return { step: "cannot", says: alerts.why_not };
  if (here.why !== null) return { step: "cannot", why: here.why };
  return { step: alerts.on ? "let-go" : "off" };
}

/** The alerts of the device in hand, turned on and off, and tried. */
export interface Alerting {
  state(): AlertingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** Call it from the tap itself: the browser asks its own question there and nowhere else. */
  turnOn(): Promise<void>;
  turnOff(): Promise<void>;
  test(): Promise<void>;
}

export interface AlertingParts {
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly busy: Busy;
  readonly browser: BrowserAlerts;
  /** They are on where they were off, or the other way round: what else shows it should look again. */
  readonly onChanged: () => void;
}

export function createAlerting({ reader, sender, clock, busy, browser, onChanged }: AlertingParts): Alerting {
  const state = createWatched<AlertingState>({
    alerts: null,
    problem: null,
    here: null,
    doing: null,
    fault: null,
    sent: false,
  });
  const set = (more: Partial<AlertingState>) => state.set({ ...state.get(), ...more });

  function know(alerts: Alerts): void {
    const before = state.get().alerts;
    set({ alerts });
    if (before !== null && before.on !== alerts.on) onChanged();
  }

  /** Counts what the Mac was asked to do: a look from before it would show how they stood then. */
  let asked = 0;
  const poll = createPoll(async () => {
    for (;;) {
      const before = asked;
      const answer = await reader.read(getAlerts);
      if (before !== asked) continue;
      if (answer.ok) know(answer.data);
      return answer;
    }
  }, clock);
  poll.watch(() => set({ problem: poll.state().problem }));

  const lookHere = async () => set({ here: await browser.look() });

  /** One thing at a time, and the page is not loaded again meanwhile. */
  async function one(doing: AlertingState["doing"], what: () => Promise<AlertFault | null>): Promise<void> {
    if (state.get().doing !== null) return;
    const letGo = busy.hold();
    set({ doing, fault: null, sent: false });
    const fault = await what();
    await lookHere();
    letGo();
    set({ doing: null, fault, sent: doing === "test" && fault === null });
  }

  /** How they stand after it. Where it did not go they may stand otherwise all the same, so the Mac is looked at. */
  async function take(answer: Answer<Alerts>): Promise<Problem | null> {
    asked += 1;
    if (answer.ok) {
      know(answer.data);
      return null;
    }
    await poll.wake();
    return answer.problem;
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      poll.start();
      void lookHere();
    },
    stop: poll.stop,
    async wake() {
      await Promise.all([poll.wake(), lookHere()]);
    },
    turnOn: () =>
      one("on", async () => {
        const key = state.get().alerts?.key ?? null;
        if (key === null) return null;
        const given = await browser.turnOn(key);
        if (given === "refused") return { kind: "not-allowed" };
        if (given === "failed") return { kind: "failed" };
        return take(await sender.send(postAlerts, given));
      }),
    turnOff: () =>
      one("off", async () => {
        // The Mac first: what is still on in the browser alone brings nothing.
        const fault = await take(await sender.send(postAlertsOff, { endpoint: state.get().here?.endpoint ?? null }));
        if (fault !== null) return fault;
        await browser.turnOff();
        return null;
      }),
    test: () => one("test", async () => take(await sender.send(postAlertsTest, null))),
  };
}
