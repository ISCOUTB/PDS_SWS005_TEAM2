/**
 * Pruebas de configuracion: el proxy del dev server de Vite debe cubrir
 * todas las rutas del backend que usa la capa api/.
 */
import { describe, expect, it } from "vitest";
import viteConfig from "../../vite.config.js";

const proxy = Object.keys(viteConfig.server?.proxy ?? {});

// codigo fuente de los modulos de api, para sacar las rutas que realmente usan
const fuentes = import.meta.glob("../api/*Api.js", {
  query: "?raw",
  import: "default",
  eager: true,
});

function rutasUsadasPorLaApi() {
  const rutas = new Set();
  for (const codigo of Object.values(fuentes)) {
    for (const [, ruta] of codigo.matchAll(/request\(\s*["`](\/[a-z]+)/g)) {
      rutas.add(ruta);
    }
  }
  return [...rutas].sort();
}

describe("proxy de Vite", () => {
  it.each(["/auth", "/products", "/categories", "/favorites", "/pricing"])(
    "incluye %s",
    (ruta) => {
      expect(proxy).toContain(ruta);
    }
  );

  // F3 (corregido): antes el proxy no tenia /cart ni /orders y en
  // `npm run dev` esas peticiones las respondia Vite con el index.html.
  it("F3: incluye /cart y /orders, que usan cartApi y ordersApi", () => {
    expect(proxy).toEqual(expect.arrayContaining(["/cart", "/orders"]));
  });

  it("F3: cubre todas las rutas que llaman los modulos de api/", () => {
    const rutas = rutasUsadasPorLaApi();
    expect(rutas).toEqual(["/auth", "/cart", "/orders", "/pricing", "/products"]);
    for (const ruta of rutas) {
      expect(proxy, `falta ${ruta} en server.proxy`).toContain(ruta);
    }
  });
});
