import { type FoundLines, type RulePlanned, getRulebookLines, postRulebookPlan } from "../entities/contract";
import { EMPTY, type RuleDeed, type RuleDraft, type RuleNamed, isFilled, isUntouched, planningOf } from "../entities/rule";
import { type Cancel, type Poll, type Problem, createWatched } from "../../../sdk/use-cases";
import { MOST, REST } from "./changing";
import { type Drafting, type DraftingPorts, type DraftingState, createDrafting } from "./drafting";

/** Milliseconds between two tries where nobody answers. */
const TRY = 5000;

/** The lines of the file that is typed which break the rule now. */
export interface Found {
  readonly lines: FoundLines | null;
  readonly looking: boolean;
  /** Why they could not be read just now. */
  readonly problem: Problem | null;
}

export interface RulingState<T> extends DraftingState<T, RuleDraft, RulePlanned> {
  readonly found: Found;
}

/** What is filled in on the sheet of one act on the house rules, one plan and one signature for all of it. */
export interface Ruling<T> extends Omit<Drafting<T, RuleDraft, RulePlanned>, "become" | "save" | "state"> {
  state(): RulingState<T>;
  /** Something was picked. With nothing in it, what stands there is asked about anew. */
  pick(more: Partial<RuleDraft>): void;
  /** The same for a field, asked about once the typing rests. */
  write(more: Partial<RuleDraft>): void;
  /** The yes, which the passkey is asked for next. */
  begin(): Promise<void>;
}

export interface RulingParts<T> extends DraftingPorts, RuleNamed {
  readonly act: RuleDeed;
  /** The reading of whoever opened the sheet, which goes on when the sheet is gone. */
  readonly lent: Poll<T>;
  readonly isOpen: (data: T) => boolean;
  /** The Mac has changed something: what else shows it should look again. */
  readonly onChanged: () => void;
}

const NONE: Found = { lines: null, looking: false, problem: null };

/** What is lent is neither begun nor ended by who borrows it. */
const borrowed = <T>(lent: Poll<T>): Poll<T> => ({ ...lent, start: () => undefined, stop: () => undefined });

export function createRuling<T>({ project, rule, act, lent, isOpen, onChanged, ...ports }: RulingParts<T>): Ruling<T> {
  const { reader, sender, clock } = ports;
  const named = { project, rule };
  const { become, save, ...drafting } = createDrafting<T, RuleDraft, RulePlanned>({
    ...ports,
    of: JSON.stringify([project, rule, act]),
    source: borrowed(lent),
    plan: (draft) => sender.send(postRulebookPlan, planningOf(named, act, draft), { most: MOST, changes: [] }),
    isOpen,
    isTouched: (draft) => !isUntouched(draft),
    isWhole: (draft) => isFilled(act, draft),
    onChanged,
  });
  const state = createWatched<RulingState<T>>({ ...drafting.state(), found: NONE });

  /** Counts the looks: an answer about another file is not shown. */
  let looks = 0;
  let next: Cancel | null = null;

  function find(rest: number): void {
    looks += 1;
    next?.();
    next = null;
    const { draft } = drafting.state();
    const path = draft?.line === true ? draft.path.trim() : "";
    state.set({ ...state.get(), found: { ...NONE, looking: path !== "" } });
    if (path === "" || rule === null) return;
    const mine = looks;
    if (rest === 0) void look(rule, path, mine);
    else next = clock.after(rest, () => void look(rule, path, mine));
  }

  async function look(of: string, path: string, mine: number): Promise<void> {
    const answer = await reader.read(getRulebookLines, { query: { project, id: of, path } });
    if (mine !== looks) return;
    if (answer.ok) return state.set({ ...state.get(), found: { ...NONE, lines: answer.data } });
    state.set({ ...state.get(), found: { ...NONE, problem: answer.problem } });
    // The rule may be gone, or nobody can read it: its own screen says so.
    if (answer.problem.kind === "refused") void lent.wake();
    next = clock.after(TRY, () => void look(of, path, mine));
  }

  drafting.watch(() => {
    const was = state.get();
    const now = drafting.state();
    state.set({ ...was, ...now });
    // What is read of the file was read before the change came to nothing.
    if (now.why !== null && now.why !== was.why) find(0);
  });

  function fill(more: Partial<RuleDraft>, rest: number): void {
    const isOther = more.path !== undefined || more.line !== undefined;
    become((_, draft) => ({ ...EMPTY, ...draft, ...more, ...(isOther ? { mark: null } : {}) }), rest);
    if (isOther) find(rest);
  }

  return {
    ...drafting,
    state: state.get,
    watch: state.watch,
    start() {
      drafting.start();
      find(0);
    },
    stop() {
      looks += 1;
      next?.();
      drafting.stop();
    },
    pick: (more) => fill(more, 0),
    write: (more) => fill(more, REST),
    begin: save,
  };
}
