import { expect, test } from "@playwright/test";

for (const width of [1440, 390]) test(`@smoke Password changes verify current credentials, retain errors and sign out on success at ${width}px`, async ({ page }, info) => {
  await page.setViewportSize({ width, height: 1000 }); let succeed = false; const changes: { body: any; authorization: string | undefined }[] = [];
  await page.context().routeWebSocket("**/*", socket => socket.close());
  await page.context().route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/change-password")) {
      changes.push({ body: route.request().postDataJSON(), authorization: route.request().headers().authorization });
      return succeed ? route.fulfill({ status: 204 }) : route.fulfill({ status: 403, json: { detail: "Current password is incorrect" } });
    }
    return route.fulfill({ json: { items: [], results: [], alerts: [] } });
  });
  await page.goto("/account"); const main = page.getByRole("main", { name: "Account workspace", exact: true });
  await main.locator("summary").filter({ hasText: /^Change password$/ }).click(); const form = main.getByRole("region", { name: "Change password", exact: true });
  await form.getByLabel("Current password", { exact: true }).fill("current-secret"); await form.getByLabel("New password", { exact: true }).fill("new-secret-password"); await form.getByLabel("Confirm new password", { exact: true }).fill("new-secret-password"); await form.getByRole("button", { name: "Change password and sign out", exact: true }).click();
  await expect(form.getByRole("alert")).toContainText("retry manually"); await expect(form.getByLabel("Current password", { exact: true })).toHaveValue("current-secret"); await expect(form.getByLabel("Current password", { exact: true })).toHaveAttribute("type", "password");
  await main.getByRole("button", { name: "Save account details", exact: true }).click(); expect(await page.evaluate(() => localStorage.getItem("ot.account.profile"))).not.toContain("current-secret"); expect(changes).toHaveLength(1);
  await expect(form.getByRole("button")).toBeVisible(); await form.getByRole("button").scrollIntoViewIfNeeded(); expect(await main.evaluate(el => el.scrollWidth <= el.clientWidth + 1)).toBe(true); await page.screenshot({ path: info.outputPath("password-change-failed.png"), fullPage: true, animations: "disabled" });
  succeed = true; await form.getByRole("button", { name: "Change password and sign out", exact: true }).click(); await expect(page).toHaveURL(/\/login$/); await expect(page.getByRole("status")).toContainText("Password changed. Sign in with your new password.");
  expect(changes).toHaveLength(2); expect(changes[1].body).toEqual({ current_password: "current-secret", new_password: "new-secret-password" }); expect(changes[1].authorization).toMatch(/^Bearer /); expect(await page.evaluate(() => localStorage.getItem("ot-access-token"))).toBeNull(); expect(await page.evaluate(() => localStorage.getItem("ot-refresh-token"))).toBeNull();
  await page.screenshot({ path: info.outputPath("password-change-confirmed.png"), fullPage: true, animations: "disabled" });
});
test("@smoke Password-change validation blocks mismatched credentials without a request", async ({ page }) => {
  let changes = 0; await page.context().routeWebSocket("**/*", socket => socket.close()); await page.context().route("**/api/**", route => { if (new URL(route.request().url()).pathname.endsWith("/auth/change-password")) changes++; return route.fulfill({ json: { items: [], results: [], alerts: [] } }); });
  await page.goto("/account"); await page.locator("summary").filter({ hasText: /^Change password$/ }).click(); const form = page.getByRole("region", { name: "Change password", exact: true }); await form.getByLabel("Current password", { exact: true }).fill("current-secret"); await form.getByLabel("New password", { exact: true }).fill("new-secret-password"); await form.getByLabel("Confirm new password", { exact: true }).fill("does-not-match"); await form.getByRole("button", { name: "Change password and sign out", exact: true }).click(); await expect(form.getByRole("alert")).toContainText("matching new passwords"); expect(changes).toBe(0);
});
