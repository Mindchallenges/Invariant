// What runs in the drawing frame, after Mermaid itself (ADR-045 I21).
//
// The frame has an origin of its own and no network. The page hands it one end
// of a channel in the first message and speaks through that alone. In come a
// drawing and the look; out go two numbers, or that it failed. Nothing of the
// drawing is ever sent back: the page would have to trust it.
(() => {
  "use strict";
  const LONGEST = 20000;

  /** The colours of the design's tokens in Mermaid's own names. */
  const themeOf = ({ colours: c, dark, size }) => ({
    darkMode: dark,
    fontFamily: "Overpass, sans-serif",
    fontSize: size,
    background: c.bg,
    mainBkg: c.panel,
    textColor: c.ink,
    titleColor: c.ink,
    lineColor: c.dim,
    primaryColor: c.panel,
    primaryTextColor: c.ink,
    primaryBorderColor: c.edge,
    secondaryColor: c.rule,
    secondaryTextColor: c.ink,
    secondaryBorderColor: c.edge,
    tertiaryColor: c.bg,
    tertiaryTextColor: c.ink,
    tertiaryBorderColor: c.edge,
    clusterBkg: c.bg,
    clusterBorder: c.edge,
    edgeLabelBackground: c.bg,
    noteBkgColor: c.sheet,
    noteTextColor: c.ink,
    noteBorderColor: c.pick,
    errorBkgColor: c.bg,
    errorTextColor: c.bad,
  });

  /** All of it is fixed here: `secure` names what no drawing may set for itself. */
  const settingsOf = (look) => {
    const settings = {
      startOnLoad: false,
      suppressErrorRendering: true,
      securityLevel: "strict",
      htmlLabels: false,
      flowchart: { htmlLabels: false },
      maxTextSize: LONGEST,
      theme: "base",
      themeVariables: themeOf(look),
      fontFamily: "Overpass, sans-serif",
    };
    return { ...settings, secure: [...Object.keys(settings), "secure", "maxEdges", "themeCSS", "look"] };
  };

  const place = document.getElementById("drawing");
  let turn = 0;

  async function draw({ source, look }) {
    turn += 1;
    const mine = turn;
    // The widths of the letters are measured, so the typeface must be there.
    await document.fonts.load(`400 ${look.size} Overpass`);
    mermaid.initialize(settingsOf(look));
    const { svg } = await mermaid.render(`drawing-${mine}`, source);
    if (mine !== turn) return null;
    place.innerHTML = svg;
    // A link would lead the frame itself away: it shows its words and no more.
    // A picture from elsewhere is refused by the policy; its address goes too.
    for (const element of place.querySelectorAll("*")) {
      const kept = element.localName === "a" ? /^$/ : /^(#|data:)/;
      for (const { name, value } of [...element.attributes]) {
        if (/href$/i.test(name) && !kept.test(value)) element.removeAttribute(name);
      }
    }
    const drawn = place.querySelector("svg");
    const { width, height } = drawn.viewBox.baseVal;
    return { width: Math.ceil(width), height: Math.ceil(height) };
  }

  addEventListener("message", function first(event) {
    const [page] = event.ports;
    if (event.source !== parent || page === undefined) return;
    removeEventListener("message", first);
    page.onmessage = ({ data }) => {
      draw(data).then(
        (size) => size !== null && page.postMessage(size),
        () => page.postMessage({ failed: true }),
      );
    };
  });
})();
