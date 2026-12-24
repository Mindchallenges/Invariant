import { definePlugin } from "../../sdk";
import { SettingsScreen } from "./ui/SettingsScreen";
import { WORDS } from "./ui/words";

export default definePlugin({
  id: "oracle-settings",
  tabs: [{ title: WORDS.tab, screen: "settings" }],
  screens: [{ path: "settings", title: WORDS.tab, View: SettingsScreen }],
});
