"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Heard, classes, useHost, useQuery, wordsOfProblem } from "../../../sdk";
import { type Happened, OPEN, folded } from "../entities/folding";
import { isHeld } from "../use-cases/talking";
import { AllowSheet } from "./AllowSheet";
import { Beside } from "./Beside";
import styles from "./ConversationScreen.module.css";
import { Edge, type EdgeRoom } from "./Edge";
import { Foot } from "./Foot";
import { HeadRow, HeadWay, TalkHead } from "./TalkHead";
import { Turns } from "./Turns";
import { useDesk } from "./desk";
import { useReading } from "./reading";
import { useRest, useRoom } from "./room";
import { WORDS, footRow } from "./words";

/** What was said with an agent, what is asked in it now, and one field to write in (board 23). */
export function ConversationScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const { of } = query;
  // Another conversation is another desk: nothing of one is ever sent to the other.
  return of === undefined ? <NoTalk /> : <OneTalk key={of} of={of} />;
}

/** The address names none. What asks for somebody stands on the lines, so it leads there. */
function NoTalk() {
  const { navigation } = useHost();
  useEffect(() => navigation.instead(""), [navigation]);
  return <p role="status">{WORDS.toLines}</p>;
}

const FIELDS = "textarea, input:not([type=radio], [type=checkbox])";

const isTypingIn = (box: Element | null): boolean => box?.contains(document.activeElement) === true && document.activeElement?.matches(FIELDS) === true;

/** Says what the first line became, once, for who does not see it: it may be folded away. */
function Changed({ says }: { says: string }) {
  const was = useRef(says);
  const [heard, setHeard] = useState("");
  useEffect(() => {
    if (was.current !== says) setHeard(says);
    was.current = says;
  }, [says]);
  return <Heard live>{heard}</Heard>;
}

function OneTalk({ of }: { of: string }) {
  const { talking, allowing, shared, state, allowed } = useDesk(of);
  const { navigation } = useHost();
  const { now, talk, problem, failures } = state;
  const gone = problem?.kind === "refused" && problem.status === 404 ? problem.says : null;

  const room = useRoom();
  const [canFold, isMac] = [room === "phone", room === "mac"];
  const [open, setOpen] = useState(OPEN);
  const [screen, columns, column] = [useRef<HTMLElement>(null), useRef<HTMLDivElement>(null), useRef<HTMLDivElement>(null)];
  const footRoom = useRef<EdgeRoom>(null);
  const wasAsking = useRef(false);
  const happened = useCallback(
    (what: Happened) => {
      if (!canFold) return;
      const isKept = isHeld(talking.state()) || isTypingIn(screen.current);
      setOpen((before) => folded(before, what, isKept));
    },
    [canFold, talking],
  );
  // Before the reading: a box scrolls only once it has its height.
  useRest(isMac ? columns : screen, isMac ? "height" : "minHeight", now !== null);
  const { hasNew, toEnd, settle } = useReading({
    box: isMac ? column : screen,
    isOwn: isMac,
    last: talk?.turns.at(-1)?.key ?? null,
    sent: state.mine.length,
    spare: useCallback(() => footRoom.current?.spare() ?? 0, []),
    onRead: useCallback((by: number) => happened({ kind: "read", by }), [happened]),
    onTop: useCallback(() => void talking.further(), [talking]),
  });
  useEffect(() => {
    if (!canFold) setOpen(OPEN);
  }, [canFold]);
  useEffect(settle, [settle, open]);

  // The choice that opened the sheet cannot be tapped once it is sent, so the keyboard would go nowhere.
  const isAsking = allowed.step !== "none";
  useEffect(() => {
    if (!isAsking && document.activeElement === document.body && wasAsking.current) screen.current?.focus({ preventScroll: true });
    wasAsking.current = isAsking;
  }, [isAsking]);

  if (now === null) {
    return (
      <article className={styles.none}>
        <p role="status">{problem === null ? WORDS.reading : wordsOfProblem(problem, failures)}</p>
        {gone !== null && <Button onClick={() => navigation.go("")}>{WORDS.lines}</Button>}
      </article>
    );
  }
  const head = <TalkHead now={now} state={state} gone={gone} />;
  const { row, opens } = footRow(now, state.draft, gone);
  const foot = (
    <Edge
      at="bottom"
      ref={footRoom}
      isInBox={isMac}
      isOpen={open.foot}
      onOpen={() => happened({ kind: "foot" })}
      row={<span className={classes(styles.short, now.asks !== null && gone === null && styles.warn)}>{row}</span>}
      opens={opens}
      over={<NewOnes has={hasNew} onTap={toEnd} />}
    >
      <Foot now={now} state={state} talking={talking} gone={gone} onChoice={(choice) => void allowing.ask(choice)} />
    </Edge>
  );
  const turns = <Turns state={state} talking={talking} />;
  // The foot comes before what was said: what is asked, and right after it the way to answer. The style sheet puts it below.
  return (
    <article ref={screen} tabIndex={-1} className={styles.screen}>
      <Changed says={now.says} />
      {isMac ? (
        <>
          <div className={styles.head}>{head}</div>
          <div ref={columns} className={styles.columns}>
            <div ref={column} className={styles.column}>
              {foot}
              {turns}
            </div>
            {now.task !== null && <Beside key={now.task} name={now.task} shared={shared} onTold={talking.add} />}
          </div>
        </>
      ) : (
        <>
          <Edge
            at="top"
            isOpen={open.head}
            onOpen={() => happened({ kind: "head" })}
            row={<HeadRow now={now} state={state} />}
            opens={WORDS.openHead}
            beside={gone === null && <HeadWay now={now} />}
          >
            {head}
          </Edge>
          {foot}
          {turns}
        </>
      )}
      <AllowSheet allowing={allowing} state={allowed} over={WORDS.whose(now.name, now.title)} />
    </article>
  );
}

/** The way to what came in below while somebody reads further up. */
const NewOnes = ({ has, onTap }: { has: boolean; onTap: () => void }) => (
  <div role="status" className={styles.over}>
    {has && <Button onClick={onTap}>{WORDS.newOnes}</Button>}
  </div>
);
