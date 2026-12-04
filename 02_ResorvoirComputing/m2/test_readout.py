"""리드아웃 점검(가짜 데이터). 실행: ~/.venvs/biocomp/bin/python 02_ResorvoirComputing/m2/test_readout.py
정보가 있으면 높게, 없으면 우연(25%) 근처가 나와야 한다."""
import numpy as np
from readout import METHODS, SUPP_METHODS, make_readout

rng = np.random.default_rng(0)


def fake(n_per, signal):
    y = np.repeat(np.arange(4), n_per)
    X = rng.normal(0, 0.03, (len(y), 60, 200))
    pattern = rng.normal(0, 1, (4, 60))
    X[:, :, :50] += signal * pattern[y][:, :, None]          # 0–2.5초에만 조건별 반응
    return X, y


for signal, lo, hi in [(0.02, 0.9, 1.01), (0.0, 0.0, 0.45)]:
    X, y = fake(19, signal)        # 앞 9개씩 학습(36), 뒤 10개씩 시험(40)
    tr = np.tile(np.arange(19) < 9, 4)
    for m in METHODS + SUPP_METHODS:
        pte, _ = make_readout(X[tr], X[~tr], m).run(y[tr], 4)
        acc = (pte == y[~tr]).mean()
        assert lo <= acc <= hi, (signal, m, acc)
        print(f"신호 {signal}: {m:5s} 정확도 {acc:.2f}")
print("ok")
