"use client";

import { type ReactNode, useState, useSyncExternalStore } from "react";
import {
  Back,
  Button,
  Exact,
  Heard,
  LinkButton,
  Part,
  ScreenHead,
  TapRow,
  Technical,
  useHasScreen,
  useHost,
  useRunning,
  useSender,
  wordsOfProblem,
} from "../../../sdk";
import type { StandingPermission, TrustedDevice, Devices as Trusted } from "../entities/contract";
import { standingHere } from "../use-cases/alerting";
import { type Devices, createDevices } from "../use-cases/devices";
import { AlertsOver, Came, useAlerting } from "./AlertsSheet";
import { Fold, splitForFold } from "./Fold";
import { SheetRow } from "./Group";
import { Item } from "./Item";
import { PermissionSheet } from "./PermissionSheet";
import { RemoveSheet } from "./RemoveSheet";
import styles from "./Rules.module.css";
import { TrustSheet } from "./TrustSheet";
import { WORDS } from "./words";

const SAID = WORDS.devices;

/** Which devices see Oracle, the alerts of this one, and what was always allowed from one (board 29). */
export function DevicesScreen() {
  const { reader, clock, busy } = useHost();
  const sender = useSender();
  const [devices] = useState(() => createDevices({ reader, sender, clock, busy }));
  useRunning(devices);
  const { data, problem, back } = useSyncExternalStore(devices.watch, devices.state, devices.state);
  const [isOut, setOut] = useState(false);
  if (isOut || problem?.kind === "unpaired") return <Out />;
  return (
    <div className={styles.screen}>
      <Back screen="settings">
        <span aria-hidden="true">‹&nbsp;</span>
        {WORDS.tab}
      </Back>
      <ScreenHead title={SAID.title}>
        {data === null || problem?.kind === "refused" ? (
          // What the Mac cannot read now is said before what it read once.
          <p role="status">{problem === null ? WORDS.opening : wordsOfProblem(problem)}</p>
        ) : (
          <p>{data.asked}</p>
        )}
      </ScreenHead>
      {data !== null && <Whole trusted={data} devices={devices} onOut={() => setOut(true)} />}
      {data !== null && back !== null && <PermissionSheet back={back} technical={data.technical} devices={devices} />}
    </div>
  );
}

/** This device is not trusted any more, which the header says. The address it stands at, loaded anew, is the page that asks for a code. */
const Out = () => (
  <div className={styles.screen}>
    <p role="status">{SAID.out}</p>
    <div>
      <LinkButton main href="?">
        {SAID.trustAgain}
      </LinkButton>
    </div>
  </div>
);

interface WholeProps {
  readonly trusted: Trusted;
  readonly devices: Devices;
  readonly onOut: () => void;
}

function Whole({ trusted, devices, onOut }: WholeProps) {
  const [isTrusting, setTrusting] = useState(false);
  const [removed, setRemoved] = useState<TrustedDevice | null>(null);
  const { technical } = trusted;
  const look = () => void devices.wake();
  return (
    <>
      <Part title={WORDS.counted(SAID.list, trusted.devices.length)}>
        <ul className={styles.rows}>
          {trusted.devices.map((device) => (
            <li key={device.id}>
              <Item title={device.name} under={device.says}>
                <Remove what={device.name} onTap={() => setRemoved(device)} />
              </Item>
            </li>
          ))}
        </ul>
      </Part>
      <Button main onClick={() => setTrusting(true)}>
        {SAID.trust}
      </Button>
      <AlertsPart />
      <Permissions trusted={trusted} onAsk={devices.ask} />
      <Signing trusted={trusted} />
      <Technical details={technical} />
      {isTrusting && <TrustSheet onClose={() => setTrusting(false)} onChanged={look} />}
      {removed !== null && (
        <RemoveSheet
          device={removed}
          isAlone={trusted.devices.length === 1}
          technical={technical}
          onClose={() => setRemoved(null)}
          onChanged={look}
          onOut={onOut}
        />
      )}
    </>
  );
}

/** Heard with what it removes: there is one in every row. */
const Remove = ({ what, onTap }: { what: string; onTap: () => void }) => (
  <Button onClick={onTap}>
    {SAID.remove}
    <Heard>: {what}</Heard>
  </Button>
);

/** One reading for the row, the sheet and the test, so that they never say two things. */
function AlertsPart() {
  const [alerting, state] = useAlerting(() => undefined);
  const [isOpen, setOpen] = useState(false);
  const { alerts, problem, doing, fault, sent } = state;
  const { step } = standingHere(state);
  const isUnread = problem?.kind === "refused" || (alerts === null && problem !== null);
  const stands = isUnread ? SAID.unread : step === "unread" ? null : step === "on" ? SAID.on : SAID.off;
  return (
    <Part title={SAID.here}>
      <ul className={styles.rows}>
        <li className={styles.line}>
          <SheetRow name={<strong>{SAID.alerts}</strong>} under={WORDS.alerts.about} value={stands} onOpen={() => setOpen(true)} />
        </li>
      </ul>
      {!isUnread && step === "on" && alerts?.why_not === null && (
        <Button disabled={doing !== null} onClick={() => void alerting.test()}>
          {doing === "test" ? WORDS.wait : WORDS.alerts.test}
        </Button>
      )}
      {!isOpen && <Came fault={fault} sent={sent} />}
      {isOpen && <AlertsOver alerting={alerting} state={state} onClose={() => setOpen(false)} />}
    </Part>
  );
}

function Permissions({ trusted: { permissions, unlisted }, onAsk }: { trusted: Trusted; onAsk: (id: string) => void }) {
  const draw = ({ id, line, says }: StandingPermission) => (
    <li key={id}>
      <Item
        title={
          <code>
            <Exact>{line}</Exact>
          </code>
        }
        under={says}
      >
        <Remove what={line} onTap={() => onAsk(id)} />
      </Item>
    </li>
  );
  const [first, rest] = splitForFold(permissions ?? []);
  return (
    <Part title={WORDS.counted(SAID.permissions, permissions?.length ?? 0)}>
      {first.length > 0 && <Fold first={first.map(draw)} rest={rest.map(draw)} />}
      <p className={styles.dim}>{unlisted}</p>
    </Part>
  );
}

/** Who can sign is another feature's screen, which this app may not have. */
function Signing({ trusted: { signing, signers } }: { trusted: Trusted }) {
  const { navigation } = useHost();
  const hasScreen = useHasScreen(signers.to);
  let row: ReactNode = <Item title={SAID.signers} under={`${signing} ${SAID.atTheMac}`} />;
  if (hasScreen) row = <TapRow title={SAID.signers} under={signing} onTap={() => navigation.go(signers.to, signers.query)} />;
  return (
    <Part title={SAID.signing}>
      <ul className={styles.rows}>
        <li>{row}</li>
      </ul>
    </Part>
  );
}
