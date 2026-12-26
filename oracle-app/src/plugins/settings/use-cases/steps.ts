import {
  getSettingsChange,
  postSettingsApply,
  postSettingsDecline,
  postSettingsSign,
} from "../entities/contract";
import type { ChangeSteps, Reader, Sender } from "../../../sdk/use-cases";

/** The routes every change of this feature is followed by, whatever its plan was about. */
export const stepsAfter = (reader: Reader, sender: Sender): Omit<ChangeSteps<unknown>, "plan"> => ({
  apply: (turn) => sender.send(postSettingsApply, { turn }),
  look: (turn) => reader.read(getSettingsChange, { query: { turn } }),
  sign: (signed) => sender.send(postSettingsSign, signed),
  decline: (turn) => sender.send(postSettingsDecline, { turn }),
});
