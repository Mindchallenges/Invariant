/**
 * One route of the contract, as the generated files name it.
 *
 * `Request` and `Response` are carried by the type alone, so a caller gets the
 * declared shapes without repeating the path or naming them again.
 */
export interface Route<Request, Response> {
  readonly method: "GET" | "POST";
  /** The path as declared; a part in angle brackets is filled by the caller. */
  readonly path: string;
  /** Never set. They keep the two types apart for the compiler. */
  readonly request?: Request;
  readonly response?: Response;
}

/**
 * In place of a body: a file's bytes, with no envelope around them. A type of
 * its own, because `null` says that there is no body at all.
 */
export interface Bytes {
  readonly bytes: true;
}

/** What is handed in to be sent: a file for bytes, else the declared value. */
export type Body<Request> = Request extends Bytes ? Blob : Request;

/** The address of a route, its parts filled in and its query added. */
export function addressOf(
  route: Pick<Route<unknown, unknown>, "path">,
  parts: Readonly<Record<string, string>> = {},
  query: Readonly<Record<string, string>> = {},
): string {
  const path = route.path.replace(/<(\w+)>/g, (_whole, name: string) => {
    const part = parts[name];
    if (part === undefined) throw new Error(`${route.path} needs its part "${name}"`);
    return encodeURIComponent(part);
  });
  const asked = new URLSearchParams(query).toString();
  return asked ? `${path}?${asked}` : path;
}
