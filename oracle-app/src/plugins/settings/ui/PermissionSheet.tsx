import { Button, Exact, Sheet, Step, Technical, useBusy, wordsOfProblem } from "../../../sdk";
import type { Detail } from "../entities/contract";
import type { Devices, TakingBack } from "../use-cases/devices";
import change from "./Change.module.css";
import styles from "./Rules.module.css";
import { WORDS, wordsOfFault } from "./words";

const SAID = WORDS.permission;

interface PermissionSheetProps {
  readonly back: TakingBack;
  readonly technical: readonly Detail[];
  readonly devices: Pick<Devices, "takeBack" | "leave">;
}

/** One line that was always allowed: to be asked about again from now on, or left as it is. */
export function PermissionSheet({ back, technical, devices }: PermissionSheetProps) {
  const { asked, end, sending } = back;
  useBusy(sending);
  return (
    <Sheet over={asked === null ? undefined : SAID.over(asked.permission.project)} title={SAID.title} onClose={devices.leave}>
      <Step name={end === null ? "asks" : "over"}>
        {end === null ? <Asks back={back} technical={technical} devices={devices} /> : <Over end={end} onDone={devices.leave} />}
      </Step>
    </Sheet>
  );
}

function Asks({ back: { asked, sending, problem, why }, technical, devices }: PermissionSheetProps) {
  return (
    <>
      {asked !== null && (
        <>
          <code className={styles.exact}>
            <Exact>{asked.permission.line}</Exact>
          </code>
          <p>{SAID.says(asked.permission.project)}</p>
        </>
      )}
      <div role="status" className={change.plan}>
        {asked === null && problem === null && why === null && <p>{WORDS.opening}</p>}
        {why !== null && <p className={change.bad}>{wordsOfFault(why)}</p>}
        {problem !== null && why === null && <p className={change.bad}>{wordsOfProblem(problem)}</p>}
      </div>
      <Button main disabled={asked === null || sending} onClick={() => void devices.takeBack()}>
        {sending ? WORDS.wait : SAID.remove}
      </Button>
      <Button onClick={devices.leave}>{WORDS.goBack}</Button>
      {why !== null && <Technical details={technical} />}
    </>
  );
}

const Over = ({ end, onDone }: { end: NonNullable<TakingBack["end"]>; onDone: () => void }) => (
  <>
    <p role="status" className={change.said}>
      {end.step === "removed" ? SAID.removed : end.says}
    </p>
    <Button main onClick={onDone}>
      {WORDS.done}
    </Button>
  </>
);
