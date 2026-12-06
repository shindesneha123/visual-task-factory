# Visual Task Factory: Adversarial Pharmaceutical Expiry VQA Benchmark

An automated synthetic benchmark generator and multimodal VLM evaluation pipeline designed to stress-test Vision-Language Models (VLMs) on real-world pharmaceutical packaging edge cases—specifically **Manufacturing Date (`MFG`) vs. Expiry Date (`EXP`)** verification under visual degradation.

## Team
* **Sneha Pravin Shinde** (`@shindesneha123`)
* **Divyesh Ravindra Gavle**

## Why This Benchmark Matters
Standard OCR and VQA benchmarks test clean, upright documents. In real-world pharmacy and healthcare settings, critical safety errors occur when VLMs confuse `MFG` dates with `EXP` dates or misread embossed/glare-obscured blister packs.

### Adversarial Stress Categories (20 Tasks, 100% Ground-Truth Verified)
1. **`clean_baseline`**: High-contrast standard pharmaceutical label layout.
2. **`foil_glare`**: Specular reflection and metallic blister-pack glare streaks across date regions.
3. **`rotated_pack`**: Arbitrary angular orientation (`-35°` to `+35°`) simulating handheld camera capture.
4. **`low_contrast_emboss`**: Uninked, low-contrast stamped/embossed text mimicking foil impressions.
5. **`deceptive_date_order`**: Inverted date placement (`EXP` printed above `MFG`) and lookalike batch numbers to test reasoning vs. positional heuristics.

## Live Evaluation Results (`gemini-3.5-flash-lite`)
Evaluated on 20 independently verified tasks (`evaluation_results/benchmark_report.json`):

| Challenge Category | Tasks | Passed | Accuracy |
| :--- | :---: | :---: | :---: |
| `clean_baseline` | 4 | 4 | **100.0%** |
| `foil_glare` | 4 | 4 | **100.0%** |
| `rotated_pack` | 4 | 4 | **100.0%** |
| `low_contrast_emboss` | 4 | 3 | **75.0%** |
| `deceptive_date_order` | 4 | 3 | **75.0%** |
| **Overall Benchmark** | **20** | **18** | **90.0%** |

![Accuracy by Challenge](evaluation_results/accuracy_by_challenge.png)

## Repository Structure
* `generate_tasks.py` — Procedural synthetic dataset generator producing 20 pharmaceutical packaging images (`generated_tasks/`) with deterministic metadata and independent ground-truth validation.
* `evaluate_models.py` — Automated VLM benchmark runner using `google-genai` structured JSON output, exact-match scoring, and matplotlib reporting.
* `generated_tasks/` — Generated benchmark images and `tasks_manifest.json`.
* `evaluation_results/` — Live model outputs (`benchmark_report.json`) and performance visualization (`accuracy_by_challenge.png`).

## Quickstart
```bash
pip install -r requirements.txt
python generate_tasks.py
python evaluate_models.py
```
