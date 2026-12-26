"use client";

import { type ReactNode, useEffect, useId, useState, useSyncExternalStore } from "react";
import {
  Button,
  Choice,
  Choices,
  Exact,
  Field,
  Heard,
  type Poll,
  Sheet,
  Step,
  Technical,
  Warning,
  createKept,
  useBusy,
  useHost,
  usePasskey,
  useRunning,
  useSender,
  wordsOfProblem,
} from "../../../sdk";
import type { Detail, Rule, RuleAct, RuleHold, Rulebook } from "../entities/contract";
import { EMPTY, type RuleDeed, type RuleDraft, movedOf, newTo, placesTyped } from "../entities/rule";
import type { House } from "../use-cases/house";
import { type Found, type Ruling, type RulingParts, type RulingState, createRuling } from "../use-cases/ruling";
import { After, Plan, Signature, stepOf } from "./Change";
import { ExactLines } from "./ExactLines";
import styles from "./Rules.module.css";
import { WORDS } from "./words";

const SAID = WORDS.rules;

/** What is typed and not signed outlives a reload of this tab, of one act on one rule at a time. */
const KEPT = createKept("oracle.house-rule");

/** What the fields of a sheet are given. */
interface Filling extends Pick<Ruling<never>, "pick" | "write"> {
  readonly draft: RuleDraft;
  readonly found: Found;
}

interface SheetOver {
  readonly onClose: () => void;
}

// -- one of the four things to a rule --------------------------------------------------

interface RuleSheetProps extends SheetOver {
  readonly rule: Rule;
  readonly act: RuleAct;
  readonly reading: Poll<Rule>;
  readonly onChanged: () => void;
  /** The rule was removed, so its screen is left. */
  readonly onGone: () => void;
}

interface FieldsProps extends Filling {
  readonly rule: Rule;
  readonly about: string;
}

/** What the sheet of one act has of its own. */
interface OwnSheet {
  readonly Fields: (props: FieldsProps) => ReactNode;
  /** There is no rule once it is done, so "Done" leaves its screen. */
  readonly endsIt: boolean;
  /** It is dangerous whatever is filled in, so its sheet begins with the warning and has a way back beside the yes. */
  readonly warnsFirst: boolean;
}

/** What each act has to be filled in with (board 30), and what else is its own: a table and no question of acts. */
const FIELDS: Record<RuleAct["id"], OwnSheet> = {
  pass: { Fields: PassFields, endsIt: false, warnsFirst: false },
  hold: { Fields: HoldFields, endsIt: false, warnsFirst: false },
  words: { Fields: WordsFields, endsIt: false, warnsFirst: false },
  remove: { Fields: RemoveFields, endsIt: true, warnsFirst: true },
};

export function RuleSheet({ rule, act: { id, title, about, warning, why_not }, reading, onClose, onChanged, onGone }: RuleSheetProps) {
  const { Fields, endsIt, warnsFirst } = FIELDS[id];
  return (
    <RulingSheet
      parts={{ project: rule.project, rule: rule.id, act: id, lent: reading, isOpen: (now: Rule) => isOpenTo(now, id), onChanged }}
      over={rule.title}
      title={title}
      warning={warning}
      closed={why_not}
      technical={rule.technical}
      onClose={onClose}
      onDone={endsIt ? onGone : onClose}
      warnsFirst={warnsFirst}
    >
      {(filling) => <Fields rule={rule} about={about} {...filling} />}
    </RulingSheet>
  );
}

const isOpenTo = ({ acts }: Rule, act: RuleAct["id"]) => acts.some((one) => one.id === act && one.why_not === null);

function PassFields({ rule: { one_line }, about, draft, found, pick, write }: FieldsProps) {
  return (
    <>
      {one_line ? (
        <Choices rows question={about} picked={[draft.line ? "line" : "file"]} onPick={([how]) => pick({ line: how === "line" })}>
          <Choice value="file" title={SAID.oneFile} />
          <Choice value="line" title={SAID.oneLine}>
            {SAID.oneLineMore}
          </Choice>
        </Choices>
      ) : (
        <p>{about}</p>
      )}
      <Field label={SAID.file} hint={SAID.fileHint} value={draft.path} onChange={(path) => write({ path })} />
      {draft.line && <Lines found={found} picked={draft.mark} onPick={(mark) => pick({ mark })} />}
      <Why draft={draft} write={write} hint={SAID.passHint} />
    </>
  );
}

/** The lines of the file that break the rule now, one choice for each text. */
function Lines({ found: { lines, looking, problem }, picked, onPick }: { found: Found; picked: string | null; onPick: (mark: string) => void }) {
  return (
    <>
      {lines !== null && lines.lines.length > 0 && (
        <Choices rows question={SAID.whichLine} picked={picked === null ? [] : [picked]} onPick={([mark]) => mark !== undefined && onPick(mark)}>
          {lines.lines.map(({ at, text, mark }) => (
            <Choice key={mark} value={mark} title={SAID.at(at)}>
              <code>
                <Exact>{text}</Exact>
              </code>
            </Choice>
          ))}
        </Choices>
      )}
      <p role="status" className={styles.dim}>
        {looking ? SAID.looking : problem !== null ? wordsOfProblem(problem) : lines?.says}
      </p>
    </>
  );
}

function HoldFields({ rule: { holds }, about, draft, pick, write }: FieldsProps) {
  const now = holds.find((one) => one.now)?.level ?? null;
  return (
    <>
      <Levels question={SAID.how} holds={holds} picked={draft.level ?? now} onPick={(level) => pick({ level })} />
      <Why draft={draft} write={write} />
      <p>{about}</p>
    </>
  );
}

function WordsFields({ rule, about, draft, write }: FieldsProps) {
  const stands = placesTyped(rule);
  const { gone, come } = movedOf(rule.places, draft.places ?? stands);
  return (
    <>
      <p>{about}</p>
      <Field long label={SAID.text} value={draft.asks ?? rule.asks} onChange={(asks) => write({ asks: newTo(rule.asks, asks) })} />
      <Field label={SAID.places} hint={SAID.placesHint} value={draft.places ?? stands} onChange={(places) => write({ places: newTo(stands, places) })} />
      {gone.length > 0 && <p>{SAID.gone(gone)}</p>}
      {come.length > 0 && <p>{SAID.come(come)}</p>}
      <Why draft={draft} write={write} />
      {draft.asks !== null && (
        <p className={styles.was}>
          <Heard>{SAID.before} </Heard>
          <s>{rule.asks}</s>
        </p>
      )}
    </>
  );
}

function RemoveFields({ about, draft, write }: FieldsProps) {
  return (
    <>
      <p>{about}</p>
      <Why draft={draft} write={write} />
    </>
  );
}

const Why = ({ draft, write, hint }: Pick<Filling, "draft" | "write"> & { hint?: string }) => (
  <Field long label={SAID.why} hint={hint} value={draft.reason} onChange={(reason) => write({ reason })} />
);

interface LevelsProps {
  readonly question: string;
  readonly holds: readonly RuleHold[];
  readonly picked: RuleHold["level"] | null;
  readonly onPick: (level: RuleHold["level"]) => void;
}

/** The ways a rule can hold. One that is not open says why and has no ring. */
function Levels({ question, holds, picked, onPick }: LevelsProps) {
  return (
    <Choices rows question={question} picked={picked === null ? [] : [picked]} onPick={([level]) => onPick(level as RuleHold["level"])}>
      {holds.map(({ level, says, more, now, why_not }) =>
        why_not === null ? (
          <Choice key={level} value={level} title={says} mark={now ? WORDS.now : undefined}>
            {more ?? undefined}
          </Choice>
        ) : (
          <p key={level} className={styles.closed}>
            <span>{says}</span> <span className={styles.dim}>{why_not}</span>
          </p>
        ),
      )}
    </Choices>
  );
}

// -- a new one ---------------------------------------------------------------------------

interface AddSheetProps extends SheetOver {
  readonly book: Rulebook;
  readonly project: string;
  readonly house: House;
}

export function AddSheet({ book: { adding, projects, technical }, project, house, onClose }: AddSheetProps) {
  return (
    <RulingSheet
      parts={{ project, rule: null, act: "add", lent: house, isOpen: isOpenToMore, onChanged: () => undefined }}
      over={projects.find(({ key }) => key === project)?.name}
      title={SAID.add}
      warning={adding?.warning ?? null}
      closed={adding?.why_not ?? null}
      technical={technical}
      onClose={onClose}
      onDone={onClose}
    >
      {({ draft, pick, write }) => (
        <>
          <p>{SAID.addAbout}</p>
          <Field label={SAID.name} value={draft.title} onChange={(title) => write({ title })} />
          <Field long label={SAID.asks} value={draft.asks ?? ""} onChange={(asks) => write({ asks })} />
          <Field label={SAID.places} hint={SAID.placesHint} value={draft.places ?? ""} onChange={(places) => write({ places })} />
          <Levels question={SAID.level} holds={adding?.holds ?? []} picked={draft.level} onPick={(level) => pick({ level })} />
          <Why draft={draft} write={write} />
          <p>{SAID.addKind}</p>
        </>
      )}
    </RulingSheet>
  );
}

const isOpenToMore = ({ adding }: Rulebook) => adding !== null && adding.why_not === null;

// -- what they have in common -------------------------------------------------------------

interface RulingSheetProps<T> extends SheetOver {
  readonly parts: Pick<RulingParts<T>, "project" | "rule" | "act" | "lent" | "isOpen" | "onChanged">;
  readonly over: string | undefined;
  readonly title: string;
  /** What can go wrong, from the moment it is open. */
  readonly warning: string | null;
  /** Why it cannot be done, where that came while it was open. */
  readonly closed: string | null;
  readonly technical: readonly Detail[];
  /** After a change that was made. */
  readonly onDone: () => void;
  readonly warnsFirst?: boolean;
  readonly children: (filling: Filling) => ReactNode;
}

function useRuling<T>(parts: RulingSheetProps<T>["parts"]): readonly [Ruling<T>, RulingState<T>] {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [ruling] = useState(() => createRuling<T>({ ...parts, reader, sender, clock, passkey, busy, kept: KEPT }));
  useRunning(ruling);
  // However the sheet is left, a passkey still asked for would hold up the next change.
  useEffect(() => ruling.leave, [ruling]);
  const state = useSyncExternalStore(ruling.watch, ruling.state, ruling.state);
  useBusy(state.draft !== null || state.run !== null);
  return [ruling, state];
}

/** One change of the house rules: what is filled in, the passkey, and what came of it. */
function RulingSheet<T>({ parts, over, title, warning, closed, technical, onClose, onDone, warnsFirst = false, children }: RulingSheetProps<T>) {
  const [ruling, state] = useRuling(parts);
  const { run, change, problem } = state;
  const step = stepOf(state);
  // The rule is gone or cannot be read, and its screen says so in the place of this.
  if (step === "pick" && problem?.kind === "refused") return null;
  const after = (then: () => void) => () => {
    ruling.leave();
    then();
  };
  const isSigning = step === "sign" && run !== null;
  return (
    <Sheet over={isSigning ? run.title : over} title={isSigning ? WORDS.signature : title} onClose={after(onClose)}>
      <Step name={step}>
        {step === "done" && change !== null && <After change={change} onDone={after(onDone)} />}
        {isSigning && (
          <Signature state={state} onSign={() => void ruling.sign()} onBack={ruling.goBack}>
            <p>{SAID.kept}</p>
            <ExactLines plan={run} />
          </Signature>
        )}
        {step === "pick" && (
          <Fill
            ruling={ruling}
            state={state}
            act={parts.act}
            warning={warning}
            warnsFirst={warnsFirst}
            closed={closed}
            technical={technical}
            onBack={after(onClose)}
          >
            {children}
          </Fill>
        )}
      </Step>
    </Sheet>
  );
}

interface FillProps<T> extends Pick<RulingSheetProps<T>, "warning" | "closed" | "technical" | "children"> {
  readonly ruling: Ruling<T>;
  readonly state: RulingState<T>;
  readonly act: RuleDeed;
  readonly warnsFirst: boolean;
  readonly onBack: () => void;
}

function Fill<T>({ ruling, state, act, warning, warnsFirst, closed, technical, onBack, children }: FillProps<T>) {
  const careful = useId();
  if (closed !== null) return <p role="status">{closed}</p>;
  const { plan, draft, found } = state;
  const says = plan === null ? warning : plan.warning;
  const isRefused = plan !== null && plan.refused !== null;
  return (
    <form
      className={styles.step}
      onSubmit={(event) => {
        // What is signed gets a tap of its own, and not Return in a field.
        event.preventDefault();
      }}
    >
      {warnsFirst && says !== null && <Warning id={careful} says={says} />}
      {children({ draft: draft ?? EMPTY, found, pick: ruling.pick, write: ruling.write })}
      <Plan
        state={state}
        onSave={() => void ruling.begin()}
        signs={SAID.sign[act]}
        warning={warning}
        {...(warnsFirst ? { warnedBy: careful } : {})}
      />
      {isRefused && <Button onClick={() => ruling.pick({})}>{WORDS.tryAgain}</Button>}
      {warnsFirst && <Button onClick={onBack}>{WORDS.goBack}</Button>}
      <ExactLines plan={plan} />
      {isRefused && <Technical details={technical} />}
    </form>
  );
}
