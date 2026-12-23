"""SYNTHETIC permit-application generator and simulated intake flagger."""
import hashlib
import json
import random

SYNTHETIC_NOTICE = ("SYNTHETIC DATA: fictional permit applications and a simulated intake "
                    "flagger generated for evaluation only. Not real Verdant, municipal or "
                    "applicant data; not a model of any real jurisdiction's code.")
PERMIT_TYPES = ("fence", "deck", "adu", "sign", "solar")
ISSUES = ("missing_doc", "setback_violation", "height_violation", "parking_shortfall", "expired_survey", "inconsistent_address")
REQUIRED_DOCS = {"fence": ("site_plan",), "deck": ("site_plan", "structural_drawings", "survey"), "adu": ("site_plan", "floor_plan", "structural_drawings", "survey"), "sign": ("sign_rendering",), "solar": ("site_plan", "electrical_diagram")}
HEIGHT_LIMIT_FT = {"fence": 6.0, "deck": 14.0, "adu": 24.0, "sign": 15.0, "solar": 18.0}
SETBACK_TYPES = ("deck", "adu")
ORDINANCES = {"v1": {"min_setback_ft": 5.0, "survey_max_age_days": 365, "adu_min_parking": 1}, "v2": {"min_setback_ft": 7.0, "survey_max_age_days": 365, "adu_min_parking": 1}}
V2_EFFECTIVE_DAY = 90
FLAGGER_RULE_VERSION = "v1"
STREETS = ("Synthetic Ave", "Example St", "Placeholder Blvd", "Fictional Rd", "Sample Ln", "Mock Pl", "Testbed Way", "Demo Ct")

def _issues_under(app, rule):
    t, docs, out = app["permit_type"], set(app["documents"]), []
    if any(d not in docs for d in REQUIRED_DOCS[t]): out.append("missing_doc")
    if t in SETBACK_TYPES and app["setback_ft"] < rule["min_setback_ft"]: out.append("setback_violation")
    if app["height_ft"] > HEIGHT_LIMIT_FT[t]: out.append("height_violation")
    if t == "adu" and app["parking_spaces"] < rule["adu_min_parking"]: out.append("parking_shortfall")
    if app.get("survey_age_days") is not None and app["survey_age_days"] > rule["survey_max_age_days"]: out.append("expired_survey")
    if app["address_site"] != app["address_form"]: out.append("inconsistent_address")
    return out

def ground_truth(app): return _issues_under(app, ORDINANCES[app["ordinance_version"]])

def make_application(rng, idx):
    t = PERMIT_TYPES[idx % len(PERMIT_TYPES)]; day = rng.randrange(180); version = "v2" if day >= V2_EFFECTIVE_DAY else "v1"
    docs = [d for d in REQUIRED_DOCS[t] if rng.random() >= 0.07]
    setback = round(rng.uniform(3.0, 14.0), 1) if t in SETBACK_TYPES else None
    height = round(HEIGHT_LIMIT_FT[t] * rng.uniform(0.6, 1.12), 1)
    parking = rng.choice((0, 1, 1, 1, 2)) if t == "adu" else None
    survey_age = rng.randrange(30, 450) if "survey" in docs else None
    number, street = rng.randrange(10, 999), rng.choice(STREETS); site = "%d %s" % (number, street); form = site
    if rng.random() < 0.08: form = "%d %s" % (number + rng.randrange(1, 9), street)
    return {"id": "SYN-%04d" % idx, "synthetic": True, "permit_type": t, "filed_day": day, "ordinance_version": version, "required_documents": list(REQUIRED_DOCS[t]), "documents": docs, "setback_ft": setback, "height_ft": height, "height_limit_ft": HEIGHT_LIMIT_FT[t], "parking_spaces": parking, "survey_age_days": survey_age, "address_site": site, "address_form": form}

def simulate_flags(app, rng):
    truth, t, preds = set(app["truth_issues"]), app["permit_type"], []
    def add(issue, lo, hi): preds.append({"issue": issue, "confidence": round(rng.uniform(lo, hi), 2)})
    if "missing_doc" in truth:
        if rng.random() < 0.96: add("missing_doc", 0.86, 0.99)
    elif rng.random() < 0.01: add("missing_doc", 0.55, 0.75)
    if t in SETBACK_TYPES:
        stale, margin = ORDINANCES[FLAGGER_RULE_VERSION]["min_setback_ft"], ORDINANCES[FLAGGER_RULE_VERSION]["min_setback_ft"] - app["setback_ft"]
        if app["setback_ft"] < stale:
            if margin < 1.0:
                if rng.random() < 0.40: add("setback_violation", 0.50, 0.80)
            elif rng.random() < 0.94: add("setback_violation", 0.75, 0.97)
        elif rng.random() < 0.02: add("setback_violation", 0.50, 0.70)
    if "height_violation" in truth:
        if rng.random() < 0.86: add("height_violation", 0.70, 0.97)
    elif rng.random() < 0.03: add("height_violation", 0.50, 0.80)
    if t == "adu":
        if "parking_shortfall" in truth:
            if rng.random() < 0.92: add("parking_shortfall", 0.70, 0.95)
        elif rng.random() < 0.35: add("parking_shortfall", 0.60, 0.90)
    if "expired_survey" in truth:
        if rng.random() < 0.90: add("expired_survey", 0.75, 0.97)
    elif app.get("survey_age_days") is not None and rng.random() < 0.02: add("expired_survey", 0.50, 0.75)
    if "inconsistent_address" in truth:
        if rng.random() < 0.80: add("inconsistent_address", 0.60, 0.95)
    elif rng.random() < 0.03: add("inconsistent_address", 0.50, 0.75)
    return preds

def generate_dataset(n=600, seed=42):
    rng, apps = random.Random(seed), []
    for i in range(n):
        app = make_application(rng, i); app["truth_issues"] = ground_truth(app); app["predicted"] = simulate_flags(app, rng); apps.append(app)
    return apps

def dataset_hash(apps):
    return hashlib.sha256(json.dumps(apps, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()

def save_jsonl(apps, path, seed=None):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"_meta": {"notice": SYNTHETIC_NOTICE, "seed": seed, "n": len(apps)}}, sort_keys=True) + "\n")
        for app in apps: fh.write(json.dumps(app, sort_keys=True) + "\n")

def load_jsonl(path):
    apps = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if "_meta" not in rec: apps.append(rec)
    return apps
