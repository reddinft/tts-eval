# TTS Eval — First Run Results (2026-02-26)

## Summary

| Model | Avg WER | Avg CER | Avg Score | Cost/1000 chars |
|-------|---------|---------|-----------|-----------------|
| **sherpa-onnx VITS** | 14.48% | 4.40% | **0.933** | $0.00 |
| macOS say | 17.63% | 5.69% | 0.918 | $0.00 |
| OpenAI TTS-1 | 14.76% | 5.19% | 0.913 | $0.015 |
| OpenAI TTS-1-HD | 16.57% | 5.47% | 0.888 | $0.030 |

## Per-Prompt Breakdown (weighted_total)

| Prompt | Category | macOS say | OpenAI TTS-1 | OpenAI TTS-1-HD | sherpa VITS |
|--------|----------|-----------|--------------|-----------------|-------------|
| p01 | pangram | 1.000 | 0.990 | 0.980 | **1.000** |
| p02 | tongue_twister | **0.948** | 0.876 | 0.857 | 0.895 |
| p03 | technical_numbers | 0.958 | 0.941 | 0.924 | **0.958** |
| p04 | technical_error | 0.934 | 0.948 | 0.930 | **0.967** |
| p05 | notification | 0.902 | 0.888 | 0.834 | **1.000** |
| p06 | statistics | 0.826 | 0.848 | 0.830 | **0.865** |
| p07 | confirmation | 0.969 | 0.949 | 0.930 | **0.969** |
| p08 | error_message | 0.961 | **0.981** | 0.923 | **1.000** |
| p09 | greeting_time | **0.925** | 0.903 | 0.881 | **0.925** |
| p10 | status_update | **0.758** | 0.806 | 0.787 | 0.754 |

## Winner by Category

| Category | Winner | Score |
|----------|--------|-------|
| pangram | macOS say / sherpa VITS (tie) | 1.000 |
| tongue_twister | macOS say | 0.948 |
| technical_numbers | macOS say / sherpa VITS (tie) | 0.958 |
| technical_error | sherpa VITS | 0.967 |
| notification | sherpa VITS | 1.000 |
| statistics | sherpa VITS | 0.865 |
| confirmation | macOS say / sherpa VITS (tie) | 0.969 |
| error_message | sherpa VITS | 1.000 |
| greeting_time | macOS say / sherpa VITS (tie) | 0.925 |
| status_update | OpenAI TTS-1 | 0.806 |

## Cost Estimate per 1000 Characters

| Model | Cost/1000 chars | Notes |
|-------|-----------------|-------|
| macOS say | $0.000 | Local, built-in |
| sherpa-onnx VITS | $0.000 | Local, offline |
| OpenAI TTS-1 | $0.015 | API |
| OpenAI TTS-1-HD | $0.030 | API |

## Key Findings

1. **sherpa-onnx VITS wins overall** (0.933 avg score) — free, offline, best quality
2. **macOS say is surprisingly competitive** (0.918) — zero cost, built-in
3. **OpenAI TTS-1-HD underperforms TTS-1** — higher cost, lower score (likely WER noise)
4. **Statistics/numbers are hardest** for all models (p06: all below 0.87)
5. **Status updates with abbreviations** (p10) are hardest overall
