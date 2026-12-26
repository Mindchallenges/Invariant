"use client";

import { useRef, useState, useSyncExternalStore } from "react";
import { Ago, Part, ScreenFrame, ScreenHead, Technical, tintOf, useAfterAction, useFocusKept, useHost, useQuery, useRunning } from "../../../sdk";
import type { Landing } from "../entities/contract";
import type { Disagreeing } from "../entities/disagreeing";
import { createLanding } from "../use-cases/landing";
import { FindingRow } from "./Finding";
import { Folded } from "./Folded";
import styles from "./Inspections.module.css";
import { WORDS, wordsOfRead } from "./words";

/** One landing with its findings. The address says which. */
export function LandingScreen() {
  const query = useQuery();
  if (query === null) return <p role="status">{WORDS.reading}</p>;
  const id = query["id"] ?? "";
  // Of another landing nothing is typed yet.
  return <OneLanding key={id} id={id} />;
}

function OneLanding({ id }: { id: string }) {
  const { reader, clock } = useHost();
  const [reading] = useState(() => createLanding(reader, clock, id));
  useRunning(reading);
  const state = useSyncExternalStore(reading.watch, reading.state, reading.state);
  useAfterAction(() => void reading.again());
  const box = useRef<HTMLElement>(null);
  useFocusKept(box);
  const says = wordsOfRead(state);
  // It is not kept any more, so nothing that was read of it can be done now.
  const isGone = state.problem?.kind === "refused" && state.problem.status === 404;
  return (
    <ScreenFrame ref={box} back={{ screen: "inspections", words: WORDS.title }}>
      {says !== null && <p role="status">{says}</p>}
      {state.data !== null && !isGone && <Whole landing={state.data} said={state.said} onSay={reading.say} />}
    </ScreenFrame>
  );
}

interface WholeProps {
  readonly landing: Landing;
  readonly said: Disagreeing;
  readonly onSay: (rule: string, words: string) => void;
}

function Whole({ landing, said, onSay }: WholeProps) {
  const { name, tint, title, at, says, passes, counts, groups, notes } = landing;
  const technical = groups.flatMap(({ findings }) =>
    findings.flatMap((one) => one.technical.map((detail) => ({ name: `${one.title}, ${detail.name}`, value: detail.value }))),
  );
  return (
    <div className={styles.whole}>
      <ScreenHead
        title={title}
        over={
          <>
            <strong className={tintOf(tint)}>{name}</strong>
            {WORDS.landed} <Ago since={at} />
          </>
        }
      >
        <p>{says}</p>
        {counts.length > 0 && (
          <ul aria-label={WORDS.howMany} className={styles.counts}>
            {counts.map((count) => (
              <li key={count} className={styles.pill}>
                {count}
              </li>
            ))}
          </ul>
        )}
        {passes.map((pass) => (
          <p key={pass}>{pass}</p>
        ))}
      </ScreenHead>
      {groups.map(({ id, title: heading, shown, more, findings }) => (
        <Part key={id} title={heading}>
          <Folded
            shown={shown}
            more={more}
            rows={findings.map((finding) => ({
              key: finding.rule,
              row: <FindingRow finding={finding} landing={landing} said={said[finding.rule] ?? ""} onSay={(words) => onSay(finding.rule, words)} />,
            }))}
          />
        </Part>
      ))}
      {notes.length > 0 && (
        <div className={styles.notes}>
          {notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>
      )}
      <Technical details={[...landing.technical, ...technical]} />
    </div>
  );
}
