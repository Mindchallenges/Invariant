import { type Answer, answered, failed } from "../../../sdk/entities";
import type {
  Alerts,
  Change,
  DeviceCode,
  DevicePlanning,
  Devices,
  FoundLines,
  PermissionAsked,
  PermissionBack,
  Planned,
  Planning,
  Rule,
  RulePlanned,
  RulePlanning,
  Rulebook,
  Setting,
  Settings,
  TaskModel,
  TaskModelPlanning,
} from "../entities/contract";
import type { Passkey, Reader, Sender } from "../../../sdk/use-cases";
import { type aHost, remembering } from "../../../../tests/a-host";
import { settled } from "../../../../tests/hand-clock";
import { createChanging } from "../use-cases/changing";
import recorded from "./recorded.json";

/** Answers recorded from the engine, over the catalogue of settings, made-up house rules and devices, and two projects that do not exist. */
export const LISTS = recorded.lists as unknown as Record<keyof typeof recorded.lists, Settings>;
export const SETTINGS = recorded.settings as unknown as Record<keyof typeof recorded.settings, Setting>;
export const PLANS = recorded.plans as unknown as Record<keyof typeof recorded.plans, Planned>;
export const CHANGES = recorded.changes as unknown as Record<keyof typeof recorded.changes, Change>;
export const TASKS = recorded.tasks as unknown as Record<keyof typeof recorded.tasks, TaskModel>;
export const ALERTS = recorded.alerts as unknown as Record<keyof typeof recorded.alerts, Alerts>;
export const BOOKS = recorded.rulebooks as unknown as Record<keyof typeof recorded.rulebooks, Rulebook>;
export const RULES = recorded.rules as unknown as Record<keyof typeof recorded.rules, Rule>;
export const FOUND = recorded.found as unknown as Record<keyof typeof recorded.found, FoundLines>;
export const RULED = recorded.ruled as unknown as Record<keyof typeof recorded.ruled, RulePlanned>;
export const DEVICES = recorded.devices as unknown as Record<keyof typeof recorded.devices, Devices>;
export const CODES = recorded.codes as unknown as Record<keyof typeof recorded.codes, DeviceCode>;
export const PERMISSIONS = recorded.permissions as unknown as Record<keyof typeof recorded.permissions, PermissionAsked>;

export const UNREACHED: Answer<never> = failed({ kind: "unreached" });
export const UNPAIRED: Answer<never> = failed({ kind: "unpaired" });
export const refused = (says: string, status = 409): Answer<never> => failed({ kind: "refused", says, status });

const GIVEN = { key_id: "k", authenticator_data: "a", client_data_json: "c", signature: "s" };

type Later<T> = Answer<T> | Promise<Answer<T>>;

/**
 * A Mac moved by hand: each question is answered with what the test set for it,
 * or not until the test says so.
 */
export function aMacWith(
  { clock, busy, kept }: Pick<ReturnType<typeof aHost>, "clock" | "busy" | "kept">,
  setting: Setting = SETTINGS.cap,
) {
  const sent: { readonly to: string; readonly body: unknown }[] = [];
  const looks: string[] = [];
  const mac = {
    setting: answered(setting) as Answer<Setting>,
    list: answered(LISTS.billing) as Answer<Settings>,
    plan: (_asked: Planning): Later<Planned> => UNREACHED,
    apply: (): Later<Change> => UNREACHED,
    change: (): Answer<Change> => UNREACHED,
    sign: (): Later<Change> => UNREACHED,
    decline: (): Answer<Change> => answered(CHANGES.declined),
    task: UNREACHED as Answer<TaskModel>,
    workPlan: (_asked: TaskModelPlanning): Answer<Planned> => UNREACHED,
    alerts: UNREACHED as Later<Alerts>,
    alertsOn: (): Later<Alerts> => UNREACHED,
    alertsOff: (): Answer<Alerts> => UNREACHED,
    alertsTest: (): Answer<Alerts> => UNREACHED,
    book: (_project: string | undefined): Later<Rulebook> => UNREACHED,
    rule: UNREACHED as Answer<Rule>,
    lines: (_path: string | undefined): Later<FoundLines> => UNREACHED,
    rulePlan: (_asked: RulePlanning): Later<RulePlanned> => UNREACHED,
    devices: UNREACHED as Answer<Devices>,
    devicePlan: (_asked: DevicePlanning): Later<Planned> => UNREACHED,
    code: (): Later<DeviceCode> => UNREACHED,
    stopCode: (): Later<DeviceCode> => UNREACHED,
    permission: (): Later<PermissionAsked> => UNREACHED,
    takeBack: (_asked: PermissionBack): Later<Devices> => UNREACHED,
  };
  type Query = Readonly<Record<string, string>>;
  const reads: Readonly<Record<string, (query: Query) => unknown>> = {
    "/settings": () => mac.list,
    "/setting": () => mac.setting,
    "/settings/change": () => mac.change(),
    "/settings/task": () => mac.task,
    "/alerts": () => mac.alerts,
    "/rulebook": ({ project }) => mac.book(project),
    "/rulebook/rule": () => mac.rule,
    "/rulebook/lines": ({ path }) => mac.lines(path),
    "/devices": () => mac.devices,
    "/devices/code": () => mac.code(),
    "/devices/permission": () => mac.permission(),
  };
  const takes: Readonly<Record<string, (body: unknown) => unknown>> = {
    plan: (body) => mac.plan(body as Planning),
    apply: () => mac.apply(),
    sign: () => mac.sign(),
    decline: () => mac.decline(),
    "task/plan": (body) => mac.workPlan(body as TaskModelPlanning),
    "/alerts": () => mac.alertsOn(),
    "/alerts/off": () => mac.alertsOff(),
    "/alerts/test": () => mac.alertsTest(),
    "/rulebook/plan": (body) => mac.rulePlan(body as RulePlanning),
    "/devices/plan": (body) => mac.devicePlan(body as DevicePlanning),
    "/devices/code/stop": () => mac.stopCode(),
    "/devices/permission/remove": (body) => mac.takeBack(body as PermissionBack),
  };
  const plain: Reader = {
    async read({ path }, asked) {
      const from = path.replace("/api/v1", "");
      looks.push(`${from}?${new URLSearchParams(asked?.query).toString()}`);
      return (await reads[from]?.(asked?.query ?? {})) as Answer<never>;
    },
  };
  const sender: Sender = {
    async send({ path }, body) {
      const to = path.replace("/api/v1", "").replace("/settings/", "");
      sent.push({ to, body });
      return (await takes[to]?.(body)) as Answer<never>;
    },
  };
  const reader = remembering(plain, clock);
  const passkey = {
    can: (): boolean => true,
    assert: async (): ReturnType<Passkey["assert"]> => GIVEN,
    create: async (): ReturnType<Passkey["create"]> => "unavailable",
  };
  return { mac, clock, busy, sent, looks, reader, sender, passkey, kept };
}

export type AMac = ReturnType<typeof aMacWith>;

/** One setting open on it, already read. */
export async function open(at: AMac, setting: Setting, onChanged: () => void = () => {}) {
  const changing = createChanging({ ...at, project: setting.project, key: setting.key, onChanged });
  changing.start();
  await settled();
  return changing;
}

export const bodies = (at: AMac, to: string) => at.sent.filter((one) => one.to === to).map((one) => one.body);

export { answered, failed, settled };
