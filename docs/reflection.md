# Reflection

The prototype’s strongest result is a readable end-to-end path: both capture routes use one schema, SQLite preserves the record, Python applies the same explicit scoring rules, and actions are simulated rather than sent. The deterministic fallback made the entire workflow repeatable without an API key. On the 30 synthetic leads it achieved 93.3% classification accuracy and 100% HOT recall, but these results are limited to this hand-authored dataset.

The fallback is intentionally crude: it often uses the whole message as the need and misses student, spam, greeting, or injection semantics. This is visible in four evaluation review cases. The safety rules are keyword-based, so paraphrases can evade them and ordinary phrases can trigger them. The prompt variants were not actually benchmarked: with no configured provider, both runs used the same fallback and the equal scores say nothing about prompt quality.

The reported 6 ms average and 6 ms median are local fallback measurements, not expected LLM latency. Provider cost is unavailable because token usage and pricing are not tracked. The API implementation also lacks production-grade delivery, monitoring, retention, and concurrency controls; no real messages or bookings occur.

If this were developed further, I would first improve extraction against reviewed synthetic edge cases and run a controlled provider comparison with fixed model settings and captured usage. Then I would strengthen human-review controls, test privacy and concurrency, and add real integrations only behind explicit consent and idempotent delivery. Those changes would require fresh evaluation and are outside this assignment prototype.
