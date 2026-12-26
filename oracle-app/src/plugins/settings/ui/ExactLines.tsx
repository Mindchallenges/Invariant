import { Exact, Line, Row } from "../../../sdk";
import type { RulePlanned } from "../entities/contract";
import styles from "./Rules.module.css";
import { WORDS } from "./words";

/** The lines a signature is for, whole. Where none can be given they are there to be copied. */
export function ExactLines({ plan }: { plan: Pick<RulePlanned, "lines" | "refused"> | null }) {
  if (plan === null || plan.lines.length === 0) return null;
  const lines = plan.lines.join("\n");
  return plan.refused === null ? (
    <Row title={WORDS.rules.signedLines}>
      <code className={styles.exact}>
        <Exact>{lines}</Exact>
      </code>
    </Row>
  ) : (
    <Row title={WORDS.rules.lines}>
      <Line line={lines} />
    </Row>
  );
}
