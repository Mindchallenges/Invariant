import { definePlugin } from "../../sdk";
import { DevicesScreen } from "./ui/DevicesScreen";
import { RulesScreen } from "./ui/RulesScreen";
import { SettingsScreen } from "./ui/SettingsScreen";
import { TaskModelScreen } from "./ui/TaskModelScreen";
import { WORDS } from "./ui/words";

/**
 * What a waiting task works with is opened from its stop, so it belongs to the lines and has no tab. The
 * trusted devices, the house rules and one rule are opened from the settings, and light their tab.
 */
export default definePlugin({
  id: "oracle-settings",
  tabs: [{ title: WORDS.tab, screen: "settings" }],
  screens: [
    { path: "settings", title: WORDS.tab, View: SettingsScreen },
    { path: "model", title: WORDS.task.title, tab: "", View: TaskModelScreen },
    { path: "devices", title: WORDS.devices.title, tab: "settings", View: DevicesScreen },
    { path: "rules", title: WORDS.rules.title, tab: "settings", View: RulesScreen },
    { path: "rule", title: WORDS.rules.one, tab: "settings", View: RulesScreen },
  ],
});
