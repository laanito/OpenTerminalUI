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

test("@smoke Portfolio opening-cash unit conflict explains recovery without losing the draft at 390px", async ({ page }) => {
  await page.setViewportSize({ width:390,height:900 });
  await portfolioAcceptanceRoutes(page);
  const saves: any[]=[];
  await page.route("**/api/portfolios",route=>route.fulfill({json:{items:[{id:"p1",name:"Core",description:"Existing mandate",currency:"USD",starting_cash:100,benchmark_symbol:"SPY",revision:3}]}}));
  await page.route("**/api/portfolios/p1",route=>{
    expect(route.request().method()).toBe("PATCH");
    const body=route.request().postDataJSON();saves.push(body);
    expect(body.expected_revision).toBe(3);
    if(saves.length===1){
      expect(body.currency).toBe("EUR");
      return route.fulfill({status:409,json:{detail:"Portfolio base currency cannot change while recorded opening cash is nonzero or invalid."}});
    }
    expect(body.currency).toBe("USD");expect(body.description).toBe("Keep denomination draft");
    return route.fulfill({json:{status:"updated",id:"p1",revision:4}});
  });
  await page.goto("/equity/portfolio?portfolio=p1&reporting_currency=USD");
  await page.getByRole("button",{name:"Portfolio settings",exact:true}).click();
  const dialog=page.getByRole("dialog",{name:"Portfolio settings · Core",exact:true});
  await dialog.getByLabel("Portfolio thesis").fill("Keep denomination draft");
  await dialog.getByLabel("Accounting base currency").selectOption("EUR");
  await dialog.getByRole("button",{name:"Save portfolio settings",exact:true}).click();
  await expect(dialog.getByRole("alert")).toContainText("Restore the saved accounting base");
  await expect(dialog.getByRole("alert")).not.toContainText("settings changed");
  await expect(dialog.getByLabel("Portfolio thesis")).toHaveValue("Keep denomination draft");
  await expect(dialog.getByLabel("Accounting base currency")).toHaveValue("EUR");
  expect(saves).toHaveLength(1);
  expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
  await dialog.getByLabel("Accounting base currency").selectOption("USD");
  await dialog.getByRole("button",{name:"Save portfolio settings",exact:true}).click();
  await expect(dialog).toHaveCount(0);expect(saves).toHaveLength(2);
});

for (const width of [1440,390]) {
  test(`@smoke Portfolio opening amount retains original units beside a different base at ${width}px`, async ({page},info) => {
    await page.setViewportSize({width,height:1000}); await portfolioAcceptanceRoutes(page);
    let writes=0;
    await page.route("**/api/portfolios",route=>route.fulfill({json:{items:[{id:"p1",name:"Core",currency:"EUR",starting_cash:100,revision:3,
      opening_cash_origin:{origin_status:"recorded",currency:"USD",boundary_date:"2026-01-01",evidence_revision:null,evidence_recorded_at:null,origin_issue:null}}]}}));
    await page.route("**/api/portfolios/p1",route=>{writes++;return route.fulfill({status:500,json:{detail:"No settings write authorized by this test"}});});
    await page.goto("/equity/portfolio?portfolio=p1&reporting_currency=USD");
    await page.getByRole("button",{name:"Portfolio settings",exact:true}).click();
    const dialog=page.getByRole("dialog",{name:"Portfolio settings · Core",exact:true});
    const native=dialog.getByRole("region",{name:"Recorded opening cash",exact:true});
    await expect(native).toContainText("100 USD");
    await expect(dialog.getByLabel("Accounting base currency")).toHaveValue("EUR");
    await dialog.getByLabel("Accounting base currency").selectOption("GBP");
    await expect(native).toContainText("100 USD"); await expect(native).not.toContainText("100 GBP");
    expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1)).toBe(true);
    await page.screenshot({path:info.outputPath("opening-unit-separate-from-base.png"),fullPage:true,animations:"disabled"});
    await page.keyboard.press("Escape"); await expect(dialog).toHaveCount(0); expect(writes).toBe(0);
  });
}
