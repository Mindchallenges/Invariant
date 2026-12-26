"use client";

import { useEffect } from "react";
import { Back, Button, Part, Row, ScreenHead, TapRow, Technical, useHere, useHost, usePoll, useRunning, wordsOfProblem } from "../../../sdk";
import type { RuleRow, Rulebook } from "../entities/contract";
import type { House } from "../use-cases/house";
import { Fold, splitForFold } from "./Fold";
import { Projects } from "./Projects";
import { AddSheet } from "./RuleSheets";
import styles from "./Rules.module.css";
import { useOver } from "./over";
import { WORDS } from "./words";

const SAID = WORDS.rules;

/** Leads to one rule. */
export type OpenRule = (project: string, id: string) => void;

interface RulesListProps {
  readonly house: House;
  /** The project the address names; null for the first there is. */
  readonly wanted: string | null;
  /** The rule that stands beside it. */
  readonly open: string | null;
  readonly isAdding: boolean;
  readonly onOpen: OpenRule;
}

/** A project's house rules: what the user changed, all of them by topic, and a new one (board 30). */
export function RulesList({ house, wanted, open, isAdding, onOpen }: RulesListProps) {
  const here = useHere();
  useRunning(house);
  useEffect(() => house.show(wanted), [house, wanted]);
  const { data, problem } = usePoll(house);
  const project = wanted ?? data?.project ?? null;
  if (problem?.kind === "refused") return <Leads says={problem.says} />;
  if (data === null) return <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>;
  if (project === null) return <Leads says={data.unread} />;
  return (
    <div className={styles.screen}>
      <Back screen="settings" query={{ project }}>
        <span aria-hidden="true">‹&nbsp;</span>
        {WORDS.tab}
      </Back>
      <Projects projects={data.projects} picked={project} onPick={(key) => here.replace({ project: key })} />
      {data.project === project ? (
        <Rules book={data} house={house} project={project} open={open} isAdding={isAdding} onOpen={onOpen} />
      ) : (
        <p role="status">{WORDS.opening}</p>
      )}
    </div>
  );
}

/** There is no project to show, and this is why. */
function Leads({ says }: { says: string | null }) {
  const { navigation } = useHost();
  return (
    <div className={styles.screen}>
      <ScreenHead title={SAID.title}>
        <p role="status">{says}</p>
      </ScreenHead>
      <div>
        <Button onClick={() => navigation.go("settings")}>{WORDS.toSettings}</Button>
      </div>
    </div>
  );
}

interface RulesProps extends Omit<RulesListProps, "wanted"> {
  readonly book: Rulebook;
  readonly project: string;
}

function Rules({ book, house, project, open, isAdding, onOpen }: RulesProps) {
  const over = useOver({ project });
  const { asked, unread, changed, topics, adding, technical } = book;
  const draw = (rule: RuleRow) => (
    <li key={rule.id} className={rule.id === open ? styles.open : undefined} aria-current={rule.id === open ? "true" : undefined}>
      <TapRow title={rule.title} under={rule.says} onTap={() => onOpen(project, rule.id)} />
    </li>
  );
  const [first, rest] = splitForFold(changed);
  return (
    <>
      <ScreenHead title={SAID.title}>
        <p role={unread === null ? undefined : "status"}>{asked ?? unread}</p>
      </ScreenHead>
      {changed.length > 0 && (
        <Part title={WORDS.counted(SAID.changed, changed.length)}>
          <Fold first={first.map(draw)} rest={rest.map(draw)} />
        </Part>
      )}
      {topics.length > 0 && (
        <Part title={SAID.all}>
          <ul className={styles.rows}>
            {topics.map((topic) => (
              <li key={topic.id}>
                <Row title={topic.title} under={topic.says} mark={topic.rules.length}>
                  <ul className={styles.inner}>{topic.rules.map(draw)}</ul>
                </Row>
              </li>
            ))}
          </ul>
        </Part>
      )}
      {adding !== null &&
        (adding.why_not === null ? (
          <Button main onClick={() => over.open({ act: "add" })}>
            {SAID.add}
          </Button>
        ) : (
          <p>{adding.why_not}</p>
        ))}
      <Technical details={technical} />
      {isAdding && adding !== null && <AddSheet book={book} project={project} house={house} onClose={over.close} />}
    </>
  );
}
