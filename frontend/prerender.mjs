// Render the actual public homepage at build time. Never serialize account data.
import { createServer } from "vite";
import { readFile, writeFile } from "node:fs/promises";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";

const server = await createServer({
  configFile: false,
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
  appType: "custom",
});
try {
  const { App } = await server.ssrLoadModule("/src/main.tsx");
  const markup = renderToStaticMarkup(
    createElement(MemoryRouter, {}, createElement(App)),
  ).replaceAll('href="/', 'href="#/');
  if (!markup.includes('href="#/Check"')) throw Error("Missing public links");
  const html = await readFile("dist/index.html", "utf8");
  const sheet = html.match(
    /<link rel="stylesheet"[^>]*href="(\/assets\/[^"]+\.css)"[^>]*>/,
  );
  if (!sheet) throw Error("Missing entry stylesheet");
  const css = await readFile("dist" + sheet[1], "utf8");
  // Hash routes share one HTML file. Hide the home preview on deep links.
  const preview =
    '<script>if(location.hash.length>2||sessionStorage.token)document.documentElement.classList.add("skip-home")</script>';
  await writeFile(
    "dist/index.html",
    html
      .replace(
        sheet[0],
        () =>
          "<style>" +
          css +
          ".skip-home #preview{display:none}</style>" +
          preview,
      )
      .replace(
        '<div id="root"></div>',
        () => '<div id="root"><div id="preview">' + markup + "</div></div>",
      ),
  );
} finally {
  await server.close();
}
