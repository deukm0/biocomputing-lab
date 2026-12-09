"""추가 C: 학습 오가노이드 2개를 완전 무작위로 50번 뽑아, 뽑기 운에 얼마나 흔들리는지 본다.

결과를 보기 전에 고정했다 (2026-12-09, 사용자 승인).
- 회차(0~4)마다 그 회차의 학습 후보(약 51개)에서 2개를 무작위로 10쌍, 서로 다른 쌍. 클론을 맞추지 않는다.
- 학습 설정은 run.py 그대로. 학습 난수 씨앗은 회차 번호라서, 같은 회차 안의 차이는 주로 뽑은 쌍에서 온다.
- 판정: 50번 중 48번 이상이 실험실 A·B 모두 평균 Dice 0.94 이상이면 "대부분의 2개로 충분하다".

이어하기: results/pairs/<이름>.csv 가 있으면 건너뛴다. 학습한 모델은 남기지 않는다.
실행: python -I pairs.py          (학습)
      python -I pairs.py report   (판정)
"""
import csv
import itertools
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

DIR = os.path.join(run.OUT, "pairs")
THRESHOLD, NEEDED = 0.94, 48


def jobs():
    for k in range(5):
        pool = sorted((o for o in run.FOLD if run.FOLD[o] != k), key=int)
        pairs = random.Random(1000 + k).sample(list(itertools.combinations(pool, 2)), 10)
        for i, pair in enumerate(pairs):
            yield f"f{k}_r{i}", k, set(pair)


def train():
    os.makedirs(DIR, exist_ok=True)
    os.makedirs(os.path.join(run.MODELS, "pairs"), exist_ok=True)
    X, Y = run.load_cache()
    for n, (name, k, pair) in enumerate(jobs()):
        test = {o for o in run.FOLD if run.FOLD[o] == k}
        assert not (pair & test)
        run.log(f"[{n + 1}/50] {name} {sorted(pair, key=int)}")
        run.train_eval(f"pairs/{name}", run.select(pair), run.select(test), X, Y, k)
        model = os.path.join(run.MODELS, "pairs", name + ".pt")
        if os.path.exists(model):
            os.remove(model)
        if run.DEV == "mps":
            run.torch.mps.empty_cache()
    run.log("끝")


def report():
    clone = {r["org_id"]: r["Clone"] for r in run.ROWS}
    rows = []
    for name, k, pair in jobs():
        with open(os.path.join(DIR, name + ".csv")) as f:
            recs = list(csv.DictReader(f))
        a, b = sorted(pair, key=int)
        row = {"run": name, "fold": k, "org1": a, "clone1": clone[a], "org2": b, "clone2": clone[b]}
        for lab in ("LabA", "LabB"):
            d = np.array([float(r["dice"]) for r in recs if r["lab"] == lab])
            row[f"{lab}_mean"] = round(float(d.mean()), 4)
            row[f"{lab}_below0.8_pct"] = round(float((d < 0.8).mean() * 100), 1)
        row["pass"] = int(min(row["LabA_mean"], row["LabB_mean"]) >= THRESHOLD)
        rows.append(row)
    with open(os.path.join(run.OUT, "pairs_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    passed = sum(r["pass"] for r in rows)
    print(f"통과 {passed}/50 → 기준 {NEEDED}: {'충족' if passed >= NEEDED else '미달'}")
    for lab in ("LabA", "LabB"):
        m = np.array([r[f"{lab}_mean"] for r in rows])
        p = np.array([r[f"{lab}_below0.8_pct"] for r in rows])
        print(lab, f"평균 {m.mean():.4f} 중앙 {np.median(m):.4f} 최저 {m.min():.4f} 최고 {m.max():.4f}",
              f"| 0.8 미만 % 중앙 {np.median(p):.1f} 최대 {p.max():.1f}")
    print("나쁜 순 6개")
    for r in sorted(rows, key=lambda r: min(r["LabA_mean"], r["LabB_mean"]))[:6]:
        print(" ", r)
    names = sorted(set(clone.values()))
    for c in names:
        has = [min(r["LabA_mean"], r["LabB_mean"]) for r in rows if c in (r["clone1"], r["clone2"])]
        no = [min(r["LabA_mean"], r["LabB_mean"]) for r in rows if c not in (r["clone1"], r["clone2"])]
        print(c, f"포함 {len(has)}회 {np.mean(has):.4f} / 미포함 {np.mean(no):.4f}")
    same = [r for r in rows if r["clone1"] == r["clone2"]]
    print("같은 클론 쌍", len(same), "통과", sum(r["pass"] for r in same),
          "/ 다른 클론 쌍", len(rows) - len(same), "통과", passed - sum(r["pass"] for r in same))


if __name__ == "__main__":
    report() if "report" in sys.argv else train()
