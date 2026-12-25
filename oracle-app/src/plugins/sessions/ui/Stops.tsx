import { Column, Columns, Follows, Line, Ways } from "../../../sdk";
import type { Stopped, Way } from "../entities/contract";
import { type Choice, isSame, outcomeOf, textsOf } from "../entities/told";
import { isOnItsWay, isTold } from "../use-cases/telling";
import { Opening } from "./Doing";
import styles from "./Stops.module.css";
import { ToldBecame, type ToldProps } from "./Told";
import { WORDS, wordsOfUntold } from "./words";

/** The most letters of what is added. The Mac takes 8000 with its own sentence before them. */
const MOST_LETTERS = 7000;

interface StopsProps extends ToldProps {
  /** Its conversation stands beside it, so nothing here leads there. */
  readonly isBeside?: boolean;
}

/** What stops it (board 22): each rule at the left on a Mac, the ways past it at the right. */
export function Stops({ isBeside = false, ...props }: StopsProps) {
  const { stopped, stopped_more: more, conversation, can_tell: canTell } = props.task;
  if (stopped.length === 0) return null;
  return (
    <>
      {stopped.map((one) => (
        <Columns key={one.rule}>
          <Column>
            <Stop stopped={one} />
          </Column>
          <Column>
            <Past stopped={one} isOne={stopped.length === 1} isBeside={isBeside} {...props} />
          </Column>
        </Columns>
      ))}
      {more > 0 && <p className={styles.more}>{WORDS.moreStops(more)}</p>}
      {conversation !== null && canTell && !isBeside && (
        <div className={styles.reply}>
          <p>{WORDS.none}</p>
          <Opening of={conversation}>{WORDS.reply}</Opening>
        </div>
      )}
    </>
  );
}

function Stop({ stopped: { title, found, follows } }: { stopped: Stopped }) {
  return (
    <section className={styles.stop}>
      <p className={styles.over}>{WORDS.stops}</p>
      <h3 className={styles.title}>{title}</h3>
      <p>{found ?? WORDS.notFound}</p>
      {follows !== null && <Follows follows={follows} />}
    </section>
  );
}

/** The ways past one rule, and what became of the one that was told. */
function Past({ stopped, isOne, isBeside, task, telling, state }: ToldProps & { stopped: Stopped; isOne: boolean; isBeside: boolean }) {
  const { rule, title, ways } = stopped;
  if (ways === null) return <p>{WORDS.noWays}</p>;
  const { typed, doing, unsure, fault, told, sent, isFromBefore } = state;
  const of = ({ id }: Way): Choice => ({ rule, way: id });
  const outcome = sent === null ? null : outcomeOf(sent);
  const instead = (way: Way) => {
    if (told !== null && isTold(state, of(way)) && outcome !== "back" && !isFromBefore) {
      return (
        <>
          <ToldBecame state={state} telling={telling} />
          {!isBeside && <Opening of={told.of}>{WORDS.open}</Opening>}
        </>
      );
    }
    return task.can_tell ? null : <OnTheMac stopped={stopped} way={way} why={task.why_not ?? WORDS.cannotTell} />;
  };
  const status = (way: Way) => {
    if (fault !== null && isSame(fault.choice, of(way))) return wordsOfUntold(fault.why);
    if (unsure && doing !== null && isSame(doing, of(way))) return WORDS.unsure;
    if (sent === null || outcome !== "back" || !isTold(state, of(way))) return null;
    return <span className={sent.tone === "plain" ? styles.plain : undefined}>{sent.says}</span>;
  };
  return (
    <Ways
      title={isOne ? WORDS.ways : WORDS.waysPast(title)}
      ways={ways}
      button={WORDS.tell}
      onTake={(way) => void telling.tell(of(way))}
      more={textsOf(typed, rule)}
      onMore={(way, text) => telling.write(of(way), text)}
      waits={doing !== null || isOnItsWay(state)}
      instead={instead}
      status={status}
      most={MOST_LETTERS}
    />
  );
}

/** Where this page cannot write to the conversation: what to say or to run there, and why. */
function OnTheMac({ stopped: { copies }, way, why }: { stopped: Stopped; way: Way; why: string }) {
  const copied = copies.find((one) => one.way === way.id);
  return (
    <>
      {copied !== undefined && (
        <>
          <p>{copied.run ? WORDS.runIt : WORDS.sayIt}</p>
          <Line line={copied.text} button={copied.run ? WORDS.copyLine : WORDS.copySentence} />
        </>
      )}
      <p className={styles.bad}>{why}</p>
    </>
  );
}
