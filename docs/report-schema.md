# Normalization Report Schema

Reports are JSON objects with this stable top-level shape:

```json
{
  "success": true,
  "input_path": "input.epub",
  "output_path": "normalized.epub",
  "mode": "permissive",
  "issues": [],
  "actions": [],
  "corrections": [],
  "file_summaries": {},
  "fatal_errors": [],
  "statistics": {},
  "started_at": "2026-04-16T00:00:00+00:00",
  "completed_at": "2026-04-16T00:00:01+00:00"
}
```

Issue objects include `issue_id`, `rule_id`, `severity`, `message`,
`file_path`, `logical_location`, `evidence`, `auto_fixed`, and
`review_required`.

Action objects include `action_id`, `rule_id`, `message`, `file_path`, and
`risk`.

Correction objects include `correction_id`, `rule_id`, `file_path`, `before`,
`after`, `confidence`, `applied`, `review_required`, `reason`, and optional
`context`.

`statistics` includes issue counts, action counts, config, rule taxonomy,
manifest/spine counts, navigation presence, and any mode-specific notes.
