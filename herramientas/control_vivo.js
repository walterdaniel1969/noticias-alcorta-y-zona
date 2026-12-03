#!/usr/bin/env node
/* Control en vivo: "todos ven lo mismo y actualizado" (lo corre GitHub Actions: .github/workflows/control.yml).
   Abre el portal PUBLICADO con un navegador real como lo ven los vecinos:
     - PC (Chrome de escritorio) entrando a noticiasalcortayzona.com
     - PC entrando con www (el link de la bio de Instagram)
     - celular dentro de Instagram entrando con www
     - una nota, en PC
   y en cada caso revisa que:
     - termine en noticiasalcortayzona.com (sin www)
     - cargue vitrina.js / app.js con la versión actual del repositorio (no una copia vieja)
     - cada espacio de publicidad tenga algo visible (anuncio o "Tu comercio, acá")
     - no haya errores de JavaScript
   Termina con código 1 si algo falla (GitHub le manda un mail al dueño del repositorio). */
const { chromium, devices } = require("playwright");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const RAIZ = path.join(__dirname, "..");
const SITIO = process.env.SITIO || "https://noticiasalcortayzona.com"; // SITIO=http://localhost:8000 para probar local (sin los casos www)
const huella = (a) => crypto.createHash("sha1").update(fs.readFileSync(path.join(RAIZ, a))).digest("hex").slice(0, 8);
const ESPERADAS = { "vitrina.js": huella("vitrina.js"), "app.js": huella("app.js") };
const NOTA = fs.readdirSync(path.join(RAIZ, "notas")).find((f) => f.startsWith("alcorta-")) || "acrobatas-ice-libertad.html";

const escritorio = { viewport: { width: 1366, height: 900 }, userAgent: devices["Desktop Chrome"].userAgent };
const instagram = { ...devices["Pixel 7"], userAgent: devices["Pixel 7"].userAgent + " Instagram 350.0.0.0 Android" };
const CASOS = [
  ["PC", escritorio, SITIO + "/", 2],
  ["PC con www (link de Instagram)", escritorio, "https://www.noticiasalcortayzona.com/", 2],
  ["Celular dentro de Instagram (con www)", instagram, "https://www.noticiasalcortayzona.com/", 2],
  ["Nota en PC", escritorio, SITIO + "/notas/" + NOTA.replace(/\.html$/, ""), 1],
].filter((c) => !process.env.SITIO || !c[2].includes("www."));
const HOST = new URL(SITIO).hostname;

(async () => {
  const b = await chromium.launch();
  const fallas = [];
  for (const [nombre, opciones, url, espaciosMinimos] of CASOS) {
    const ctx = await b.newContext(opciones);
    const p = await ctx.newPage();
    const errores = [];
    p.on("pageerror", (e) => errores.push(e.message));
    await p.route(/googletagmanager|google-analytics|onesignal/, (r) => r.abort());
    const mal = (m) => fallas.push(nombre + ": " + m);
    try {
      await p.goto(url + (process.env.SITIO && url.includes("/notas/") ? ".html" : "") + (url.includes("?") ? "&" : "?") + "no_medir=1", { waitUntil: "domcontentloaded", timeout: 45000 });
      // Las fotos de santafe.gob.ar no cargan desde GitHub Actions: no esperar a que termine toda la red.
      await p.waitForLoadState("networkidle", { timeout: 15000 }).catch(() => {});
      await p.waitForTimeout(2500);
      const d = await p.evaluate(() => ({
        host: location.hostname,
        scripts: [...document.scripts].map((s) => s.src).filter(Boolean),
        espacios: [...document.querySelectorAll("[data-espacio]")].map((e) => ({
          esp: e.dataset.espacio, alto: e.offsetHeight,
          contenido: !!e.querySelector("iframe, img, .vitrina-libre"),
        })),
      }));
      if (d.host !== HOST) mal("quedó en " + d.host + " (tenía que llevar al portal sin www)");
      for (const [a, h] of Object.entries(ESPERADAS)) {
        const s = d.scripts.find((x) => x.includes("/" + a));
        if (!s) mal("no carga /" + a);
        else if (!s.includes("?v=" + h)) mal("/" + a + " es una versión vieja (" + s.split("/").pop() + ", la actual es ?v=" + h + ")");
      }
      if (d.espacios.length < espaciosMinimos) mal("hay " + d.espacios.length + " espacios de publicidad (se esperaban " + espaciosMinimos + ")");
      for (const e of d.espacios) if (!e.alto || !e.contenido) mal("el espacio de publicidad " + e.esp + " está vacío o no se ve");
      if (errores.length) mal("errores de JavaScript: " + errores.slice(0, 3).join(" | "));
      console.log((fallas.some((f) => f.startsWith(nombre + ":")) ? "FALLA " : "OK    ") + nombre + " — " +
        d.espacios.map((e) => e.esp + (e.alto ? "✓" : "✗")).join(" "));
    } catch (e) {
      mal("no se pudo abrir (" + e.message.split("\n")[0] + ")");
      console.log("FALLA " + nombre);
    }
    await ctx.close();
  }
  await b.close();
  if (fallas.length) {
    console.log("\nPROBLEMAS:\n- " + fallas.join("\n- "));
    process.exit(1);
  }
  console.log("\nOK: en PC, con www y dentro de Instagram se ve el portal actual con su publicidad.");
})();
