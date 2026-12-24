import { type Answer, failed } from "../entities/answer";
import { addressOf } from "../entities/route";
import { isTooLong } from "./body";
import type { Api } from "./api";

/** What was sent, in order, for a test to look at. */
export interface Sent {
  readonly address: string;
  readonly body: unknown;
}

/**
 * The client for tests: it answers what was recorded for an address, says
 * "unreached" for one nobody recorded, and keeps what was sent. The shared
 * tests hold it to the real one.
 *
 * @param recorded by method and address, `GET /api/v1/meta`
 */
export function createRecordedApi(
  recorded: Readonly<Record<string, Answer<unknown>>>,
): Api & { readonly sent: readonly Sent[] } {
  const sent: Sent[] = [];
  const answerTo = <T>(what: string) => (recorded[what] ?? failed({ kind: "unreached" })) as Answer<T>;
  return {
    sent,
    reader: {
      read: async (route, asked = {}) =>
        answerTo(`GET ${addressOf(route, asked.parts, asked.query)}`),
    },
    files: {
      read: async (route, asked = {}) =>
        answerTo(`GET ${addressOf(route, asked.parts, asked.query)}`),
    },
    sender: {
      async send(route, body, { parts, query, most } = {}) {
        const address = addressOf(route, parts, query);
        if (isTooLong(body, most)) return failed({ kind: "too-long" });
        sent.push({ address, body });
        return answerTo(`POST ${address}`);
      },
    },
  };
}
