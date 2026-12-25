import { Button, Choice, Choices, Field, Row, TapRow } from "../../../sdk";
import { type Picked, isWhole } from "../entities/answers";
import type { Asks, Prompt } from "../entities/contract";
import { isGoing } from "../entities/mine";
import type { Talking } from "../use-cases/talking";
import styles from "./Asked.module.css";
import type { FootProps } from "./Foot";
import { WORDS } from "./words";

/** The most letters of one's own words, as the Mac takes them. */
const MOST = 8000;

/** One's own words among the choices, by a name none of them has. */
const OWN = "own";

/** What the agent asks in the conversation. One question with one answer is answered with a tap; else it is picked and sent. */
export function Questions({ asks, now, state, talking }: FootProps & { asks: Prompt }) {
  const { questions, says } = asks;
  const { picks, mine, doing } = state;
  const isAnswered = doing !== null || mine.some((one) => one.sent.kind === "question" && isGoing(one));
  const [first] = questions;
  if (!now.may.answer) return <OnlyRead asks={asks} />;
  if (first !== undefined && questions.length === 1 && !first.many) {
    return (
      <div role="group" aria-label={says} className={styles.asked}>
        <p className={styles.title} dir="auto">
          {first.text}
        </p>
        <One question={first} pick={picks[0]} isAnswered={isAnswered} talking={talking} />
      </div>
    );
  }
  return (
    <div role="group" aria-label={says} className={styles.asked}>
      {questions.map((question, at) => (
        <Several key={at} question={question} pick={picks[at]} onPick={(more) => talking.pick(at, more)} />
      ))}
      <Button main disabled={isAnswered || !isWhole(questions, picks)} onClick={() => void talking.answer()}>
        {WORDS.sendAnswer}
      </Button>
    </div>
  );
}

function One({ question: { choices, other }, pick, isAnswered, talking }: { question: Asks; pick: Picked | undefined; isAnswered: boolean; talking: Talking }) {
  const tell = (more: Partial<Picked>) => {
    talking.pick(0, more);
    void talking.answer();
  };
  return (
    <>
      <ul className={styles.list}>
        {choices.map(({ number, says, more }) => (
          <li key={number}>
            <TapRow title={says} disabled={isAnswered} onTap={() => tell({ choices: [number], isOwn: false })} {...(more === null ? {} : { under: more })} />
          </li>
        ))}
      </ul>
      {other && (
        <Row title={WORDS.own}>
          <Field label={WORDS.ownLabel} most={MOST} value={pick?.own ?? ""} onChange={(own) => talking.pick(0, { own })} />
          <Button disabled={isAnswered || (pick?.own ?? "").trim() === ""} onClick={() => tell({ isOwn: true })}>
            {WORDS.sendAnswer}
          </Button>
        </Row>
      )}
    </>
  );
}

function Several({ question: { text, many, other, choices }, pick, onPick }: { question: Asks; pick: Picked | undefined; onPick: (more: Partial<Picked>) => void }) {
  const isOwn = pick?.isOwn ?? false;
  return (
    <div className={styles.question}>
      <Choices
        rows
        question={text}
        many={many}
        picked={[...(pick?.choices ?? []).filter(() => many || !isOwn).map(String), ...(isOwn ? [OWN] : [])]}
        onPick={(all) => onPick({ isOwn: all.includes(OWN), ...(many || !all.includes(OWN) ? { choices: all.filter((one) => one !== OWN).map(Number) } : {}) })}
      >
        {choices.map(({ number, says, more }) => (
          <Choice key={number} value={String(number)} title={says}>
            {more ?? undefined}
          </Choice>
        ))}
        {other && <Choice value={OWN} title={WORDS.own} />}
      </Choices>
      {isOwn && <Field label={WORDS.ownLabel} most={MOST} value={pick?.own ?? ""} onChange={(own) => onPick({ own })} />}
    </div>
  );
}

/** What is asked where no answer can be given from here. */
const OnlyRead = ({ asks: { says, questions } }: { asks: Prompt }) => (
  <div role="group" aria-label={says} className={styles.asked}>
    {questions.map(({ text, choices }, at) => (
      <div key={at} className={styles.question}>
        <p className={styles.title} dir="auto">
          {text}
        </p>
        <ul className={styles.list}>
          {choices.map(({ number, says: choice, more }) => (
            <li key={number}>
              {choice} {more !== null && <span className={styles.more}>{more}</span>}
            </li>
          ))}
        </ul>
      </div>
    ))}
  </div>
);
