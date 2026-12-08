# Google AI Overviews: checklist

A separate, named check through a browser (MCP), not a `run.py` task. Its own folder `out/<host>/<date>-ai-overviews/`
with its own `report.md`; the audit's final report gets one Summary row and its findings, if any.

1. **Preflight of the MCP servers the check needs** (e.g. Chrome MCP):
   - call one cheap tool of each server (for Chrome MCP: list the tabs);
   - it fails: try once more, then look at the server's settings (flat and nested keys);
   - two failures: write `not checked: MCP unavailable (<error>)` into the report. Never skip it silently.

<!-- The rest of the checklist: task ai-visibility. -->
