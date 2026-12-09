"""추가 D: 학습 오가노이드를 몇 개까지 줄여도 전체(약 51개) 수준을 유지하는가.

결과를 보기 전에 고정했다 (2026-12-09, 사용자 제안).
- 학습 개수 N = 5, 10, 20, 30 (2개는 추가 C의 50번을 그대로 쓴다).
- 회차(0~4)마다 그 회차의 학습 후보에서 N개를 무작위로 10번, 각각 다른 조합. 클론을 맞추지 않는다.
- 학습 설정은 run.py 그대로. 학습 난수 씨앗은 회차 번호.
- 기준점은 같은 회차의 전체 학습(segformer_all_fold{k}) 점수다. 회차마다 시험 사진이 달라서 절대 점수가 아니라 차이로 본다.
- 판정: N에서 50번의 [전체 점수 - 그 점수] 평균이 실험실 A·B 모두 0.005 이하이면 그 N은 "전체 수준 유지".
  가장 작은 그런 N이 답이다. 참고로 같이 본다: 전체보다 0.01 넘게 낮은 횟수, 0.94 통과 횟수(추가 C와 비교용).

이어하기: results/sizes/<이름>.csv 가 있으면 건너뛴다. 학습한 모델은 남기지 않는다.
실행: python -I sizes.py          (학습)
      python -I sizes.py report   (판정)
"""
import csv
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

DIR = os.path.join(run.OUT, "sizes")
SIZES = (5, 10, 20, 30)
GAP = 0.005


def draws():
    out = {}
    for n in SIZES:
        for k in range(5):
            pool = sorted((o for o in run.FOLD if run.FOLD[o] != k), key=int)
            rng = random.Random(2000 + 100 * n + k)
            seen = []
            while len(seen) < 10:
                s = tuple(sorted(rng.sample(pool, n), key=int))
                if s not in seen:
                    seen.append(s)
            for i, s in enumerate(seen):
                out[(n, k, i)] = set(s)
    return out


def jobs():
    d = draws()
    for i in range(10):  # 끝나기 전에 멈춰도 모든 N의 횟수가 비슷하도록 섞어서 돈다
        for k in range(5):
            for n in SIZES:
                yield f"n{n:02d}_f{k}_r{i}", n, k, d[(n, k, i)]


def train():
    os.makedirs(DIR, exist_ok=True)
    os.makedirs(os.path.join(run.MODELS, "sizes"), exist_ok=True)
    X, Y = run.load_cache()
    for c, (name, n, k, s) in enumerate(jobs()):
        if os.path.exists(os.path.join(DIR, name + ".csv")):
            continue
        test = {o for o in run.FOLD if run.FOLD[o] == k}
        assert not (s & test) and len(s) == n
        run.log(f"[{c + 1}/200] {name}")
        run.train_eval(f"sizes/{name}", run.select(s), run.select(test), X, Y, k)
        model = os.path.join(run.MODELS, "sizes", name + ".pt")
        if os.path.exists(model):
            os.remove(model)
        if run.DEV == "mps":
            run.torch.mps.empty_cache()
    run.log("끝")


def means(path):
    with open(path) as f:
        recs = list(csv.DictReader(f))
    return {lab: float(np.mean([float(r["dice"]) for r in recs if r["lab"] == lab])) for lab in ("LabA", "LabB")}


def report():
    full = {k: means(os.path.join(run.OUT, f"segformer_all_fold{k}.csv")) for k in range(5)}
    rows = []
    for k in range(5):  # N=2는 추가 C의 결과
        for i in range(10):
            rows.append((2, k, means(os.path.join(run.OUT, "pairs", f"f{k}_r{i}.csv"))))
    for name, n, k, _ in jobs():
        p = os.path.join(DIR, name + ".csv")
        if os.path.exists(p):
            rows.append((n, k, means(p)))
    out = []
    print("N  횟수 | A평균 B평균 | 전체와의 차이 A / B | 0.01 넘게 낮은 횟수 | 0.94 통과 | B 흩어짐")
    for n in (2,) + SIZES:
        r = [x for x in rows if x[0] == n]
        if not r:
            continue
        gA = np.array([full[k]["LabA"] - m["LabA"] for _, k, m in r])
        gB = np.array([full[k]["LabB"] - m["LabB"] for _, k, m in r])
        a = np.array([m["LabA"] for _, _, m in r])
        b = np.array([m["LabB"] for _, _, m in r])
        worse = int(((gA > 0.01) | (gB > 0.01)).sum())
        ps = int(((a >= 0.94) & (b >= 0.94)).sum())
        ok = gA.mean() <= GAP and gB.mean() <= GAP
        print(f"{n:<3}{len(r):>3} | {a.mean():.4f} {b.mean():.4f} | {gA.mean():+.4f} / {gB.mean():+.4f}"
              f" | {worse:>3} | {ps:>3} | {b.std(ddof=1):.4f} {'← 전체 수준 유지' if ok else ''}")
        out.append({"N": n, "runs": len(r), "LabA_mean": round(a.mean(), 4), "LabB_mean": round(b.mean(), 4),
                    "gapA": round(gA.mean(), 4), "gapB": round(gB.mean(), 4), "worse_than_0.01": worse,
                    "pass_0.94": ps, "LabB_sd": round(b.std(ddof=1), 4), "keeps_full_level": int(ok)})
    with open(os.path.join(run.OUT, "sizes_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    report() if "report" in sys.argv else train()
