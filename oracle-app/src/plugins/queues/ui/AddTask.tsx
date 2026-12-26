"use client";

import { type ReactNode, type RefObject, useEffect, useId, useRef, useState, useSyncExternalStore } from "react";
import {
  Act, Button, Field, Line, PasskeyStep, Sheet, Step, Warning, classes, createKept, tintOf, useActionState, useAfterAction, useBusy,
  useFocusHeld, useHost, usePasskey, useRunning, useSender, wordsOfProblem,
} from "../../../sdk";
import type { Adding, AddingPlan } from "../entities/contract";
import { pressOf, shortOf } from "../entities/wanted";
import { type AddingOne, type AddingState, createAdding, isOpen, isTooLong } from "../use-cases/adding";
import { AddPlace } from "./AddPlace";
import styles from "./AddTask.module.css";
import { type ChooserProps, PickList, ProjectList } from "./Choosing";
import { Lock } from "./Lock";
import { WORDS, unbroken, wordsOfNotAdded } from "./words";

const SAID = WORDS.adding;

/** What is typed and not on the line yet outlives a reload of this tab, once the Mac found nothing private in it. */
const KEPT = createKept("oracle.adding");

/** The underlined words of the one sentence. */
type Word = keyof typeof SAID.which;

/** What a tapped word opens in the sheet's place: a table and no question of words. */
const CHOOSERS: Record<Word, (props: ChooserProps) => ReactNode> = {
  project: ProjectList,
  place: AddPlace,
  route: ({ data, wanted, adding, onBack }) => (
    <PickList of={data.route} was={wanted.route} onTake={(route) => adding.pick({ route })} onBack={onBack} />
  ),
  model: ({ data, wanted, adding, onBack }) => (
    <PickList of={data.model} was={wanted.model} onTake={(model) => adding.pick({ model })} onBack={onBack} />
  ),
  effort: ({ data, wanted, adding, onBack }) => (
    <PickList of={data.effort} was={wanted.effort} onTake={(effort) => adding.pick({ effort })} onBack={onBack} />
  ),
};

interface AddTaskProps {
  /** Whose screen it is opened on. Another one can be picked. */
  readonly project: string;
  readonly onClose: () => void;
  /** A task was put on a line, so what shows it should look again. */
  readonly onChanged: () => void;
}

/** A new task, words first and the rest one sentence (board 26 B). */
export function AddTask({ project, onClose, onChanged }: AddTaskProps) {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [adding] = useState(() => createAdding({ project, reader, sender, clock, passkey, busy, kept: KEPT, onChanged }));
  useRunning(adding);
  // However the sheet is left, a passkey still asked for would hold up the next change.
  useEffect(() => adding.leave, [adding]);
  const state = useSyncExternalStore(adding.watch, adding.state, adding.state);
  useBusy(state.wanted.words !== "" || state.run !== null);
  /** The word whose choices are open, and the one that has the keyboard back. */
  const [open, setOpen] = useState<Word | null>(null);
  const [last, setLast] = useState<Word | null>(null);

  const { data, run, wanted } = state;
  // Only the project can be picked while nothing can be put on the line of this one.
  const word = run === null && data !== null && (open === "project" || isOpen(state)) ? open : null;
  const step = stepOf(state);
  const at = data?.projects.find(({ key }) => key === wanted.project);
  return (
    <Sheet
      over={step === "done" ? at !== undefined && <strong className={classes(styles.project, tintOf(at.tint))}>{at.name}</strong> : SAID.over}
      title={word === null ? TITLES[step] : SAID.which[word]}
      onClose={onClose}
    >
      <Step name={word ?? step}>
        {word !== null && data !== null ? (
          <Chooser
            word={word}
            data={data}
            wanted={wanted}
            adding={adding}
            onBack={() => {
              setOpen(null);
              setLast(word);
            }}
          />
        ) : (
          <Now
            state={state}
            adding={adding}
            last={last}
            onWord={setOpen}
            onAdd={() => {
              setLast(null);
              void adding.add();
            }}
            onClose={onClose}
          />
        )}
      </Step>
    </Sheet>
  );
}

function Chooser({ word, ...props }: ChooserProps & { readonly word: Word }) {
  const Choices = CHOOSERS[word];
  return <Choices {...props} />;
}

/** What the sheet shows: what is wanted, the passkey, the moment after it, or that it is on the line. */
type StepName = "fill" | "sign" | "write" | "done";

const TITLES: Record<StepName, string> = { fill: SAID.title, sign: SAID.signature, write: SAID.signature, done: SAID.there };

function stepOf({ run, change, signing }: AddingState): StepName {
  if (change?.state === "done") return "done";
  if (run?.locked !== true) return "fill";
  // Once it is signed there is no way back.
  return signing === "signed" ? "write" : "sign";
}

interface FillProps {
  readonly state: AddingState;
  readonly adding: AddingOne;
  readonly last: Word | null;
  readonly onWord: (word: Word) => void;
  readonly onAdd: () => void;
}

function Now({ onClose, ...props }: FillProps & { readonly onClose: () => void }) {
  const { state, adding } = props;
  const { change, run } = state;
  const how = change?.state === "working" ? change.says : null;
  switch (stepOf(state)) {
    case "done":
      return <After state={state} adding={adding} onClose={onClose} />;
    case "write":
      return (
        <>
          <p role="status">{how}</p>
          <Button main disabled>
            {SAID.wait}
          </Button>
        </>
      );
    case "sign":
      return (
        <PasskeyStep state={state} onSign={() => void adding.sign()} onBack={adding.goBack}>
          <p>{SAID.signs(run?.title ?? "")}</p>
          <p role="status" className={styles.how}>
            {how}
          </p>
        </PasskeyStep>
      );
    case "fill":
      return <Fill {...props} />;
  }
}

// -- what is wanted ----------------------------------------------------------------------

function Fill({ state, adding, last, onWord, onAdd }: FillProps) {
  const held = useFocusHeld();
  const { data, problem, isRead, wanted, marks } = state;
  const refused = problem?.kind === "refused" ? problem.says : null;
  const first = refused ?? (data !== null && isRead ? unbroken(data.says) : null);
  if (data === null || (isRead && data.project === null)) {
    return <p role="status">{first ?? (problem === null ? WORDS.readingStop : wordsOfProblem(problem, state.failures))}</p>;
  }
  // The Mac has said that nothing can be put there. While it is asked, the button waits.
  const isClosed = refused !== null || (isRead && data.unread !== null);
  return (
    <div {...held} className={styles.fill}>
      <p role="status">{first ?? WORDS.readingStop}</p>
      <Field long whole label={SAID.field} value={wanted.words} onChange={adding.write} most={data.most} marks={marks} />
      <Sentence data={data} state={state} last={last} onWord={onWord} />
      <Said state={state} />
      {!isClosed && <Put state={state} onAdd={onAdd} />}
      {isOpen(state) && data.then !== null && <p className={styles.dim}>{unbroken(data.then)}</p>}
    </div>
  );
}

interface SentenceProps {
  readonly data: Adding;
  readonly state: AddingState;
  readonly last: Word | null;
  readonly onWord: (word: Word) => void;
}

/** All but the words themselves. Before the line can be read, and where it cannot, it has the project alone. */
function Sentence({ data, state, last, onWord }: SentenceProps) {
  const hint = useId();
  const { wanted, run } = state;
  const { joints, places } = SAID;
  const hasAll = isOpen(state);
  const canMove = data.projects.some(({ key, unread }) => key !== wanted.project && unread === null);
  const name = data.projects.find(({ key }) => key === wanted.project)?.name;
  const { word, then } = places[wanted.place];
  const said = (which: Word, says: string) => (
    <Tapped hint={hint} says={says} hasKeyboard={which === last} disabled={run !== null} onTap={() => onWord(which)} />
  );
  return (
    <div className={styles.rest}>
      <p className={styles.sentence}>
        {joints.in}
        {hasAll || canMove ? said("project", name ?? "") : <strong>{name}</strong>}
        {hasAll && (
          <>
            {joints.place}
            {said("place", word(wanted.after?.title ?? ""))}
            {then}
            {joints.route}
            {said("route", shortOf(data.route, wanted.route))}
            {joints.model}
            {said("model", shortOf(data.model, wanted.model))}
            {joints.effort}
            {said("effort", shortOf(data.effort, wanted.effort))}
          </>
        )}
        {joints.end}
      </p>
      {(hasAll || canMove) && (
        <p id={hint} className={styles.dim}>
          {SAID.change}
        </p>
      )}
    </div>
  );
}

interface TappedProps {
  readonly says: string;
  readonly hint: string;
  /** Its choices were open, so it has the keyboard again. */
  readonly hasKeyboard: boolean;
  readonly disabled: boolean;
  readonly onTap: () => void;
}

function Tapped({ says, hint, hasKeyboard, disabled, onTap }: TappedProps) {
  const word: RefObject<HTMLButtonElement | null> = useRef(null);
  // After the step, which takes the keyboard for itself when it is drawn.
  useEffect(() => {
    if (hasKeyboard) word.current?.focus();
  }, [hasKeyboard]);
  return (
    <button ref={word} type="button" className={styles.word} aria-describedby={hint} disabled={disabled} onClick={onTap}>
      {says}
    </button>
  );
}

/** Why it is not on the line, and how it goes on: each sentence once, whoever says it. */
function Said({ state }: { state: AddingState }) {
  const { why, unsure, wentBack, unplanned, problem, failures, plan, change, data } = state;
  const unread = unplanned ?? (problem?.kind === "refused" ? null : problem);
  const bad = new Set([
    why === null ? null : wordsOfNotAdded(why),
    unsure ? SAID.unsure : null,
    unread === null ? null : wordsOfProblem(unread, unplanned === null ? failures : 1),
    plan?.refused ?? null,
    data !== null && isTooLong(state) ? SAID.tooLong(data.most) : null,
  ]);
  return (
    <div role="status" className={styles.said}>
      {wentBack !== null && <p>{wentBack}</p>}
      {[...bad].map((says) => says !== null && <p key={says} className={styles.bad}>{says}</p>)}
      {change?.state === "working" && !unsure && <p>{change.says}</p>}
    </div>
  );
}

/** What the plan asks for, and the one button; where no passkey can be asked for, the line for the Mac in its place. */
function Put({ state: { plan, planning, isRead, run }, onAdd }: { state: AddingState; onAdd: () => void }) {
  const passkey = usePasskey();
  const [reason, careful] = [useId(), useId()];
  const press = pressOf(plan, planning || run !== null || !isRead, passkey.can());
  return (
    <>
      {plan !== null && plan.says !== null && (
        <p role="status" className={styles.reason}>
          <Lock says={null} />
          <span id={reason}>{plan.says}</span>
        </p>
      )}
      {plan !== null && plan.warning !== null && <Warning id={careful} says={plan.warning} />}
      {press === "at-the-mac" ? (
        <AtTheMac signing={plan?.signing ?? null} />
      ) : (
        <Button main disabled={press !== "add"} aria-describedby={`${careful} ${reason}`} onClick={onAdd}>
          {press === "wait" ? SAID.wait : SAID.put}
        </Button>
      )}
    </>
  );
}

function AtTheMac({ signing }: { signing: AddingPlan["signing"] }) {
  return (
    <div className={styles.said}>
      <p className={styles.bad}>{signing?.why_not ?? SAID.noPasskeys}</p>
      {signing !== null && (
        <>
          <p>{SAID.atTheMac}</p>
          <Line line={signing.line} />
        </>
      )}
    </div>
  );
}

// -- once it is on the line --------------------------------------------------------------

const PROJECT = "project";

/** It asks first, so nothing here opens a stop. */
const NO_STOP = () => undefined;

function After({ state: { change, stop, off, wanted }, adding, onClose }: Pick<FillProps, "state" | "adding"> & { readonly onClose: () => void }) {
  const { navigation } = useHost();
  const action = useActionState();
  useAfterAction(() => {
    // Taken off, there is nothing left to say of it here.
    if (action.step === "done" && action.job.ok !== false) onClose();
    else adding.wake();
  });
  return (
    <>
      <div role="status" className={styles.said}>
        <p className={styles.stands}>{change?.says}</p>
        {change !== null && change.holds !== null && <p>{unbroken(change.holds)}</p>}
      </div>
      <div className={styles.buttons}>
        <Button main onClick={onClose}>
          {SAID.done}
        </Button>
        {/* In this sheet's place: Back leads to the line, and not to a sheet with nothing in it. */}
        {stop !== null && <Button onClick={() => navigation.instead(PROJECT, { project: wanted.project, stop })}>{SAID.show}</Button>}
        {off !== null && <Act action={off} onStop={NO_STOP} />}
      </div>
    </>
  );
}
