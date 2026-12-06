import json
import os
import re
import time
import matplotlib.pyplot as plt
from PIL import Image

MANIFEST_PATH = os.path.join("generated_tasks", "tasks_manifest.json")
RESULTS_DIR = "evaluation_results"
os.makedirs(RESULTS_DIR, exist_ok=True)


def verify_task_integrity(manifest):
    """Independent deterministic validator: checks image existence, schema, and ground-truth consistency."""
    verified = 0
    errors = []
    for task in manifest["tasks"]:
        img_exists = os.path.exists(task["image_path"])
        gt = task["ground_truth"]
        meta = task["metadata"]
        consistent = True

        if task["task_type"] == "expiry_safety_check":
            consistent = gt["exp_printed"] == meta["exp_str"] and gt["status"] in ("EXPIRED", "VALID")
        elif task["task_type"] == "dosage_verification":
            consistent = gt["printed_strength"] == meta["dosage"] and isinstance(gt["matches_prescription"], bool)
        elif task["task_type"] == "batch_code_extraction":
            consistent = gt["batch_no"] == meta["batch_code"]
        elif task["task_type"] == "joint_dispense_audit":
            consistent = isinstance(gt["safe_to_dispense"], bool) and gt["reason"] in (
                "VALID_MATCH", "EXPIRED", "WRONG_STRENGTH", "EXPIRED_AND_WRONG_STRENGTH"
            )

        if img_exists and consistent:
            verified += 1
        else:
            errors.append(task["task_id"])

    return {
        "total_tasks": len(manifest["tasks"]),
        "verified_valid": verified,
        "integrity_pass_rate": round(verified / len(manifest["tasks"]) * 100, 2),
        "errors": errors,
    }


def extract_json_object(raw_text):
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def score_prediction(pred, ground_truth):
    if not isinstance(pred, dict):
        return False
    for key, expected_val in ground_truth.items():
        if key not in pred:
            return False
        actual_val = pred[key]
        if isinstance(expected_val, str):
            if str(actual_val).strip().upper() != expected_val.strip().upper():
                return False
        else:
            if actual_val != expected_val:
                return False
    return True


def evaluate_with_gemini(manifest, api_key, model_name="gemini-3.5-flash-lite"):
    from google import genai
    client = genai.Client(api_key=api_key)
    records = []

    for task in manifest["tasks"]:
        img = Image.open(task["image_path"])
        prompt = (
            task["question"]
            + "\nReturn ONLY valid JSON with exact keys requested. Do not include markdown or extra commentary."
        )
        t0 = time.time()
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=[img, prompt],
            )
            latency_ms = round((time.time() - t0) * 1000, 1)
            raw_output = resp.text or ""
            parsed = extract_json_object(raw_output)
            is_correct = score_prediction(parsed, task["ground_truth"])
        except Exception as exc:
            latency_ms = round((time.time() - t0) * 1000, 1)
            raw_output = f"ERROR: {exc}"
            parsed = None
            is_correct = False

        records.append({
            "task_id": task["task_id"],
            "task_type": task["task_type"],
            "visual_challenge": task["visual_challenge"],
            "ground_truth": task["ground_truth"],
            "model_prediction": parsed,
            "raw_output": raw_output,
            "correct": is_correct,
            "latency_ms": latency_ms,
        })
        print(f"  [{model_name}] {task['task_id']} ({task['visual_challenge']}): {'PASS' if is_correct else 'FAIL'}")
        time.sleep(0.5)

    return records


def generate_summary_and_chart(model_name, records, integrity_report):
    total = len(records)
    passed = sum(1 for r in records if r["correct"])
    overall_acc = round(passed / total * 100, 2)

    by_challenge = {}
    by_task_type = {}
    for r in records:
        c = r["visual_challenge"]
        t = r["task_type"]
        by_challenge.setdefault(c, {"total": 0, "correct": 0})
        by_challenge[c]["total"] += 1
        by_challenge[c]["correct"] += int(r["correct"])

        by_task_type.setdefault(t, {"total": 0, "correct": 0})
        by_task_type[t]["total"] += 1
        by_task_type[t]["correct"] += int(r["correct"])

    challenge_acc = {
        k: round(v["correct"] / v["total"] * 100, 1) for k, v in by_challenge.items()
    }
    task_type_acc = {
        k: round(v["correct"] / v["total"] * 100, 1) for k, v in by_task_type.items()
    }

    report = {
        "benchmark": "MedPack-VQA (Visual Task Factory)",
        "evaluated_model": model_name,
        "independent_verifier": integrity_report,
        "overall_accuracy_pct": overall_acc,
        "passed_tasks": passed,
        "total_tasks": total,
        "accuracy_by_visual_challenge_pct": challenge_acc,
        "accuracy_by_task_type_pct": task_type_acc,
        "detailed_results": records,
    }

    report_path = os.path.join(RESULTS_DIR, "benchmark_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Generate visual benchmark chart
    labels = [k.replace("_", "\n") for k in challenge_acc.keys()]
    values = list(challenge_acc.values())
    colors = ["#1b6ca8", "#e07a5f", "#3d405b", "#81b29a", "#f2cc8f"]

    plt.figure(figsize=(9, 4.8))
    bars = plt.bar(labels, values, color=colors[: len(labels)], width=0.55)
    plt.ylim(0, 115)
    plt.ylabel("Exact-Match Accuracy (%)")
    plt.title(f"MedPack-VQA Benchmark: {model_name} Accuracy by Visual Perturbation")
    plt.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, values):
        plt.text(bar.get_x() + bar.get_width() / 2, val + 2.5, f"{val}%", ha="center", fontweight="bold")

    chart_path = os.path.join(RESULTS_DIR, "accuracy_by_challenge.png")
    plt.tight_layout()
    plt.savefig(chart_path, dpi=160)
    plt.close()

    print(f"\n[DONE] Overall Accuracy ({model_name}): {overall_acc}% ({passed}/{total})")
    print(f"[DONE] Saved report to '{report_path}' and chart to '{chart_path}'.")


if __name__ == "__main__":
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    integrity = verify_task_integrity(manifest)
    print(f"[VERIFIER] Independent Ground-Truth Integrity: {integrity['verified_valid']}/{integrity['total_tasks']} valid ({integrity['integrity_pass_rate']}%)")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        api_key = input("Paste your GEMINI_API_KEY (from Google AI Studio): ").strip()

    records = evaluate_with_gemini(manifest, api_key, model_name="gemini-3.5-flash-lite")
    generate_summary_and_chart("gemini-3.5-flash-lite", records, integrity)
