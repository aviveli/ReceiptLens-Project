# Category fallback check (feedback F4)

This check tests whether `openai/gpt-6-luna` can stay as the text-only category fallback. The model receives only the item names and the category list, as the [expense-categorization spec](../../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md) requires.

## Cases

[cases.csv](cases.csv) has 20 cases. C01–C12 use item names from CORD validation rows outside the 20-receipt model selection slice. C13–C20 are synthetic and cover categories that CORD does not contain. Items in one case are separated by ` | `.

## Procedure

1. Two members label every case independently in `label_a` and `label_b`. Use one category from the v2 list: Food & Dining, Groceries, Transport, Shopping, Health, Entertainment, Bills & Utilities, Other, Bags, Fees. Do not look at the other member's labels or at model output.
2. Commit the labels. Compare the two columns together, settle each disagreement, and write the result in `adjudicated_label`. Record each disagreement and its resolution in the journal.
3. Before the run, a member writes a prediction entry in [the journal](../../docs/journal.md). The entry states the expected number of correct cases and the minimum number of correct cases that keeps Luna as the fallback.
4. Run the check with that minimum:

```powershell
$py = Join-Path $env:LOCALAPPDATA 'ReceiptLens\model-selection-venv\Scripts\python.exe'
& $py -m scripts.check_category_fallback
$run = Get-Date -Format yyyy-MM-dd-HHmmss
& $py -m scripts.check_category_fallback --live --min-correct <N> --output ".\eval\runs\category-fallback-$run\metrics.json"
```

The first command checks the labels and sends no requests. The live command makes 20 calls with no retries. It refuses to start if a case has no valid adjudicated label.

5. Record the result in [ADR-0006](../../docs/adr/0006-model-provider-low-cost-hosted-vlm.md) and the observed result in the journal.
