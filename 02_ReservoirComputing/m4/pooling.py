"""M4 (추가, 2026-12-09): 뉴런을 몇 개씩 섞어 읽어도 분류가 되는가. [내 아이디어]

질문: 전극 하나에는 뉴런 여럿의 신호가 섞여 들어온다. 뉴런을 하나씩 따로 읽지 않고
뭉개서 읽으면 정확도가 얼마나 떨어지는가?

흉내 내는 방법: 한 네트워크의 뉴런 60개를 무작위로 같은 크기 묶음 k개로 나누고,
묶음마다 뉴런들의 ΔF/F를 평균 내 "가짜 전극" k개를 만든다. 그 k개 신호로 M2와 같은 방식으로 분류한다.

설정 (점수를 보기 전에 고정)
- 과제: 4분류(four), 분할: cv10 (m1/splits.csv 그대로), 네트워크 16개
- 묶음 크기 1, 2, 3, 5, 6, 10, 20, 60 → 가짜 전극 수 k = 60, 30, 20, 12, 10, 6, 3, 1
- 묶음 방식: 무작위 20번 (네트워크·k마다 다른 난수, seed 0에서 갈라 씀). 같은 묶음은 10회차 모두에 쓴다.
- 섞을 때 합 대신 평균: 릿지의 λ = 1이 신호 크기에 따라 다르게 작동하지 않게 하려고. 합과 평균은 크기만 다르다.
- 리드아웃: M2의 방법 C(프레임별 릿지, 원 ΔF/F, 79.2%)를 주로, 방법 A(뉴런별 10초 평균 + 로지스틱, 68.0%)를 함께.
- 판정: 라벨 섞기 1,000번(첫 번째 묶음, 방법 C만), 네트워크마다 상위 5%를 넘는지. 16개 중 4개 이상 넘으면 "구분 가능" (M2와 같은 규칙).
- 확인: k = 60은 원래 뉴런 그대로라 M2의 C 79.2%, A 68.0%가 다시 나와야 한다.

사용자 예측 (실행 전, 2026-12-09)
- k = 10: 정확도가 떨어질 것. 근거: 특징이 60개에서 10개로 줄어 구분하기 어려워짐.
  6개씩 평균이라 잡음은 1/√6(약 2.5배 감소)이지만, 뉴런끼리 비슷하게 움직였으므로 잡음 감소의 도움은 크지 않을 것.
- k = 1: 정확도가 크게 무너질 것. 근거: 숫자 하나로 4가지를 구분해야 함.

실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m4/pooling.py
출력: m4/results/pooling.csv (네트워크 × k × 묶음 × 방법별 정확도), pooling_perm.csv (판정)
"""
import os
import sys

for _v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "m2"))
sys.path.insert(0, str(HERE.parents[1] / "external" / "data_analysis_code"))
from readout import make_readout  # noqa: E402
from run_readout import fold_data  # noqa: E402
from tohoku import selected_networks  # noqa: E402

GROUP_SIZES = (1, 2, 3, 5, 6, 10, 20, 60)
N_PARTITIONS = 20
N_PERM = 1000
METHODS = ("C", "A")
SEED = 0


def pool(X, groups):
    """X: (n, 60, 200) → (n, k, 200). groups: (k, 묶음 크기) 뉴런 번호."""
    return np.stack([X[:, g].mean(axis=1) for g in groups], axis=1)


def run_network(net):
    data = fold_data("four", net, "cv10", N_PERM)          # 10회차, 섞기 순서도 M2와 같다
    n_neurons = data[0][0].shape[1]
    rows, perm_rows = [], []
    for size in GROUP_SIZES:
        k = n_neurons // size
        rng = np.random.default_rng([SEED, int(net[7:]), size])
        for p in range(N_PARTITIONS):
            groups = rng.permutation(n_neurons)[: k * size].reshape(k, size)
            for m in METHODS:
                correct = total = 0
                perm_correct = np.zeros(N_PERM, int)
                for Xtr, Xte, ytr, yte, perms in data:
                    ro = make_readout(pool(Xtr, groups), pool(Xte, groups), m)
                    correct += (ro.run(ytr, 4)[0] == yte).sum()
                    total += len(yte)
                    if p == 0 and m == "C":
                        perm_correct += np.array([(ro.run(perms[i], 4)[0] == yte).sum() for i in range(N_PERM)])
                rows.append(dict(network=net, size=size, k=k, partition=p, method=m, acc=correct / total))
                if p == 0 and m == "C":
                    thr = np.quantile(perm_correct / total, 0.95)
                    perm_rows.append(dict(network=net, size=size, k=k, acc=correct / total,
                                          perm_mean=perm_correct.mean() / total, thr95=thr,
                                          passed=bool(correct / total > thr)))
    print(f"{net} 끝", flush=True)
    return rows, perm_rows


def main():
    nets = selected_networks()
    with ProcessPoolExecutor() as ex:
        out = list(ex.map(run_network, nets))
    res = HERE / "results"
    res.mkdir(exist_ok=True)
    df = pd.DataFrame([r for o in out for r in o[0]])
    pf = pd.DataFrame([r for o in out for r in o[1]])
    df.to_csv(res / "pooling.csv", index=False)
    pf.to_csv(res / "pooling_perm.csv", index=False)
    # 네트워크마다 묶음 20번을 평균 낸 뒤, 16개 네트워크의 평균
    summ = (df.groupby(["method", "k", "network"]).acc.mean().groupby(["method", "k"])
            .agg(["mean", "std", "min", "max"]).round(3))
    print(summ.to_string())
    print(pf.groupby("k").passed.sum().rename("통과 네트워크 수 (C, 16개 중)").to_string())


if __name__ == "__main__":
    main()
