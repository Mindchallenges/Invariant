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

/** The browser's passkeys, an Adapter (docs/guidelines/patterns, gof.adapter). */
export const browserPasskey: Passkey = {
  can: () =>
    window.isSecureContext === true && "PublicKeyCredential" in window && "credentials" in navigator,
  async assert(ask) {
    try {
      const given = await navigator.credentials.get({
        publicKey: {
          challenge: bytesOf(ask.challenge),
          rpId: ask.rp_id,
          userVerification: "required",
          timeout: PATIENCE,
          allowCredentials: ask.keys.map((key) => ({ type: "public-key", id: bytesOf(key) })),
        },
      });
      if (given === null) return "not-given";
      const { rawId, response } = given as PublicKeyCredential;
      const said = response as AuthenticatorAssertionResponse;
      return {
        key_id: textOf(rawId),
        authenticator_data: textOf(said.authenticatorData),
        client_data_json: textOf(said.clientDataJSON),
        signature: textOf(said.signature),
      };
    } catch (error) {
      // The browser says the same for "no", for too late, and for no such key here.
      return error instanceof DOMException && error.name === "NotAllowedError" ? "not-given" : "failed";
    }
  },
};
