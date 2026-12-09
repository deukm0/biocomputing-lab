"""탐색 분석(결과 후, [내 아이디어]): 네 소리 조건의 반응이 서로 얼마나 다른가를 상관으로 본다.

실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/similarity.py
- 녹화 하나 = 뉴런 60개의 구간 평균 → 60차원 점
- 네트워크마다 뉴런별로 40개 녹화에 걸쳐 표준화(평균 0, 표준편차 1). 안 하면 "늘 밝은 뉴런"이 모든 녹화를 비슷하게 만든다.
- 녹화 두 개의 피어슨 상관 → 조건 쌍(a, b)별 평균(같은 녹화끼리는 뺌) → 16개 네트워크 평균
출력: 화면 표, ../figures/m2_similarity.png (Git 제외)
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "external" / "data_analysis_code"))
from tohoku import CONDITIONS, load_network, selected_networks  # noqa: E402

WINDOWS = {"0–2.5초": slice(0, 50), "2.5–10초": slice(50, 200)}
NAMES = ["여-zero", "여-one", "남-zero", "남-one"]


def cond_corr(X, sl):
    F = X[:, :, :, sl].mean(axis=3).reshape(40, 60)          # (조건×반복, 뉴런)
    F = (F - F.mean(0)) / F.std(0)
    R = np.corrcoef(F)
    lab = np.repeat(np.arange(4), 10)
    M = np.zeros((4, 4))
    for a in range(4):
        for b in range(4):
            blk = R[np.ix_(lab == a, lab == b)]
            M[a, b] = blk[~np.eye(10, dtype=bool)].mean() if a == b else blk.mean()
    return M


def main():
    plt.rcParams["font.family"] = "AppleGothic"
    plt.rcParams["axes.unicode_minus"] = False
    nets = selected_networks()
    fig, axes = plt.subplots(1, len(WINDOWS), figsize=(11, 4.6))
    for ax, (name, sl) in zip(axes, WINDOWS.items()):
        Ms = np.stack([cond_corr(load_network(n), sl) for n in nets])
        M = Ms.mean(0)
        same = np.diag(M).mean()
        spk = np.mean([M[0, 1], M[2, 3]])                      # 같은 화자, 다른 숫자
        dig = np.mean([M[0, 2], M[1, 3]])                      # 다른 화자, 같은 숫자
        both = np.mean([M[0, 3], M[1, 2]])                     # 둘 다 다름
        win = (np.diagonal(Ms, axis1=1, axis2=2).mean(1) > Ms[:, ~np.eye(4, dtype=bool)].mean(1)).sum()
        print(f"[{name}] 같은 조건 {same:.2f} | 같은 화자·다른 숫자 {spk:.2f} | 다른 화자·같은 숫자 {dig:.2f} | "
              f"둘 다 다름 {both:.2f} | 같은 조건이 더 비슷한 네트워크 {win}/16")
        im = ax.imshow(M, cmap="RdBu_r", vmin=-0.6, vmax=0.6)
        for a in range(4):
            for b in range(4):
                ax.text(b, a, f"{M[a, b]:.2f}", ha="center", va="center")
        ax.set_xticks(range(4), NAMES)
        ax.set_yticks(range(4), NAMES)
        ax.set_title(f"{name} 평균 반응의 상관 (16개 네트워크 평균)")
    fig.colorbar(im, ax=axes, shrink=0.8)
    out = HERE.parent / "figures" / "m2_similarity.png"
    fig.savefig(out, dpi=120, bbox_inches="tight")
    print("그림:", out.relative_to(HERE.parent))


if __name__ == "__main__":
    main()
