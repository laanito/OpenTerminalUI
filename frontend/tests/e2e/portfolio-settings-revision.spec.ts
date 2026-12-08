import { expect, test } from "@playwright/test";
import { portfolioAcceptanceRoutes } from "./portfolio-acceptance-fixtures";

test("@smoke Portfolio settings preserve conflicting drafts and require reviewing a fresh account", async ({ page }) => {
  await portfolioAcceptanceRoutes(page);
  let revision = 3;
  const saves: any[] = [];
  await page.route("**/api/portfolios", route => route.fulfill({ json: { items: [{ id: "p1", name: "Core", description: "Existing mandate", currency: "USD", benchmark_symbol: "SPY", revision }] } }));
  await page.route("**/api/portfolios/p1", route => {
    expect(route.request().method()).toBe("PATCH");
    const body = route.request().postDataJSON(); saves.push(body);
    if (saves.length === 1) {
      expect(body.expected_revision).toBe(3);
      revision = 4;
      return route.fulfill({ status: 409, json: { detail: "Portfolio settings changed" } });
    }
    expect(body.expected_revision).toBe(4);
    revision = 5;
    return route.fulfill({ json: { status: "updated", id: "p1", revision } });
  });
  await page.goto("/equity/portfolio?portfolio=p1&reporting_currency=USD");
  await page.getByRole("button", { name: "Portfolio settings", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Portfolio settings · Core", exact: true });
  await dialog.getByLabel("Portfolio thesis").fill("Keep this draft");
  await dialog.getByRole("button", { name: "Save portfolio settings", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("Portfolio settings changed");
  await expect(dialog.getByLabel("Portfolio thesis")).toHaveValue("Keep this draft");
  expect(saves).toHaveLength(1);
  await page.keyboard.press("Escape"); await expect(dialog).toHaveCount(0);
  await page.getByRole("button", { name: "Refresh report", exact: true }).click();
  await expect(page.getByRole("button", { name: "Portfolio settings", exact: true })).toBeEnabled();
  await page.getByRole("button", { name: "Portfolio settings", exact: true }).click();
  await dialog.getByLabel("Portfolio thesis").fill("Reviewed fresh account");
  await dialog.getByRole("button", { name: "Save portfolio settings", exact: true }).click();
  await expect(dialog).toHaveCount(0);
  expect(saves).toHaveLength(2);
});
