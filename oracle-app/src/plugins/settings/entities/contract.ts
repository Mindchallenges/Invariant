/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/settings.schema.json a576581448e38b177d87f8a64af6b1b7f52d3dff608111aab291565cb6a87d10
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/** The yes to a plan. */
export type Applying = {
  readonly turn: string;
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

/** "Go back" from the passkey. The change ends before this is answered, so the next one can begin at once. */
export type Declining = {
  readonly turn: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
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

/** What a change would be. ``value`` is a choice's, or what is typed, read as the command reads it; null is nothing set. ``everywhere`` means every project, each at its own level. */
export type Planning = {
  readonly everywhere: boolean;
  readonly key: string;
  readonly project: string;
  readonly value: string | null;
};

/**
 * One setting, whole, as its sheet shows it.
 *
 * ``name`` is the project's, or "On this Mac" for one of the Mac's own. ``value`` is how it stands in words, ``typed`` the same as its field takes it, or null for nothing set.
 *
 * ``by`` is what it is changed with. ``choices``: one of ``choices``. ``several``: any of ``choices``, sent with commas between them, and as an empty text for none; only where every entry it has is one of them. ``number``, ``hours`` ("8-20"), ``entries`` (with commas), ``mapping`` (as YAML) and ``text``: a field, beside which ``choices`` holds at most the one that stands for nothing set. ``nothing``: it is only shown, and ``fixed`` says why. ``unit`` is what stands behind a number, "days", or null.
 *
 * ``source`` says where the value comes from, "Set in this project." and ``allowed`` whose word it rests on, "Signed by Ada on 12 December.", or null. ``everywhere`` is the box that changes it in all projects, or null where there is one project, or the setting is the Mac's own.
 *
 * A row that stands on no setting has a key that begins with ``door.``: its ``value`` is empty where there is no count, its ``source`` is empty, and ``technical`` holds the lines to run at the Mac.
 */
export type Setting = {
  readonly allowed: string | null;
  readonly by: "choices" | "several" | "number" | "hours" | "entries" | "mapping" | "text" | "nothing";
  readonly choices: ReadonlyArray<SettingChoice>;
  readonly everywhere: string | null;
  readonly fixed: string | null;
  readonly key: string;
  readonly lock: "free" | "looser" | "always" | "none";
  readonly name: string;
  readonly project: string;
  readonly says: string;
  readonly source: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly title: string;
  readonly typed: string | null;
  readonly unit: string | null;
  readonly value: string;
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

/**
 * One value that can be picked.
 *
 * ``value`` is what a :class:`Planning` sends for it, and null for nothing set ("No limit", "The usual model"). ``now`` says that it holds today and ``locked`` that picking it would ask for the passkey. In a list, where several hold at once, ``locked`` is about adding this one or taking it away, whichever a tap would do.
 */
export type SettingChoice = {
  readonly locked: boolean;
  readonly now: boolean;
  readonly says: string;
  readonly value: string | null;
};

/**
 * One row of a group.
 *
 * ``key`` is the setting's key, a family's with its part, or ``door.<name>`` for a row that stands on no setting. ``value`` is how it stands, in words, or null where there is nothing to say. ``others`` is "The other projects: 85 %" where all of them share another value ("The other project:" where there is one), else null, and always null for a setting of the Mac's own, which ``mac`` marks. ``first`` is false for a row behind "<n> more". ``opens`` is where a tap leads, or null for the setting's own sheet.
 */
export type SettingRow = {
  readonly first: boolean;
  readonly key: string;
  readonly lock: "free" | "looser" | "always" | "none";
  readonly mac: boolean;
  readonly name: string;
  readonly opens: Opens | null;
  readonly others: string | null;
  readonly value: string | null;
};

/** What the passkey gave, and the request it is for. */
export type SettingSignature = {
  readonly authenticator_data: string;
  readonly client_data_json: string;
  readonly key_id: string;
  readonly request: string;
  readonly signature: string;
};

/**
 * One project's settings and the buttons of all projects.
 *
 * ``asked`` is the first sentence of the screen and ``lock`` the one that explains the lock. ``project`` is the key of the one shown, null where there is no project. ``unread`` says why it cannot be read, and then there are no groups.
 */
export type Settings = {
  readonly asked: string;
  readonly groups: ReadonlyArray<SettingsGroup>;
  readonly lock: string;
  readonly project: string | null;
  readonly projects: ReadonlyArray<SettingsProject>;
  readonly unread: string | null;
};

/** A group with its rows, in the catalogue's order. ``more`` is the button for the rows that are not first, "56 more", or null where all are. A group without rows is not sent. */
export type SettingsGroup = {
  readonly id: string;
  readonly more: string | null;
  readonly rows: ReadonlyArray<SettingRow>;
  readonly title: string;
};

/** One project's button. ``tint`` is its colour's number and ``unread`` why its settings cannot be read, or null. */
export type SettingsProject = {
  readonly key: string;
  readonly name: string;
  readonly tint: number;
  readonly unread: string | null;
};

/** Whether the change can be signed on this page now, and why not, or null. ``line`` is the command that makes the same change at the Mac. */
export type SigningOffer = {
  readonly can: boolean;
  readonly line: string;
  readonly why_not: string | null;
};

export const getSettings: Route<null, Settings> = { method: "GET", path: "/api/v1/settings" };

export const getSetting: Route<null, Setting> = { method: "GET", path: "/api/v1/setting" };

export const postSettingsPlan: Route<Planning, Planned> = { method: "POST", path: "/api/v1/settings/plan" };

export const postSettingsApply: Route<Applying, Change> = { method: "POST", path: "/api/v1/settings/apply" };

export const getSettingsChange: Route<null, Change> = { method: "GET", path: "/api/v1/settings/change" };

export const postSettingsSign: Route<SettingSignature, Change> = { method: "POST", path: "/api/v1/settings/sign" };

export const postSettingsDecline: Route<Declining, Change> = { method: "POST", path: "/api/v1/settings/decline" };
