# R1 Access
Audit a local HTML revision, compare it with the previous source for the same page, then attach keyboard and screen-reader observations to that exact audit. The independent manual review makes it clear which parts were actually exercised.
![Exported audit of the regional-language revision, with a separate manual-review column](screenshots/workbench.png)

The exported report is a static HTML handoff. It preserves what the source rules saw alongside pending keyboard and screen-reader checks; the recipient can open it without accessing the audit database.
### Reproduce the regression
```sh
python3 -m access --db runtime/demo.db scan campus-events examples/baseline.html
python3 -m access --db runtime/demo.db scan campus-events examples/revision.html
python3 -m access --db runtime/demo.db export 2 runtime/review.html
```
Open the exported HTML. The controlled baseline has five findings. Four are no longer observed in the revision, and one inline colour pair still needs human review. The comparison uses explicit unique element IDs where present and a structural path otherwise. Use the same page key across revisions. A new key starts its own baseline.
Eight rules cover missing document language, missing image alt, selected authored accessible name paths, duplicate IDs, heading skips, positive tabindex, regional-script language hints and simple inline contrast. The colour check calculates the unrounded WCAG ratio for direct opaque hex pairs. Cascade, inherited/composited colours, large type and exceptions need manual inspection. Devanagari has multiple associated languages. Script cues are prompts for a pronunciation review.
To attach a manual result after doing the task, run `python3 -m access --db runtime/demo.db manual 2 keyboard pass "Describe the actual keyboard route tested."`. Verdicts can be pass, fail or blocked. A new digest starts with all manual checks pending. An exact retry of the latest snapshot reuses the assessment. Export to a new .json path for machine-readable results.
In CI use `scan PAGE FILE --fail-new-high`. Exit 1 indicates new High findings relative to the previous stored baseline for that page, 2 indicates an invocation/parse error, and 0 means no new High findings. Preserve the trusted baseline DB between runs or scan both old and new sources in the same job, as the example workflow does. The first scan treats every finding as new. Passing the gate does not establish full accessibility.
[Deploy and restore](docs/deployment.md) · [Test evidence](docs/testing.md) · [Architecture](docs/architecture.md) · [Security](SECURITY.md). MIT. AI-assisted implementation.
