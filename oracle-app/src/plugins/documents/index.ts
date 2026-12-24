import { definePlugin } from "../../sdk";
import { DocumentsScreen } from "./ui/DocumentsScreen";
import { PageScreen } from "./ui/PageScreen";
import { WORDS } from "./ui/words";

export default definePlugin({
  id: "oracle-documents",
  tabs: [{ title: WORDS.tab, screen: "documents" }],
  screens: [
    { path: "documents", title: WORDS.tab, View: DocumentsScreen },
    { path: "page", title: WORDS.tab, tab: "documents", View: PageScreen },
  ],
});
