#!/usr/bin/env python3
"""TTS Eval — read scores and print comparison table."""

import json
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).parent
SCORES_DIR = BASE_DIR / "data" / "scores"


def main():
    models = yaml.safe_load((BASE_DIR / "models.yaml").read_text())["models"]
    prompts = yaml.safe_load((BASE_DIR / "prompts.yaml").read_text())["prompts"]

    model_ids = [m["id"] for m in models]
    model_names = {m["id"]: m["name"] for m in models}

    # Collect scores
    results: dict[str, list[dict]] = {mid: [] for mid in model_ids}

    for mid in model_ids:
        model_dir = SCORES_DIR / mid
        if not model_dir.exists():
            continue
        for f in sorted(model_dir.glob("*.json")):
            data = json.loads(f.read_text())
            if "error" not in data:
                results[mid].append(data)

    # Print summary table
    print("\n" + "=" * 80)
    print("TTS EVAL — MODEL COMPARISON REPORT")
    print("=" * 80)
    print(
        f"{'Model':<25} {'n':>3} {'Avg WER':>8} {'Avg CER':>8} "
        f"{'Avg Score':>10} {'Avg Latency':>12} {'Total Cost':>10}"
    )
    print("-" * 80)

    for mid in model_ids:
        scores = results[mid]
        if not scores:
            print(f"{model_names[mid]:<25} {'—':>3}")
            continue

        n = len(scores)
        avg_wer = sum(s["wer"] for s in scores) / n
        avg_cer = sum(s["cer"] for s in scores) / n
        avg_score = sum(s["weighted_total"] for s in scores) / n
        avg_lat = sum(s["gen_latency_ms"] for s in scores) / n
        total_cost = sum(s["cost_usd"] for s in scores)

        print(
            f"{model_names[mid]:<25} {n:>3} {avg_wer:>7.2%} {avg_cer:>7.2%} "
            f"{avg_score:>9.3f} {avg_lat:>10.0f}ms ${total_cost:>8.4f}"
        )

    print("=" * 80)

    # Per-prompt breakdown
    print("\n\nPER-PROMPT BREAKDOWN (weighted_total)")
    print("-" * 80)
    header = f"{'Prompt':<12}"
    for mid in model_ids:
        header += f" {mid:<15}"
    print(header)
    print("-" * 80)

    for prompt in prompts:
        row = f"{prompt['id']:<12}"
        for mid in model_ids:
            score_file = SCORES_DIR / mid / f"{prompt['id']}.json"
            if score_file.exists():
                data = json.loads(score_file.read_text())
                if "error" not in data:
                    row += f" {data['weighted_total']:>13.3f}  "
                else:
                    row += f" {'ERR':>13}  "
            else:
                row += f" {'—':>13}  "
        print(row)

    print()


if __name__ == "__main__":
    main()
