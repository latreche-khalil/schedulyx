"""Generate exactly 500 synthetic, zero-PII students covering ALL 37 FS Skikda specialties."""

import csv
from pathlib import Path

# Sum = 40+40+30+30 + 6*15 + 27*10 = 140 + 90 + 270 = 500 students across 37 specialties -> 41 groups
COHORTS = [
    # Mathématiques (Wing A - MI)
    ("FAC_SCIENCES", "MATH", "L1_MI", "L1", 40),
    ("FAC_SCIENCES", "MATH", "L2_MATH", "L2", 15),
    ("FAC_SCIENCES", "MATH", "L3_MATH", "L3", 10),
    ("FAC_SCIENCES", "MATH", "M1_ANALYSE", "M1", 10),
    ("FAC_SCIENCES", "MATH", "M1_PROBA_STAT", "M1", 10),
    ("FAC_SCIENCES", "MATH", "M1_MATH_APP", "M1", 10),
    # Informatique (Wing A - MI)
    ("FAC_SCIENCES", "INFO", "L2_Info", "L2", 40),
    ("FAC_SCIENCES", "INFO", "L3_SI", "L3", 15),
    ("FAC_SCIENCES", "INFO", "L3_ISIL", "L3", 15),
    ("FAC_SCIENCES", "INFO", "M1_IA", "M1", 10),
    ("FAC_SCIENCES", "INFO", "M1_GLAA", "M1", 10),
    ("FAC_SCIENCES", "INFO", "M1_SIAA", "M1", 10),
    ("FAC_SCIENCES", "INFO", "M1_RSD", "M1", 10),
    ("FAC_SCIENCES", "INFO", "M1_DS", "M1", 10),
    ("FAC_SCIENCES", "INFO", "M2_IA", "M2", 10),
    ("FAC_SCIENCES", "INFO", "M2_SIAA", "M2", 10),
    # Sciences de la Nature et de la Vie (Wing B - SNV)
    ("FAC_SCIENCES", "SNV", "L1_SNV", "L1", 30),
    ("FAC_SCIENCES", "SNV", "L2_SNV", "L2", 15),
    ("FAC_SCIENCES", "SNV", "L3_BIOCHIM", "L3", 10),
    ("FAC_SCIENCES", "SNV", "L3_ECOL", "L3", 10),
    ("FAC_SCIENCES", "SNV", "L3_BEMA", "L3", 10),
    ("FAC_SCIENCES", "SNV", "L3_AGRO", "L3", 10),
    ("FAC_SCIENCES", "SNV", "L3_ALIM", "L3", 10),
    ("FAC_SCIENCES", "SNV", "M1_BIOTECH", "M1", 10),
    ("FAC_SCIENCES", "SNV", "M1_MICROBIO", "M1", 10),
    # Physique (Wing C - SM)
    ("FAC_SCIENCES", "PHYS", "L1_SM", "L1", 30),
    ("FAC_SCIENCES", "PHYS", "L2_PHYS", "L2", 15),
    ("FAC_SCIENCES", "PHYS", "L3_PHYS_FOND", "L3", 10),
    ("FAC_SCIENCES", "PHYS", "L3_PHYS_ENERG", "L3", 10),
    ("FAC_SCIENCES", "PHYS", "L3_PHYS_MAT", "L3", 10),
    ("FAC_SCIENCES", "PHYS", "M1_PHYS_ENR", "M1", 10),
    # Chimie (Wing C - SM)
    ("FAC_SCIENCES", "CHIM", "L2_CHIM", "L2", 15),
    ("FAC_SCIENCES", "CHIM", "L3_CHIM_FOND", "L3", 10),
    ("FAC_SCIENCES", "CHIM", "L3_CHIM_ANAL", "L3", 10),
    ("FAC_SCIENCES", "CHIM", "M1_CHIM_PHARMA", "M1", 10),
    ("FAC_SCIENCES", "CHIM", "M1_CHIM_ORG", "M1", 10),
    ("FAC_SCIENCES", "CHIM", "M1_CHIM_MAT", "M1", 10),
]

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def generate(output_path: Path) -> int:
    rows = []
    global_idx = 1
    for faculty_id, dept_id, cohort_id, level, count in COHORTS:
        for i in range(count):
            letter = ALPHABET[(i * len(ALPHABET)) // count]
            synthetic_sort_name = f"{letter}_SynStudent_{global_idx:04d}"
            rows.append(
                {
                    "student_code": f"STU_{global_idx:04d}",
                    "synthetic_name": synthetic_sort_name,
                    "faculty_id": faculty_id,
                    "department_id": dept_id,
                    "cohort_id": cohort_id,
                    "level": level,
                }
            )
            global_idx += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "student_code",
                "synthetic_name",
                "faculty_id",
                "department_id",
                "cohort_id",
                "level",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "students_cohort.csv"
    n = generate(out)
    print(f"Generated {n} synthetic students across all {len(COHORTS)} FS specialties at {out}")
