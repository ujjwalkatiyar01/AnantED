#!/usr/bin/env python3
"""Pre-download every local model. Hour 0, item 1. Never on venue wifi.

Downloads (several GB total): faster-whisper small, EasyOCR english,
NLLB-200 distilled 600M, multilingual-e5-small embeddings.
Requires the optional local-model dependencies from requirements.txt.
"""

from __future__ import annotations

import sys


def main() -> int:
    failures: list[str] = []

    def step(name: str, fn) -> None:
        print(f"→ {name} …", flush=True)
        try:
            fn()
            print(f"  ✓ {name}")
        except Exception as exc:
            failures.append(name)
            print(f"  ✗ {name}: {type(exc).__name__}: {exc}")

    step("faster-whisper small", lambda: __import__("faster_whisper").WhisperModel("small", compute_type="int8"))
    step("easyocr english", lambda: __import__("easyocr").Reader(["en"], gpu=False))

    def _nllb():
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M")
        AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-distilled-600M")
    step("NLLB-200 600M", _nllb)

    def _embeddings():
        from sentence_transformers import SentenceTransformer
        SentenceTransformer("intfloat/multilingual-e5-small")
    step("multilingual-e5-small", _embeddings)

    if failures:
        print(f"\nIncomplete: {', '.join(failures)}. Re-run after installing the "
              "optional local-model dependencies (see requirements.txt).")
        return 1
    print("\nAll models cached. MODEL_PROVIDER=local is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
