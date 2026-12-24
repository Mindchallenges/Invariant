/**
 * What a passkey is asked and what it answers, all of it base64url text, as the
 * engine writes and reads it. The engine's own declaration of the first has
 * more fields; these are what the browser needs.
 */
export interface PasskeyAsk {
  /** The request it signs. */
  readonly request: string;
  readonly challenge: string;
  /** The keys that may sign, by their ids. */
  readonly keys: readonly string[];
  readonly rp_id: string;
}

export interface Assertion {
  readonly key_id: string;
  readonly authenticator_data: string;
  readonly client_data_json: string;
  readonly signature: string;
}

/** An assertion with the request it is for: what is sent. */
export type Signed = Assertion & { readonly request: string };

/** Why there is no assertion: not to be had here, not given, or gone wrong. */
export type PasskeyFault = "unavailable" | "not-given" | "failed";
