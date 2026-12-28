"use client";

import { useEffect, useId, useRef, useState, useSyncExternalStore } from "react";
import {
  Button, Field, Line, PasskeyStep, Sheet, Step, TapRow, Technical, classes, createKept, tintOf, useBusy, useFocusHeld, useHost, usePasskey,
  useRunning, useSender, wordsOfProblem,
} from "../../../sdk";
import type { NewTalk, OpeningPlan } from "../entities/contract";
import { type End, endOf, isNothing, messageOf, modelOf, pressOf } from "../entities/wanted-talk";
import { type OpeningOne, type OpeningState, createOpening, isOpen, isTooLong } from "../use-cases/opening";
import { Lock } from "./Lock";
import styles from "./NewConversation.module.css";
import { PickModel } from "./PickModel";
import { WORDS, wordsOfNotOpened } from "./words";

const SAID = WORDS.opening;
const CONVERSATION = "conversation";

/** What is typed and not open yet outlives a reload of this tab, once the Mac found nothing private in it. */
const KEPT = createKept("oracle.opening");

interface NewConversationProps {
  /** Whose screen it is opened on. No other can be picked. */
  readonly project: string;
  readonly onClose: () => void;
}

/** A conversation opened by hand (board 26). */
export function NewConversation({ project, onClose }: NewConversationProps) {
  const { reader, clock, busy } = useHost();
  const [sender, passkey] = [useSender(), usePasskey()];
  const [opening] = useState(() => createOpening({ project, reader, sender, clock, passkey, busy, kept: KEPT }));
  useRunning(opening);
  // However the sheet is left, a passkey still asked for would hold up the next change.
  useEffect(() => opening.leave, [opening]);
  const state = useSyncExternalStore(opening.watch, opening.state, opening.state);
  useBusy(!isNothing(state.wanted) || state.run !== null);
  const [isPicking, setPicking] = useState(false);
  /** The choices were open, so their row has the keyboard again. */
  const [wasPicking, setWasPicking] = useState(false);

  const { data } = state;
  const step = stepOf(state);
  if (isPicking && step === "fill" && data !== null && isOpen(state)) {
    return (
      <Sheet over={SAID.over} title={SAID.whichModel} onClose={onClose}>
        <Step name="model">
          <PickModel
            data={data}
            was={state.wanted.model}
            onTake={opening.pick}
            onBack={() => {
              setPicking(false);
              setWasPicking(true);
            }}
          />
        </Step>
      </Sheet>
    );
  }
  return (
    <Sheet over={step === "end" && data !== null ? <Whose data={data} /> : SAID.over} title={titleOf(step, state)} onClose={onClose}>
      <Step name={step}>
        {step === "fill" && (
          <Fill
            state={state}
            opening={opening}
            hasRow={wasPicking}
            onModel={() => setPicking(true)}
            onOpen={() => {
              setWasPicking(false);
              void opening.open();
            }}
            onClose={onClose}
          />
        )}
        {step === "sign" && <Sign state={state} opening={opening} />}
        {step === "open" && <BeingOpened state={state} />}
        {step === "end" && <After state={state} onClose={onClose} />}
      </Step>
    </Sheet>
  );
}

const Whose = ({ data: { name, tint } }: { data: NewTalk }) => <strong className={classes(styles.project, tintOf(tint))}>{name}</strong>;

/** What the sheet shows: what is wanted, the passkey, the moment after it, or what became of it. */
type StepName = "fill" | "sign" | "open" | "end";

function stepOf({ run, change, signing }: OpeningState): StepName {
  if (change?.state === "done") return "end";
  if (run?.locked !== true) return "fill";
  // Once it is signed there is no way back, also where nobody said that the signature arrived.
  return signing === "signed" || (signing !== "ready" && change?.state === "working") ? "open" : "sign";
}

/** A title for each way it can stand, and what can be done: a table and no question of states. */
const ENDS: Record<End, { readonly title: string; readonly open: "now" | "later" | "never" }> = {
  there: { title: SAID.ends.there, open: "now" },
  "looked-for": { title: SAID.ends["looked-for"], open: "later" },
  unseen: { title: SAID.ends.unseen, open: "never" },
};

function titleOf(step: StepName, state: OpeningState): string {
  if (step === "end") return ENDS[endOf(state)].title;
  return step === "fill" ? SAID.title : SAID.signature;
}

// -- what is wanted ----------------------------------------------------------------------

interface FillProps {
  readonly state: OpeningState;
  readonly opening: OpeningOne;
  /** The row Model has the keyboard. */
  readonly hasRow: boolean;
  readonly onModel: () => void;
  readonly onOpen: () => void;
  readonly onClose: () => void;
}

function Fill({ state, opening, hasRow, onModel, onOpen, onClose }: FillProps) {
  const held = useFocusHeld();
  const { data, problem, failures, wanted, marks, run } = state;
  if (problem?.kind === "refused") return <p role="status">{problem.says}</p>;
  if (data === null) return <p role="status">{problem === null ? SAID.reading : wordsOfProblem(problem, failures)}</p>;
  return (
    <div {...held} className={styles.fill}>
      <p role="status">{data.says}</p>
      <p>
        <Whose data={data} />
      </p>
      {data.unread === null && (
        <>
          <Field label={SAID.name} value={wanted.name} onChange={(name) => opening.write({ name })} most={data.most_name} marks={marks} />
          <Field
            long
            whole
            label={SAID.message}
            hint={SAID.hint}
            value={wanted.words}
            onChange={(words) => opening.write({ words })}
            most={data.most}
            marks={marks}
          />
          <ModelRow says={modelOf(data.models, wanted)} hasKeyboard={hasRow} disabled={run !== null} onTap={onModel} />
          <Looked state={state} />
          <Said state={state} most={data.most} />
          <Put state={state} onOpen={onOpen} />
          <Button onClick={onClose}>{SAID.goBack}</Button>
        </>
      )}
    </div>
  );
}

interface ModelRowProps {
  readonly says: string;
  readonly hasKeyboard: boolean;
  readonly disabled: boolean;
  readonly onTap: () => void;
}

function ModelRow({ says, hasKeyboard, disabled, onTap }: ModelRowProps) {
  const box = useRef<HTMLDivElement>(null);
  // After the step, which takes the keyboard for itself when it is drawn.
  useEffect(() => {
    if (hasKeyboard) box.current?.querySelector("button")?.focus();
  }, [hasKeyboard]);
  return (
    <div ref={box}>
      <TapRow title={SAID.model} under={says} disabled={disabled} onTap={onTap} />
    </div>
  );
}

/** What was looked at. While the next is asked for its place stays, empty: what was so of the name before is said of no other. */
function Looked({ state: { plan, looked } }: { state: OpeningState }) {
  if (looked === null || looked.checked.length + looked.technical.length === 0) return null;
  const isOld = plan === null;
  return (
    <div className={classes(styles.looked, isOld && styles.old)} aria-hidden={isOld || undefined}>
      {looked.checked.length > 0 && (
        <ul aria-label={SAID.looked} className={styles.checked}>
          {looked.checked.map((says) => (
            <li key={says}>{says}</li>
          ))}
        </ul>
      )}
      <Technical title={SAID.technical} copies={SAID.command} details={looked.technical} />
    </div>
  );
}

/** Why it is not open, and how it goes on: each sentence once, whoever says it. */
function Said({ state, most }: { state: OpeningState; most: number }) {
  const { why, unsure, wentBack, unplanned, problem, failures, plan, change } = state;
  const unread = unplanned ?? problem;
  const bad = new Set([
    why === null ? null : wordsOfNotOpened(why),
    unsure ? SAID.unsure : null,
    unread === null ? null : wordsOfProblem(unread, unplanned === null ? failures : 1),
    plan?.refused ?? null,
    isTooLong(state) ? SAID.tooLong(most) : null,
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
function Put({ state: { plan, planning, run }, onOpen }: { state: OpeningState; onOpen: () => void }) {
  const passkey = usePasskey();
  const reason = useId();
  const press = pressOf(plan, planning || run !== null, passkey.can());
  return (
    <>
      <div role="status" className={styles.said}>
        {plan !== null && plan.says !== null && (
          <p className={styles.reason}>
            <Lock says={null} />
            <span id={reason}>{plan.says}</span>
          </p>
        )}
      </div>
      {press === "at-the-mac" ? (
        <AtTheMac signing={plan?.signing ?? null} />
      ) : (
        <Button main disabled={press !== "open"} aria-describedby={reason} onClick={onOpen}>
          {press === "wait" ? SAID.wait : SAID.open}
        </Button>
      )}
    </>
  );
}

function AtTheMac({ signing }: { signing: OpeningPlan["signing"] }) {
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

// -- the passkey -------------------------------------------------------------------------

function Sign({ state, opening }: { state: OpeningState; opening: OpeningOne }) {
  const { run, change, unsure, notSigned, wanted } = state;
  const message = messageOf(wanted);
  // Of a conversation the host's step has not the words: what nobody answered is said here.
  const isUnsure = unsure || notSigned?.kind === "unreached";
  return (
    <PasskeyStep
      state={{ ...state, unsure: false, notSigned: isUnsure ? null : notSigned }}
      onSign={() => void opening.sign()}
      onBack={opening.goBack}
    >
      <p>{SAID.signs(run?.name ?? "")}</p>
      {message !== null && (
        <div>
          <p>{SAID.begins}</p>
          <blockquote className={styles.message}>{wanted.words}</blockquote>
        </div>
      )}
      <div role="status" className={styles.said}>
        {change?.state === "working" && !isUnsure && <p>{change.says}</p>}
        {isUnsure && <p>{SAID.unsure}</p>}
      </div>
    </PasskeyStep>
  );
}

const BeingOpened = ({ state: { change } }: { state: OpeningState }) => (
  <>
    <p role="status">{change?.state === "working" && change.says}</p>
    <Button main disabled>
      {SAID.wait}
    </Button>
  </>
);

// -- once it was opened ------------------------------------------------------------------

function After({ state, onClose }: { state: OpeningState; onClose: () => void }) {
  const { navigation } = useHost();
  const held = useFocusHeld();
  const { change, conversation, problem, failures } = state;
  const { open } = ENDS[endOf(state)];
  return (
    <div {...held} className={styles.fill}>
      <div role="status" className={styles.said}>
        <p className={styles.stands}>{change?.says}</p>
        {change !== null && change.holds !== null && <p>{change.holds}</p>}
        {open === "later" && problem !== null && <p className={styles.bad}>{wordsOfProblem(problem, failures)}</p>}
      </div>
      <div className={styles.buttons}>
        {open !== "never" && (
          // In this sheet's place: Back leads to the project, and not to a sheet with nothing in it.
          <Button main disabled={conversation === null} onClick={() => conversation !== null && navigation.instead(CONVERSATION, { of: conversation })}>
            {open === "now" ? SAID.open : SAID.wait}
          </Button>
        )}
        <Button main={open === "never"} onClick={onClose}>
          {SAID.done}
        </Button>
      </div>
    </div>
  );
}
