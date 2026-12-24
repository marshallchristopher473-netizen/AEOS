"""Phase 0. Needs a live SGLang server; prints the numbers it measured (run with -s)."""

from __future__ import annotations

import uuid
from statistics import median

import pytest

from src.graph.ontology import load_task
from src.serving.prompt_builder import fixed_prefix
from src.serving.sglang_client import SGLangClient
from tests.conftest import need

TRIALS = 5


@pytest.fixture(scope="module")
def client():
    need("SGLANG_BASE_URL")
    need("MODEL_NAME")
    client = SGLangClient.from_env()
    ask(client, "warm up", "Hello")
    yield client
    client.close()


def ask(client, system, question):
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    return client.complete(messages, schema=None, max_tokens=1)


def test_second_request_with_a_shared_prefix_prefills_faster(client):
    prefix = fixed_prefix(load_task("lesson_plan"))
    pairs = []
    for _ in range(TRIALS):
        # A new first line makes every trial start cold.
        system = f"Trial {uuid.uuid4().hex}\n{prefix}"
        pairs.append((ask(client, system, "List the stages."), ask(client, system, "Name the first tool.")))
    cold = median(first.ttft_s for first, _ in pairs)
    warm = median(second.ttft_s for _, second in pairs)
    hit = sum(s.cached_tokens for _, s in pairs) / sum(s.prompt_tokens for _, s in pairs)
    print(f"\nmodel={client.model} prompt_tokens={pairs[0][1].prompt_tokens} trials={TRIALS} "
          f"cold_ttft_ms={cold * 1000:.0f} warm_ttft_ms={warm * 1000:.0f} "
          f"speedup={cold / warm:.1f}x second_request_hit_rate={hit:.1%}")
    assert all(second.ttft_s < first.ttft_s for first, second in pairs)
    assert hit > 0.9
    # Guards the measurement: a "cold" request that was already cached proves nothing.
    assert max(f.cached_tokens / f.prompt_tokens for f, _ in pairs) < 0.1


def test_a_change_at_the_front_of_the_prompt_loses_the_cache(client):
    prefix = fixed_prefix(load_task("lesson_plan"))
    ask(client, prefix, "List the stages.")
    changed = ask(client, f"Request {uuid.uuid4().hex}\n{prefix}", "List the stages.")
    assert changed.cached_tokens / changed.prompt_tokens < 0.1
