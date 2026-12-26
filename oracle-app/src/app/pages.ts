import type { Plugin, Screen } from "../sdk";
import type { Installed } from "../ui/host";

/** A tab as the header draws it, with every page that counts as being on it. */
export interface TabPlace {
  readonly title: string;
  readonly path: string;
  readonly pages: readonly string[];
}

/** The plug-ins of the registry, in its order, each under its own id. */
export function installedOf(registry: Readonly<Record<string, Plugin>>): readonly Plugin[] {
  return Object.entries(registry).map(([id, plugin]) => {
    if (plugin.id !== id) throw new Error(`the registry has ${plugin.id} under the id ${id}`);
    return plugin;
  });
}

/**
 * The pages the app is built with: every screen of the registry, and always a
 * front. Where no plug-in claims the front, the first screen stands there too;
 * where there is no screen at all there is no page here, and the host says so.
 */
export function pagesOf(plugins: readonly Plugin[]): readonly Screen[] {
  const screens = plugins.flatMap((plugin) => plugin.screens);
  const taken = new Set<string>();
  for (const { path } of screens) {
    if (taken.has(path)) throw new Error(`two screens claim the address "${path}"`);
    taken.add(path);
  }
  const first = screens[0];
  return first === undefined || taken.has("") ? screens : [{ ...first, path: "" }, ...screens];
}

export function tabsOf(plugins: readonly Plugin[]): readonly TabPlace[] {
  const screens = plugins.flatMap((plugin) => plugin.screens);
  const lent = screens.some((screen) => screen.path === "") ? undefined : screens[0]?.path;
  return plugins
    .flatMap((plugin) => plugin.tabs)
    .map(({ title, screen }) => ({
      title,
      path: screen,
      pages: [
        ...(screen === lent ? [""] : []),
        screen,
        ...screens.filter(({ path, tab }) => tab === screen && path !== screen).map(({ path }) => path),
      ],
    }));
}

/** What a screen may ask of the others, whoever contributes it. */
export function contributionsOf(plugins: readonly Plugin[]): Installed {
  return {
    screens: plugins.flatMap((plugin) => plugin.screens.map(({ path }) => path)),
    documentBlocks: plugins.flatMap((plugin) => plugin.documentBlocks),
    projectSheets: plugins.flatMap((plugin) => plugin.projectSheets),
  };
}
