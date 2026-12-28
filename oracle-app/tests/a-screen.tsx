import { act, render } from "@testing-library/react";
import { onTestFinished } from "vitest";
import type { Plugin } from "../src/sdk";
import { type Host, HostProvider, ScreenPath } from "../src/ui/host";
import { ALONE_AT, aHost } from "./a-host";
import { settled } from "./hand-clock";

/** A host whose address a test can move. */
type Moved = Host & Pick<ReturnType<typeof aHost>, "address">;

interface Shown<H extends Moved> {
  /** What the address says after the screen's own path. */
  readonly query?: Readonly<Record<string, string>>;
  /** The host around it; without one, a Mac that answers nothing. */
  readonly host?: H;
}

/**
 * A plug-in's screen as the app has it: in the host, at an address, which the
 * page knows only once it runs, and which follows the browser's history. The one
 * way a plug-in's tests reach the host's provider.
 */
export async function showScreen<H extends Moved = ReturnType<typeof aHost>>(
  plugin: Plugin,
  path: string,
  { query = {}, host = aHost() as Moved as H }: Shown<H> = {},
) {
  const screen = plugin.screens.find((one) => one.path === path);
  if (screen === undefined) throw new Error(`${plugin.id} has no screen "${path}"`);
  // In the step that is there: what is noted in it is what a screen comes back to.
  window.history.replaceState(window.history.state, "", `?${new URLSearchParams(query).toString()}`);
  const follow = () => act(() => host.address.became(window.location.search.slice(1)));
  window.addEventListener("popstate", follow);
  onTestFinished(() => window.removeEventListener("popstate", follow));
  const drawn = render(
    <HostProvider value={host}>
      <ScreenPath value={ALONE_AT}>
        <screen.View />
      </ScreenPath>
    </HostProvider>,
  );
  follow();
  await act(settled);
  return { host, ...drawn };
}
