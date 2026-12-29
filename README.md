# ReceiptLens

ReceiptLens project repository.

## Status

The AI component extracts a receipt, checks the arithmetic, retries mismatches, and reads the total and date independently with Tesseract. It returns an auto-post or review decision and a category assignment. It does not write to the ledger.

The [receipt contract](services/ai/contracts.py) takes normalized values. The VLM must return amounts as exact decimal strings and leave unprinted or unreadable fields absent. Arithmetic treats missing adjustments as zero only in the equation; it does not change the extraction.

### Offline tests and telemetry

Run the AI tests and type check from the repository root. The tests use stubbed model responses and an in-memory exporter. They do not require provider credentials or Tesseract.

```powershell
python -m pip install -r .\services\ai\requirements-test.txt
$env:LITELLM_LOCAL_MODEL_COST_MAP = 'True'
python -m unittest discover -s .\services\ai\tests -v
python -m pyright --pythonversion 3.12 .\services\ai
```

The application supplies the OpenTelemetry provider and exporter. Without a provider, the adapter does not export spans. For local console output, install `opentelemetry-sdk==1.46.2` in the application environment and configure it before processing receipts:

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
```

See [decomposition and degradation](docs/m2-decomposition.md) for the model contracts, failure outcomes, and span attributes.

### Run the component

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
