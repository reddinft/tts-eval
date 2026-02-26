# TTS Eval — First Run Findings

**Date:** 2026-02-26
**Models tested:** macOS say, OpenAI TTS-1, OpenAI TTS-1-HD, sherpa-onnx VITS
**Prompts:** 10 (pangrams, tongue twisters, technical text, notifications)
**Scoring:** Whisper round-trip WER (40%) + CER (20%) + latency (25%) + cost (15%)

## Results Summary

| Model | Avg Score | Avg WER | Avg CER | Cost |
|-------|-----------|---------|---------|------|
| sherpa-onnx VITS (offline) | **0.933** | 14.48% | 4.40% | $0.00 |
| macOS say (baseline) | 0.918 | 17.63% | 5.69% | $0.00 |
| OpenAI TTS-1 | 0.913 | 14.76% | 5.19% | $0.012 |
| OpenAI TTS-1-HD | 0.888 | 16.57% | 5.47% | $0.023 |

## Key Findings

1. **sherpa-onnx VITS wins overall** (0.933) — free, offline, best average score.
   Three perfect scores on p01, p05, p08.

2. **macOS say is surprisingly competitive** at 0.918 — zero cost, no API dependency.

3. **OpenAI TTS-1-HD doesn't justify 2x cost over TTS-1.** Scored *lower* (0.888 vs 0.913).
   HD model traded latency for audio quality that Whisper couldn't distinguish.

4. **Numbers and statistics are hard for all models.** p06 (probability/percentages) and
   p10 (sprint stats) scored lowest across the board.

5. **ElevenLabs** not tested — needs API key setup.

## Recommendation

For OpenClaw voice output: **use sherpa-onnx VITS** as default (free, offline, best scoring).
Fall back to OpenAI TTS-1 when higher naturalness needed. Skip TTS-1-HD.
