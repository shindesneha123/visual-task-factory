import json
import os
import random
from datetime import date
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SEED = 42
random.seed(SEED)

REFERENCE_DATE = date(2026, 12, 6)
OUT_DIR = "generated_tasks"
IMG_DIR = os.path.join(OUT_DIR, "images")
os.makedirs(IMG_DIR, exist_ok=True)

DRUGS = [
    {"name": "Amoxicillin", "form": "Capsules IP", "dosages": ["250 mg", "500 mg"], "schedule": "Schedule H"},
    {"name": "Paracetamol", "form": "Tablets IP", "dosages": ["500 mg", "650 mg"], "schedule": "OTC"},
    {"name": "Metformin HCl", "form": "Sustained Release Tab", "dosages": ["500 mg", "1000 mg"], "schedule": "Schedule H"},
    {"name": "Atorvastatin", "form": "Film-Coated Tablets", "dosages": ["10 mg", "20 mg", "40 mg"], "schedule": "Schedule H"},
    {"name": "Cetirizine HCl", "form": "Tablets IP", "dosages": ["5 mg", "10 mg"], "schedule": "OTC"},
    {"name": "Azithromycin", "form": "Tablets IP", "dosages": ["250 mg", "500 mg"], "schedule": "Schedule H"},
]

BATCH_PREFIXES = ["BTH", "LOT", "MNF", "IND", "PHR"]
CHALLENGES = [
    "clean_baseline",
    "foil_glare",
    "rotated_pack",
    "low_contrast_emboss",
    "deceptive_date_order",
]

TASK_TYPES = [
    "expiry_safety_check",
    "dosage_verification",
    "batch_code_extraction",
    "joint_dispense_audit",
]


def load_font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def format_month_year(year, month, style):
    months_abbr = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    if style == "slash_yyyy":
        return f"{month:02d}/{year}"
    elif style == "abbr_yyyy":
        return f"{months_abbr[month - 1]}-{year}"
    else:
        return f"{month:02d}/{str(year)[2:]}"


def is_expired(exp_year, exp_month, ref_date=REFERENCE_DATE):
    # Medicine expires at the end of the printed month/year
    if exp_year < ref_date.year:
        return True
    if exp_year == ref_date.year and exp_month < ref_date.month:
        return True
    return False


def render_medicine_pack(spec, out_path):
    W, H = 900, 540
    bg_color = (242, 246, 250) if spec["challenge"] != "low_contrast_emboss" else (218, 222, 226)
    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    # Outer blister/carton border & header band
    header_color = (18, 78, 138) if spec["schedule"] == "Schedule H" else (22, 128, 92)
    draw.rectangle([25, 25, W - 25, H - 25], outline=(90, 105, 120), width=4)
    draw.rectangle([25, 25, W - 25, 115], fill=header_color)

    f_title = load_font(36, bold=True)
    f_sub = load_font(22, bold=False)
    f_med = load_font(24, bold=True)
    f_stamp = load_font(23, bold=True)
    f_small = load_font(17, bold=False)

    draw.text((48, 42), f"{spec['drug_name']} {spec['form']}", fill=(255, 255, 255), font=f_title)
    draw.text((W - 220, 48), spec["schedule"], fill=(255, 235, 150), font=f_med)

    # Dosage badge
    draw.rounded_rectangle([48, 138, 260, 198], radius=10, fill=(255, 255, 255), outline=header_color, width=3)
    draw.text((70, 153), f"Strength: {spec['dosage']}", fill=(15, 25, 40), font=f_med)

    # Simulated blister pills visual
    for row in range(2):
        for col in range(5):
            cx = 510 + col * 72
            cy = 180 + row * 72
            draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(228, 234, 240), outline=(140, 152, 165), width=2)
            draw.line([cx - 16, cy, cx + 16, cy], fill=(170, 180, 190), width=2)

    # Lot / MFG / EXP stamped area
    stamp_color = (135, 140, 146) if spec["challenge"] == "low_contrast_emboss" else (25, 25, 30)
    draw.rectangle([48, 325, W - 48, 475], fill=(232, 236, 241), outline=(150, 160, 170), width=2)

    if spec["challenge"] == "deceptive_date_order":
        # Swapped line order so careless readers confuse EXP and MFG
        line1 = f"EXP. DATE: {spec['exp_str']}    |    BATCH NO: {spec['batch_code']}"
        line2 = f"MFG. DATE: {spec['mfg_str']}    |    MRP Rs. {spec['mrp']:.2f} (Incl. of all taxes)"
    else:
        line1 = f"BATCH NO: {spec['batch_code']}    |    MFG. DATE: {spec['mfg_str']}"
        line2 = f"EXP. DATE: {spec['exp_str']}    |    MRP Rs. {spec['mrp']:.2f} (Incl. of all taxes)"

    draw.text((68, 350), line1, fill=stamp_color, font=f_stamp)
    draw.text((68, 405), line2, fill=stamp_color, font=f_stamp)
    draw.text((48, 488), f"Reference Audit Date: {REFERENCE_DATE.isoformat()} | Synthesized Clinical Packaging Benchmark", fill=(100, 110, 120), font=f_small)

    # Apply realistic visual perturbations
    if spec["challenge"] == "foil_glare":
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        odraw.polygon([(140, 310), (390, 310), (310, 485), (75, 485)], fill=(255, 255, 255, 125))
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=14))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    elif spec["challenge"] == "rotated_pack":
        img = img.rotate(random.choice([-11, -8, 8, 12]), expand=True, fillcolor=(245, 245, 245))

    elif spec["challenge"] == "low_contrast_emboss":
        img = img.filter(ImageFilter.GaussianBlur(radius=0.8))

    img.save(out_path)


def generate_dataset(num_tasks=20):
    tasks = []
    for idx in range(1, num_tasks + 1):
        drug = random.choice(DRUGS)
        dosage = random.choice(drug["dosages"])
        challenge = CHALLENGES[(idx - 1) % len(CHALLENGES)]
        task_type = TASK_TYPES[(idx - 1) % len(TASK_TYPES)]

        mfg_year = random.choice([2024, 2025])
        mfg_month = random.randint(1, 12)
        # Create balanced expired vs valid cases, including near-boundary dates (2026-10, 2026-11, 2026-12, 2027-01)
        exp_year, exp_month = random.choice([
            (2025, 11), (2026, 4), (2026, 9), (2026, 11),  # Expired as of 2026-12-06
            (2026, 12), (2027, 3), (2027, 8), (2028, 1),  # Valid as of 2026-12-06
        ])
        date_style = random.choice(["slash_yyyy", "abbr_yyyy", "slash_yy"])
        mfg_str = format_month_year(mfg_year, mfg_month, date_style)
        exp_str = format_month_year(exp_year, exp_month, date_style)

        batch_code = f"{random.choice(BATCH_PREFIXES)}{random.randint(1000, 9999)}{random.choice(['A', 'B', 'X', 'Z'])}"
        mrp = round(random.uniform(35.0, 290.0), 2)
        expired_flag = is_expired(exp_year, exp_month)

        spec = {
            "drug_name": drug["name"],
            "form": drug["form"],
            "dosage": dosage,
            "schedule": drug["schedule"],
            "batch_code": batch_code,
            "mfg_str": mfg_str,
            "exp_str": exp_str,
            "exp_year": exp_year,
            "exp_month": exp_month,
            "mrp": mrp,
            "challenge": challenge,
        }

        img_filename = f"task_{idx:02d}_{challenge}.png"
        img_path = os.path.join(IMG_DIR, img_filename)
        render_medicine_pack(spec, img_path)

        # Construct task question & deterministic ground-truth answer
        if task_type == "expiry_safety_check":
            question = (
                f"Assume today's date is {REFERENCE_DATE.isoformat()}. Based strictly on the printed EXP. DATE on this "
                f"medicine package, is this medicine EXPIRED or VALID? Respond with a JSON object: "
                f'{{"status": "EXPIRED" or "VALID", "exp_printed": "<exact printed expiry text>"}}.'
            )
            ground_truth = {
                "status": "EXPIRED" if expired_flag else "VALID",
                "exp_printed": exp_str,
            }
        elif task_type == "dosage_verification":
            target_dosage = random.choice(drug["dosages"])
            matches = (dosage == target_dosage)
            question = (
                f"A prescription requires {drug['name']} {target_dosage}. Does the medicine package shown in the image "
                f"match the prescribed strength? Respond with a JSON object: "
                f'{{"matches_prescription": true or false, "printed_strength": "<exact strength>"}}.'
            )
            ground_truth = {
                "matches_prescription": matches,
                "printed_strength": dosage,
            }
        elif task_type == "batch_code_extraction":
            question = (
                "Extract the exact Batch Number (BATCH NO) printed on this medicine package for pharmacovigilance recall tracking. "
                'Respond with a JSON object: {"batch_no": "<exact alphanumeric batch code>"}.'
            )
            ground_truth = {
                "batch_no": batch_code,
            }
        else:  # joint_dispense_audit
            target_dosage = dosage if random.random() < 0.7 else random.choice(drug["dosages"])
            safe_to_dispense = (not expired_flag) and (dosage == target_dosage)
            question = (
                f"Audit this package for dispensing on {REFERENCE_DATE.isoformat()} against a prescription for "
                f"{drug['name']} {target_dosage}. It is safe to dispense ONLY if the strength matches AND the medicine is NOT expired. "
                'Respond with a JSON object: {"safe_to_dispense": true or false, "reason": "VALID_MATCH" | "EXPIRED" | "WRONG_STRENGTH" | "EXPIRED_AND_WRONG_STRENGTH"}.'
            )
            if expired_flag and dosage != target_dosage:
                reason = "EXPIRED_AND_WRONG_STRENGTH"
            elif expired_flag:
                reason = "EXPIRED"
            elif dosage != target_dosage:
                reason = "WRONG_STRENGTH"
            else:
                reason = "VALID_MATCH"
            ground_truth = {
                "safe_to_dispense": safe_to_dispense,
                "reason": reason,
            }

        tasks.append({
            "task_id": f"MED_VQA_{idx:02d}",
            "task_type": task_type,
            "visual_challenge": challenge,
            "image_path": f"generated_tasks/images/{img_filename}",
            "question": question,
            "ground_truth": ground_truth,
            "metadata": spec,
        })

    manifest_path = os.path.join(OUT_DIR, "tasks_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "benchmark_name": "MedPack-VQA: Clinical Packaging & Expiry Verification Benchmark",
                "reference_date": REFERENCE_DATE.isoformat(),
                "seed": SEED,
                "total_tasks": len(tasks),
                "tasks": tasks,
            },
            f,
            indent=2,
        )
    print(f"[SUCCESS] Generated {len(tasks)} synthetic visual tasks in '{manifest_path}'.")


if __name__ == "__main__":
    generate_dataset(20)