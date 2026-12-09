"""허브 대표 카드 데모용: 4분류 cv10에서 시험 발화마다 네트워크별 예측(A, C)을 저장한다.

반응 데이터는 저장하지 않는다 — 예측 라벨(0~3)만 (정확도·혼동 행렬과 같은 분석 결과).
입력: m1/splits.csv, Tohoku 반응(data_analysis_code/tohoku.py)
출력: m2/results/four_cv10_predictions.json
실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/demo_predictions.py
"""
import json
from pathlib import Path

import numpy as np

from run_readout import SPLITS, fold_data, label
from readout import make_readout
from tohoku import selected_networks

HERE = Path(__file__).resolve().parent
TASK, SCHEME, METHODS = "four", "cv10", ["A", "C"]

conds = list(SPLITS[SPLITS.task == TASK].condition.drop_duplicates())
nets = list(selected_networks())
df = SPLITS[(SPLITS.task == TASK) & (SPLITS.scheme == SCHEME)]
# fold_data와 같은 순서: 겹 번호 순, 겹 안에서는 분할표 행 순서
utts = []
for k in sorted(df.fold.unique()):
    te = df[(df.fold == k) & (df.role == "test")]
    utts += [(c, int(r)) for c, r in zip(te.condition, te.repeat)]
pred = {m: np.full((len(utts), len(nets)), -1, int) for m in METHODS}

for n, net in enumerate(nets):
    data = fold_data(TASK, net, SCHEME, n_perm=1)
    row = 0
    for Xtr, Xte, ytr, yte, _ in data:
        for m in METHODS:
            pte, _ = make_readout(Xtr, Xte, m).run(ytr, len(conds))
            pred[m][row:row + len(yte), n] = pte
        row += len(yte)
    print(net, {m: f"{(pred[m][:, n] == [label(TASK, c) for c, _ in utts]).mean():.3f}" for m in METHODS})

truth = np.array([label(TASK, c) for c, _ in utts])
for m in METHODS:
    print(m, "평균 정확도", round(float((pred[m] == truth[:, None]).mean()), 4))
out = {"conditions": conds, "networks": nets,
       "utterances": [{"condition": c, "repeat": r} for c, r in utts],
       "predictions": {m: pred[m].tolist() for m in METHODS}}
(HERE / "results" / "four_cv10_predictions.json").write_text(json.dumps(out, ensure_ascii=False))
print("저장: m2/results/four_cv10_predictions.json")
