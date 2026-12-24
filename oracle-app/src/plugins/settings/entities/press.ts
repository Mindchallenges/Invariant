import type { Planned } from "./contract";

/**
 * What may be pressed below a setting (boards 6 and 7): nothing yet, a moment's
 * wait for the plan, "Save", "Sign and save", or only the line for the Mac.
 */
export type Press = "nothing" | "wait" | "save" | "sign" | "at-the-mac";

/**
 * @param passkeys whether this browser can ask for one; the Mac knows the rest
 */
export function pressOf(plan: Planned | null, planning: boolean, passkeys: boolean): Press {
  if (planning) return "wait";
  if (plan === null || plan.turn === null) return "nothing";
  if (!plan.locked) return "save";
  return passkeys && plan.signing?.can === true ? "sign" : "at-the-mac";
}
