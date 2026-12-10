import { expect, test } from "@playwright/test";
// Synthetic callback/API routes must not be bypassed by a worker-owned fetch.
test.use({ serviceWorkers: "block" });
const id = "11111111-1111-4111-8111-111111111111";
const title = "Daily agent for worldwide market research and long-term investment context";
for (const width of [1440, 390]) {
  test(`@smoke OAuth consent, bounded connection cards and revocation at ${width}px`, async ({ page }, info) => {
    await page.setViewportSize({ width, height: 1000 });
    const marketEnabled = width === 1440;
    const scopes = marketEnabled ? ["connection:read", "market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:report"] : ["connection:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:report"];
    const writes: any[] = []; let revoked = false, failed = false;
    await page.routeWebSocket("**/*", socket => socket.close());
    await page.route("**/api/**", async route => {
      const path = new URL(route.request().url()).pathname, method = route.request().method();
      if (path === `/api/oauth/consent/${id}`) {
        if (method === "GET") return route.fulfill({ json: { client_name: title, redirect_uri: "http://127.0.0.1:49199/callback", scopes: ["connection:read"], expires_at: 1999999999, csrf_token: "review-csrf", available_scopes: scopes, portfolio_options: [{ id, name: "Core with a documented multi-market mandate for long-term research" }] } });
        writes.push(route.request().postDataJSON());
        return route.fulfill({ json: { redirect_url: `${new URL(page.url()).origin}/oauth-test-callback?code=fixture-code` } });
      }
      if (path === "/api/oauth/status") return route.fulfill({ json: { enabled: true } });
      if (path === "/api/oauth/connections") return failed ? route.fulfill({ status: 503, json: { detail: "PRIVATE_TRACE_MUST_NOT_RENDER" } }) : route.fulfill({ json: [{ id, client_id: "preregistered-hermes-agent", name: title, scopes, portfolio_ids: [id], created_at: 1900000000, expires_at: 1999999999, revoked_at: revoked ? 1900000001 : null }] });
      if (path === `/api/oauth/connections/${id}` && method === "DELETE") { revoked = true; return route.fulfill({ status: 204 }); }
      return route.fulfill({ json: { items: [], results: [], quotes: [] } });
    });
    await page.route(/\/oauth-test-callback(?:\?|$)/, route => route.fulfill({ contentType: "text/html", body: "<h1>Agent callback received</h1>" }));
    await page.goto(`/oauth/consent?request=${id}`);
    const approval = page.getByRole("region", { name: "Agent connection approval" });
    await expect(approval.getByRole("heading", { name: title })).toBeVisible();
    await expect(approval).toContainText("Private Notes search is not enabled");
    await expect(approval.getByRole("checkbox", { name: /Allow Journal editing/ })).toBeDisabled();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio holdings reading/ })).toBeDisabled();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio ledger reading/ })).toBeDisabled();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio reporting/ })).toBeDisabled();
    await expect(approval.getByRole("checkbox", { name: /Allow Journal deletion/ })).toBeDisabled();
    if (marketEnabled) {
      const checkbox = approval.getByRole("checkbox", { name: /Allow public market research/ });
      await expect(checkbox).not.toBeChecked(); await checkbox.check();
      await expect(approval.getByRole("list", { name: "Requested permissions" })).toContainText("Search the public instrument catalogue");
    } else await expect(approval.getByRole("checkbox", { name: /Allow public market research/ })).toHaveCount(0);
    const historyCheckbox = approval.getByRole("checkbox", { name: /Allow public price history/ });
    await expect(historyCheckbox).not.toBeChecked(); await historyCheckbox.check();
    await expect(approval.getByRole("list", { name: "Requested permissions" })).toContainText("Read bounded daily closing-price history");
    const technicalCheckbox = approval.getByRole("checkbox", { name: /Allow technical observations/ });
    await expect(technicalCheckbox).not.toBeChecked(); await technicalCheckbox.check();
    await expect(approval.getByRole("list", { name: "Requested permissions" })).toContainText("No AI synthesis or trading actions");
    const noteCheckbox = approval.getByRole("checkbox", { name: /Allow private note research/ });
    await expect(noteCheckbox).not.toBeChecked(); await noteCheckbox.check();
    await expect(approval).toContainText("Journal reading is not enabled");
    await expect(approval.getByRole("list", { name: "Requested permissions" })).toContainText("No answer generation");
    const journalCheckbox = approval.getByRole("checkbox", { name: /Allow Journal reading/ });
    await expect(journalCheckbox).not.toBeChecked(); await journalCheckbox.check();
    await expect(approval).toContainText("Journal reading is enabled");
    await expect(approval).toContainText("Portfolio access is not enabled");
    const writeCheckbox = approval.getByRole("checkbox", { name: /Allow Note ingestion/ });
    await expect(writeCheckbox).not.toBeChecked(); await writeCheckbox.check();
    await expect(approval).toContainText("can create or replace the supported external Notes");
    await approval.getByRole("checkbox", { name: /Allow Journal editing/ }).check();
    await expect(approval.getByRole("checkbox", { name: /Allow Journal deletion/ })).not.toBeChecked();
    await approval.getByRole("checkbox", { name: /Allow Journal deletion/ }).check();
    await expect(approval).toContainText("Journal deletion is enabled");
    await approval.getByRole("checkbox", { name: /Allow Portfolio account reading/ }).check();
    await expect(approval.getByRole("button", { name: "Approve connection", exact: true })).toBeDisabled();
    await expect(approval.getByRole("radio", { name: "Only selected portfolios", exact: true })).toBeChecked();
    await approval.getByRole("checkbox", { name: /^Core with a documented/ }).check();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio holdings reading/ })).not.toBeChecked();
    await approval.getByRole("checkbox", { name: /Allow Portfolio holdings reading/ }).check();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio ledger reading/ })).not.toBeChecked();
    await approval.getByRole("checkbox", { name: /Allow Portfolio ledger reading/ }).check();
    await expect(approval.getByRole("checkbox", { name: /Allow Portfolio reporting/ })).not.toBeChecked();
    await approval.getByRole("checkbox", { name: /Allow Portfolio reporting/ }).check();
    await expect(approval).toContainText("Current reporting may fetch market snapshots and dated FX");
    await expect(approval.getByRole("list", { name: "Requested permissions" })).toContainText("not verified ledger cost");
    await approval.getByText("Connection details", { exact: true }).click();
    await expect(approval.getByText("http://127.0.0.1:49199/callback", { exact: true })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    await page.screenshot({ path: info.outputPath("oauth-consent.png"), fullPage: true });
    await approval.getByRole("textbox", { name: "Connection name" }).fill("Hermes daily research");
    await approval.getByRole("button", { name: "Approve connection", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Agent callback received" })).toBeVisible();
    expect(writes).toEqual([{ name: "Hermes daily research", decision: "approve", csrf_token: "review-csrf", scopes, portfolio_ids: [id], all_portfolios: false }]);
    await page.goto("/equity/settings"); await page.getByRole("tab", { name: "Agents", exact: true }).click();
    const manager = page.getByRole("region", { name: "Agent connections", exact: true });
    await expect(manager.getByRole("heading", { name: title })).toBeVisible();
    await expect(manager).toContainText("Portfolio reading: 1 selected account(s)");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    await manager.getByRole("button", { name: `Revoke ${title}`, exact: true }).click();
    await expect(manager.getByRole("status")).toHaveText("Connection revoked.");
    await expect(manager.getByRole("button", { name: `Revoke ${title}`, exact: true })).toHaveCount(0);
    await page.screenshot({ path: info.outputPath("oauth-connections.png"), fullPage: true });
    failed = true; await manager.getByRole("button", { name: "Refresh connections", exact: true }).click();
    await expect(manager.getByRole("alert")).toContainText("Connections unavailable");
    await expect(manager.getByRole("heading", { name: title })).toHaveCount(0);
    await expect(page.getByText("PRIVATE_TRACE_MUST_NOT_RENDER")).toHaveCount(0);
    await page.goto("/oauth/consent");
    await expect(page.getByRole("alert")).toContainText("missing or invalid");
    await expect(page.getByRole("button", { name: "Approve connection", exact: true })).toHaveCount(0);
  });
}
