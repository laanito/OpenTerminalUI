import type { Page } from "@playwright/test";

/** Call after setting the browser clock, before the first navigation. */
export async function seedClockRelativeSession(page: Page) {
  // Host-dated storage can be weeks ahead of a fixed test clock. Its refresh
  // timeout then exceeds the browser's signed 32-bit limit and fires at once.
  await page.addInitScript(() => {
    const token = (seconds: number) => `x.${btoa(JSON.stringify({
      sub: "e2e-user", email: "e2e@example.com", role: "trader",
      exp: Math.floor(Date.now() / 1000) + seconds,
    }))}.y`;
    localStorage.setItem("ot-access-token", token(3600));
    localStorage.setItem("ot-refresh-token", token(7200));
  });
}
