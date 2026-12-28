/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/sessions.schema.json 276fc496b50b225c03ec4c958978f7a7c89f4b7865fe8094281b759b1421cb83
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/** What a message refers to, which the Mac words: a rule that stops the task with the way chosen past it, or a note left in the documents. */
export type About = {
  readonly note: string | null;
  readonly rule: string | null;
  readonly way: string | null;
};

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

/** The answers to all questions of a prompt, in their order. */
export type Answering = {
  readonly answers: ReadonlyArray<Reply>;
  readonly of: string;
  readonly turn: string;
};

/**
 * What a tap on a permission's choice is about to do, before it is done.
 *
 * ``line`` is what the Mac names of what is asked for. ``adds`` is the rule an "always" adds, in the prompt's words, and ``kept`` where that stands, both null for any other choice. ``run`` are the button's words, and ``turn`` is for this choice alone.
 */
export type Asked = {
  readonly adds: string | null;
  readonly expires: number;
  readonly kept: string | null;
  readonly line: string;
  readonly run: string;
  readonly says: string;
  readonly title: string;
  readonly turn: string;
};

/** One question the agent put in the conversation itself. ``many`` says that several choices may be taken, ``other`` that own words may be written. */
export type Asks = {
  readonly choices: ReadonlyArray<Choice>;
  readonly header: string;
  readonly many: boolean;
  readonly other: boolean;
  readonly text: string;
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

/** One way to answer. ``more`` is what it leads to or, on a permission, what it allows beyond this once, or null. */
export type Choice = {
  readonly more: string | null;
  readonly number: number;
  readonly says: string;
};

/** The yes to one asked choice. */
export type Choosing = {
  readonly choice: number;
  readonly of: string;
  readonly turn: string;
};

/** A command that can be sent as a message, and what it does. */
export type Command = {
  readonly command: string;
  readonly does: string;
};

/**
 * A conversation as it is now, whole or from where the reader has it.
 *
 * ``turns`` take the place of the turn ``joins`` and of all after it. Where ``joins`` is null they are all there is, and what was drawn before goes. No turns and a ``joins`` is nothing new. ``mark`` goes into the next read, with the key of the last turn. ``earlier`` is what to ask for what is further back, or null. ``unread`` says why the reading stops there, or null. ``task`` is the stop's key, or null where no task belongs to it.
 *
 * ``says`` is the first line, ``short`` its few words for a head that is folded, and ``tone`` whether it calls. ``answer`` is the way to what waits for the user outside of the conversation, a sign-off or a question that was filed, and stands right below the first line; else null. What is asked in the conversation itself is ``asks``, answered here where ``may.answer`` is true and only read where it is not.
 */
export type Conversation = {
  readonly answer: Step | null;
  readonly asks: Prompt | null;
  readonly boot: string;
  readonly commands: ReadonlyArray<Command>;
  readonly earlier: string | null;
  readonly joins: string | null;
  readonly mark: string;
  readonly may: May;
  readonly name: string;
  readonly of: string;
  readonly project: string;
  readonly says: string;
  readonly sends: ReadonlyArray<Sent>;
  readonly short: string;
  readonly task: string | null;
  readonly tint: number;
  readonly title: string;
  readonly tone: "plain" | "warn" | "bad";
  readonly turn: string | null;
  readonly turns: ReadonlyArray<Turn>;
  readonly unread: string | null;
};

/** What chooses a way on the Mac, where this page cannot tell the agent: a line to run there, or, where ``run`` is false, a sentence to say to it. */
export type Copied = {
  readonly run: boolean;
  readonly text: string;
  readonly way: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** What was said before a turn, oldest first, and what to ask for the next piece, or null. ``unread`` says why it ends there, or null at the beginning. */
export type Earlier = {
  readonly earlier: string | null;
  readonly turns: ReadonlyArray<Turn>;
  readonly unread: string | null;
};

/** How far the task is, along its route. */
export type Far = {
  readonly parts: ReadonlyArray<Part>;
  readonly says: string;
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

/** Something that happened. ``job`` finds its result, while the Mac still knows it, or is null. */
export type Happened = {
  readonly at: number;
  readonly job: string | null;
  readonly says: string;
};

/** A conversation without a task. ``says`` is how it stands and ``last`` the sentence of what its agent said last, or null. ``opens`` shows it while it is open, else null. ``action`` is what can be done with it, null where ``says`` has why not. */
export type LeftConversation = {
  readonly action: Action | null;
  readonly key: string;
  readonly last: string | null;
  readonly name: string;
  readonly opens: Opens | null;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/** A folder no task uses, and whether everything in it has landed. */
export type LeftFolder = {
  readonly key: string;
  readonly name: string;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/** A task that nothing on the first screen leads to: its conversation is not open, or it has landed. ``says`` is how it stands and ``opens`` its own screen. ``action`` is what can be done with it, whose key is the task's as on that screen; null where ``says`` has why not. */
export type LeftTask = {
  readonly action: Action | null;
  readonly key: string;
  readonly name: string;
  readonly opens: Opens;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/** All of them. ``says`` is the first line, whatever could be read, and ``unread`` which projects could not be, or null. ``shown`` of each list are drawn and the rest stand behind its ``more``, which is null where there is no rest. ``how`` is how each kind goes, or null where nothing is left. */
export type Leftovers = {
  readonly closed: ReadonlyArray<LeftTask>;
  readonly conversations: ReadonlyArray<LeftConversation>;
  readonly folders: ReadonlyArray<LeftFolder>;
  readonly how: string | null;
  readonly landed: ReadonlyArray<LeftTask>;
  readonly more_closed: string | null;
  readonly more_conversations: string | null;
  readonly more_folders: string | null;
  readonly more_landed: string | null;
  readonly says: string;
  readonly shown: number;
  readonly technical: ReadonlyArray<Detail>;
  readonly unread: string | null;
};

/** What can be done from here now. ``why_not`` says why nothing can be written, or why what is asked cannot be answered here, else null. ``hint`` are the words of the empty field. */
export type May = {
  readonly answer: boolean;
  readonly hint: string;
  readonly stop: boolean;
  readonly why_not: string | null;
  readonly write: boolean;
};

/**
 * What a new conversation can be in one project.
 *
 * ``says`` is the sheet's first line. ``unread`` says why none can be opened there from here, or is null; with it ``models`` is empty. ``model_says`` stands above the list of ``models``, of which the project's own is first and there once. ``most`` is the letters of a first message, and ``most_name`` those of a name.
 */
export type NewTalk = {
  readonly model_says: string;
  readonly models: ReadonlyArray<WorkChoice>;
  readonly most: number;
  readonly most_name: number;
  readonly name: string;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly unread: string | null;
};

/** How it stands. ``conversation`` is its key once it is there, else null, and ``waits`` says that it was opened and is still looked for. */
export type Opened = {
  readonly change: Change;
  readonly conversation: string | null;
  readonly waits: boolean;
};

/** A conversation as it is wanted. ``name``, ``words`` (its first message) and ``model`` are null where nothing was typed or picked. */
export type Opening = {
  readonly model: string | null;
  readonly name: string | null;
  readonly project: string;
  readonly words: string | null;
};

/**
 * A :class:`Planned` for a new conversation. ``was`` is what the project's own work with and ``becomes`` what this one would, "Fable, high effort". ``steps`` is empty and ``warning`` null.
 *
 * ``name`` is what it will go by, null where it is refused. ``checked`` is what was looked at just now, a sentence each. ``marks`` are the words that caused a refusal, as they were typed, and ``technical`` the exact command and its folder.
 */
export type OpeningPlan = {
  readonly becomes: string | null;
  readonly checked: ReadonlyArray<string>;
  readonly locked: boolean;
  readonly marks: ReadonlyArray<string>;
  readonly name: string | null;
  readonly refused: string | null;
  readonly says: string | null;
  readonly signing: SigningOffer | null;
  readonly steps: ReadonlyArray<PlannedStep>;
  readonly technical: ReadonlyArray<Detail>;
  readonly turn: string | null;
  readonly warning: string | null;
  readonly was: string;
  readonly where: string;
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

/** One stretch of the task's route. ``says`` how it stands, or null. */
export type Part = {
  readonly here: boolean;
  readonly says: string | null;
  readonly title: string;
};

/** One project's part, by its name. ``refused`` says why it is left out, or null. */
export type PlannedStep = {
  readonly name: string;
  readonly refused: string | null;
};

/**
 * What the agent waits for: an answer to its questions, or a permission.
 *
 * A permission has ``line``, what the Mac names of what it is asked for, and ``choices``; a question has ``questions``, all answered in one sending. ``short`` are the words of the row its answers fold to.
 */
export type Prompt = {
  readonly choices: ReadonlyArray<Choice>;
  readonly kind: "question" | "permission";
  readonly line: string | null;
  readonly questions: ReadonlyArray<Asks>;
  readonly says: string;
  readonly short: string;
};

/** The answer to one question: its choices by number, own words, or both. */
export type Reply = {
  readonly choices: ReadonlyArray<number>;
  readonly other: string | null;
};

/** What the passkey gave, and the request it is for. */
export type RunSignature = {
  readonly authenticator_data: string;
  readonly client_data_json: string;
  readonly key_id: string;
  readonly request: string;
  readonly signature: string;
};

/** A turn alone: the yes to a plan, or "Go back" from the passkey. */
export type RunTurn = {
  readonly turn: string;
};

/** The last thing one of the two said in its conversation. */
export type Said = {
  readonly at: number;
  readonly by: "you" | "agent";
  readonly text: string;
};

/** A message. With ``about`` the text is what the user adds, and may be empty. */
export type Sending = {
  readonly about: About | null;
  readonly of: string;
  readonly text: string;
  readonly turn: string;
};

/**
 * What was sent from this device, and what became of it.
 *
 * ``of`` is the conversation it went to, where it is followed. ``text`` is what is typed there, the Mac's own sentence of a choice with it, and stands in the answer to the sending alone: the Mac keeps none, so a read has null. ``until`` is when it can no longer be undone, or null. ``back`` are the words of the button that takes it back, or null, and ``again`` says that it may be sent anew.
 */
export type Sent = {
  readonly again: boolean;
  readonly back: string | null;
  readonly id: string;
  readonly kind: "message" | "interrupt" | "question" | "permission";
  readonly of: string;
  readonly says: string;
  readonly state: "held" | "queued" | "due" | "typed" | "delivered" | "not_confirmed" | "refused" | "cancelled" | "dropped";
  readonly text: string | null;
  readonly tone: "plain" | "warn" | "bad";
  readonly until: number | null;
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

/** One thing to do about the task: its name, what it does, and its button. */
export type Step = {
  readonly action: Action;
  readonly says: string;
  readonly title: string;
};

/**
 * What stops the task: a house rule or a checkpoint, by its title.
 *
 * ``rule`` is its id, which goes back with the way that is chosen (``About``). ``found`` is null where what it found cannot be read now; an inspector's own words stand in it in quotation marks, whole sentences as they are drawn. ``ways`` is null where the engine did not say which there are. ``copies`` has an entry for each open way where ``Task.can_tell`` is false, and is empty where it is true.
 */
export type Stopped = {
  readonly copies: ReadonlyArray<Copied>;
  readonly follows: Follows | null;
  readonly found: string | null;
  readonly rule: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly title: string;
  readonly ways: Ways | null;
};

/** The wish that the agent stops what it does now. */
export type Stopping = {
  readonly of: string;
  readonly turn: string;
};

/**
 * One task, whole.
 *
 * ``says`` is whether anything is asked, and what comes if nothing is done; ``going`` is what goes on, a sentence each. ``stopped`` holds three at most and ``stopped_more`` how many there are beyond them. ``answer`` is the way to do what ``says`` asks for, drawn right under it, before all else: where the agent waits in its open conversation, and where its closed one can be reopened. It is null for anything else, where ``signoff`` opens what is asked, where the choice is among the ways of ``stopped``, and where ``says`` itself says what to do on the Mac. ``signoff`` opens the request that waits for the user, or is null. ``step`` is the suggested next step, or null, and never the same as ``answer``; ``more`` are the others. ``conversation`` is its key, null where there is none to open, which ``closed`` explains. ``route`` and ``far`` are null where the Mac cannot tell. ``can_tell`` says that a message to its agent can be sent from here now, else ``why_not``.
 */
export type Task = {
  readonly answer: Step | null;
  readonly can_tell: boolean;
  readonly closed: string | null;
  readonly conversation: string | null;
  readonly facts: ReadonlyArray<Detail>;
  readonly far: Far | null;
  readonly going: ReadonlyArray<string>;
  readonly key: string;
  readonly last: ReadonlyArray<Said>;
  readonly more: ReadonlyArray<Step>;
  readonly name: string;
  readonly project: string;
  readonly recent: ReadonlyArray<Happened>;
  readonly route: string | null;
  readonly says: string;
  readonly signoff: Opens | null;
  readonly step: Step | null;
  readonly stopped: ReadonlyArray<Stopped>;
  readonly stopped_more: number;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
  readonly tone: "plain" | "warn" | "bad";
  readonly why_not: string | null;
};

/**
 * One thing said, or the steps an agent took between two of them.
 *
 * ``text`` is as it was written, never markup; for ``steps`` it says how many, and ``steps`` holds a line for each. ``going`` says that the last of them is under way. ``cut`` says that a text was longer than what is here, or that the steps began further back.
 */
export type Turn = {
  readonly at: number;
  readonly by: "you" | "agent" | "steps";
  readonly cut: boolean;
  readonly going: boolean;
  readonly key: string;
  readonly steps: ReadonlyArray<string>;
  readonly text: string;
};

/** Taking back what was sent, while it has not gone out. */
export type Undoing = {
  readonly id: string;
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

export const getTask: Route<null, Task> = { method: "GET", path: "/api/v1/task" };

export const getConversation: Route<null, Conversation> = { method: "GET", path: "/api/v1/conversation" };

export const getConversationEarlier: Route<null, Earlier> = { method: "GET", path: "/api/v1/conversation/earlier" };

export const postConversationSend: Route<Sending, Sent> = { method: "POST", path: "/api/v1/conversation/send" };

export const postConversationStop: Route<Stopping, Sent> = { method: "POST", path: "/api/v1/conversation/stop" };

export const postConversationAnswer: Route<Answering, Sent> = { method: "POST", path: "/api/v1/conversation/answer" };

export const getConversationChoice: Route<null, Asked> = { method: "GET", path: "/api/v1/conversation/choice" };

export const postConversationChoice: Route<Choosing, Sent> = { method: "POST", path: "/api/v1/conversation/choice" };

export const postConversationUndo: Route<Undoing, Sent> = { method: "POST", path: "/api/v1/conversation/undo" };

export const getLeftovers: Route<null, Leftovers> = { method: "GET", path: "/api/v1/leftovers" };

export const getConversationNew: Route<null, NewTalk> = { method: "GET", path: "/api/v1/conversation/new" };

export const postConversationNewPlan: Route<Opening, OpeningPlan> = { method: "POST", path: "/api/v1/conversation/new/plan" };

export const postConversationNewOpen: Route<RunTurn, Opened> = { method: "POST", path: "/api/v1/conversation/new/open" };

export const getConversationNewOpened: Route<null, Opened> = { method: "GET", path: "/api/v1/conversation/new/opened" };

export const postConversationNewSign: Route<RunSignature, Opened> = { method: "POST", path: "/api/v1/conversation/new/sign" };

export const postConversationNewDecline: Route<RunTurn, Opened> = { method: "POST", path: "/api/v1/conversation/new/decline" };
