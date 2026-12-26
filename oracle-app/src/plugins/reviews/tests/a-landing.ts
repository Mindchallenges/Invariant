import type { Answer } from "../../../sdk/entities";
import type { Inspections, Landing } from "../entities/contract";
import recorded from "./recorded.json";

/** Answers recorded from the engine (tests/inspections_page.py), over projects that do not exist. */
export const LISTS = recorded.lists as unknown as Record<keyof typeof recorded.lists, Inspections>;
export const LANDINGS = recorded.landings as unknown as Record<keyof typeof recorded.landings, Landing>;
/** What the host's sheet is told: the question, the one for a note with something private in it, and how it went. */
export const { asks: ASKS, private: PRIVATE, done: DONE } = recorded.sheet;

export const good = <T>(data: T): Answer<T> => ({ ok: true, data });
export const UNREACHED: Answer<never> = { ok: false, problem: { kind: "unreached" } };
const refused = (says: string, status: number): Answer<never> => ({ ok: false, problem: { kind: "refused", says, status } });
export const GONE = refused(recorded.refused.gone, 404);
export const UNREAD = refused(recorded.refused.unread, 503);

export const { landing: ID } = LANDINGS.whole;
/** The first finding that can be sent back, and the key it goes by. */
export const { rule: RULE, back: BACK } = LANDINGS.whole.groups[1]!.findings[0]!;
