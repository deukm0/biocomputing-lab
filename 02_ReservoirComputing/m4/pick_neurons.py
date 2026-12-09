"""M4 후속 (2026-12-09): 섞어서 손해인가, 숫자가 적어서 손해인가. [내 아이디어]

같은 k에서 두 가지를 비교한다.
- 섞기(pooling.py 결과 재사용): 뉴런 60개를 k묶음으로 평균 → 모든 뉴런이 조금씩 들어가지만 뭉개진다.
- 고르기(이 파일): 뉴런 k개만 무작위로 골라 그대로 쓰고 나머지는 버린다 → 뭉개지지 않지만 버린 뉴런의 정보는 없다.

해석 규칙 (실행 전에 고정)
- 고르기 ≥ 섞기: 섞는 것 자체가 정보를 지운다(뭉개짐이 손해).
- 섞기 > 고르기: 버리는 것보다 섞어서라도 다 담는 게 낫다(손해의 원인은 숫자가 적은 것).
- 같은 k, 같은 네트워크끼리 짝지어 비교한다(무작위 20번 평균). 16개 네트워크 중 몇 개에서 어느 쪽이 높은지 센다.

설정은 pooling.py와 같다: 4분류, cv10, 방법 C·A, 무작위 20번, seed 0에서 갈라 씀(묶음과 다른 난수열).
k = 1, 3, 6, 10, 12, 20, 30 (k = 60은 둘이 같다).

사용자 예측 (실행 전, 2026-12-09): k = 10에서 섞기가 더 높다. 근거: 평균으로 희석되더라도 뉴런마다 다른 정보가 있으므로,
나머지를 아예 버리는 것보다 평균 내서라도 들어가는 게 낫다. 손해의 원인은 특징 수가 적은 것이다.

실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m4/pick_neurons.py
출력: m4/results/select.csv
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

KS = (1, 3, 6, 10, 12, 20, 30)
N_DRAWS = 20
METHODS = ("C", "A")
SEED = 1                                                   # 묶음(seed 0)과 다른 난수열


def run_network(net):
    data = fold_data("four", net, "cv10", 1)
    rows = []
    for k in KS:
        rng = np.random.default_rng([SEED, int(net[7:]), k])
        for d in range(N_DRAWS):
            keep = rng.permutation(60)[:k]
            for m in METHODS:
                correct = total = 0
                for Xtr, Xte, ytr, yte, _ in data:
                    ro = make_readout(Xtr[:, keep], Xte[:, keep], m)
                    correct += (ro.run(ytr, 4)[0] == yte).sum()
                    total += len(yte)
                rows.append(dict(network=net, k=k, draw=d, method=m, acc=correct / total))
    return rows


def main():
    with ProcessPoolExecutor() as ex:
        out = list(ex.map(run_network, selected_networks()))
    sel = pd.DataFrame([r for o in out for r in o])
    sel.to_csv(HERE / "results" / "select.csv", index=False)
    pool = pd.read_csv(HERE / "results" / "pooling.csv")
    a = sel.groupby(["method", "k", "network"]).acc.mean().rename("select")
    b = pool[pool.k.isin(KS)].groupby(["method", "k", "network"]).acc.mean().rename("pool")
    j = pd.concat([a, b], axis=1)
    j["pool_wins"] = j["pool"] > j["select"]
    s = j.groupby(["method", "k"]).agg(select=("select", "mean"), pool=("pool", "mean"),
                                        pool_wins=("pool_wins", "sum")).round(3)
    s["diff_%p"] = ((s["pool"] - s["select"]) * 100).round(1)
    print(s.to_string())


if __name__ == "__main__":
    main()
