"""PREDICTION 판정 기준을 그대로 적용한다. 실행: ~/.venvs/biocomp/bin/python 02_ReservoirComputing/m2/judge.py four

- 주 기준: 네트워크 정확도 > 섞기 1,000회의 950번째 점수(상위 5%)인 네트워크가 16개 중 4개 이상 → 구분 가능
- 보조 기준: 16개 정확도 vs 각자의 섞기 평균, 짝 t검정(양측) p < 0.05
- 보류 ①: cv10과 paper73의 주 기준 판정이 다르면
- 보류 ②: Network1의 이미 본 겹(1번)을 빼고 다시 셌을 때 판정이 바뀌면 (cv10)
- 이상 네트워크: 14~15개가 넘고 1~2개만 못 넘으면 그 네트워크 표시
출력: m2/results/<task>_networks.csv, <task>_summary.csv, 그림은 ../figures/(Git 제외)
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import ttest_rel

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from readout import EXPLORE_METHODS, METHODS, SUPP_METHODS  # noqa: E402

NEED = 4
RANK = 950          # 1,000개 중 950번째


def per_network(d, drop_fold=None):
    obs, n_test, perm = d["obs"], d["n_test"], d["perm"]
    if drop_fold is not None:
        keep = np.arange(len(obs)) != drop_fold
        obs, n_test, perm = obs[keep], n_test[keep], perm[:, keep]
    acc = obs.sum() / n_test.sum()
    pacc = perm.sum(axis=1) / n_test.sum()
    thr = np.sort(pacc)[RANK - 1]
    return dict(acc=acc, perm_mean=pacc.mean(), thr95=thr, passed=acc > thr,
                p_perm=(1 + (pacc >= acc).sum()) / (1 + len(pacc)), n_test=int(n_test.sum()))


def main(task):
    # PREDICTION 방법(<task>.npz)과 결과 전에 추가한 보조 방법(_supp, _lframe)을 함께 읽는다
    z = {}
    for suf in ("", "_supp", "_lframe", "_explore", "_explore2"):
        f = HERE / "results" / f"{task}{suf}.npz"
        if f.exists():
            with np.load(f) as part:
                z.update({k: part[k] for k in part.files})
    keys = {tuple(k.split("|")[:3]) for k in z}
    nets = sorted({k[0] for k in keys}, key=lambda n: int(n[7:]))
    schemes = sorted({k[1] for k in keys})
    methods = [m for m in METHODS + SUPP_METHODS + EXPLORE_METHODS if any(k[2] == m for k in keys)]
    group = lambda m: "PREDICTION" if m in METHODS else "보조" if m in SUPP_METHODS else "탐색"  # noqa: E731
    get = lambda n, s, m: {f: z[f"{n}|{s}|{m}|{f}"] for f in ("obs", "n_test", "perm", "train_acc", "conf")}  # noqa: E731

    rows = []
    for s in schemes:
        for m in methods:
            for n in nets:
                d = get(n, s, m)
                r = per_network(d)
                r.update(network=n, scheme=s, method=m, train_acc=float(d["train_acc"]))
                if s == "cv10" and n == "Network1":
                    r["acc_drop_seen"] = per_network(d, drop_fold=0)["acc"]
                rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "results" / f"{task}_networks.csv", index=False)

    summ = []
    for (s, m), g in df.groupby(["scheme", "method"], sort=False):
        n_pass = int(g.passed.sum())
        t = ttest_rel(g.acc, g.perm_mean)
        row = dict(group=group(m), scheme=s, method=m, n_pass=n_pass, distinguishable=n_pass >= NEED,
                   acc_mean=g.acc.mean(), acc_sd=g.acc.std(ddof=1), perm_mean=g.perm_mean.mean(),
                   train_acc_mean=g.train_acc.mean(), t_p=t.pvalue, t_pass=t.pvalue < 0.05 and g.acc.mean() > g.perm_mean.mean())
        if s == "cv10":
            d1 = per_network(get("Network1", s, m), drop_fold=0)
            n_pass_drop = n_pass - int(g[g.network == "Network1"].passed.iloc[0]) + int(d1["passed"])
            row["n_pass_drop_seen"] = n_pass_drop
            row["hold_seen"] = (n_pass_drop >= NEED) != (n_pass >= NEED)
        row["odd_networks"] = ",".join(g[~g.passed].network) if n_pass in (14, 15) else ""
        summ.append(row)
    summ = pd.DataFrame(summ)
    for m in methods:   # 보류 ①
        j = summ[summ.method == m].distinguishable
        summ.loc[summ.method == m, "hold_split"] = j.nunique() > 1
    summ.to_csv(HERE / "results" / f"{task}_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(summ.round(3).to_string(index=False))

    # 그림 1: 네트워크별 정확도와 섞기 상위 5% 선
    K = get(nets[0], schemes[0], methods[0])["conf"].shape[0]
    fig, axes = plt.subplots(len(schemes), len(methods), figsize=(3.4 * len(methods), 3.6 * len(schemes)),
                             sharey=True, squeeze=False)
    x = np.arange(1, len(nets) + 1)
    for i, s in enumerate(schemes):
        for j, m in enumerate(methods):
            ax, g = axes[i, j], df[(df.scheme == s) & (df.method == m)]
            ax.hlines(g.thr95, x - 0.35, x + 0.35, color="0.6", lw=2, label="섞기 상위 5%")
            ax.scatter(x, g.acc, c=np.where(g.passed, "tab:blue", "tab:red"), zorder=3, label="정확도")
            ax.axhline(1 / K, color="k", ls=":", lw=1)
            ax.set_title(f"[{group(m)}] {m} · {s} · 통과 {int(g.passed.sum())}/16", fontsize=9)
            ax.set_xticks(x)
            ax.set_xlabel("Network")
            ax.set_ylim(0, 1.02)
        axes[i, 0].set_ylabel("시험 정확도")
    axes[0, 0].legend(loc="upper left", fontsize=8)
    plt.rcParams["font.family"] = "AppleGothic"
    fig.tight_layout()
    figdir = HERE.parent / "figures"
    figdir.mkdir(exist_ok=True)
    fig.savefig(figdir / f"m2_{task}_accuracy.png", dpi=120)

    # 그림 2: 혼동 행렬 (cv10, 없으면 화자 전환의 transfer, 16개 네트워크 합)
    cs = "cv10" if "cv10" in schemes else schemes[0]
    fig, axes = plt.subplots(1, len(methods), figsize=(3.4 * len(methods), 3.8))
    for ax, m in zip(axes, methods):
        conf = sum(get(n, cs, m)["conf"] for n in nets)
        ax.imshow(conf, cmap="Blues")
        for a in range(K):
            for b in range(K):
                ax.text(b, a, conf[a, b], ha="center", va="center")
        ax.set_title(f"[{group(m)}] {m} · {cs} (16개 합)", fontsize=9)
        ax.set_xlabel("예측")
        ax.set_ylabel("정답")
    fig.tight_layout()
    fig.savefig(figdir / f"m2_{task}_confusion.png", dpi=120)
    print(f"그림: figures/m2_{task}_accuracy.png, m2_{task}_confusion.png")


if __name__ == "__main__":
    plt.rcParams["font.family"] = "AppleGothic"
    plt.rcParams["axes.unicode_minus"] = False
    main(sys.argv[1])
