import { BUILD } from "../src/ui/generated/build";
import recordedMeta from "./recorded/meta.json";
import recordedScreens from "./recorded/screens.json";

type Asked = Readonly<Record<string, string | null>>;

/** One answer, and what a screen has to ask for it, one way or another; null stands for what it leaves out. */
interface Recorded {
  readonly asked: readonly Asked[];
  readonly data: unknown;
}

/**
 * What a Mac answers every screen, by the path below `/api/v1`. The host's own and no plug-in's: a
 * way between two screens is the host's, and stands whichever plug-in is left out. The contract's
 * schemas hold each answer to its shape (`contract.test.ts`).
 */
export const ANSWERS: Readonly<Record<string, readonly Recorded[]>> = {
  ...recordedScreens,
  // The screen of the tests' own (`a-probe.tsx`), which the contract knows nothing of.
  "/probe": [{ asked: [{}], data: {} }],
};

/** What each screen is told, as what leads there names it. */
export const KEYS = {
  project: { project: "/work/billing/.git" },
  suggestions: { project: "/work/billing/.git" },
  task: { key: "/work/billing/.git|stop:Q1" },
  conversation: { of: "/work/billing/.git|s1" },
  signoff: { id: "000000000001" },
  question: { id: "q1" },
  following: { id: "q2" },
  model: { stop: "/made/up/billing|stop:Q7" },
  landing: { id: "/k/Billing|s1" },
  page: { project: "billing", page: "bill" },
  settings: { project: "/made/up/billing" },
  rule: { project: "/made/up/billing", id: "code.sums" },
} as const satisfies Record<string, Readonly<Record<string, string>>>;

/** Answers only what it is asked by its right name. By another it knows nothing, as the Mac. */
const answerTo = (path: string, query: URLSearchParams): Recorded | undefined =>
  ANSWERS[path]?.find(({ asked }) => asked.some((one) => Object.entries(one).every(([name, value]) => query.get(name) === value)));

const BELOW = "/api/v1";

/** A Mac that answers every screen, over the wire. */
export function aWholeMac() {
  const asked: string[] = [];
  /** What it was asked and does not know: a screen that asked by another's query, or a read nobody recorded. */
  const unknown: string[] = [];
  const { api, boot, data: meta } = recordedMeta;
  const from = { api, boot, build: BUILD };
  return {
    /** How old its read is that an answer to a screen rests on, in seconds; what it says of itself rests on none. */
    age: null as number | null,
    /** While this is set no answer to a screen comes back: what is asked waits for it. */
    waits: null as Promise<void> | null,
    /** What every screen is told in place of its answer, where it is a refusal. */
    refuses: null as number | null,
    /** The same for what it says of itself, which the header reads. */
    refusesItself: null as number | null,
    asked,
    unknown,
    async fetch(address: string, { method = "GET" }: RequestInit = {}): Promise<Response> {
      asked.push(address);
      const { pathname, searchParams } = new URL(address, "http://mac");
      const path = pathname.slice(BELOW.length);
      if (path === "/meta" && this.refusesItself !== null) return Response.json({ ...from, error: "The Mac says no." }, { status: this.refusesItself });
      if (path === "/meta") return Response.json({ ...from, data: meta, age: null });
      if (method === "GET" && this.waits !== null) await this.waits;
      if (method === "GET" && this.refuses !== null) return Response.json({ ...from, error: "The Mac says no." }, { status: this.refuses });
      const answer = answerTo(path, searchParams);
      if (answer !== undefined) return Response.json({ ...from, data: answer.data, age: this.age });
      unknown.push(address);
      return Response.json({ ...from, error: "The Mac knows nothing of it." }, { status: 404 });
    },
  };
}
