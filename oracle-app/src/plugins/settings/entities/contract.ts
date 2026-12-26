/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/settings.schema.json 9e13677dfd484b77a49c35d02222426412fe8dbb4b6daa11666dda61e3cb5d9c
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/**
 * The alerts of the device that asks, and of no other.
 *
 * ``on`` says that the Mac sends them here. ``can`` says whether they can be turned on from this page now, ``why_not`` why not, or null. ``key`` is what the browser subscribes with, null where ``can`` is false. ``says`` is how they stand, in one sentence; what only the browser knows it does not say.
 */
export type Alerts = {
  readonly can: boolean;
  readonly key: string | null;
  readonly on: boolean;
  readonly says: string;
  readonly why_not: string | null;
};

/** No more alerts for this device: of the one subscription ``endpoint`` names, or of all it has where that is null. */
export type AlertsOff = {
  readonly endpoint: string | null;
};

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

/** "Stop, trust nothing": the code of this turn ends at once. */
export type CodeStopping = {
  readonly turn: string;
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
 * What a new device needs, for the device that asked for it alone.
 *
 * ``open`` while it works, with the ``link``, the ``code`` and when it ``ends``, in seconds since 1970. ``used`` once a device was trusted with it, and ``over`` once it ended without one: then the three are null. ``says`` is one sentence in every state.
 */
export type DeviceCode = {
  readonly code: string | null;
  readonly ends: number | null;
  readonly link: string | null;
  readonly says: string;
  readonly state: "open" | "used" | "over";
};

/** A device more, or one less. ``device`` is null for ``trust`` alone. */
export type DevicePlanning = {
  readonly act: "trust" | "remove";
  readonly device: string | null;
};

/**
 * The trusted devices, this one first, and what belongs to them.
 *
 * ``permissions`` are the newest first, null where they cannot be read, and ``unlisted`` is the sentence under them, true in each case. ``signing`` says who can sign, in a few words, and ``signers`` what its row opens.
 */
export type Devices = {
  readonly asked: string;
  readonly devices: ReadonlyArray<TrustedDevice>;
  readonly permissions: ReadonlyArray<StandingPermission> | null;
  readonly signers: Opens;
  readonly signing: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly unlisted: string;
};

/** One text that breaks the rule now. ``at`` are the lines it stands on, and ``mark`` names the text, wherever that stands in the file: a pass for it is for each of them. */
export type FoundLine = {
  readonly at: ReadonlyArray<number>;
  readonly mark: string;
  readonly text: string;
};

/** The lines of one file that break a rule now, the first fifty. ``says`` is said where there are none and why, or where there are more, else null. */
export type FoundLines = {
  readonly lines: ReadonlyArray<FoundLine>;
  readonly says: string | null;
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

/** A permission as it is asked about. ``nonce`` takes it back, once, within two minutes, and ends the one this device was given before. */
export type PermissionAsked = {
  readonly nonce: string;
  readonly permission: StandingPermission;
};

/** The yes to "Ask me again for this?". */
export type PermissionBack = {
  readonly id: string;
  readonly nonce: string;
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
 * One house rule, whole.
 *
 * ``says`` is its first sentence, whether anything is asked and how it stays. ``asks`` is what it asks, in its own words, and ``facts`` the plain table under it. ``holds`` are the ways it can hold, the strictest first. ``places`` is where it holds, as it is written. ``one_line`` says whether a pass can be for one line of a file: only a rule that a program checks has such lines.
 */
export type Rule = {
  readonly acts: ReadonlyArray<RuleAct>;
  readonly asks: string;
  readonly facts: ReadonlyArray<Detail>;
  readonly holds: ReadonlyArray<RuleHold>;
  readonly id: string;
  readonly name: string;
  readonly one_line: boolean;
  readonly passes: ReadonlyArray<RulePass>;
  readonly places: ReadonlyArray<string>;
  readonly project: string;
  readonly says: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
  readonly topic: string;
};

/**
 * One row under "Change it".
 *
 * ``says`` stands under its title, and ``about`` on its sheet: what it means for how the rule holds now. ``warning`` is what can go wrong, or null. It is the plan's too, so it is there before anything is filled in and is said once. ``why_not`` says why it cannot be done to this rule and what to do instead, or null.
 */
export type RuleAct = {
  readonly about: string;
  readonly id: "pass" | "hold" | "words" | "remove";
  readonly says: string;
  readonly title: string;
  readonly warning: string | null;
  readonly why_not: string | null;
};

/** What "Add a rule" needs. ``holds`` are the ways a new rule can hold, none of them now. ``warning`` is what can go wrong, or null. ``why_not`` says why none can be added from here, or null, and then ``holds`` is empty. */
export type RuleAdding = {
  readonly holds: ReadonlyArray<RuleHold>;
  readonly warning: string | null;
  readonly why_not: string | null;
};

/**
 * One way a rule can hold.
 *
 * ``more`` stands under it, "It still looks and reports, but stops nothing.", or is null. ``now`` says that it holds like that today. ``why_not`` says why it cannot hold like that, or null, and is said in the place of ``more``. There is no lock beside one, since every change of a rule asks for the passkey.
 */
export type RuleHold = {
  readonly level: "blocker" | "warn" | "off";
  readonly more: string | null;
  readonly now: boolean;
  readonly says: string;
  readonly why_not: string | null;
};

/** One place that may break the rule. ``says`` is for how much of it, until when and by whom. */
export type RulePass = {
  readonly path: string;
  readonly says: string;
};

/** A :class:`Planned` with the rule's name, a new one's too, and ``lines``, the exact lines that are signed. It asks for the passkey wherever it can be done at all, and ``was`` and ``becomes`` say everything that is signed, in words. */
export type RulePlanned = {
  readonly becomes: string | null;
  readonly lines: ReadonlyArray<string>;
  readonly locked: boolean;
  readonly refused: string | null;
  readonly says: string | null;
  readonly signing: SigningOffer | null;
  readonly steps: ReadonlyArray<PlannedStep>;
  readonly title: string;
  readonly turn: string | null;
  readonly warning: string | null;
  readonly was: string;
  readonly where: string;
};

/**
 * What is wanted of a house rule, or a new one.
 *
 * ``rule`` is null for ``add`` alone. Each act reads its own fields, and the others are null: ``pass`` a ``path`` and, for one line, its ``mark``; ``hold`` a ``level``; ``words`` what it ``asks`` and its ``places``, each null where it stays; ``add`` a ``title``, what it ``asks``, ``places`` and a ``level``. ``places`` is the whole list, with commas between them. ``reason`` is why, and is always asked for.
 */
export type RulePlanning = {
  readonly act: "pass" | "hold" | "words" | "remove" | "add";
  readonly asks: string | null;
  readonly level: "blocker" | "warn" | "off" | null;
  readonly mark: string | null;
  readonly path: string | null;
  readonly places: string | null;
  readonly project: string;
  readonly reason: string;
  readonly rule: string | null;
  readonly title: string | null;
};

/** One house rule in a list. ``says`` is what the user changed about it, or how it holds. */
export type RuleRow = {
  readonly id: string;
  readonly says: string;
  readonly title: string;
};

/** The rules of one topic, in the order they are written. ``says`` is how they hold, "Every one stops the work." or "1 only warns.". */
export type RuleTopic = {
  readonly id: string;
  readonly rules: ReadonlyArray<RuleRow>;
  readonly says: string;
  readonly title: string;
};

/**
 * One project's house rules and the buttons of all projects.
 *
 * ``asked`` is the first sentence of the screen. Where the rules cannot be read, or there are none, ``unread`` says so in its place: one of the two is null. With ``unread`` there are no topics and no ``adding``. A project's button says whether its rules can be read. ``changed`` are the rules the user gave a pass, made looser or gave other words, the newest change first.
 */
export type Rulebook = {
  readonly adding: RuleAdding | null;
  readonly asked: string | null;
  readonly changed: ReadonlyArray<RuleRow>;
  readonly project: string | null;
  readonly projects: ReadonlyArray<SettingsProject>;
  readonly technical: ReadonlyArray<Detail>;
  readonly topics: ReadonlyArray<RuleTopic>;
  readonly unread: string | null;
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

/** One project's button. ``tint`` is its colour's number and ``unread`` why its settings, or its house rules, cannot be read, or null. */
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

/** One line that was always allowed from a device. ``line`` is exact, ``project`` the project's name, and ``says`` where, from which device and when. */
export type StandingPermission = {
  readonly id: string;
  readonly line: string;
  readonly project: string;
  readonly says: string;
};

/** What the browser gave for its alerts, the last two as base64url text. */
export type Subscription = {
  readonly auth: string;
  readonly endpoint: string;
  readonly p256dh: string;
};

/**
 * What one waiting task works with, and what it may work with instead.
 *
 * ``stop`` is the key its stop has on the line. ``joined`` are the titles of the tasks that were joined into it, every one, since a change and its signature are for them too, and ``more`` says how many, or null for none. ``says`` is the sentence that says what the lists are for. Each list begins with the choice whose ``value`` is null, "As the project has it: Opus", and goes on from the smallest. The project's own value is not in it a second time, and a model that is never used is not in it at all. ``fixed`` stands in the place of ``says`` where nothing can be changed any more, and says why: one of the two is null, and with ``fixed`` both lists are empty.
 */
export type TaskModel = {
  readonly efforts: ReadonlyArray<WorkChoice>;
  readonly fixed: string | null;
  readonly joined: ReadonlyArray<string>;
  readonly models: ReadonlyArray<WorkChoice>;
  readonly more: string | null;
  readonly name: string;
  readonly project: string;
  readonly says: string | null;
  readonly stop: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
};

/** What a waiting task is to work with. Both are always sent, and null is as the project has it. */
export type TaskModelPlanning = {
  readonly effort: string | null;
  readonly model: string | null;
  readonly stop: string;
};

/** One device that may open Oracle. ``here`` says that it is the one that asks, and ``says`` when it was last here and since when it is trusted. ``leaves`` is what of it stays when it is removed, "The 1 permission it gave stays. You can remove it in the list.", or null. */
export type TrustedDevice = {
  readonly here: boolean;
  readonly id: string;
  readonly leaves: string | null;
  readonly name: string;
  readonly says: string;
};

/**
 * One model, or one effort, that a task can work with.
 *
 * ``value`` is what is sent for it, and null for "As the project has it: Opus". ``more`` is what it means, "Smaller and faster.", or null. ``now`` says that it holds today, and ``locked`` that picking it would ask for the passkey.
 */
export type WorkChoice = {
  readonly locked: boolean;
  readonly more: string | null;
  readonly now: boolean;
  readonly says: string;
  readonly value: string | null;
};

export const getSettings: Route<null, Settings> = { method: "GET", path: "/api/v1/settings" };

export const getSetting: Route<null, Setting> = { method: "GET", path: "/api/v1/setting" };

export const postSettingsPlan: Route<Planning, Planned> = { method: "POST", path: "/api/v1/settings/plan" };

export const postSettingsApply: Route<Applying, Change> = { method: "POST", path: "/api/v1/settings/apply" };

export const getSettingsChange: Route<null, Change> = { method: "GET", path: "/api/v1/settings/change" };

export const postSettingsSign: Route<SettingSignature, Change> = { method: "POST", path: "/api/v1/settings/sign" };

export const postSettingsDecline: Route<Declining, Change> = { method: "POST", path: "/api/v1/settings/decline" };

export const getSettingsTask: Route<null, TaskModel> = { method: "GET", path: "/api/v1/settings/task" };

export const postSettingsTaskPlan: Route<TaskModelPlanning, Planned> = { method: "POST", path: "/api/v1/settings/task/plan" };

export const getAlerts: Route<null, Alerts> = { method: "GET", path: "/api/v1/alerts" };

export const postAlerts: Route<Subscription, Alerts> = { method: "POST", path: "/api/v1/alerts" };

export const postAlertsOff: Route<AlertsOff, Alerts> = { method: "POST", path: "/api/v1/alerts/off" };

export const postAlertsTest: Route<null, Alerts> = { method: "POST", path: "/api/v1/alerts/test" };

export const getRulebook: Route<null, Rulebook> = { method: "GET", path: "/api/v1/rulebook" };

export const getRulebookRule: Route<null, Rule> = { method: "GET", path: "/api/v1/rulebook/rule" };

export const getRulebookLines: Route<null, FoundLines> = { method: "GET", path: "/api/v1/rulebook/lines" };

export const postRulebookPlan: Route<RulePlanning, RulePlanned> = { method: "POST", path: "/api/v1/rulebook/plan" };

export const getDevices: Route<null, Devices> = { method: "GET", path: "/api/v1/devices" };

export const postDevicesPlan: Route<DevicePlanning, Planned> = { method: "POST", path: "/api/v1/devices/plan" };

export const getDevicesCode: Route<null, DeviceCode> = { method: "GET", path: "/api/v1/devices/code" };

export const postDevicesCodeStop: Route<CodeStopping, DeviceCode> = { method: "POST", path: "/api/v1/devices/code/stop" };

export const getDevicesPermission: Route<null, PermissionAsked> = { method: "GET", path: "/api/v1/devices/permission" };

export const postDevicesPermissionRemove: Route<PermissionBack, Devices> = { method: "POST", path: "/api/v1/devices/permission/remove" };
