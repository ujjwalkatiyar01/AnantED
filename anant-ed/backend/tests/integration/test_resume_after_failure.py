"""Guards the claim: checkpointing works. Kill at translate, resume at
translate — transcription (here: reconcile etc.) is never repeated."""

import app.jobs.runner as runner_module
from app.jobs.runner import load_checkpoint, run_pipeline
from app.jobs.stages import Stage
from tests.conftest import create_transcript_lecture


async def test_kill_at_translate_resumes_at_translate(
    client, teacher_headers, monkeypatch,
):
    lecture_id = await create_transcript_lecture(client, teacher_headers)

    calls = {"reconcile": 0, "translate": 0}
    real_reconcile = runner_module.NODE_BY_STAGE[Stage.RECONCILE]
    real_translate = runner_module.NODE_BY_STAGE[Stage.TRANSLATE]

    async def counting_reconcile(state, ctx):
        calls["reconcile"] += 1
        return await real_reconcile(state, ctx)

    async def exploding_translate(state, ctx):
        calls["translate"] += 1
        if calls["translate"] == 1:
            raise RuntimeError("simulated quota failure")
        return await real_translate(state, ctx)

    monkeypatch.setitem(runner_module.NODE_BY_STAGE, Stage.RECONCILE, counting_reconcile)
    monkeypatch.setitem(runner_module.NODE_BY_STAGE, Stage.TRANSLATE, exploding_translate)

    # first run dies at translate — but the early publish already happened
    result = await run_pipeline(lecture_id)
    assert result == "PARTIAL"
    checkpoint = load_checkpoint(lecture_id)
    assert checkpoint is not None
    assert Stage.RECONCILE in checkpoint["completed_stages"]
    assert Stage.TRANSLATE not in checkpoint["completed_stages"]

    r = await client.get(f"/lectures/{lecture_id}/status", headers=teacher_headers)
    body = r.json()
    assert body["retryable"] is True
    assert body["publishedAt"] is not None  # students kept what existed

    # retry resumes: reconcile does NOT run again, translate does
    r = await client.post(f"/lectures/{lecture_id}/retry", headers=teacher_headers)
    assert r.status_code == 200
    assert r.json()["resumed"] is True
    final = await run_pipeline(lecture_id, resume=True)  # deterministic re-run
    assert final in ("READY", "PARTIAL")
    assert calls["reconcile"] == 1, "an already-done stage was re-executed"
    assert calls["translate"] >= 2
