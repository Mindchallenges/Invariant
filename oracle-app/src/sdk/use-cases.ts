/** The door for a plug-in's `use-cases/` and `adapters/`: the ports it may name. */
export * from "./entities";
export type { ActionState, Actions } from "../use-cases/action";
export type { Busy } from "../use-cases/busy";
export {
  type Begins,
  type ChangeCommand,
  type ChangeState,
  type ChangeSteps,
  type WhyNotDone,
  createChange,
  isDone,
} from "../use-cases/change";
export { createOlder } from "../use-cases/ageing";
export { happened } from "../use-cases/deeds";
export { type Poll, createPoll } from "../use-cases/poll";
export type {
  Address,
  Asked,
  Cancel,
  Clock,
  Files,
  Here,
  KeepingReader,
  Kept,
  Navigation,
  Passkey,
  Reader,
  Repeated,
  Sender,
  Sending,
} from "../use-cases/ports";
export { type SignState, type Signing, createSigning } from "../use-cases/sign";
export { type Watched, createWatched } from "../use-cases/watched";
