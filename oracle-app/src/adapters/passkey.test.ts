import { afterEach, describe, expect, it, vi } from "vitest";
import { createAddress } from "./address";
import { browserPasskey } from "./passkey";

const buffer = (...bytes: number[]) => new Uint8Array(bytes).buffer;

/** A browser whose passkeys answer this. */
const aBrowser = (get: () => Promise<unknown>) => {
  const asked = vi.fn(get);
  vi.stubGlobal("PublicKeyCredential", class {});
  Object.defineProperty(window, "isSecureContext", { value: true, configurable: true });
  Object.defineProperty(navigator, "credentials", { value: { get: asked }, configurable: true });
  return asked;
};
const ask = { request: "r1", challenge: "-_8", keys: ["AQI"], rp_id: "mac.example" };

afterEach(() => {
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, "credentials");
  Reflect.deleteProperty(window, "isSecureContext");
});

describe("the browser's passkey", () => {
  it("can be asked only over HTTPS, in a browser that has them", () => {
    expect(browserPasskey.can()).toBe(false);
    aBrowser(async () => null);
    expect(browserPasskey.can()).toBe(true);
    Object.defineProperty(window, "isSecureContext", { value: false, configurable: true });
    expect(browserPasskey.can()).toBe(false);
  });
  it("is asked for the finger or the face, for these keys and this name", async () => {
    const response = {
      authenticatorData: buffer(255),
      clientDataJSON: buffer(0xfb, 0xff),
      signature: buffer(1, 2, 3),
    };
    const get = aBrowser(async () => ({ rawId: buffer(1, 2), response }));
    expect(await browserPasskey.assert(ask)).toEqual({
      key_id: "AQI",
      authenticator_data: "_w",
      client_data_json: "-_8",
      signature: "AQID",
    });
    expect(get).toHaveBeenCalledWith({
      publicKey: {
        challenge: new Uint8Array([0xfb, 0xff]),
        rpId: "mac.example",
        userVerification: "required",
        timeout: 120_000,
        allowCredentials: [{ type: "public-key", id: new Uint8Array([1, 2]) }],
      },
    });
  });
  it("says whether it was not given or went wrong", async () => {
    const throwing = (error: Error) => async () => {
      throw error;
    };
    aBrowser(async () => null);
    expect(await browserPasskey.assert(ask)).toBe("not-given");
    aBrowser(throwing(new DOMException("no", "NotAllowedError")));
    expect(await browserPasskey.assert(ask)).toBe("not-given");
    aBrowser(throwing(new DOMException("no", "SecurityError")));
    expect(await browserPasskey.assert(ask)).toBe("failed");
  });
});

it("tells the address's query when the router moved, and only then", () => {
  const address = createAddress();
  const changed = vi.fn();
  address.watch(changed);
  expect(address.query()).toBeNull();
  address.became("");
  expect(address.query()).toEqual({});
  address.became("page=1&words=a+b");
  address.became("page=1&words=a+b");
  expect(address.query()).toEqual({ page: "1", words: "a b" });
  expect(changed).toHaveBeenCalledTimes(2);
});
