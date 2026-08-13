"""Local provider: zero keys, zero network.

faster-whisper for speech, EasyOCR for boards (not PaddleOCR — Apple Silicon),
NLLB-200 for translation, sentence-transformers for embeddings. Every model is
lazy-loaded on first use and every miss degrades to less content: an
unavailable model raises ProviderUnavailable and the calling stage records a
quality flag instead of inventing output.

Models must be pre-downloaded with scripts/download_models.py — day one, not
demo day (risk R1).
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger
from app.providers.base import (
    BoardRead,
    Provider,
    ProviderUnavailable,
    Segment,
    SenseChoice,
    VisualFact,
)

log = get_logger(__name__)

from app.core.languages import NLLB_CODES as _NLLB_CODES  # noqa: E402


class LocalProvider(Provider):
    name = "local"

    def __init__(self) -> None:
        self._whisper = None
        self._ocr = None
        self._nllb = None
        self._nllb_tokenizer = None

    # --- lazy loaders --------------------------------------------------------
    def _load_whisper(self):
        if self._whisper is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise ProviderUnavailable("faster-whisper not installed") from exc
            self._whisper = WhisperModel(get_settings().WHISPER_MODEL, compute_type="int8")
        return self._whisper

    def _load_ocr(self):
        if self._ocr is None:
            try:
                import easyocr
            except ImportError as exc:
                raise ProviderUnavailable("easyocr not installed") from exc
            self._ocr = easyocr.Reader(["en"], gpu=False)
        return self._ocr

    def _load_nllb(self):
        if self._nllb is None:
            try:
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
            except ImportError as exc:
                raise ProviderUnavailable("transformers not installed") from exc
            model_name = get_settings().TRANSLATION_MODEL
            self._nllb_tokenizer = AutoTokenizer.from_pretrained(model_name)
            self._nllb = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        return self._nllb

    # --- provider interface --------------------------------------------------
    async def transcribe(self, audio_path: Path, language: str | None) -> list[Segment]:
        model = self._load_whisper()

        def _run() -> list[Segment]:
            segments, _info = model.transcribe(str(audio_path), language=language)
            return [
                Segment(
                    start_ms=int(s.start * 1000),
                    end_ms=int(s.end * 1000),
                    text=s.text.strip(),
                    confidence=float(getattr(s, "avg_logprob", 0.0) + 1.0) / 2 + 0.5,
                )
                for s in segments
            ]

        return await asyncio.to_thread(_run)

    async def read_board(self, image_paths: list[Path]) -> list[BoardRead]:
        reader = self._load_ocr()

        def _run() -> list[BoardRead]:
            out: list[BoardRead] = []
            for path in image_paths:
                results = reader.readtext(str(path))
                text = "\n".join(r[1] for r in results)
                conf = sum(r[2] for r in results) / len(results) if results else 0.0
                out.append(
                    BoardRead(
                        asset_id=str(path), text=text, confidence=conf,
                        formula_latex=None, formula_confidence=None,
                    )
                )
            return out

        return await asyncio.to_thread(_run)

    async def analyze_visual(self, image_path: Path, transcript_hint: str) -> VisualFact:
        # Deterministic heuristic fallback — the honest degraded path from
        # 02-TRD §6.2. A model-quality description needs the gemini provider.
        reads = await self.read_board([image_path])
        text = reads[0].text if reads else ""
        vtype = "diagram" if any(w in text.lower() for w in ("->", "→", "tree", "node")) else "text"
        return VisualFact(
            asset_id=str(image_path),
            visual_type=vtype,
            description=f"OCR-derived summary (degraded): {text[:200]}",
            confidence=0.4,
        )

    async def translate(self, text: str, source: str, target: str) -> str:
        if source == target or not text.strip():
            return text
        model = self._load_nllb()
        tokenizer = self._nllb_tokenizer

        def _run() -> str:
            tokenizer.src_lang = _NLLB_CODES[source]
            inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
            tokens = model.generate(
                **inputs,
                forced_bos_token_id=tokenizer.convert_tokens_to_ids(_NLLB_CODES[target]),
                max_length=512,
            )
            return tokenizer.batch_decode(tokens, skip_special_tokens=True)[0]

        return await asyncio.to_thread(_run)

    async def resolve_sense(
        self, term, candidates, transcript_context, board_text, visual_type, target_language
    ) -> SenseChoice:
        # No local LLM: unlisted terms stay in the source language. Correct
        # degradation — less content, never wrong content.
        return SenseChoice(
            term=term,
            chosen_sense="",
            keep_source_term=True,
            rejected=candidates,
            evidence="no local judgment model; term kept in source language",
            confidence=0.0,
        )

    async def write_notes(self, moments: list[dict], language: str, directive: str) -> dict:
        # Template fallback (02-TRD table: notes degrade to template-filled).
        topics = [
            {
                "topic": m.get("topic_label") or f"Part {m.get('sequence_no', i) + 1}",
                "points": [m.get("key_takeaway") or m.get("original_transcript", "")[:160]],
                "sourceMomentIds": [m["id"]],
            }
            for i, m in enumerate(moments)
        ]
        return {
            "overview": "Auto-assembled from the lecture transcript (template mode).",
            "topic_wise_key_points": topics,
            "glossary": [],
            "recap": topics[-1]["points"][0] if topics else "",
            "source_moment_ids": [m["id"] for m in moments],
        }

    async def answer(self, question: str, evidence: list[dict], language: str, directive: str) -> dict:
        if not evidence:
            return {"answer": "", "cited_moment_ids": []}
        top = evidence[0]
        return {
            "answer": f"From the lecture: {top.get('content', '')[:220]}",
            "cited_moment_ids": [e["moment_id"] for e in evidence[:2]],
        }

    async def healthcheck(self) -> dict:
        models = {}
        for label, loader in (
            ("whisper", self._load_whisper),
            ("ocr", self._load_ocr),
            ("translation", self._load_nllb),
        ):
            try:
                loader()
                models[label] = True
            except ProviderUnavailable:
                models[label] = False
        return {"provider": "local", "ok": any(models.values()), "models": models}
