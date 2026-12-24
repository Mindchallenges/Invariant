/**
 * The first sentence of what follows, "Permanent.", apart from the rest: by itself
 * it says whether somebody is asked again. A single sentence is all of it.
 */
export function leadOf(says: string): { readonly lead: string; readonly rest: string } {
  const lead = /^[^.!?]*[.!?](?=\s)/.exec(says)?.[0] ?? says;
  return { lead, rest: says.slice(lead.length) };
}
