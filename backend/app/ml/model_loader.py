import json
from pathlib import Path
from typing import Any, Dict, Optional

import joblib

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"

_cache: Dict[str, Any] = {}


def load_job_model() -> Optional[Dict[str, Any]]:
    if "job" in _cache:
        return _cache["job"]
    path = ARTIFACTS_DIR / "job_scam_model.joblib"
    if not path.exists():
        return None
    bundle = joblib.load(path)
    _cache["job"] = bundle
    return bundle


def load_upi_model() -> Optional[Dict[str, Any]]:
    if "upi" in _cache:
        return _cache["upi"]
    path = ARTIFACTS_DIR / "upi_scam_model.joblib"
    if not path.exists():
        return None
    bundle = joblib.load(path)
    _cache["upi"] = bundle
    return bundle


def load_evaluation_report() -> Optional[Dict[str, Any]]:
    path = ARTIFACTS_DIR / "evaluation_report.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def clear_model_cache() -> None:
    _cache.clear()
