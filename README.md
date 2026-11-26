# SCHEDULYX X — Adaptive University Resource Utilization & Scheduling Intelligence

> **Team OUTLIERS** (Khalil Latreche & Mohamed Islam Hadibi) — *The Exception Is Our Standard.*  
> **Hackathon IA:** *« IA légère pour l'université algérienne »* (Nov 26–29, 2026) | **License:** MIT

## 1. The Problem (In Plain Words)
Algerian university faculties do not merely struggle to draw timetables—they struggle to **use their rooms, seats, and shared laboratories efficiently**:
- A 100-seat amphitheater assigned to a 20-student class (**seat waste**).
- Shared computer labs across faculty wings double-booked or left idle while another department searches for space (**interdepartmental conflict**).
- A single teacher absence or room closure breaking several other timetables (**cascading disruption**).

## 2. Our Solution (Lightweight, 100% Offline, Zero System Refactoring)
**SCHEDULYX X** plugs directly into standard **CSV/Excel files** (without touching PROGRES or Moodle) and runs **100% offline on an ordinary laptop CPU**:
1. **CSV Cohort Splitter:** Uploads synthetic specialty lists (e.g., 100 students) and splits them alphabetically into balanced groups sized to fit real lab capacities.
2. **Fiche de Vœux & Approval Gate:** Imports teacher module wishes, 2-day/week defaults, and long-commute flags (`lives_far`, no home address stored), flags wish conflicts, and waits for one-click administrator approval.
3. **Hybrid Neuro-Symbolic AI Engine:**
   - **OR-Tools CP-SAT Optimization:** Zero hard conflicts across departments, teachers, groups, room capacities, and equipment (`PC_Lab`, `Bio_Lab`, `Physics_Lab`), while minimizing seat waste (`P_waste`), student gaps, and cross-wing movement.
   - **Live What-If Repair:** Fixes room closures or teacher absences with minimal disruption to unaffected classes and clear, factual explanations.
   - **Offline NLU & Local Policy RAG:** Converts plain-language constraints into confirmed JSON and retrieves cited regulation clauses (document + page).

## 3. Hardware & Measured Footprint (No GPU)
- **Tested Hardware:** Intel Core i5-1145G7 @ 2.60 GHz | 7.7 GB RAM | No GPU | 100% Offline.
- **Open-Source Stack:** Python 3.12, Google OR-Tools (CP-SAT), FastAPI, SQLAlchemy (SQLite default, PostgreSQL-ready), React/TypeScript, pandas, openpyxl, rank-bm25, psutil, Pytest.
- **Data Safety:** Strictly synthetic/anonymized CSV datasets (`data/synthetic_faculty/`). Zero real personal data.

## 4. Quick Start (Local & Offline)
```powershell
# 1. Backend setup & tests
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v

# 2. Launch API server
uvicorn app.main:app --reload --port 8000
```

## 5. Known Limits & Extensibility
- CP-SAT is a Symbolic AI constraint solver (not a deep-learning model); optimality is bounded by a configurable time limit.
- Multi-faculty rollout and PostgreSQL persistence are supported by design (`faculty_id`, CSV-driven room types, `DATABASE_URL`) and scheduled post-hackathon.
- Full technical documentation is available in [SCHEDULYX_X_Documentation.pdf](SCHEDULYX_X_Documentation.pdf).
