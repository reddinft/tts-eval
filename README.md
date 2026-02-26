# TTS Eval

Comparative evaluation framework for text-to-speech models.

## Models

| ID | Provider | Cost/char | Status |
|---|---|---|---|
| `macos_say` | macOS `say` (local) | $0 | ✅ Enabled |
| `openai_tts1` | OpenAI TTS-1 | $0.000015 | ✅ Enabled |
| `openai_tts1_hd` | OpenAI TTS-1-HD | $0.000030 | ✅ Enabled |
| `sherpa_vits` | sherpa-onnx VITS (local) | $0 | ✅ Enabled |
| `elevenlabs` | ElevenLabs | $0.000030 | ❌ Blocked (needs API key) |

## Scoring

Audio quality is measured via **Whisper round-trip**: generate audio → transcribe with
OpenAI Whisper → compute Word Error Rate (WER) and Character Error Rate (CER) against
the original text.

**Weighted score:** WER (40%) + CER (20%) + Latency (25%) + Cost (15%)

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# Generate audio from all enabled models
python3 generate.py
python3 generate.py --model macos_say          # single model
python3 generate.py --dry-run                   # preview only

# Score generated audio (requires OPENAI_API_KEY)
python3 score.py
python3 score.py --model macos_say

# Print comparison report
python3 report.py
```

## Directory Structure

```
tts-eval/
├── models.yaml       # Model definitions
├── prompts.yaml      # 10 evaluation prompts
├── generate.py       # Audio generation
├── score.py          # Whisper round-trip scoring
├── report.py         # Comparison table
├── data/
│   ├── audio/        # Generated audio (gitignored)
│   │   └── {model_id}/{prompt_id}.wav
│   └── scores/       # Score JSON files (gitignored)
│       └── {model_id}/{prompt_id}.json
└── requirements.txt
```

## Environment Variables

- `OPENAI_API_KEY` — required for OpenAI TTS and Whisper scoring
- `ELEVENLABS_API_KEY` — required for ElevenLabs (currently disabled)
