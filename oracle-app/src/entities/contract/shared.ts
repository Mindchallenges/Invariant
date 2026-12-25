/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/shared.schema.json 811788df56120b993c969c887360ad37b04330ddc73a5717384a8d63c6401da1
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
/**
 * One thing that may be done, as a button.
 *
 * ``confirm`` is the key to ask about before it runs, ``opens`` what it only shows; exactly one of them is set. ``note`` names a field that must be filled first, or null.
 */
export type Action = {
  readonly confirm: string | null;
  readonly id: string;
  readonly note: string | null;
  readonly opens: Opens | null;
  readonly words: string;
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

/**
 * What a tap shows: a screen of the app, a screen of today's page, or a stop.
 *
 * ``to`` is the screen's name, or the stop's key; ``query`` is what the screen is told beside it.
 */
export type Opens = {
  readonly kind: "screen" | "today" | "stop";
  readonly query: Readonly<Record<string, string>>;
  readonly to: string;
};

/**
 * What a change would do. Nothing is written yet.
 *
 * ``refused`` says why nothing can be saved: the value does not fit, it stands like that already, or no project can be written now. Then ``turn`` is null. Else ``turn`` begins the change. ``where`` is "In Billing", "In both projects", "In all five projects" or "On this Mac". ``was`` and ``becomes`` are in words, ``was`` "Not the same everywhere" where the projects differ, ``becomes`` null where the value cannot be read.
 *
 * ``says`` is why it asks for the passkey, null where ``locked`` is false, and so is ``signing``. ``warning`` is what can go wrong, or null.
 */
export type Planned = {
  readonly becomes: string | null;
  readonly locked: boolean;
  readonly refused: string | null;
  readonly says: string | null;
  readonly signing: SigningOffer | null;
  readonly steps: ReadonlyArray<PlannedStep>;
  readonly turn: string | null;
  readonly warning: string | null;
  readonly was: string;
  readonly where: string;
};

/** One project's part, by its name. ``refused`` says why it is left out, or null. */
export type PlannedStep = {
  readonly name: string;
  readonly refused: string | null;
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

/** Whether the change can be signed on this page now, and why not, or null. ``line`` is the command that makes the same change at the Mac. */
export type SigningOffer = {
  readonly can: boolean;
  readonly line: string;
  readonly why_not: string | null;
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
