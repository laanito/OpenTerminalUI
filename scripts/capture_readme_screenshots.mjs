// Publish curated screenshots of the implemented UI from reviewed browser evidence.
// This replaces the legacy live-account/job-driving capture workflow.
// From any directory: node scripts/capture_readme_screenshots.mjs [--check]
// Re-capture a changed screen with its scoped frontend/tests/e2e fixture first,
// review it, then update assets/screenshots/manifest.json and run this command.
import path from "node:path";
import fs from "node:fs/promises";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const output = path.join(root, "assets/screenshots");
if (process.argv.slice(2).some(arg => arg !== "--check")) throw new Error("Usage: node scripts/capture_readme_screenshots.mjs [--check]");
const check = process.argv.includes("--check");
const manifest = JSON.parse(await fs.readFile(path.join(output, "manifest.json"), "utf8"));
if (manifest.schema_version !== 1 || !Array.isArray(manifest.entries) || !manifest.entries.length) throw new Error("Invalid screenshot manifest");
const seen = new Set();
let stale = false;
for (const { file, source } of manifest.entries) {
  if (!/^[a-z0-9-]+\.png$/.test(file) || seen.has(file) || typeof source !== "string" || !source.startsWith("docs/design/v3/evidence/") || source.split("/").includes("..")) throw new Error("Invalid screenshot entry");
  seen.add(file);
  const bytes = await fs.readFile(path.join(root, source));
  const target = path.join(output, file);
  if (check) {
    const current = await fs.readFile(target).catch(error => { if (error.code === "ENOENT") return null; throw error; });
    if (!current?.equals(bytes)) { console.error(`Stale screenshot: ${file}`); stale = true; }
  } else {
    await fs.writeFile(target, bytes);
  }
}
if (stale) process.exitCode = 1;
else console.log(`${check ? "Verified" : "Published"} ${seen.size} curated UI screenshots. No app, credentials or network used.`);
