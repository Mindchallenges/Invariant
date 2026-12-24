import { type Answer, answered, failed } from "../../../sdk/entities";
import type { Change, Planned, Planning, Setting, Settings } from "../entities/contract";
import type { Passkey, Reader, Sender } from "../../../sdk/use-cases";
import type { aHost } from "../../../../tests/a-host";
import { settled } from "../../../../tests/hand-clock";
import { createChanging } from "../use-cases/changing";
import recorded from "./recorded.json";

/** Answers recorded from the catalogue of settings, for two projects that do not exist. */
export const LISTS = recorded.lists as unknown as Record<keyof typeof recorded.lists, Settings>;
export const SETTINGS = recorded.settings as unknown as Record<keyof typeof recorded.settings, Setting>;
export const PLANS = recorded.plans as unknown as Record<keyof typeof recorded.plans, Planned>;
export const CHANGES = recorded.changes as unknown as Record<keyof typeof recorded.changes, Change>;

export const UNREACHED: Answer<never> = failed({ kind: "unreached" });
export const refused = (says: string, status = 409): Answer<never> => failed({ kind: "refused", says, status });

const GIVEN = { key_id: "k", authenticator_data: "a", client_data_json: "c", signature: "s" };

/**
 * A Mac moved by hand: each question is answered with what the test set for it,
 * or not until the test says so.
 */
export function aMacWith({ clock, busy, kept }: Pick<ReturnType<typeof aHost>, "clock" | "busy" | "kept">, setting: Setting) {
  const sent: { readonly to: string; readonly body: unknown }[] = [];
  const looks: string[] = [];
  const mac = {
    setting: answered(setting) as Answer<Setting>,
    list: answered(LISTS.billing) as Answer<Settings>,
    plan: (_asked: Planning): Answer<Planned> | Promise<Answer<Planned>> => UNREACHED,
    apply: (): Answer<Change> | Promise<Answer<Change>> => UNREACHED,
    change: (): Answer<Change> => UNREACHED,
    sign: (): Answer<Change> | Promise<Answer<Change>> => UNREACHED,
    decline: (): Answer<Change> => answered(CHANGES.declined),
  };
  const reader: Reader = {
    async read(route, asked) {
      const { path } = route;
      looks.push(`${path.replace("/api/v1", "")}?${new URLSearchParams(asked?.query).toString()}`);
      const answer = path.endsWith("/change") ? mac.change() : path.endsWith("/setting") ? mac.setting : mac.list;
      return answer as Answer<never>;
    },
  };
  const sender: Sender = {
    async send(route, body) {
      const to = route.path.replace("/api/v1/settings/", "");
      sent.push({ to, body });
      if (to === "plan") return mac.plan(body as unknown as Planning) as Answer<never>;
      return mac[to as "apply" | "sign" | "decline"]() as Answer<never>;
    },
  };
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
