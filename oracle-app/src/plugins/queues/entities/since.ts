/** Since when something waits, as a person would say it. */
export type Since =
  | { readonly on: "morning" | "afternoon" | "evening" | "yesterday" }
  | { readonly on: "day"; readonly date: Date; readonly isThisYear: boolean };

const midnight = (at: Date) => new Date(at.getFullYear(), at.getMonth(), at.getDate()).getTime();
const DAY = 86_400_000;

/**
 * The engine words a stop so ("your call since this morning"); a card is worded
 * here, since it stays on the screen while the day goes on.
 *
 * @param since seconds since 1970, by the Mac's clock
 * @param now milliseconds since 1970, by this device's
 */
export function sinceOf(since: number, now: number): Since {
  const [date, today] = [new Date(since * 1000), new Date(now)];
  // Rounded: the night the clocks change is an hour longer or shorter.
  const days = Math.round((midnight(today) - midnight(date)) / DAY);
  if (days > 1) return { on: "day", date, isThisYear: date.getFullYear() === today.getFullYear() };
  if (days === 1) return { on: "yesterday" };
  const hour = date.getHours();
  return { on: hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening" };
}
