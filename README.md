# ReceiptLens

ReceiptLens project repository.

## Status

The AI component's [typed contracts](services/ai/contracts.py) are available. The extraction and decision pipeline is not implemented yet.

The receipt contract takes normalized values. Supply amounts as exact decimal strings or integers, and use `null` or omit a field when it is not printed. Do not replace a missing amount with zero. The extraction adapter must normalize printed number formatting before it validates the receipt.

Install the contract dependency and run the contract tests from the repository root:

```powershell
python -m pip install -r .\services\ai\requirements.txt
python -m unittest discover -s .\tests -p test_ai_contracts.py -v
```

To work on the [DSPy signature scaffolds](services/ai/signatures.py), install `.\services\ai\requirements-dspy.txt` with `python -m pip install -r`.

See [CORD v2 dataset and dev baseline](docs/dataset.md) for the verified snapshot and evaluation instructions.
