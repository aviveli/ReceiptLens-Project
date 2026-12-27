# Design

A repair fixes the output format and an arithmetic retry fixes the amounts. Separate counters keep INV-E4 and the `passed_after_retry` rule unchanged. A repaired extraction is the first valid extraction, so it can auto-post. The eval reports the auto-post precision of repaired receipts separately.

The validation errors sent to the model contain field paths and error messages only, never the invalid values, because those can contain receipt text.

- **Alternative:** no repair, as in M1. The team chose the repair (decision 2). Switch back if the `dev` run shows that repairs rarely succeed or that repaired receipts have lower auto-post precision.
