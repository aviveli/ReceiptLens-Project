# ReceiptLens

ReceiptLens project repository.

## Status

The AI component extracts a receipt, checks the arithmetic, retries mismatches, and reads the total and date independently with Tesseract. It returns an auto-post or review decision and a category assignment. It does not write to the ledger.

The [receipt contract](services/ai/contracts.py) takes normalized values. The VLM must return amounts as exact decimal strings and leave unprinted or unreadable fields absent. Arithmetic treats missing adjustments as zero only in the equation; it does not change the extraction.

Run the offline AI tests from the repository root:

```powershell
python -m pip install -r .\services\ai\requirements-dspy.txt
python -m unittest discover -s .\tests -p 'test_ai*.py' -v
```

Call [`process_receipt`](services/ai/pipeline.py) with JPEG or PNG bytes and a timezone-aware upload timestamp. Supply the Item Category Map with keys from `normalize_item_name()`. The result includes the gate outcomes and review reasons, extraction attempts, OCR reading, and category source.

The LiteLLM adapters need credentials for the configured providers. The extractor sends the image, and the fallback classifier sends item names only. Use only data approved for sharing. Tesseract runs locally and needs `tesseract` on `PATH` (or an explicit executable path) and the `eng` language data by default.

```python
from services.ai.contracts import ExpenseCategory
from services.ai.ocr import TesseractReader
from services.ai.pipeline import process_receipt
from services.ai.vlm import LiteLLMCategoryClassifier, LiteLLMReceiptExtractor

result = process_receipt(
    image_bytes,
    upload_time=uploaded_at,
    extractor=LiteLLMReceiptExtractor(),
    baseline=TesseractReader(),
    classifier=LiteLLMCategoryClassifier(),
    item_category_map={"latte": ExpenseCategory.FOOD_AND_DINING},
)
```

See [CORD v2 dataset and dev baseline](docs/dataset.md) for the verified snapshot and evaluation instructions.
