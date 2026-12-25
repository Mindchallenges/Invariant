/** The door for a plug-in's `entities/`: values, and nothing that can do anything. */
export { type Answer, type Problem, answered, failed } from "../entities/answer";
export { type Ago, agoOf } from "../entities/ago";
export type { Assertion, Attestation, PasskeyAsk, PasskeyFault, PasskeyMaking, Signed } from "../entities/passkey";
export type { Mark as MarkName, Rail } from "../entities/marks";
export { type Freshness, type PollState, freshnessOf } from "../entities/poll";
export { type Body, type Bytes, type Route, addressOf } from "../entities/route";
