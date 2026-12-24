"use client";

import { useEffect, useRef, useState } from "react";
import { Ago, Button, Card, Heard, Technical, useHost, useQuery, wordsOfProblem } from "../../../sdk";
import type { Question } from "../entities/contract";
import type { AnsweringState } from "../use-cases/answering";
import { AnswerForm } from "./AnswerForm";
import { Given } from "./Given";
import { Part } from "./Part";
import styles from "./QuestionScreen.module.css";
import { Sent } from "./Sent";
import { Talk } from "./Talk";
import { type Desk, useDesk } from "./desk";
import { WORDS } from "./words";

/** One question of an agent, whole (boards 14 to 18). */
export function QuestionScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { id, speak } = query;
  if (id === undefined) return <NoQuestion />;
  // Another question is another desk: nothing of one is ever sent to the other.
  return <OneQuestion key={id} id={id} speak={speak !== undefined} />;
}

/** The address names none. What is open stands among the calls on the lines, so it leads there. */
function NoQuestion() {
  const { navigation } = useHost();
  useEffect(() => navigation.instead(""), [navigation]);
  return <p role="status">{WORDS.toLines}</p>;
}

function OneQuestion({ id, speak }: { id: string; speak: boolean }) {
  const { state, ...desk } = useDesk(id);
  const { navigation } = useHost();
  const { question, problem } = state;
  const toLines = () => navigation.go("");
  if (question === null) {
    return (
      <Card title={WORDS.title}>
        <p role="status">{problem === null ? WORDS.reading : wordsOfProblem(problem)}</p>
        {problem?.kind === "refused" && <Button onClick={toLines}>{WORDS.lines}</Button>}
      </Card>
    );
  }
  return (
    <article className={styles.screen}>
      <Head question={question} />
      {problem?.kind === "refused" && <p className={styles.bad}>{wordsOfProblem(problem)}</p>}
      <About question={question} />
      <Rest question={question} state={state} desk={desk} speak={speak} />
      {state.sent && <Sent question={question} desk={desk} />}
      <Technical details={question.technical} />
    </article>
  );
}

function Head({ question }: { question: Question }) {
  const { navigation } = useHost();
  const { following } = question;
  return (
    <header>
      <p className={styles.dim}>
        <strong className={styles.who}>{question.name}</strong> {WORDS.asks} <Ago since={question.asked} />
      </p>
      <h2 className={styles.title} lang={question.speaking.language}>
        {question.question}
      </h2>
      <p>{question.asks}</p>
      {question.put_off !== null && <p>{question.put_off}</p>}
      {question.place !== null && (
        <p className={styles.row}>
          <span className={styles.dim}>{WORDS.place(question.place)}</span>
          {following !== null && question.answer === null && (
            <Button onClick={() => navigation.go("question", { id: following })}>{WORDS.next}</Button>
          )}
        </p>
      )}
    </header>
  );
}

function About({ question }: { question: Question }) {
  const { language } = question.speaking;
  return (
    <>
      {question.lacks.length > 0 && (
        <Part title={WORDS.lacksTitle}>
          <ul className={styles.list}>
            {question.lacks.map((one) => (
              <li key={one}>{one}</li>
            ))}
          </ul>
          <p className={styles.dim}>{WORDS.lacks}</p>
        </Part>
      )}
      {question.about !== "" && (
        <Part title={WORDS.about}>
          <p className={styles.theirs} lang={language}>
            {question.about}
          </p>
        </Part>
      )}
      {question.why_now !== "" && (
        <Part title={WORDS.whyNow}>
          <p className={styles.theirs} lang={language}>
            {question.why_now}
          </p>
        </Part>
      )}
      <Replies question={question} />
      {question.talk.length > 0 && (
        <Part title={WORDS.talk}>
          <Talk talk={question.talk} language={language} />
        </Part>
      )}
    </>
  );
}

/** Says that a reply came, for who does not see it come. */
function Replies({ question }: { question: Question }) {
  const replies = question.talk.filter((said) => said.by === "agent").length;
  const first = useRef(replies);
  return <Heard live>{replies > first.current ? WORDS.replied : ""}</Heard>;
}

interface RestProps {
  readonly question: Question;
  readonly state: AnsweringState;
  readonly desk: Desk;
  readonly speak: boolean;
}

/** The form while an answer can be given, else what became of the question. */
function Rest({ question, state, desk, speak }: RestProps) {
  const isOpen = question.state === "open" || question.state === "put_off";
  // Whether it was answered while somebody looked: then what is new gets the focus.
  const [wasOpen, setWasOpen] = useState(isOpen);
  useEffect(() => {
    if (isOpen) setWasOpen(true);
  }, [isOpen]);
  if (isOpen || state.changing) return <AnswerForm question={question} state={state} desk={desk} speak={speak} />;
  return <Given question={question} state={state} desk={desk} fresh={wasOpen} />;
}
