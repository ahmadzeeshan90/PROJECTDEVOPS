// Validates the research JSON files that the Angular site loads at runtime.
// Usage: node scripts/validate_research_json.mjs <data-directory>
import { readFileSync } from "node:fs";
import { join } from "node:path";

const dir = process.argv[2];
if (!dir) {
  console.error("Usage: node scripts/validate_research_json.mjs <data-directory>");
  process.exit(2);
}

const files = ["dataset-summary", "experiment-results", "feature-selection", "research-summary"];
const loaded = {};

for (const name of files) {
  const parsed = JSON.parse(readFileSync(join(dir, `${name}.json`), "utf8"));
  if (!parsed || typeof parsed !== "object") {
    throw new Error(`${name}.json is not a JSON object`);
  }
  loaded[name] = parsed;
}

const scenarios = loaded["experiment-results"].scenarios;
if (!Array.isArray(scenarios) || scenarios.length !== 5) {
  throw new Error("Expected five experiment scenarios");
}
for (const scenario of scenarios) {
  if (!scenario.measured) {
    throw new Error(`Scenario ${scenario.id} has no measured result`);
  }
}

console.log("Research JSON validated.");
