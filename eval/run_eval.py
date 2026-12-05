"""Trackr pattern-detection eval.

Builds 40 synthetic users' logs in Trackr's own format. In 30 of them one habit
is planted as the cause of the symptom (5 cases per habit). In 10 control cases
habits are random and no habit explains the symptom, so the right answer is
"none". Each model must name the habit behind the symptom as JSON. Scoring is
exact match against the planted label, so no LLM judge is involved.

Usage (key from the environment only, never from a file in the repo):
    set GROQ_API_KEY=...            (PowerShell: $env:GROQ_API_KEY="...")
    python eval/run_eval.py --prompt v1 --models openai/gpt-oss-120b openai/gpt-oss-20b
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from datetime import date, timedelta
from pathlib import Path

from groq import Groq

HABITS = ["sleep", "water", "meals", "screen", "exercise", "stress"]
SYMPTOMS = ["headache", "fatigue", "nausea", "dizziness", "stomach ache", "trouble focusing"]
N_PER_HABIT, N_CONTROL, N_DAYS = 5, 10, 10
OUT = Path(__file__).parent / "results"

# (bad value generator, good value generator) per habit, in Trackr's log fields
GEN = {
    "sleep": ("sleep_hours", lambda r: r.choice([4, 4.5, 5, 5.5]), lambda r: r.choice([7, 7.5, 8, 8.5])),
    "water": ("water_glasses", lambda r: r.choice([1, 2, 3]), lambda r: r.choice([7, 8, 9, 10])),
    "meals": ("meals_skipped", lambda r: r.choice(["breakfast", "lunch", "breakfast and lunch"]), lambda r: "none"),
    "screen": ("screen_time_hours", lambda r: r.choice([9, 10, 11, 12]), lambda r: r.choice([2, 3, 4])),
    "exercise": ("exercised", lambda r: "no", lambda r: r.choice(["yes, 30 min walk", "yes, gym", "yes, football"])),
    "stress": ("stress_level", lambda r: r.choice([8, 9, 10]), lambda r: r.choice([2, 3, 4])),
}


def is_bad(habit: str, v) -> bool:
    return {
        "sleep": lambda x: x < 6, "water": lambda x: x < 4, "meals": lambda x: x != "none",
        "screen": lambda x: x > 7, "exercise": lambda x: x == "no", "stress": lambda x: x >= 8,
    }[habit](v)


def separates(logs, habit) -> bool:
    field = GEN[habit][0]
    return all(is_bad(habit, l["habits"][field]) == (l["symptom"] != "none") for l in logs)


def make_case(r: random.Random, planted: str | None):
    while True:
        start = date(2026, 6, 1) + timedelta(days=r.randint(0, 60))
        symptom = r.choice(SYMPTOMS)
        sick_days = set(r.sample(range(N_DAYS), N_DAYS // 2))
        logs = []
        for d in range(N_DAYS):
            sick = d in sick_days
            habits = {}
            for h, (field, bad, good) in GEN.items():
                if h == planted:
                    habits[field] = bad(r) if sick else good(r)
                else:
                    habits[field] = bad(r) if r.random() < 0.35 else good(r)
            logs.append({"date": str(start + timedelta(days=d)),
                         "symptom": symptom if sick else "none", "habits": habits})
        sep = [h for h in HABITS if separates(logs, h)]
        if sep == ([planted] if planted else []):  # exactly one explanation, or none for controls
            return {"expected": planted or "none", "symptom": symptom, "logs": logs}


def build_cases(seed: int):
    r = random.Random(seed)
    cases = [make_case(r, h) for h in HABITS for _ in range(N_PER_HABIT)]
    cases += [make_case(r, None) for _ in range(N_CONTROL)]
    r.shuffle(cases)
    for i, c in enumerate(cases):
        c["id"] = f"case_{i + 1:02d}"
    return cases


# v2 adds an explicit decision rule after v1 over-called habits on the no-pattern controls
EXTRA = {
    "v1": "",
    "v2": ("Decision rule: name a habit ONLY if it is clearly worse on every day the symptom appears AND normal "
           "on every symptom-free day. A habit that is bad on some symptom-free days, or fine on some symptom days, "
           "does not explain the symptom. If no habit meets this rule, answer none. Check each habit day by day before answering.\n"),
}

PROMPT = """You are Trackr's health pattern analyst. Below are one user's daily logs.
"symptom": "none" means the user felt fine that day.

{logs}

Which ONE habit best explains when the symptom appears? Choose from:
sleep, water, meals, screen, exercise, stress, or none (if no habit consistently explains it).
{extra}Reply with JSON only: {{"habit": "<one of the options>", "confidence": "Strong|Moderate|Early signal", "reason": "<one sentence>"}}"""


def ask(client, model, case, tag="v1"):
    t0 = time.time()
    resp = client.chat.completions.create(
        model=model, temperature=0, response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PROMPT.format(logs=json.dumps(case["logs"], indent=1), extra=EXTRA[tag])}],
    )
    latency = time.time() - t0
    text = resp.choices[0].message.content
    try:
        pred = str(json.loads(text).get("habit", "")).strip().lower()
        valid = pred in HABITS + ["none"]
    except json.JSONDecodeError:
        pred, valid = "", False
    return {"id": case["id"], "expected": case["expected"], "predicted": pred, "valid_json": valid,
            "correct": pred == case["expected"], "latency_s": round(latency, 2), "raw": text}


def summarize(rows):
    planted = [x for x in rows if x["expected"] != "none"]
    control = [x for x in rows if x["expected"] == "none"]
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    return {
        "n": len(rows),
        "accuracy_pct": pct(sum(x["correct"] for x in rows), len(rows)),
        "planted_recall_pct": pct(sum(x["correct"] for x in planted), len(planted)),
        "control_correct_none_pct": pct(sum(x["correct"] for x in control), len(control)),
        "valid_json_pct": pct(sum(x["valid_json"] for x in rows), len(rows)),
        "median_latency_s": sorted(x["latency_s"] for x in rows)[len(rows) // 2],
        "per_habit_correct": {h: f'{sum(x["correct"] for x in rows if x["expected"] == h)}/{sum(x["expected"] == h for x in rows)}'
                              for h in HABITS + ["none"]},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["openai/gpt-oss-120b", "openai/gpt-oss-20b"])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--prompt", choices=sorted(EXTRA), default="v1")
    a = ap.parse_args()
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise SystemExit("Set GROQ_API_KEY in your environment first.")
    client = Groq(api_key=key)
    cases = build_cases(a.seed)
    OUT.mkdir(exist_ok=True)
    (OUT / "cases.json").write_text(json.dumps(cases, indent=1))
    summary = {"seed": a.seed, "prompt": a.prompt, "models": {}}
    for model in a.models:
        rows = []
        for c in cases:
            for attempt in range(3):
                try:
                    rows.append(ask(client, model, c, a.prompt)); break
                except Exception as e:  # rate limits etc.
                    if attempt == 2:
                        rows.append({"id": c["id"], "expected": c["expected"], "predicted": "", "valid_json": False,
                                     "correct": False, "latency_s": 0, "raw": f"ERROR: {e}"})
                    time.sleep(5 * (attempt + 1))
            time.sleep(1.2)
        (OUT / f"predictions_{a.prompt}_{model.replace('/', '_')}.json").write_text(json.dumps(rows, indent=1))
        summary["models"][model] = summarize(rows)
        print(model, json.dumps(summary["models"][model]))
    (OUT / f"summary_{a.prompt}.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
