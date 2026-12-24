/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/signing.schema.json 0c4105ab3f7f579d2a7832a2374370356431c8d87f5ba802c940bfacf69b6374
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/**
 * What became of a request once it was answered.
 *
 * ``over`` stands above ``title``, "Signed as Ada" over "A one-time pass". ``note`` is what the user wrote with a no and ``way`` the title of the way they asked for instead, each null where there is none.
 */
export type Answered = {
  readonly facts: ReadonlyArray<Detail>;
  readonly note: string | null;
  readonly over: string;
  readonly says: ReadonlyArray<string>;
  readonly title: string;
  readonly way: string | null;
};

/**
 * A change that was begun, and how it stands.
 *
 * ``working`` until its request is filed or it is over, ``asks`` with ``ask`` while the passkey is waited for, ``done`` once at least one project was changed, ``not_done`` where none was: it was declined, too late, or could not be written, and ``says`` why. ``says`` is one sentence in every state, "Changed to 85 %." when done. ``holds`` is "In Billing, from the next task on." when done, else null. ``steps`` are there once it is over.
 */
export type Change = {
  readonly ask: SettingAsk | null;
  readonly holds: string | null;
  readonly says: string;
  readonly state: "working" | "asks" | "done" | "not_done";
  readonly steps: ReadonlyArray<ChangedStep>;
  readonly turn: string;
};

/** What became of one project's part. ``why`` is the reason where it was not changed, else null. */
export type ChangedStep = {
  readonly name: string;
  readonly ok: boolean;
  readonly why: string | null;
};

/** A no. ``note`` is what the agent reads, or null, and ``way`` the id of the way asked for instead, one the request offers, or null. */
export type Declining = {
  readonly note: string | null;
  readonly request: string;
  readonly way: string | null;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/**
 * What comes of it when the work lands without a fix.
 *
 * ``permanent`` says that nobody is asked about this again. ``says`` begins with the short of it in a sentence of its own, "Permanent." or "It comes back.", which is drawn bold. ``adds`` is the rule's own sentence, or null.
 */
export type Follows = {
  readonly adds: string | null;
  readonly permanent: boolean;
  readonly says: string;
};

/** This device: whether it can make a passkey and why not, or null, and whether it ``has`` one that can sign already. */
export type Here = {
  readonly can: boolean;
  readonly has: boolean;
  readonly why_not: string | null;
};

/** A passkey the browser made, and the name it signs with. */
export type Made = {
  readonly attestation_object: string;
  readonly challenge_id: string;
  readonly client_data_json: string;
  readonly name: string;
};

/** What the browser takes to make a passkey, good until ``expires``. */
export type Making = {
  readonly challenge: string;
  readonly challenge_id: string;
  readonly expires: number;
  readonly rp_id: string;
  readonly user_id: string;
};

/** A passkey that was made and signs nothing until somebody says yes. ``device`` is null where the Mac does not know it. ``ask`` is null where this page cannot approve it; ``line`` approves it at the Mac. */
export type NewKey = {
  readonly ask: SettingAsk | null;
  readonly at: number;
  readonly device: string | null;
  readonly line: string;
  readonly name: string;
  readonly pending: string;
};

/** "It is not mine": the waiting passkey goes at once. */
export type Refusing = {
  readonly pending: string;
};

/** The wish to remove a passkey, which another one signs. */
export type Removing = {
  readonly signer: string;
};

/**
 * What the passkey is asked, all but ``rp_id`` as base64url text.
 *
 * ``request`` is the request that is signed and ``keys`` the keys that may sign it. It stays the same for as long as its change asks, so one that was read a while ago is still good.
 */
export type SettingAsk = {
  readonly challenge: string;
  readonly keys: ReadonlyArray<string>;
  readonly request: string;
  readonly rp_id: string;
};

/** What the passkey gave, and the request it is for. For a new passkey that waits for a yes, ``request`` is that key's own waiting id. */
export type Signature = {
  readonly authenticator_data: string;
  readonly client_data_json: string;
  readonly key_id: string;
  readonly request: string;
  readonly signature: string;
};

/** Who can sign, what waits for a yes, and what this device can do. */
export type Signers = {
  readonly here: Here;
  readonly keys: ReadonlyArray<SigningKey>;
  readonly says: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly waiting: ReadonlyArray<NewKey>;
};

/** One passkey that can sign. ``devices`` are the devices known to hold it, ``here`` says that this is one. ``added`` is a day as it is read, ``last`` when it signed last, or null. */
export type SigningKey = {
  readonly added: string;
  readonly devices: ReadonlyArray<string>;
  readonly here: boolean;
  readonly last: number | null;
  readonly name: string;
  readonly signer: string;
};

/** Whether the change can be signed on this page now, and why not, or null. ``line`` is the command that makes the same change at the Mac. */
export type SigningOffer = {
  readonly can: boolean;
  readonly line: string;
  readonly why_not: string | null;
};

/**
 * What an agent asks the user to sign, whole.
 *
 * ``project``, ``name`` and ``tint`` are null for the Mac itself. ``says`` is the first line. ``follows``, ``recorded``, ``reason`` and ``warning`` are null where there is nothing to say, and ``more`` is what stands behind "More about this choice". ``signs`` is the plain table of what is signed, empty where the engine has no words for it, and ``lines`` the plan's own lines, always whole. ``ask`` is what the passkey is asked, null where this page cannot sign it, which ``signing`` explains. ``others`` are the other ways through, null where the request came with none. ``said`` is null while ``state`` is ``open``.
 */
export type Signoff = {
  readonly ask: SettingAsk | null;
  readonly does: string;
  readonly ends: number;
  readonly follows: Follows | null;
  readonly id: string;
  readonly lines: ReadonlyArray<string>;
  readonly more: ReadonlyArray<Detail>;
  readonly name: string | null;
  readonly others: Ways | null;
  readonly project: string | null;
  readonly reason: string | null;
  readonly recorded: string | null;
  readonly said: Answered | null;
  readonly says: string;
  readonly signing: SigningOffer;
  readonly signs: ReadonlyArray<Detail>;
  readonly since: number;
  readonly state: "open" | "signed" | "declined" | "ended";
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number | null;
  readonly title: string;
  readonly warning: string | null;
  readonly who: string;
};

/** "Go back" from the passkey while a removal asks for it. The removal ends before this is answered. */
export type Stopping = {
  readonly turn: string;
};

/**
 * One way through, in the words the engine has for it everywhere.
 *
 * ``when`` stands under its title: when it is right, or for the fix who does it. The fix alone is ``recommended``, and nothing follows it, so ``follows`` is null there. ``line`` is what to run, and is there only where ``at_mac`` says that it cannot be taken from here. ``note`` says something more, or is null, and ``then`` what comes after the button.
 */
export type Way = {
  readonly at_mac: boolean;
  readonly cost: string;
  readonly does: string;
  readonly follows: Follows | null;
  readonly good: string;
  readonly id: string;
  readonly line: string | null;
  readonly note: string | null;
  readonly reach: string;
  readonly recommended: boolean;
  readonly recorded: string;
  readonly skips: string;
  readonly then: string;
  readonly title: string;
  readonly undo: string;
  readonly when: string;
};

/** Every way through one thing that stops the work, in the order they are drawn. */
export type Ways = {
  readonly open: ReadonlyArray<Way>;
  readonly withheld: ReadonlyArray<Withheld>;
};

/** A way somebody might look for and that is not possible here, and why. */
export type Withheld = {
  readonly title: string;
  readonly why: string;
};

export const getSigningRequest: Route<null, Signoff> = { method: "GET", path: "/api/v1/signing/request" };

export const postSigningSign: Route<Signature, Signoff> = { method: "POST", path: "/api/v1/signing/sign" };

export const postSigningDecline: Route<Declining, Signoff> = { method: "POST", path: "/api/v1/signing/decline" };

export const getSigningSigners: Route<null, Signers> = { method: "GET", path: "/api/v1/signing/signers" };

export const postSigningSignersBegin: Route<null, Making> = { method: "POST", path: "/api/v1/signing/signers/begin" };

export const postSigningSignersAdd: Route<Made, Signers> = { method: "POST", path: "/api/v1/signing/signers/add" };

export const postSigningSignersApprove: Route<Signature, Signers> = { method: "POST", path: "/api/v1/signing/signers/approve" };

export const postSigningSignersRefuse: Route<Refusing, Signers> = { method: "POST", path: "/api/v1/signing/signers/refuse" };

export const postSigningSignersRemove: Route<Removing, Change> = { method: "POST", path: "/api/v1/signing/signers/remove" };

export const getSigningSignersRemoval: Route<null, Change> = { method: "GET", path: "/api/v1/signing/signers/removal" };

export const postSigningSignersRemovalSign: Route<Signature, Change> = { method: "POST", path: "/api/v1/signing/signers/removal/sign" };

export const postSigningSignersRemovalStop: Route<Stopping, Change> = { method: "POST", path: "/api/v1/signing/signers/removal/stop" };
