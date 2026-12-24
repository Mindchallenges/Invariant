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

/** What a new passkey is made from, as the engine writes it, and the name it signs with. */
export interface PasskeyMaking {
  readonly challenge: string;
  readonly rp_id: string;
  readonly user_id: string;
  readonly name: string;
}

/** What a browser says of a passkey it made. */
export interface Attestation {
  readonly attestation_object: string;
  readonly client_data_json: string;
}

/** Why there is none: not to be had here, not given, or gone wrong. */
export type PasskeyFault = "unavailable" | "not-given" | "failed";
