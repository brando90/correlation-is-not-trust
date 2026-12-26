"""Check the frozen shared inputs and independent replays of the three decisions."""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "results"
NAMES = dict(gain_rps="constant_minus_model_rps", over_length_rps="length_minus_model_rps",
             generated_excess="generated_switch_minus_repeat")


def compare(a, b):
    assert a["test_prompts"] == b["prompts"] == 200
    assert a["development_prompts"] == 64
    assert a["draws"] == b["draws"] == 20000 and a["seed"] == b["seed"] == 2026122652
    assert a["audit"]["sha256"] == b["log_sha256"]
    assert a["audit"]["plan_sha256"] == b["plan_sha256"]
    assert a["labels_sha256"] == b["labels_sha256"]
    assert a["verdict"] == b["verdict"]
    changes = {}
    for key, label in NAMES.items():
        bounds = (key+"_lower",key+"_upper") if key == "generated_excess" else (key,key)
        first = [a["metrics"][k][0] for k in bounds] + a["simultaneous95"][key]
        second = b["primary"][label]["bounds"] + b["primary"][label]["simultaneous95"]
        # Independent parametrizations and optimizers for the two ordinal fits.
        tol = 1e-12 if key == "generated_excess" else 2e-6
        np.testing.assert_allclose(first, second, rtol=0, atol=tol)
        changes[key] = float(np.max(np.abs(np.subtract(first,second))))
    for k, v in b["rps"].items():
        field = "rps" if k == "model" else k+"_rps"
        np.testing.assert_allclose(a["metrics"][field][0], v, rtol=0, atol=2e-6)
    return changes


def replay():
    a,b = (json.loads((ROOT / file).read_bytes()) for file in ["analysis52.json","verification52.json"])
    return compare(a,b)


if __name__ == "__main__":
    print("Primary estimates and interval endpoints, largest absolute differences", replay())
