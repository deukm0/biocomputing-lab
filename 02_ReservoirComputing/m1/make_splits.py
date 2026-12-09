"""M1 분할표 생성. 결과(정확도)를 보기 전에 학습/시험 파일을 고정한다. PREDICTION 방법 표 그대로.

실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m1/make_splits.py
출력: m1/splits.csv  (네트워크와 무관, 16개 모두 같은 표를 쓴다)
      m1/networks.csv (선택된 네트워크, Spon 유무, 이미 본 겹)

splits.csv 한 행 = (과제, 분할 방식, 겹, 조건, 반복 번호) → 역할(train/test)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "external" / "data_analysis_code"))
from tohoku import N_REPEATS, load_spon, selected_networks  # noqa: E402

OUT = Path(__file__).resolve().parent
REPEATS = range(1, N_REPEATS + 1)

# 과제별로 쓰는 조건
WITHIN_TASKS = {
    "four": ("f1_zero", "f1_one", "m1_zero", "m1_one"),
    "same_f": ("f1_zero", "f1_one"),
    "same_m": ("m1_zero", "m1_one"),
}
TRANSFER_TASKS = {  # 학습 화자 전부 → 상대 화자 전부
    "transfer_f2m": (("f1_zero", "f1_one"), ("m1_zero", "m1_one")),
    "transfer_m2f": (("m1_zero", "m1_one"), ("f1_zero", "f1_one")),
}


def rows():
    for task, conds in WITHIN_TASKS.items():
        # 주 분석: 10겹. k번째 겹의 시험 = 각 조건의 k번 파일
        for k in REPEATS:
            for c in conds:
                for r in REPEATS:
                    yield task, "cv10", k, c, r, "test" if r == k else "train"
        # 보조 분석: 논문식 7:3. 1~7 학습, 8~10 시험
        for c in conds:
            for r in REPEATS:
                yield task, "paper73", 0, c, r, "train" if r <= 7 else "test"
    for task, (train_conds, test_conds) in TRANSFER_TASKS.items():
        for c in train_conds:
            for r in REPEATS:
                yield task, "transfer", 0, c, r, "train"
        for c in test_conds:
            for r in REPEATS:
                yield task, "transfer", 0, c, r, "test"


def main():
    splits = pd.DataFrame(rows(), columns=["task", "scheme", "fold", "condition", "repeat", "role"])
    splits.to_csv(OUT / "splits.csv", index=False)

    nets = selected_networks()
    pd.DataFrame({
        "network": nets,
        "has_spon": [load_spon(n) is not None for n in nets],
        # Network1의 각 조건 1번 파일은 2026-12-01 그림으로 이미 봤다 → cv10의 1번 겹
        "seen_fold": [1 if n == "Network1" else "" for n in nets],
    }).to_csv(OUT / "networks.csv", index=False)

    # 요약 출력 (정확도 아님, 개수만)
    print(splits.groupby(["task", "scheme", "role"]).size().unstack("role").to_string())
    print(f"\n네트워크 {len(nets)}개: {nets[0]} … {nets[-1]}")


if __name__ == "__main__":
    main()
