import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const target = process.env.SMOKE_URL || "http://127.0.0.1:3000";
const hosted = target === "https://decisionos-api-32lj.onrender.com";
assert(hosted || /^http:\/\/127\.0\.0\.1:\d+$/.test(target));
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
  args: ["--no-sandbox"],
});
try {
  const p = await browser.newPage({ viewport: { width: 1400, height: 1050 } });
  p.setDefaultTimeout(hosted ? 120000 : 30000);
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("response", (r) => {
    if (r.status() >= 400 && r.status() !== 401)
      console.log(r.status(), r.url());
  });
  await p.goto(target);
  const click = (name) =>
    p.getByRole("button", { name, exact: true }).first().click();
  await p.waitForSelector(".ring");
  assert.equal(await p.locator(".trend").count(), 4);
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: "/tmp/dashboard.png", fullPage: true });
  await p.getByText("$112,768.00").waitFor();
  await click("Forecasts");
  await click("Run forecast");
  await p.getByText(/WAPE 16.57%/).waitFor();
  assert.equal(await p.locator(".comparison").count(), 4);
  await p.screenshot({ path: "/tmp/forecast.png" });
  await click("Simulator");
  await click("Calculate and save");
  await p.getByText(/→/).waitFor();
  await click("Analyst");
  await click("Sales");
  await p.getByText(/Net sales were/).waitFor();
  await click("Reports");
  await Promise.all([
    p.waitForEvent("download"),
    p.getByText("Export").click(),
  ]);
  await click("Overview");
  await p.setViewportSize({ width: 390, height: 844 });
  await p.screenshot({ path: "/tmp/mobile.png", fullPage: true });
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  await click("Menu");
  await click("Customers");
  await p.getByText(/Model withheld/).waitFor();
  await p.setViewportSize({ width: 1400, height: 960 });
  await click("Data sources");
  await p.locator("input[type=file]").setInputFiles({
    name: "fixture.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "order_id,customer_id,ordered_at,currency,status,product_id,quantity,unit_price_minor,discount_minor\na,b,2026-01-01T00:00:00Z,USD,completed,shoe,2,100,10",
    ),
  });
  await click("Confirm replacement");
  await p.locator(".cards strong").first().getByText("$1.90").waitFor();
  await p.reload();
  await p.locator(".cards strong").first().getByText("$1.90").waitFor();
  await click("Settings");
  await click("Sign out / switch account");
  if (!hosted) {
    await click("Create account");
    await p.fill("[name=name]", "Browser test");
    await p.fill("[name=email]", "test" + Date.now() + "@example.org");
    await p.fill("[name=password]", crypto.randomUUID());
    await click("Continue");
    await p.getByText("Import order items").waitFor();
  } else {
    await p.getByText("Explore synthetic demo").waitFor();
  }
  assert.deepEqual(errors, []);
  console.log("Browser workflow passed");
} finally {
  await browser.close();
}
