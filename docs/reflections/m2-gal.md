# M2 reflection: Gal

## 1. What I owned

I owned the way we measure the system: the [claims](../../eval/claims.md), the [threshold contract](../../eval/contract.yaml), the [datasheet](../../eval/datasheet.md), the [harness](../../eval/harness/) and the check that runs on GitHub. I also owned the [runs](../../eval/runs/), the [evaluation report](../m2-eval-report.md) and the [retry experiment](../m2-hook-experiment.md).

- I added the harness, the red-team set and the regression check on 29 December (`8f5f4b8`, `be15cba`, `8141203`).
- I ran the live runs on 30 December, including the single `test` run (`2dcc9e2`).
- I labelled all 100 `dev` receipts, and so did Ido, separately from me ([labels](../../eval/judge/labels/)).
- Aviv and I compared 12 wrong-looking amounts with the photos ([log](../../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches)).

The hardest part was the report, because I had to bring all our conclusions down into one document.

On paper, I was the reviewer for the specification, the verifiability document, the ADRs, the component code, and the agreement report and judge ([index](../m2-index.md)). In practice we did most of the work together, so I did not really check them separately.

## 2. Where I think I stand

| Topic | Level I can show without documents | Evidence |
| --- | --- | --- |
| AI component | Apply | The second-reader rule ([ADR-0009](../adr/0009-second-reader-blocks-on-conflicting-totals.md)) |
| Prompt program | Analyze | Why we did not submit the compiled prompt ([report](../m2-eval-report.md#4-optimization)) |
| Evaluation | Understand | Why 98% precision can never pass with 100 receipts ([ADR-0008](../adr/0008-threshold-derivation.md)) |
| Judge and agreement | Apply | Why κ was only 0.171 although Ido and I agreed on 24 of 30 ([report](../../eval/judge/agreement.md)) |

A level I could not reach at the start of M2: Analyze, for the prompt program. I had never compared a prompt with and without examples before.

## 3. One decision I made: what to do with Tesseract

I wanted Tesseract as a second reader because I thought it would be a good guardrail: simple and clear-cut. Then we saw the results. On 100 real photos it found a total only 3 times, and the one time it disagreed with the model, Tesseract was wrong.

We had three options:

1. Use it only as the baseline, and never let it block a receipt.
2. Block only when it sees two different totals on one image.
3. Do that, and also keep blocking on any single difference.

The agent recommended option 1. I didn't follow it, and I chose option 2 ([ADR-0009](../adr/0009-second-reader-blocks-on-conflicting-totals.md)). The reason was the red-team receipts, because that was the only place where Tesseract had any value in our tests. It caught the two that had slipped through ([red-team run after the change](../../eval/runs/pipeline-redteam-2026-12-30-new-rules/metrics.json)).

My second choice was option 1, baseline only. It would have been the better choice in all our tests except the red team. So if we did not need to catch receipts like those two, I would have chosen it.

What worries me is that we no longer have a clear-cut guardrail. But it was an illusion that we ever had one, so I am OK with that.

## 4. One thing I got wrong: I thought this was an easy job for AI

- **What I predicted:** the [regression prediction](../journal.md#regression-set-8-cases-5-trials-each) in the journal says 39 of 40 trials would pass, and that the risky case was RG07, where the model might "fix" a strange year. The agent suggested this and I accepted it. My own feeling was different: I believed Tesseract would be the bad one, because it has no brain and just reads simple text.
- **What happened:** [35 of 40 passed](../../eval/runs/regression-regression-2026-12-30/summary.json). RG07 was fine. RG05 failed all 5 times: the model read 79.920 correctly, but Tesseract read 79.928 and blocked the receipt. This was the result that surprised me most. I expected Tesseract to be bad, but not that bad.
- **What I believed that was wrong:** that reading receipts is an easy job for AI. Now I fear that our dataset is too small and that the AI can miss. When I compared the `test` differences with the photos, the model had posted a wrong total on two receipts, and no check stopped them ([rows 20 and 59](../../improvement-log.md#2026-12-30---test-amount-mismatches)).
- **What I changed:** a single different total from Tesseract no longer blocks a receipt (`0833503`). The next run passed [40 of 40](../../eval/runs/regression-regression-2026-12-30-2/summary.json).

## 5. How I used AI

**What I gave it.** I gave the agent the specs to implement, because it can do that more efficiently than me. It also ran the evaluations and drafted documents.

**What I kept for myself.** I made the decisions about what to conclude from the tests. For example, I decided to submit the prompt without examples, because they [did not improve much and cost more](../m2-eval-report.md#4-optimization). I also decided to turn the retry off.

**How I checked it.** Mostly, I trusted it. The tests gave me some indication that it works, but not proof. They are example tests with a fake model, and GitHub replays saved model answers. The strongest check I did myself was comparing receipts with their photos: 12 from `dev` with Aviv, and 12 from `test` ([log](../../improvement-log.md)).

**What went wrong.**

- Sometimes it felt like we were wasting time on unimportant things, for example on writing down who [owns](../m2-ownership.md) what.
- Two receipts failed in one run, and the agent first blamed the model provider. The Windows log showed that my laptop had gone to sleep ([log](../../improvement-log.md#2026-12-30---the-laptop-slept-during-a-live-run)).

**Before and after.**

| Change | Before | After |
| --- | ---: | ---: |
| Second-reader rule: red-team receipts wrongly posted | 2 of 22 | 0 of 22 |
| Second-reader rule: regression trials passed | 35 of 40 | 40 of 40 |
| Retry turned off: totals correct on `dev` | 97 of 98 | 95 of 98 |

I turned the retry off because we don't get much from it and it costs money for nothing ([ADR-0012](../adr/0012-arithmetic-retry-off-by-default.md)). In the run with retries, it fixed one total, and all 9 retried receipts still went to a person. I still think it was the right decision.

## 6. My M1 commitment

I don't remember what I said after M1 that I would do differently, so I can't say if I did it.

## 7. My M3 commitment

In M3 I will make sure I understand the steps we need to take before we start working on them.
