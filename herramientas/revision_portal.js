#!/usr/bin/env node
/* Revisión del portal publicado con un navegador real (lo corre GitHub Actions a pedido:
   .github/workflows/revision.yml). Simula celulares, abre noticiasalcortayzona.com y deja en el
   registro de la corrida: errores de la página, si aparecen la invitación a instalar y los botones
   de app y avisos, el estado del service worker y de OneSignal (avisos). No se suscribe ni envía nada. */
const { chromium, devices } = require("playwright");
const SITIO = process.env.SITIO || "https://noticiasalcortayzona.com/";

(async () => {
  const b = await chromium.launch(process.env.PERMISO_AVISOS ? { channel: "chromium" } : {});
  const casos = [
    ["Android Chrome", { ...devices["Pixel 7"] }],
    ["Android dentro de Instagram", { ...devices["Pixel 7"], userAgent: devices["Pixel 7"].userAgent + " Instagram 350.0.0.0 Android" }],
    ["iPhone Safari", { ...devices["iPhone 14"] }],
  ];
  for (const [nombre, opciones] of casos) {
    const ctx = await b.newContext(opciones);
    const p = await ctx.newPage();
    const errores = [];
    const consola = [];
    p.on("pageerror", (e) => errores.push(e.message));
    p.on("console", (m) => { if (["error", "warning"].includes(m.type()) || /onesignal|push|service ?worker/i.test(m.text())) consola.push(m.type() + ": " + m.text().slice(0, 240)); });
    p.on("requestfailed", (r) => consola.push("FALLÓ " + r.url().slice(0, 120) + " " + (r.failure() || {}).errorText));
    if (process.env.PERMISO_AVISOS) {
      await ctx.grantPermissions(["notifications"], { origin: SITIO.replace(/\/$/, "") });
      await ctx.addInitScript(() => {
        window.OneSignalDeferred = window.OneSignalDeferred || [];
        window.OneSignalDeferred.unshift(function (OS) { try { OS.Debug.setLogLevel("trace"); } catch (e) {} });
      });
    }
    await p.goto(SITIO, { waitUntil: "load", timeout: 60000 });
    await p.waitForTimeout(20000);
    if (process.env.PERMISO_AVISOS && nombre === "Android Chrome") {
      const r = await p.evaluate(() => new Promise((ok) => {
        const fin = setTimeout(() => ok({ timeout: true }), 20000);
        (window.OneSignalDeferred = window.OneSignalDeferred || []).push(async function (OS) {
          const out = {};
          try { out.permisoOS = OS.Notifications.permission; } catch (e) { out.e1 = e.message; }
          try { await OS.User.PushSubscription.optIn(); } catch (e) { out.optInError = e.message; }
          await new Promise((r) => setTimeout(r, 6000));
          try { out.optedIn = OS.User.PushSubscription.optedIn; out.subId = OS.User.PushSubscription.id; out.token = !!OS.User.PushSubscription.token; } catch (e) { out.e2 = e.message; }
          clearTimeout(fin); ok(out);
        });
      }));
      console.log("Prueba de suscripción:", JSON.stringify(r));
    }
    const estado = await p.evaluate(async () => {
      const r = {};
      r.tarjetaInstalar = !!document.querySelector("#nam-app");
      r.textoTarjeta = (document.querySelector("#nam-app") || {}).innerText || "";
      r.enlaceInstalar = !!document.querySelector(".nam-app-acceso");
      r.botonAvisos = !!document.querySelector(".nam-avisos-acceso");
      r.oneSignalCargado = typeof window.OneSignal === "object";
      try { r.oneSignalSoportado = window.OneSignal && window.OneSignal.Notifications ? window.OneSignal.Notifications.isPushSupported() : null; } catch (e) { r.oneSignalSoportado = "error " + e.message; }
      try { r.permiso = typeof Notification !== "undefined" ? Notification.permission : "sin Notification"; } catch (e) {}
      r.slidedown = !!document.querySelector("#onesignal-slidedown-container, .onesignal-slidedown-container");
      try {
        const regs = await navigator.serviceWorker.getRegistrations();
        r.serviceWorkers = regs.map((x) => (x.active || x.installing || x.waiting || {}).scriptURL || "?");
      } catch (e) { r.serviceWorkers = "error " + e.message; }
      r.appJs = [...document.scripts].map((s) => s.src).filter((s) => /app\.js|onesignal/i.test(s));
      return r;
    });
    console.log("\n===== " + nombre + " =====");
    console.log(JSON.stringify(estado, null, 2));
    console.log("Errores de página:", errores.length ? errores : "ninguno");
    console.log("Consola:", consola.length ? "\n  " + consola.slice(0, 60).join("\n  ") : "nada");
    await ctx.close();
  }
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
