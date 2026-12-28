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

describe("a new passkey", () => {
  const making = { challenge: "-_8", rp_id: "mac.example", user_id: "AQI", name: "Ada" };
  const made = { rawId: buffer(1), response: { attestationObject: buffer(255), clientDataJSON: buffer(0xfb, 0xff) } };
  const makes = (create: () => Promise<unknown>, tapped?: boolean) => {
    const asked = vi.fn(create);
    aBrowser(async () => null);
    Object.defineProperty(navigator, "credentials", { value: { create: asked }, configurable: true });
    if (tapped !== undefined) {
      Object.defineProperty(navigator, "userActivation", { value: { isActive: tapped }, configurable: true });
    }
    return asked;
  };
  afterEach(() => void Reflect.deleteProperty(navigator, "userActivation"));

  it("is made in the tap itself, before anything is waited for", async () => {
    const create = makes(async () => made, true);
    const given = browserPasskey.create(making);
    expect(create).toHaveBeenCalledWith({
      publicKey: {
        challenge: new Uint8Array([0xfb, 0xff]),
        rp: { id: "mac.example", name: "invariant" },
        user: { id: new Uint8Array([1, 2]), name: "Ada", displayName: "Ada" },
        pubKeyCredParams: [{ type: "public-key", alg: -7 }],
        authenticatorSelection: { residentKey: "required", userVerification: "required" },
        attestation: "none",
        timeout: 120_000,
      },
    });
    expect(await given).toEqual({ attestation_object: "_w", client_data_json: "-_8" });
  });
  it("is not made where nobody has just tapped", async () => {
    const create = makes(async () => made, false);
    expect(await browserPasskey.create(making)).toBe("failed");
    expect(create).not.toHaveBeenCalled();
  });
  it("is asked for all the same where a browser does not say", async () => {
    makes(async () => made);
    expect(await browserPasskey.create(making)).toEqual({ attestation_object: "_w", client_data_json: "-_8" });
  });
  it("says whether it was not wanted or went wrong", async () => {
    makes(async () => null);
    expect(await browserPasskey.create(making)).toBe("not-given");
    makes(async () => Promise.reject(new DOMException("no", "NotAllowedError")));
    expect(await browserPasskey.create(making)).toBe("not-given");
    makes(async () => Promise.reject(new Error("no")));
    expect(await browserPasskey.create(making)).toBe("failed");
  });
});

it("tells a screen the address's query when the router moved, and only then, and never another screen's", () => {
  const address = createAddress();
  const changed = vi.fn();
  address.watch(changed);
  expect(address.query("page")).toBeNull();
  address.became("page", "");
  expect(address.query("page")).toEqual({});
  address.became("page", "page=1&words=a+b");
  const told = address.query("page");
  address.became("page", "page=1&words=a+b");
  expect(told).toEqual({ page: "1", words: "a b" });
  expect(address.query("page")).toBe(told);
  expect(address.query("")).toBeNull();
  expect(changed).toHaveBeenCalledTimes(2);
  // The same query at another path is another screen's.
  address.became("", "page=1&words=a+b");
  expect(address.query("page")).toBeNull();
  expect(address.query("")).toEqual(told);
  expect(changed).toHaveBeenCalledTimes(3);
});
