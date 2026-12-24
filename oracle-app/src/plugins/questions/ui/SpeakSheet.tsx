"use client";

import { type ReactNode, type RefObject, useEffect, useRef } from "react";
import { Button, Sheet } from "../../../sdk";
import { addressOfPage, isInstalled } from "../adapters/recorder";
import type { Heard, Question } from "../entities/contract";
import type { Answering, AnsweringState } from "../use-cases/answering";
import { type Speaking, type SpeakingState, bodyOf } from "../use-cases/speaking";
import styles from "./SpeakSheet.module.css";
import { Line } from "./Talk";
import talks from "./Talk.module.css";
import { useSpeaking } from "./desk";
import shared from "./sheets.module.css";
import { WORDS, aloud, inSafari, wordsOfFault, wordsOfSpeaking } from "./words";

interface SpeakSheetProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly answering: Answering;
  readonly onClose: () => void;
  /** Closes it and gives the keyboard to the field. */
  readonly onType: () => void;
}

/** Hearing the question and answering by speaking (board 17). */
export function SpeakSheet({ question, state: sent, answering, onClose, onType }: SpeakSheetProps) {
  const { speaking, state } = useSpeaking(question.id, question.speaking.language, answering);
  const { heard, step } = state;
  const lines = aloud(question);
  const { around, understood } = useSteps(step);
  const correct = () => {
    if (heard !== null) answering.correct(heard);
    onType();
  };
  // Once something was understood the question alone stands above it: the yes is in sight then.
  const above = heard === null ? lines : lines.slice(0, 1);
  return (
    <Sheet over={WORDS.readsYouSpeak} title={heard === null ? WORDS.speakTitle : WORDS.understoodTitle} onClose={onClose}>
      <div className={shared.talk}>
        <ol className={talks.talk}>
          <Line by="other" name={WORDS.oracle} language={question.speaking.language} words={above.join("\n")} />
          {heard !== null && <Line by="you" name={WORDS.youSpoken} language={undefined} words={heard.text} />}
        </ol>
      </div>
      {heard !== null && <Understood heard={heard} place={understood} />}
      <Told state={state} sent={sent} question={question} />
      <div ref={around} className={shared.steps}>
        {heard === null ? (
          <Begin speaking={speaking} state={state} lines={lines} canSpeak={question.speaking.can}>
            <Button onClick={onType}>{WORDS.type}</Button>
          </Begin>
        ) : (
          <Confirm speaking={speaking} onCorrect={correct} />
        )}
      </div>
      {sent.draft.words.trim() !== "" && step === "understood" && <p className={shared.dim}>{WORDS.typedStays}</p>}
    </Sheet>
  );
}

/** Each step has buttons of its own, so the keyboard is led on with it: to the
 * first of them, or to what was understood. Never to the yes: that is looked for. */
function useSteps(step: SpeakingState["step"]) {
  const around = useRef<HTMLDivElement>(null);
  const understood = useRef<HTMLDivElement>(null);
  const last = useRef(step);
  useEffect(() => {
    if (last.current === step) return;
    last.current = step;
    if (step === "understood") understood.current?.focus();
    else around.current?.querySelector("button")?.focus();
  }, [step]);
  return { around, understood };
}

function Understood({ heard, place }: { heard: Heard; place: RefObject<HTMLDivElement | null> }) {
  return (
    <div ref={place} tabIndex={-1} className={styles.understood}>
      <span className={shared.dim}>{WORDS.wouldWrite}</span>
      <strong>{bodyOf(heard.says ?? heard.text)}</strong>
    </div>
  );
}

const NOW: Partial<Record<SpeakingState["step"], string>> = {
  reading: WORDS.isReading,
  opening: WORDS.micOpening,
  listening: WORDS.listening,
  writing: WORDS.writing,
};
const YES_NOW: Partial<Record<SpeakingState["yes"], string>> = {
  reading: WORDS.readingBack,
  listening: WORDS.listeningYes,
  writing: WORDS.writingYes,
  unclear: WORDS.unclear,
};

/** How it stands, read out as it changes. */
function Told({ state, sent, question }: { state: SpeakingState; sent: AnsweringState; question: Question }) {
  const { step, yes, voice, fault } = state;
  const now = step === "understood" ? YES_NOW[yes] : NOW[step];
  const isOpen = step === "listening" || (step === "understood" && yes === "listening");
  const needsSafari = fault?.kind === "unable" && isInstalled();
  return (
    <>
      <div role="status" className={shared.said}>
        {sent.sending === "answer" && <p>{sent.unsure ? WORDS.unsure : WORDS.sending}</p>}
        {sent.fault?.what === "answer" && <p className={shared.bad}>{wordsOfFault(sent.fault)}</p>}
        {now !== undefined && sent.sending === null && <p className={isOpen ? styles.open : undefined}>{now}</p>}
        {fault !== null && <p className={shared.bad}>{wordsOfSpeaking(fault)}</p>}
        {needsSafari && <p className={styles.address}>{inSafari(addressOfPage())}</p>}
      </div>
      {step === "ready" && (
        <div className={shared.said}>
          {question.speaking.why_not !== null && <p>{question.speaking.why_not}</p>}
          {voice === "none" && <p>{WORDS.noVoice}</p>}
          {(question.speaking.why_not !== null || fault !== null) && <p className={shared.dim}>{WORDS.dictate}</p>}
          {question.speaking.can && fault === null && <p className={shared.dim}>{WORDS.soundHint}</p>}
        </div>
      )}
      {step === "understood" && (
        <p className={shared.said}>{voice === "there" ? WORDS.yesHint : WORDS.yesTapHint}</p>
      )}
    </>
  );
}

interface BeginProps {
  readonly speaking: Speaking;
  readonly state: SpeakingState;
  readonly lines: readonly string[];
  readonly canSpeak: boolean;
  readonly children: ReactNode;
}

/** Listening first, then speaking; either can be left out. */
function Begin({ speaking, state, lines, canSpeak, children }: BeginProps) {
  const { step, voice, fault } = state;
  const isIdle = step === "ready";
  if (step === "listening") {
    return (
      <Button main onClick={speaking.finish}>
        {WORDS.iAmDone}
      </Button>
    );
  }
  if (step === "opening" || step === "writing") return children;
  // Who has begun to speak has heard it already.
  const isHeardFirst = voice === "there" && isIdle && fault === null;
  return (
    <>
      {voice === "there" && (
        <Button main={isHeardFirst} onClick={isIdle ? () => void speaking.listen(lines) : speaking.quiet}>
          {isIdle ? WORDS.listen : WORDS.stopReading}
        </Button>
      )}
      {canSpeak && (
        <Button main={!isHeardFirst} onClick={() => void speaking.speak()}>
          {WORDS.sayIt}
        </Button>
      )}
      {children}
    </>
  );
}

interface ConfirmProps {
  readonly speaking: Speaking;
  readonly onCorrect: () => void;
}

function Confirm({ speaking, onCorrect }: ConfirmProps) {
  return (
    <>
      <Button main onClick={() => void speaking.yes()}>
        {WORDS.yes}
      </Button>
      <Button onClick={() => void speaking.sayYes()}>{WORDS.yesByVoice}</Button>
      <Button onClick={() => void speaking.speak()}>{WORDS.again}</Button>
      <Button onClick={onCorrect}>{WORDS.correct}</Button>
    </>
  );
}
