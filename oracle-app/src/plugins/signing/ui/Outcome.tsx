import type { Answered } from "../entities/contract";
import { Facts } from "./Facts";
import parts from "./parts.module.css";
import { WORDS } from "./words";

/** What became of a request: the first sentence, what it was about, then the rest. */
export function Outcome({ said: { says, facts, note, way } }: { said: Answered }) {
  const [first, ...rest] = says;
  return (
    <>
      {first !== undefined && <p>{first}</p>}
      <Facts facts={way === null ? facts : [...facts, { name: WORDS.insteadOf, value: way }]} name={WORDS.signs} />
      {note !== null && <blockquote className={parts.quoted}>{note}</blockquote>}
      {rest.map((one) => (
        <p key={one}>{one}</p>
      ))}
    </>
  );
}
