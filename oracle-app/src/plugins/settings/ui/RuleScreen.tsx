"use client";

import { useState } from "react";
import { Back, Button, Part, ScreenHead, TapRow, Technical, tintOf, useHost, usePoll, useRunning, wordsOfProblem } from "../../../sdk";
import type { Rule, RuleAct } from "../entities/contract";
import { midLine } from "../entities/rule";
import { createOneRule } from "../use-cases/house";
import { Fold, splitForFold } from "./Fold";
import { Item } from "./Item";
import { Lock } from "./Lock";
import { RuleSheet } from "./RuleSheets";
import styles from "./Rules.module.css";
import { useOver } from "./over";
import { WORDS } from "./words";

const SAID = WORDS.rules;

interface RuleScreenProps {
  readonly project: string;
  readonly id: string;
  /** What is being done to it: the sheet that is open. */
  readonly act: string | null;
  /** The list stands beside it, so there is no way back to it. */
  readonly isBeside: boolean;
  /** A rule has changed, so what lists them should look again. */
  readonly onChanged: () => void;
}

/** One house rule: what it asks, how it holds, what may break it, and changing it (board 30). */
export function RuleScreen({ project, id, act, isBeside, onChanged }: RuleScreenProps) {
  const { reader, clock, navigation } = useHost();
  const [reading] = useState(() => createOneRule(reader, clock, project, id));
  useRunning(reading);
  const { data, problem } = usePoll(reading);
  const over = useOver({ project, id });
  const doing = data?.acts.find((one) => one.id === act) ?? null;
  const toList = () => navigation.go("rules", { project });
  return (
    <div className={styles.screen}>
      {problem?.kind === "refused" ? (
        // Of a rule that is gone, or cannot be read, nothing else is true any more.
        <>
          <p role="status">{problem.says}</p>
          <div>
            <Button onClick={toList}>{SAID.toList}</Button>
          </div>
        </>
      ) : data === null ? (
        <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>
      ) : (
        <>
          {!isBeside && (
            <Back screen="rules" query={{ project }}>
              <span aria-hidden="true">‹&nbsp;</span>
              {SAID.title}
            </Back>
          )}
          <Whole rule={data} onAct={(next) => over.open({ act: next })} />
        </>
      )}
      {data !== null && doing !== null && (
        <RuleSheet
          key={doing.id}
          rule={data}
          act={doing}
          reading={reading}
          onClose={over.close}
          onChanged={onChanged}
          onGone={() => navigation.instead("rules", { project })}
        />
      )}
    </div>
  );
}

function Whole({ rule, onAct }: { rule: Rule; onAct: (act: RuleAct["id"]) => void }) {
  const { name, tint, topic, title, says, asks, facts, passes, acts, technical } = rule;
  const [first, rest] = splitForFold(
    passes.map((pass, at) => (
      <li key={`${at} ${pass.path}`}>
        <Item title={pass.path} under={pass.says} />
      </li>
    )),
  );
  const whose = (
    <>
      <span className={tintOf(tint)}>
        <strong className={styles.over}>{name}</strong>
      </span>
      {topic !== "" && `, ${midLine(topic)}`}
    </>
  );
  return (
    <>
      <ScreenHead over={whose} title={title}>
        <p>{says}</p>
      </ScreenHead>
      <Part title={SAID.asks}>
        <p className={styles.own}>{asks}</p>
      </Part>
      <table className={styles.facts}>
        <tbody>
          {facts.map((fact) => (
            <tr key={fact.name}>
              <th scope="row">{fact.name}</th>
              <td>{fact.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {passes.length > 0 && (
        <Part title={WORDS.counted(SAID.passes, passes.length)}>
          <Fold first={first} rest={rest} />
        </Part>
      )}
      <Part title={SAID.change}>
        <ul className={styles.rows}>
          {acts.map((one) => (
            <li key={one.id}>
              {one.why_not === null ? (
                <TapRow title={<Locked title={one.title} />} under={one.says} onTap={() => onAct(one.id)} />
              ) : (
                <Item title={one.title} under={one.why_not} />
              )}
            </li>
          ))}
        </ul>
      </Part>
      <Technical details={technical} />
    </>
  );
}

const Locked = ({ title }: { title: string }) => (
  <>
    {title} <Lock says={WORDS.lock.choice} />
  </>
);
