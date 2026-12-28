import { type Answer, answered, failed } from "../entities/answer";
import { API_MAJOR, type Origin, opened } from "../entities/envelope";
import { addressOf } from "../entities/route";
import type { Files, Reader, Sender } from "../use-cases/ports";
import { isTooLong } from "./body";

/** Longer than this is no answer: a phone that slept leaves a request hanging. */
const PATIENCE = 15_000;
/** A photo over a slow connection takes its time. */
const PATIENCE_WITH_A_FILE = 120_000;

/** What each answer tells about the engine behind it. */
export interface Seen extends Origin {
  /** The engine started again since the answer before this one. */
  readonly restarted: boolean;
}

export interface ApiParts {
  readonly fetch: typeof globalThis.fetch;
  /** Called for every envelope, before its answer is handed on. */
  readonly onSeen: (seen: Seen) => void;
  /** Called when the page is served at its HTTPS name now. */
  readonly onMoved: () => void;
}

/** The ports of `/api/v1`. Together, because they share the last `boot`. */
export interface Api {
  readonly reader: Reader;
  readonly files: Files;
  readonly sender: Sender;
}

/**
 * The `/api/v1` client, an Adapter (docs/guidelines/patterns, gof.adapter):
 * it turns HTTP and the envelope into answers, and is the one place that
 * compares `api` and `boot`.
 */
export function createApi({ fetch, onSeen, onMoved }: ApiParts): Api {
  let lastBoot: string | null = null;

  /** What came back, taken as `take` says; or why nothing did. */
  async function reach<T>(
    address: string,
    patience: number,
    how: RequestInit,
    take: (response: Response) => Promise<Answer<T>>,
  ): Promise<Answer<T>> {
    try {
      const response = await fetch(address, {
        cache: "no-store",
        ...how,
        credentials: "same-origin",
        // A listener with a certificate answers plain HTTP with a redirect to
        // another name. Followed, it would end as an error nobody can read.
        redirect: "manual",
        signal: AbortSignal.timeout(patience),
      });
      if (response.type === "opaqueredirect") {
        onMoved();
        return failed({ kind: "moved" });
      }
      if (response.status === 401) return failed({ kind: "unpaired" });
      return await take(response);
    } catch {
      return failed({ kind: "unreached" });
    }
  }

  async function unwrap<T>(response: Response): Promise<Answer<T>> {
    const envelope = opened(await response.json());
    if (envelope === null) return failed({ kind: "unreached" });
    const { api, build, boot } = envelope;
    onSeen({ api, build, boot, restarted: lastBoot !== null && lastBoot !== boot });
    lastBoot = boot;
    if (api !== API_MAJOR) return failed({ kind: "other-version" });
    if ("error" in envelope) {
      return failed({ kind: "refused", says: envelope.error, status: response.status });
    }
    // The engine's own tests hold every answer to the schema this type is from.
    return answered(envelope.data as T, envelope.age);
  }

  const ask = <T>(address: string, patience: number, how: RequestInit) => reach<T>(address, patience, how, unwrap);

  return {
    reader: {
      // An address that cannot be made is the caller's mistake and rejects; what
      // happens on the way is an answer.
      read: async (route, asked = {}) =>
        ask(addressOf(route, asked.parts, asked.query), PATIENCE, { method: "GET" }),
    },
    files: {
      // Its name comes from what is in it, so the browser's own copy is as good.
      read: async (route, asked = {}) =>
        reach(
          addressOf(route, asked.parts, asked.query),
          PATIENCE_WITH_A_FILE,
          { method: "GET", cache: "default" },
          async (response) => (response.ok ? answered(await response.blob()) : unwrap(response)),
        ),
    },
    sender: {
      async send(route, body, { parts, query, most } = {}) {
        const address = addressOf(route, parts, query);
        if (isTooLong(body, most)) return failed({ kind: "too-long" });
        if (body instanceof Blob) {
          return ask(address, PATIENCE_WITH_A_FILE, { method: "POST", body });
        }
        const headers = { "Content-Type": "application/json" };
        return ask(address, PATIENCE, { method: "POST", headers, body: JSON.stringify(body) });
      },
    },
  };
}
