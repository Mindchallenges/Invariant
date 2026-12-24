import type { ReactNode } from "react";
import { Box, Choice, Choices, Field, Select } from "../../../sdk";
import type { Setting, SettingChoice } from "../entities/contract";
import { type Hours, hoursOf, pickedOf, severalOf, spanOf } from "../entities/draft";
import styles from "./Controls.module.css";
import { Lock } from "./Lock";
import { WORDS } from "./words";

interface ControlsProps {
  readonly setting: Setting;
  readonly value: string | null;
  /** A choice was made. */
  readonly onPick: (value: string | null) => void;
  /** Something is being typed. */
  readonly onWrite: (value: string) => void;
}

/** What each kind of setting is changed with (board 6), a table and no question of kinds. */
const CONTROLS: Record<Setting["by"], (props: ControlsProps) => ReactNode> = {
  choices: One,
  several: Several,
  hours: Span,
  number: Typed,
  entries: Typed,
  mapping: Typed,
  text: Typed,
  nothing: () => null,
};

export function Controls(props: ControlsProps) {
  const Control = CONTROLS[props.setting.by];
  return <Control {...props} />;
}

const markOf = ({ now, locked }: SettingChoice) =>
  now || locked ? (
    <span className={styles.marks}>
      {now && WORDS.now}
      {locked && <Lock says={WORDS.lock.choice} />}
    </span>
  ) : undefined;

/** Rings are told apart by their place: nothing set is a choice with no word of its own. */
function One({ setting: { says, choices }, value, onPick }: ControlsProps) {
  const at = choices.findIndex((choice) => choice.value === value);
  return (
    <Choices rows question={says} picked={[String(at)]} onPick={([place]) => onPick(choices[Number(place)]?.value ?? null)}>
      {choices.map((choice, place) => (
        <Choice key={choice.value ?? ""} value={String(place)} title={choice.says} mark={markOf(choice)} />
      ))}
    </Choices>
  );
}

function Several({ setting: { says, choices }, value, onPick }: ControlsProps) {
  return (
    <Choices rows many question={says} picked={pickedOf(value)} onPick={(picked) => onPick(severalOf(choices, picked))}>
      {choices.map((choice) => (
        <Choice key={choice.value} value={choice.value ?? ""} title={choice.says} mark={markOf(choice)} />
      ))}
    </Choices>
  );
}

const HINTS: Partial<Record<Setting["by"], string>> = { entries: WORDS.entries, mapping: WORDS.mapping };

function Typed({ setting, value, onPick, onWrite }: ControlsProps) {
  const { by, unit, says } = setting;
  return (
    <>
      <p>{says}</p>
      <Stands setting={setting} />
      <Field
        label={WORDS.field(unit)}
        value={value ?? ""}
        onChange={onWrite}
        hint={HINTS[by]}
        figures={by === "number"}
        long={by === "mapping" || by === "text" || by === "entries"}
      />
      <NothingSet setting={setting} value={value} onPick={onPick} />
    </>
  );
}

const HOURS = Array.from({ length: 25 }, (_, at) => at);

function Span({ setting, value, onPick }: ControlsProps) {
  const hours = hoursOf(value);
  const pick = (more: Partial<Hours>) => onPick(spanOf({ ...hours, ...more }));
  return (
    <>
      <p>{setting.says}</p>
      <Stands setting={setting} />
      <div className={styles.span}>
        <Hour label={WORDS.from} value={hours.from} onPick={(from) => pick({ from })} />
        <Hour label={WORDS.to} value={hours.to} onPick={(to) => pick({ to })} />
      </div>
      <NothingSet setting={setting} value={value} onPick={onPick} />
    </>
  );
}

function Hour({ label, value, onPick }: { label: string; value: string; onPick: (hour: string) => void }) {
  return (
    <Select label={label} value={value} onChange={onPick}>
      <option value="" disabled>
        {WORDS.noHour}
      </option>
      {HOURS.map((at) => (
        <option key={at} value={String(at)}>
          {WORDS.hour(at)}
        </option>
      ))}
    </Select>
  );
}

/** How a setting with a field stands: its choices would say it by themselves. */
function Stands({ setting: { value, lock } }: { setting: Setting }) {
  return (
    <p>
      {WORDS.stands} <strong>{value}</strong>
      {lock === "always" && `. ${WORDS.always}`}
    </p>
  );
}

/** "No limit" and its like, beside a field that cannot say it. */
function NothingSet({ setting, value, onPick }: Omit<ControlsProps, "onWrite">) {
  const [nothing] = setting.choices;
  if (nothing === undefined) return null;
  return (
    <Box on={value === null} onChange={(on) => onPick(on ? null : (setting.typed ?? ""))} mark={markOf(nothing)}>
      {nothing.says}
    </Box>
  );
}
