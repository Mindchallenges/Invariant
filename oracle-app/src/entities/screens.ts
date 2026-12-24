/** The address of a screen inside the app, and of what it is to show there. */
export function hrefOf(path: string, query: Readonly<Record<string, string>> = {}): string {
  const at = path === "" ? "/" : `/${path}/`;
  const asked = new URLSearchParams(query).toString();
  return asked ? `${at}?${asked}` : at;
}

/** An address without the slashes around it, as screens name theirs. */
export function pathOf(pathname: string): string {
  return pathname.replace(/^\/+|\/+$/g, "");
}
