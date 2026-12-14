// Copies the Research OS (the static app at the repository root, version 1 plus the version 2
// Early Warning Centre) into public/lab so Vercel serves it at /lab/. Runs before every build.
// The copy is generated, ignored by Git, and contains only files that are public by design.
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const repo = join(web, "..");
const out = join(web, "public", "lab");

if (!existsSync(join(repo, "index.html")) || !existsSync(join(repo, "js"))) {
  console.warn("Research OS files not found next to web/: /lab will not be available in this build.");
  process.exit(0);
}
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
for (const f of ["index.html", "styles.css"]) cpSync(join(repo, f), join(out, f));
cpSync(join(repo, "js"), join(out, "js"), { recursive: true });
const data = join(repo, "data", "early-warning");
if (existsSync(data)) {
  cpSync(data, join(out, "data", "early-warning"), {
    recursive: true,
    // The forecast archive and the run log stay in the repository; the page does not need them.
    filter: (src) =>
      !src.includes(`${join("early-warning", "archive")}`) && !src.endsWith("last-run-log.txt"),
  });
}
console.log("Copied the Research OS to public/lab.");
