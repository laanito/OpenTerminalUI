# Current interface screenshots

These 18 images show the **unreleased v3 UI on main**, not the tagged v2.8.0
interface. They replace legacy screenshots in the README/public documentation
site. All values come from synthetic review fixtures. A populated chart, sample
fallback or experimental page does not certify live providers or financial results.
Hidden tools remain hidden; this gallery does not change support classifications.

[manifest.json](manifest.json) maps every image to its reviewed browser capture.
Most captures were recorded during their individual v3 presentation reviews;
Portfolio was recaptured in the cross-surface acceptance run after #362. They are
screenshots of the implemented app, not the historical standalone design study.
See the [terminal manual](../../docs/wiki/User-Manual.md) and
[review index](../../docs/design/v3/README.md).

To refresh a changed screen, run its scoped fixture-based Playwright journey,
inspect the resulting image, preserve it under the design evidence directory and
update the manifest. Then publish the curated files or check for drift:

```sh
node scripts/capture_readme_screenshots.mjs
node scripts/capture_readme_screenshots.mjs --check
```

This command only copies reviewed files. It requires no application login,
credentials, network, model generation or real backtest/portfolio operation.
Historical images elsewhere under assets are retained as history; current docs
must reference this gallery rather than those pre-overhaul screenshots.
