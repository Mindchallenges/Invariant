"use client";

import { type ReactNode, useId } from "react";
import type { Ways as Every, Way } from "../../entities/contract/shared";
import { useFocusHeld } from "../after";
import { WORDS } from "../words";
import { Button } from "./Button";
import { Field } from "./Field";
import { Follows } from "./Follows";
import { Line } from "./Line";
import { Row } from "./Row";
import styles from "./Ways.module.css";

const SAID = WORDS.ways;

/** What an opened way says of itself, in the order of the boards. */
const PARTS = ["reach", "skips", "recorded", "undo", "good", "cost"] as const;

interface TakesProps {
  /** What the button says: "Ask for this instead". */
  readonly button: string;
  readonly onTake: (way: Way) => void;
  /** What is typed to the agent about each way, by the way's id. The feature keeps it. */
  readonly more: Readonly<Record<string, string>>;
  readonly onMore: (way: Way, more: string) => void;
  /** Its tap is on its way to the Mac, so nothing can be tapped twice. */
  readonly waits?: boolean;
  /**
   * What stands in the place of the field and the button of a way: it was asked for
   * already, or nothing can be asked from here. Null leaves them.
   */
  readonly instead?: (way: Way) => ReactNode;
  /** How the last tap on that way went, where there is something to say. */
  readonly status?: (way: Way) => ReactNode;
  /** An example of what may be said to the agent. */
  readonly example?: string;
  /** The most letters it takes. */
  readonly most?: number;
}

interface WaysProps extends TakesProps {
  /** What they are called: "Other ways through". */
  readonly title: string;
  readonly ways: Every;
}

/**
 * Every way through one thing that stops the work, for a sign-off and for a task
 * (boards 19 and 22). They are the alternatives of one choice, so none of them is
 * folded away. The words of a way are the engine's; what a tap does is the feature's.
 */
export function Ways({ title, ways: { open, withheld }, ...takes }: WaysProps) {
  const heading = useId();
  return (
    <section aria-labelledby={heading} className={styles.ways}>
      <h2 id={heading} className={styles.title}>
        {title}
      </h2>
      <ul className={styles.list}>
        {open.map((way) => (
          <li key={way.id}>
            <One way={way} {...takes} />
          </li>
        ))}
        {withheld.length > 0 && (
          <li>
            <Row title={SAID.withheld} under={SAID.withheldUnder}>
              <dl className={styles.parts}>
                {withheld.map((one) => (
                  <div key={one.title}>
                    <dt className={styles.name}>{one.title}</dt>
                    <dd className={styles.says}>{one.why}</dd>
                  </div>
                ))}
              </dl>
            </Row>
          </li>
        )}
      </ul>
    </section>
  );
}

const markOf = ({ recommended, at_mac }: Way) =>
  recommended ? { mark: SAID.recommended } : at_mac ? { mark: SAID.atTheMac } : {};

function One({ way, ...takes }: { way: Way } & TakesProps) {
  return (
    <Row title={way.title} under={way.when} {...markOf(way)}>
      <p>{way.does}</p>
      {way.follows !== null && <Follows follows={way.follows} />}
      <dl className={styles.parts}>
        {PARTS.map((part) => (
          <div key={part}>
            <dt className={styles.name}>{SAID.parts[part]}</dt>
            <dd className={styles.says}>{way[part]}</dd>
          </div>
        ))}
      </dl>
      {way.note !== null && <p>{way.note}</p>}
      <Take way={way} {...takes} />
    </Row>
  );
}

/** The end of an opened way. One gives way to another there, and none leaves the keyboard on what is gone. */
function Take(props: { way: Way } & TakesProps) {
  const held = useFocusHeld();
  return (
    <div {...held} className={styles.take}>
      <Ending {...props} />
    </div>
  );
}

/** The line for the Mac, what the feature puts there, or the button. */
function Ending({ way, more, onMore, button, onTake, waits = false, instead, status, example, most }: { way: Way } & TakesProps) {
  if (way.line !== null) {
    return (
      <>
        <p>{SAID.run}</p>
        <Line line={way.line} button={SAID.copy} />
      </>
    );
  }
  const other = instead?.(way) ?? null;
  if (other !== null) return other;
  return (
    <>
      <Field
        label={SAID.more}
        hint={example}
        long
        value={more[way.id] ?? ""}
        onChange={(said) => onMore(way, said)}
        {...(most === undefined ? {} : { most })}
      />
      <p role="status" className={styles.status}>
        {status?.(way)}
      </p>
      <Button disabled={waits} onClick={() => onTake(way)}>
        {button}
      </Button>
      <p className={styles.then}>{way.then}</p>
    </>
  );
}
