# ADR-0010: Judge the expense category with a different model that does not see the pipeline's answer

- **Status:** Accepted by the team on 2026-12-30 (reported by Gal). The agent proposed the design at Gal's request.
- **Date:** 2026-12-30
- **Milestone:** M2

## Context

The team labelled two dimensions: the expense category and the `auto_post` or `review` decision. The decision has only 2 `review` labels in the recheck, too few to measure a judge. The category has 100 settled human labels.

The pipeline uses `gpt-6-luna` for categories. A judge that uses the same model could prefer its own mistakes.

## Alternatives considered

1. **A different model that chooses a category itself; code compares it with the pipeline.** The judge cannot be anchored by the pipeline's answer, and one answer gives both agreement and error rates.
2. **A judge that sees the pipeline's category and says right or wrong.** Closer to a usual judge, but it can lean towards the answer it is shown.
3. **The same model as the pipeline.** Cheaper, but with self-preference bias.
4. **A model from another provider.** More independent, but the project has only an OpenAI key.

## Decision

We use **option 1** with `gpt-5.4-mini-2026-03-17`, a dated snapshot. It is tuned on 50 receipts and calibrated once on the other 50. The code refuses a second calibration.

## Consequences

- The judge [did not meet](../../eval/judge/calibration.md) both conditions set before the run, so no claim depends on it. C9 uses the human labels.
- The judge and the pipeline share a provider, so their mistakes may be related.

## Revisit when

A key for another provider is available, or the labels contain enough receipts outside Food & Dining to measure those classes.
