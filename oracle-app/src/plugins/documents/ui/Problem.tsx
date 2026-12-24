import { type Problem as Why, wordsOfProblem } from "../../../sdk";

/** Why something is not here. */
export function Problem({ why }: { why: Why }) {
  return <p role="status">{wordsOfProblem(why)}</p>;
}
