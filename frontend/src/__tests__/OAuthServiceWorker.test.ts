// Exercise the real worker's fetch handler: OAuth must bypass Cache API entirely.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { runInNewContext } from "node:vm";
import { expect, test, vi } from "vitest";

test.each(["/oauth/authorize?state=private", "/oauth/consent?request=id", "/.well-known/oauth-authorization-server", "/.well-known/oauth-protected-resource/mcp", "/mcp", "/callback?code=private", "/api/oauth/connections"])("service worker leaves %s to the network", path => {
  const handlers: Record<string, (event: any) => void> = {};
  const respondWith = vi.fn();
  const caches = { open: vi.fn(), match: vi.fn() };
  const source = readFileSync(resolve(process.cwd(), "public/sw.js"), "utf8");
  runInNewContext(source, { URL, caches, self: { location: { origin: "https://terminal.example" }, addEventListener: (name: string, handler: (event: any) => void) => { handlers[name] = handler; } } });
  handlers.fetch({ request: { url: "https://terminal.example" + path, method: "GET", mode: "navigate", headers: new Headers({ accept: "text/html" }) }, respondWith });
  expect(respondWith).not.toHaveBeenCalled();
  expect(caches.open).not.toHaveBeenCalled();
  expect(caches.match).not.toHaveBeenCalled();
});
