import { useState } from "react";
import { Choice, Choices } from "../../../sdk";
import type { NewTask } from "../entities/contract";
import { type ChooserProps, Choosing } from "./Choosing";
import { WORDS } from "./words";

const SAID = WORDS.adding;

/** Where on the line a task goes: next, at the end, or behind one that is there. */
export function AddPlace({ data, wanted, adding, onBack }: ChooserProps) {
  const [place, setPlace] = useState(wanted.place);
  const [behind, setBehind] = useState(wanted.after?.key ?? null);
  const after = data.after.find(({ key }) => key === behind) ?? null;
  const isWhole = place !== "after" || after !== null;
  return (
    <Choosing
      take={SAID.takePlace}
      onTake={isWhole ? () => adding.pick({ place, after: place === "after" ? after : null }) : null}
      onBack={onBack}
    >
      <Choices rows question={data.ahead} picked={[place]} onPick={([one]) => setPlace(one as NewTask["place"])}>
        <Choice value="next" title={data.next} />
        <Choice value="end" title={SAID.atTheEnd} />
        {data.after.length > 0 && (
          <Choice value="after" title={SAID.afterOne}>
            {SAID.afterMore}
          </Choice>
        )}
      </Choices>
      {place === "after" && data.after.length > 0 && (
        <Choices rows question={SAID.whichTask} picked={behind === null ? [] : [behind]} onPick={([key]) => setBehind(key ?? null)}>
          {data.after.map(({ key, title }) => (
            <Choice key={key} value={key} title={title} />
          ))}
        </Choices>
      )}
    </Choosing>
  );
}
