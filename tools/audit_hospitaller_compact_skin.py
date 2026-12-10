"""Gate major sleeve-contact regressions against the reviewed overhead."""

import json
import os
import runpy

PREFIX = os.environ.get("OVERHEAD_SKIN_PREFIX", "hospitaller-overhead-body-led-v12")
SOURCE = "hospitaller-overhead-body-led-v3"
path = os.path.join(os.path.dirname(__file__), "audit_hospitaller_recovery_skin.py")
os.environ["SKIN_START"], os.environ["SKIN_END"] = "40", "90"
reports = {}
for prefix in (SOURCE, PREFIX):
    os.environ["SKIN_PREFIX"] = prefix
    report = runpy.run_path(path)
    reports[prefix] = report["results"][prefix]
comparisons = {}
for side in ("Right", "Left"):
    for surface in ("torso", "helmet"):
        old = reports[SOURCE][side][surface]["minimum"]
        new = reports[PREFIX][side][surface]["minimum"]
        floor = min(0, old) - .002
        comparisons[f"{side}_{surface}"] = dict(previous=old, revised=new, floor=floor)
        if new < floor:
            raise RuntimeError(f"New weighted sleeve contact at {side} {surface}: {new} < {floor}")
with open(os.path.join(report["OUT"], PREFIX + "-skin-regression.json"), "w", encoding="utf-8") as handle:
    json.dump(comparisons, handle, indent=2)
print("OVERHEAD_SKIN_REGRESSION_PASS", json.dumps(comparisons))
print("Small inherited contacts remain; this is not all-body collision certification.")
