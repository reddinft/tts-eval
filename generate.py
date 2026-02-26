#!/usr/bin/env python3
"""TTS Eval — generate audio from all enabled models.

Output: data/audio/{model_id}/{prompt_id}.wav
Skip ElevenLabs if ELEVENLABS_API_KEY not set.
Usage: python3 generate.py [--model MODEL_ID] [--prompt PROMPT_ID] [--dry-run]
"""

import argparse
import os
import subprocess
import time
from pathlib import Path

import yaml

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "data" / "audio"


def load_config():
    models = yaml.safe_load((BASE_DIR / "models.yaml").read_text())["models"]
    prompts = yaml.safe_load((BASE_DIR / "prompts.yaml").read_text())["prompts"]
    return models, prompts


def generate_macos_say(text: str, output_path: Path, model_cfg: dict) -> dict:
    """Generate audio using macOS `say` command."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # say outputs AIFF by default; convert to WAV-like format
    aiff_path = output_path.with_suffix(".aiff")
    start = time.time()
    # Use simpler format that works without display session
    result = subprocess.run(
        ["say", "-o", str(aiff_path), text],
        capture_output=True,
    )
    if result.returncode != 0:
        # Fallback: try with explicit voice
        result = subprocess.run(
            ["say", "-v", "Samantha", "-o", str(aiff_path), text],
            capture_output=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"say failed: {result.stderr.decode()}")
    latency_ms = (time.time() - start) * 1000
    # Convert AIFF to WAV using afconvert
    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "LEI16@22050", str(aiff_path), str(output_path)],
        check=True, capture_output=True,
    )
    aiff_path.unlink(missing_ok=True)
    return {"latency_ms": latency_ms, "cost": 0.0}


def generate_openai(text: str, output_path: Path, model_cfg: dict) -> dict:
    """Generate audio using OpenAI TTS API."""
    if OpenAI is None:
        raise RuntimeError("openai package not installed. Run: pip install openai")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    start = time.time()
    response = client.audio.speech.create(
        model=model_cfg["model"],
        voice=model_cfg["voice"],
        input=text,
        response_format="wav",
    )
    latency_ms = (time.time() - start) * 1000
    response.stream_to_file(str(output_path))
    cost = len(text) * model_cfg.get("cost_per_char", 0)
    return {"latency_ms": latency_ms, "cost": cost}


def generate_sherpa_onnx(text: str, output_path: Path, model_cfg: dict) -> dict:
    """Generate audio using sherpa-onnx offline TTS."""
    runtime_dir = Path(model_cfg["runtime_dir"]).expanduser()
    model_dir = Path(model_cfg["model_dir"]).expanduser()
    binary = runtime_dir / "bin" / "sherpa-onnx-offline-tts"

    if not binary.exists():
        raise RuntimeError(f"sherpa-onnx binary not found at {binary}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    start = time.time()
    subprocess.run(
        [
            str(binary),
            f"--vits-model={model_dir / 'en_US-lessac-high.onnx'}",
            f"--vits-tokens={model_dir / 'tokens.txt'}",
            f"--vits-data-dir={model_dir / 'espeak-ng-data'}",
            f"--output-filename={output_path}",
            text,
        ],
        check=True,
        capture_output=True,
    )
    latency_ms = (time.time() - start) * 1000
    return {"latency_ms": latency_ms, "cost": 0.0}


def generate_elevenlabs(text: str, output_path: Path, model_cfg: dict) -> dict:
    """Generate audio using ElevenLabs API (stub — skips if key not set)."""
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        print(f"  ⚠️  Skipping ElevenLabs (ELEVENLABS_API_KEY not set)")
        return {"skipped": True}
    # TODO: implement when key is available
    raise NotImplementedError("ElevenLabs generation not yet implemented")


GENERATORS = {
    "local": generate_macos_say,
    "openai": generate_openai,
    "sherpa_onnx": generate_sherpa_onnx,
    "elevenlabs": generate_elevenlabs,
}


def main():
    parser = argparse.ArgumentParser(description="TTS Eval — generate audio")
    parser.add_argument("--model", help="Only generate for this model ID")
    parser.add_argument("--prompt", help="Only generate for this prompt ID")
    parser.add_argument("--dry-run", action="store_true", help="Print plan without generating")
    args = parser.parse_args()

    models, prompts = load_config()

    for model in models:
        if not model.get("enabled", True):
            continue
        if args.model and model["id"] != args.model:
            continue

        gen_fn = GENERATORS.get(model["provider"])
        if not gen_fn:
            print(f"⚠️  No generator for provider: {model['provider']}")
            continue

        print(f"\n🔊 Model: {model['name']} ({model['id']})")

        for prompt in prompts:
            if args.prompt and prompt["id"] != args.prompt:
                continue

            output_path = AUDIO_DIR / model["id"] / f"{prompt['id']}.wav"

            if args.dry_run:
                print(f"  [dry-run] Would generate: {output_path}")
                continue

            if output_path.exists():
                print(f"  ✓ Already exists: {prompt['id']}")
                continue

            try:
                result = gen_fn(prompt["text"], output_path, model)
                if result.get("skipped"):
                    continue
                print(f"  ✓ {prompt['id']}: {result['latency_ms']:.0f}ms, ${result['cost']:.4f}")
            except Exception as e:
                print(f"  ✗ {prompt['id']}: {e}")

    print("\n✅ Generation complete.")


if __name__ == "__main__":
    main()
