import { useHost } from "../../../sdk";
import { headOf } from "../entities/acts";
import type { Card as CardRead } from "../entities/contract";
import { sinceOf } from "../entities/since";
import { Act } from "./Acts";
import { Fold } from "./Fold";
import styles from "./Waits.module.css";
import { block } from "./scrolling";
import { WORDS, wordsOfSince } from "./words";

interface WaitsProps {
  /** In the engine's order, with its folds. */
  readonly cards: readonly CardRead[];
  readonly open: ReadonlySet<string>;
  readonly onToggle: (fold: string) => void;
  readonly onStop: (key: string) => void;
}

/** The user's calls. The first that can be answered from here has the screen's main button. */
export function Waits({ cards, open, onToggle, onStop }: WaitsProps) {
  if (cards.length === 0) return null;
  const main = cards.find(({ action }) => action !== null)?.key;
  const rows = cards.flatMap((card) => {
    if (card.holds.length === 0) return [<Call key={card.key} card={card} main={card.key === main} onStop={onStop} />];
    const isOpen = open.has(card.key);
    return [
      <li key={card.key} className={styles.fold} {...block}>
        <Fold says={card.says} open={isOpen} onToggle={() => onToggle(card.key)} />
      </li>,
      ...(isOpen ? card.holds.map((held) => <Call key={held.key} card={held} main={false} onStop={onStop} />) : []),
    ];
  });
  return (
    <section aria-label={WORDS.calls}>
      <ul className={styles.calls}>{rows}</ul>
    </section>
  );
}

/** One call: whose it is, what is asked, what stands still, since when, and one button or where to act. */
function Call({ card, main, onStop }: { card: CardRead; main: boolean; onStop: (key: string) => void }) {
  const [head, rest] = headOf(card);
  const { clock } = useHost();
  const elsewhere = <p className={styles.where}>{card.where ?? WORDS.elsewhere}</p>;
  return (
    <li className={styles.call} {...block}>
      <p className={styles.says}>
        {head !== null && <strong>{head}</strong>}
        {rest}
        {card.still !== null && ` ${card.still}`}
      </p>
      {card.since !== null && <p className={styles.where}>{wordsOfSince(sinceOf(card.since, clock.now()))}</p>}
      {card.action !== null && (
        <div className={styles.act}>
          <Act action={card.action} main={main} onStop={onStop} otherwise={elsewhere} />
        </div>
      )}
      {(card.action === null || card.where !== null) && elsewhere}
    </li>
  );
}
