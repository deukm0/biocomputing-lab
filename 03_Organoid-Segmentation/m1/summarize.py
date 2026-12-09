"""run.py 결과(results/*.csv)를 표 하나(results/summary.csv)로 모으고 화면에 출력한다.
실행: python -I summarize.py
"""
import csv
import glob
import os

import numpy as np

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def load(name):
    with open(os.path.join(R, name + ".csv")) as f:
        return list(csv.DictReader(f))


def pooled(group):
    """5회차의 시험 결과를 합친다. 모든 사진이 정확히 한 번씩 시험된다."""
    return sum((load(f"segformer_{group}_fold{k}") for k in range(5)), [])


METHODS = [("classic", None), ("sam_point", None), ("sam_box", None)]
METHODS += [(f"segformer_{g}", g) for g in ("all", "onlyLabA", "onlyLabB", "n02", "n04", "n08", "n16")]


def all_results():
    return {name: (pooled(g) if g else load(name)) for name, g in METHODS}


if __name__ == "__main__":
    res = all_results()
    rows = []
    for name, rs in res.items():
        assert len(rs) == len({r["img_id"] for r in rs}) == 1407, (name, len(rs))
        row = {"method": name, "n": len(rs)}
        for lab in ("LabA", "LabB"):
            d = np.array([float(r["dice"]) for r in rs if r["lab"] == lab])
            row.update({f"{lab}_mean": round(d.mean(), 3), f"{lab}_sd": round(d.std(), 3),
                        f"{lab}_below0.8": int((d < 0.8).sum())})
        err = np.array([abs(int(r["pred_area"]) - int(r["gt_area"])) / int(r["gt_area"]) for r in rs])
        row["area_error_median"] = round(float(np.median(err)), 3)
        rows.append(row)
        print(row)
    with open(os.path.join(R, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    for name in ("classic", "sam_point", "sam_box", "segformer_all"):
        days = sorted({int(r["day"]) for r in res[name]})
        print(name, "날짜별", {d: round(float(np.mean([float(r["dice"]) for r in res[name] if int(r["day"]) == d])), 2) for d in days})
    print("segformer_all 최저", [(r["img_id"], r["dice"]) for r in sorted(res["segformer_all"], key=lambda r: float(r["dice"]))[:8]])
    for g in ("all", "n02", "n04", "n08", "n16"):
        print(g, "회차별", [round(float(np.mean([float(r["dice"]) for r in load(f"segformer_{g}_fold{k}")])), 3) for k in range(5)])
