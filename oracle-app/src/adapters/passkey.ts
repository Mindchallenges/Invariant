import type { PasskeyFault } from "../entities/passkey";
import type { Passkey } from "../use-cases/ports";

/** As long as today's page gives the finger or the face. */
const PATIENCE = 120_000;

const bytesOf = (text: string) =>
  Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (letter) => letter.charCodeAt(0));

const textOf = (bytes: ArrayBuffer) =>
  btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replace(/=+$/, "");

/** The one kind of key the Mac can check: ES256, by its number among the algorithms. */
const ES256 = -7;
/** The Mac's name in the list of passkeys a device keeps, as today's page has it. */
const KEPT_FOR = "invariant";

/** What the browser gave, or why it gave nothing. It is asked at once, in the call itself. */
async function given(ask: () => Promise<Credential | null>): Promise<PublicKeyCredential | PasskeyFault> {
  try {
    return ((await ask()) as PublicKeyCredential | null) ?? "not-given";
  } catch (error) {
    // The browser says the same for "no", for too late, and for no such key here.
    return error instanceof DOMException && error.name === "NotAllowedError" ? "not-given" : "failed";
  }
}

/** The browser's passkeys, an Adapter (docs/guidelines/patterns, gof.adapter). */
export const browserPasskey: Passkey = {
  can: () =>
    window.isSecureContext === true && "PublicKeyCredential" in window && "credentials" in navigator,
  async assert(ask) {
    const key = await given(() =>
      navigator.credentials.get({
        publicKey: {
          challenge: bytesOf(ask.challenge),
          rpId: ask.rp_id,
          userVerification: "required",
          timeout: PATIENCE,
          allowCredentials: ask.keys.map((id) => ({ type: "public-key", id: bytesOf(id) })),
        },
      }),
    );
    if (typeof key === "string") return key;
    const said = key.response as AuthenticatorAssertionResponse;
    return {
      key_id: textOf(key.rawId),
      authenticator_data: textOf(said.authenticatorData),
      client_data_json: textOf(said.clientDataJSON),
      signature: textOf(said.signature),
    };
  },
  async create({ challenge, rp_id, user_id, name }) {
    // Some browsers would make one unasked. One that does not know of taps refuses by itself.
    if (navigator.userActivation?.isActive === false) return "failed";
    const key = await given(() =>
      navigator.credentials.create({
        publicKey: {
          challenge: bytesOf(challenge),
          rp: { id: rp_id, name: KEPT_FOR },
          user: { id: bytesOf(user_id), name, displayName: name },
          pubKeyCredParams: [{ type: "public-key", alg: ES256 }],
          authenticatorSelection: { residentKey: "required", userVerification: "required" },
          attestation: "none",
          timeout: PATIENCE,
        },
      }),
    );
    if (typeof key === "string") return key;
    const said = key.response as AuthenticatorAttestationResponse;
    return { attestation_object: textOf(said.attestationObject), client_data_json: textOf(said.clientDataJSON) };
  },
};
