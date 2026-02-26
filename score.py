#!/usr/bin/env python3
"""TTS Eval — score audio via Whisper round-trip WER.

Scoring: WER (40%) + CER (20%) + latency_ms (25%) + cost_estimate (15%)
Output: data/scores/{model_id}/{prompt_id}.json
Requires: OpenAI Whisper API (cloud)
"""

import argparse
import json
import os
import time
from pathlib import Path

import yaml

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "data" / "audio"
SCORES_DIR = BASE_DIR / "data" / "scores"


def load_config():
    models = yaml.safe_load((BASE_DIR / "models.yaml").read_text())["models"]
    prompts = yaml.safe_load((BASE_DIR / "prompts.yaml").read_text())["prompts"]
    return models, prompts


def compute_wer(reference: str, hypothesis: str) -> float:
    """Word Error Rate via edit distance."""
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0

    # Dynamic programming
    d = [[0] * (len(hyp_words) + 1) for _ in range(len(ref_words) + 1)]
    for i in range(len(ref_words) + 1):
        d[i][0] = i
    for j in range(len(hyp_words) + 1):
        d[0][j] = j
    for i in range(1, len(ref_words) + 1):
        for j in range(1, len(hyp_words) + 1):
            cost = 0 if ref_words[i - 1] == hyp_words[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)

    return d[len(ref_words)][len(hyp_words)] / len(ref_words)


def compute_cer(reference: str, hypothesis: str) -> float:
    """Character Error Rate via edit distance."""
    ref = reference.lower()
    hyp = hypothesis.lower()
    if not ref:
        return 0.0 if not hyp else 1.0

    d = [[0] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) + 1):
        d[i][0] = i
    for j in range(len(hyp) + 1):
        d[0][j] = j
    for i in range(1, len(ref) + 1):
        for j in range(1, len(hyp) + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)

    return d[len(ref)][len(hyp)] / len(ref)


def transcribe_whisper(audio_path: Path) -> tuple[str, float]:
    """Transcribe audio via OpenAI Whisper API. Returns (text, latency_ms)."""
    if OpenAI is None:
        raise RuntimeError("openai package not installed")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    start = time.time()
    with open(audio_path, "rb") as f:
        transcript = client.audio.transcriptions.create(model="whisper-1", file=f)
    latency_ms = (time.time() - start) * 1000
    return transcript.text, latency_ms


def score_prompt(model_cfg: dict, prompt_cfg: dict) -> dict | None:
    """Score a single model×prompt pair."""
    audio_path = AUDIO_DIR / model_cfg["id"] / f"{prompt_cfg['id']}.wav"
    if not audio_path.exists():
        return None

    try:
        hypothesis, transcribe_ms = transcribe_whisper(audio_path)
    except Exception as e:
        return {"error": str(e)}

    reference = prompt_cfg["text"]
    wer = compute_wer(reference, hypothesis)
    cer = compute_cer(reference, hypothesis)

    # Read generation metadata if available
    gen_meta_path = audio_path.with_suffix(".meta.json")
    gen_latency_ms = 0
    cost = 0.0
    if gen_meta_path.exists():
        meta = json.loads(gen_meta_path.read_text())
        gen_latency_ms = meta.get("latency_ms", 0)
        cost = meta.get("cost", 0)
    else:
        cost = len(reference) * model_cfg.get("cost_per_char", 0)

    # Normalize latency: 0-1 where 1.0 = ≤500ms, 0.0 = ≥5000ms
    latency_score = max(0.0, min(1.0, 1.0 - (gen_latency_ms - 500) / 4500))

    # Normalize cost: 0-1 where 1.0 = $0, 0.0 = ≥$0.01
    cost_score = max(0.0, min(1.0, 1.0 - cost / 0.01))

    # WER/CER: lower is better → invert for scoring
    wer_score = max(0.0, 1.0 - wer)
    cer_score = max(0.0, 1.0 - cer)

    # Weighted total: WER(40%) + CER(20%) + latency(25%) + cost(15%)
    weighted_total = (
        wer_score * 0.40
        + cer_score * 0.20
        + latency_score * 0.25
        + cost_score * 0.15
    )

    return {
        "model_id": model_cfg["id"],
        "prompt_id": prompt_cfg["id"],
        "reference": reference,
        "hypothesis": hypothesis,
        "wer": round(wer, 4),
        "cer": round(cer, 4),
        "wer_score": round(wer_score, 4),
        "cer_score": round(cer_score, 4),
        "latency_score": round(latency_score, 4),
        "cost_score": round(cost_score, 4),
        "weighted_total": round(weighted_total, 4),
        "gen_latency_ms": round(gen_latency_ms, 1),
        "transcribe_latency_ms": round(transcribe_ms, 1),
        "cost_usd": round(cost, 6),
    }


def main():
    parser = argparse.ArgumentParser(description="TTS Eval — score audio")
    parser.add_argument("--model", help="Only score this model ID")
    parser.add_argument("--prompt", help="Only score this prompt ID")
    args = parser.parse_args()

    models, prompts = load_config()

    for model in models:
        if not model.get("enabled", True):
            continue
        if args.model and model["id"] != args.model:
            continue

        print(f"\n📊 Scoring: {model['name']} ({model['id']})")

        for prompt in prompts:
            if args.prompt and prompt["id"] != args.prompt:
                continue

            result = score_prompt(model, prompt)
            if result is None:
                print(f"  ⚠️  No audio for {prompt['id']}")
                continue
            if "error" in result:
                print(f"  ✗ {prompt['id']}: {result['error']}")
                continue

            # Save score
            score_path = SCORES_DIR / model["id"] / f"{prompt['id']}.json"
            score_path.parent.mkdir(parents=True, exist_ok=True)
            score_path.write_text(json.dumps(result, indent=2))
            print(
                f"  ✓ {prompt['id']}: WER={result['wer']:.2%} "
                f"CER={result['cer']:.2%} total={result['weighted_total']:.3f}"
            )

    print("\n✅ Scoring complete.")


if __name__ == "__main__":
    main()
