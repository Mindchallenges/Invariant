import type { ComponentType } from "react";

/** A tab in the header. It opens one of the plug-in's own screens. */
export interface Tab {
  readonly title: string;
  /** The path of the screen it opens. */
  readonly screen: string;
}

/** A screen of its own, at an address of its own. */
export interface Screen {
  /** Under the app's address; "" is the front. */
  readonly path: string;
  readonly title: string;
  /**
   * The tab that is lit on it, by the screen that tab opens; null for none. It may
   * be another plug-in's. The screen of a tab is on that tab and leaves this out.
   */
  readonly tab?: string | null;
  readonly View: ComponentType;
}

/** A block beside a document, given the document it stands beside. */
export interface DocumentBlock {
  readonly id: string;
  readonly View: ComponentType<{ readonly project: string; readonly page: string }>;
}

/**
 * A sheet a feature opens on a project's screen, behind a button of its own there. The
 * screen is another feature's: it draws the buttons and one sheet at a time, knowing none.
 */
export interface ProjectSheet {
  readonly id: string;
  /** What its button says. */
  readonly words: string;
  readonly View: ComponentType<{ readonly project: string; readonly onClose: () => void }>;
}

/**
 * What one feature contributes. Each slot is a list the host goes through; it
 * never asks which plug-in an entry came from (ADR-045 D14). A card in what
 * waits, a count and an action on a stop are the engine's half's: it alone can
 * order them, and they come with the lines (I5).
 */
export interface Plugin {
  readonly id: string;
  readonly tabs: readonly Tab[];
  readonly screens: readonly Screen[];
  readonly documentBlocks: readonly DocumentBlock[];
  readonly projectSheets: readonly ProjectSheet[];
}

const NOTHING: Omit<Plugin, "id"> = {
  tabs: [],
  screens: [],
  documentBlocks: [],
  projectSheets: [],
};

/** Declares a plug-in; a slot it leaves out is empty. */
export function definePlugin(declared: Pick<Plugin, "id"> & Partial<Plugin>): Plugin {
  const plugin = { ...NOTHING, ...declared };
  for (const tab of plugin.tabs) {
    if (!plugin.screens.some((screen) => screen.path === tab.screen)) {
      throw new Error(`${plugin.id}: the tab "${tab.title}" opens no screen of its own`);
    }
  }
  for (const { path, tab } of plugin.screens) {
    // Left out by mistake, it would be a screen that says nothing of where the reader is.
    if (tab === undefined && !plugin.tabs.some(({ screen }) => screen === path)) {
      throw new Error(`${plugin.id}: the screen "${path}" does not say which tab it belongs to`);
    }
  }
  return plugin;
}
