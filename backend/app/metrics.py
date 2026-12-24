from app.database.connection import SessionLocal
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths
from app.core.policy_engine import run_scan
from app.ground_truth import GROUND_TRUTH


def direct_only_findings(db):
    """Baseline: only looks at permissions granted directly to a user."""
    found = set()
    for perm in db.query(Permission).filter_by(subject_type="user").all():
        if perm.action == "admin" and perm.effect == "allow":
            user = db.get(User, perm.subject_id)
            res = db.get(Resource, perm.resource_id)
            if res.sensitivity == "high":
                found.add((user.username, res.name, "admin"))
    return found


def engine_findings(db):
    return {(f["user"], f["resource"], f["permission"]) for f in run_scan(db)}


def score(found, expected_risky, expected_legit):
    risky = set(expected_risky)
    legit = set(expected_legit)
    tp = len(found & risky)
    fn = len(risky - found)
    fp = len(found & legit)
    tn = len(legit - found)
    detection = 100 * tp / (tp + fn) if (tp + fn) else 0
    precision = 100 * tp / (tp + fp) if (tp + fp) else 0
    fpr = 100 * fp / (fp + tn) if (fp + tn) else 0
    return {
        "true_positives": tp,
        "false_negatives": fn,
        "false_positives": fp,
        "detection_rate_percent": round(detection, 1),
        "precision_percent": round(precision, 1),
        "false_positive_rate_percent": round(fpr, 1),
    }


def compute_metrics():
    db = SessionLocal()
    try:
        risky = GROUND_TRUTH["risky"]
        legit = GROUND_TRUTH["legitimate"]
        engine = score(engine_findings(db), risky, legit)
        baseline = score(direct_only_findings(db), risky, legit)
        return {"engine": engine, "baseline_direct_only": baseline}
    finally:
        db.close()
