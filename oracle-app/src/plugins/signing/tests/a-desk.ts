import { type Answer, answered, failed } from "../../../sdk/entities";
import type { Passkey, Reader, Sender } from "../../../sdk/use-cases";
import { type aHost, remembering } from "../../../../tests/a-host";
import { settled } from "../../../../tests/hand-clock";
import type { Answered, Change, Making, NewKey, Signers, SigningKey, Signoff, Way, Ways } from "../entities/contract";

/** What the hand clock says when a test begins, in the Mac’s seconds. */
export const NOW = 1000;
const HOUR = 3600;

const PERMANENT = {
  permanent: true,
  says: "Permanent. Each change is asked about once. After this one lands, nobody is asked about it again, and later changes are judged only on what they change themselves.",
  adds: null,
};

const aWay = (id: string, title: string, when: string, more: Partial<Way> = {}): Way => ({
  id,
  title,
  when,
  recommended: false,
  at_mac: false,
  does: "The rule stops asking about this file.",
  follows: { permanent: false, says: "It stays until somebody takes it out. Then the rule asks there again.", adds: null },
  reach: "This one file, in every later change.",
  skips: "Whatever this rule would find in this file.",
  recorded: "In the project’s house rules, with your name and the date.",
  undo: "Take the pass out of the house rules.",
  good: "The rule still holds everywhere else.",
  cost: "A real mistake in this file is not found any more.",
  note: null,
  line: null,
  then: "This declines the request above. The agent then asks you to sign this one.",
  ...more,
});

export const FILE = aWay("file", "Give this file a standing pass", "Right when the rule does not fit what this file is for.");
export const WARN = aWay("warn", "Make the rule only warn", "Right when the rule is too strict for this project, and not only for this change.");

export const WAYS: Ways = {
  open: [
    aWay("fix", "Fix the cause", "The agent fixes it. You sign nothing.", {
      recommended: true,
      does: "The agent changes the work so that the rule holds.",
      follows: null,
    }),
    FILE,
    WARN,
    aWay("retire", "Remove the rule", "Right when the rule itself is wrong for this project."),
    aWay("force", "Pass every checkpoint, this once", "Right when a checkpoint is itself broken and the work cannot wait.", {
      at_mac: true,
      line: "invariant pipeline advance landing --force",
    }),
  ],
  withheld: [{ title: "Give this line a standing pass", why: "This rule is about the whole change, not about one line." }],
};

export const ASK = { request: "0a1b2c3d4e5f", challenge: "Yw", keys: ["aw"], rp_id: "mac.example" };

export const SIGNOFF: Signoff = {
  id: "0a1b2c3d4e5f",
  project: "billing",
  name: "Billing",
  tint: 0,
  state: "open",
  title: "Give “Open/closed” a one-time pass?",
  says: "The agent waits for your yes or no. Nothing is written until you answer, and the request ends in 23 hours if you do not.",
  since: NOW - 720,
  ends: NOW + 23 * HOUR + 60,
  does: "This change may pass this one rule, once. The rule stays as it is, and every other rule still holds.",
  follows: PERMANENT,
  recorded: "It is written down with the task and named under Inspections once the work lands.",
  more: [
    { name: "When it is right", value: "Right when the rule is right and this one change has to go first." },
    { name: "How it is undone", value: "It cannot be undone once the work has landed." },
  ],
  who: "An agent working in Billing asks you to sign this as Ada.",
  reason: "The new export has to land before the month ends.",
  warning: null,
  signs: [
    { name: "Rule", value: "Open/closed" },
    { name: "Pass", value: "one-time, for this one landing" },
    { name: "Project", value: "Billing" },
    { name: "Task", value: "Invoice export" },
    { name: "Signed by", value: "Ada" },
  ],
  lines: ["override solid.open-closed", "for the task Invoice export"],
  signing: { can: true, why_not: null, line: "invariant guidelines override solid.open-closed" },
  ask: ASK,
  others: WAYS,
  said: null,
  technical: [{ name: "Request", value: "0a1b2c3d4e5f" }],
};

export const PLAIN: Signoff = {
  ...SIGNOFF,
  signing: { ...SIGNOFF.signing, can: false, why_not: "This page has no secure connection, so it cannot ask for your passkey." },
  ask: null,
};

const over = (state: Signoff["state"], said: Partial<Answered>): Signoff => ({
  ...SIGNOFF,
  state,
  says: "Nothing is asked of you here any more.",
  ask: null,
  others: null,
  said: { over: "Nothing was written", title: "Declined", says: [], facts: [], note: null, way: null, ...said },
});

export const SIGNED = over("signed", {
  over: "Signed as Ada",
  title: "A one-time pass",
  says: [
    "What you signed is written now, and the agent carries on. You need do nothing more.",
    "Once the work has landed it is named under Inspections.",
  ],
  facts: [
    { name: "Rule", value: "Open/closed" },
    { name: "Task", value: "Invoice export" },
  ],
});
const READS_ON = "The agent reads your note and goes on from there. You need do nothing more.";
export const DECLINED = over("declined", { says: [READS_ON], note: "Not this month." });
export const ASKED_INSTEAD = over("declined", { says: ["The agent will send you a new request."], way: FILE.title });
export const ENDED = over("ended", { over: "Nothing was signed", title: "The request ended", says: ["Nobody answered it in time."] });

export const PHONE: SigningKey = { signer: "k1", name: "Ada", devices: ["Ada’s iPhone"], here: true, added: "2 December", last: null };
export const LAPTOP: SigningKey = { signer: "k2", name: "Ada", devices: [], here: false, added: "9 December", last: NOW - 3 * 24 * HOUR };
export const TABLET: NewKey = {
  pending: "p1",
  name: "Ada",
  device: "Ada’s iPad",
  at: NOW - 180,
  ask: { ...ASK, request: "p1" },
  line: "invariant guidelines signer add p1",
};

export const SIGNERS: Signers = {
  says: "One device waits for your yes. Everything else here stays as it is until you change it.",
  here: { can: true, why_not: null, has: true },
  waiting: [TABLET],
  keys: [PHONE, LAPTOP],
  technical: [{ name: "Kept in", value: "~/.invariant/config.yaml" }],
};
export const QUIET: Signers = { ...SIGNERS, says: "Nothing is asked of you here.", waiting: [] };
export const APPROVED: Signers = { ...QUIET, keys: [PHONE, LAPTOP, { ...LAPTOP, signer: "k3", devices: ["Ada’s iPad"], last: null }] };

export const MAKING: Making = { challenge_id: "c1", challenge: "Yw", rp_id: "mac.example", user_id: "dQ", expires: NOW + 300 };

export const CHANGE: Change = { turn: "t1", state: "working", says: "One moment.", ask: null, holds: null, steps: [] };
export const ASKS: Change = { ...CHANGE, state: "asks", ask: { ...ASK, request: "r9" } };
export const REMOVED: Change = { ...CHANGE, state: "done", says: "It is removed." };

export const UNREACHED: Answer<never> = failed({ kind: "unreached" });
export const refused = (says: string, status = 409): Answer<never> => failed({ kind: "refused", says, status });

const GIVEN = { key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" };
const NEW = { attestation_object: "YQ", client_data_json: "Yg" };

type Said<T> = () => Answer<T> | Promise<Answer<T>>;

/** A Mac moved by hand: each route answers what the test set for it, or not until the test says so. */
export function aMacWith({ clock, busy, kept }: Pick<ReturnType<typeof aHost>, "clock" | "busy" | "kept">) {
  const sent: { readonly to: string; readonly body: unknown }[] = [];
  const looks: string[] = [];
  const mac = {
    "/request": (() => answered(SIGNOFF)) as Said<Signoff>,
    "/sign": (() => UNREACHED) as Said<Signoff>,
    "/decline": (() => UNREACHED) as Said<Signoff>,
    "/signers": (() => answered(SIGNERS)) as Said<Signers>,
    "/signers/begin": (() => answered(MAKING)) as Said<Making>,
    "/signers/add": (() => UNREACHED) as Said<Signers>,
    "/signers/approve": (() => UNREACHED) as Said<Signers>,
    "/signers/refuse": (() => UNREACHED) as Said<Signers>,
    "/signers/remove": (() => answered(CHANGE)) as Said<Change>,
    "/signers/removal": (() => answered(ASKS)) as Said<Change>,
    "/signers/removal/sign": (() => UNREACHED) as Said<Change>,
    "/signers/removal/stop": (() => answered(CHANGE)) as Said<Change>,
  };
  const toOf = (path: string) => path.replace("/api/v1/signing", "") as keyof typeof mac;
  const plain: Reader = {
    async read(route, asked) {
      const query = new URLSearchParams(asked?.query).toString();
      looks.push(`${toOf(route.path)}${query && `?${query}`}`);
      return (await mac[toOf(route.path)]()) as Answer<never>;
    },
  };
  const sender: Sender = {
    async send(route, body) {
      sent.push({ to: toOf(route.path), body });
      return (await mac[toOf(route.path)]()) as Answer<never>;
    },
  };
  const reader = remembering(plain, clock);
  const passkey = {
    can: (): boolean => true,
    assert: async (): ReturnType<Passkey["assert"]> => GIVEN,
    create: async (): ReturnType<Passkey["create"]> => NEW,
  };
  return { mac, clock, busy, kept, sent, looks, reader, sender, passkey };
}

export type AMac = ReturnType<typeof aMacWith>;

export const bodies = (at: AMac, to: string) => at.sent.filter((one) => one.to === to).map((one) => one.body);

/** An answer that comes when the test lets it. */
export function later<T>() {
  let come: (answer: Answer<T>) => void = () => {};
  const answer = new Promise<Answer<T>>((done) => (come = done));
  return { say: () => answer, come };
}

export { answered, failed, settled };
