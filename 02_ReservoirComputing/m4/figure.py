"""M4 그림: 가짜 전극 수 k에 따른 4분류 정확도 (16개 네트워크, 묶음 20번 평균)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
plt.rcParams["font.family"] = "AppleGothic"
plt.rcParams["axes.unicode_minus"] = False
df = pd.read_csv(HERE / "results" / "pooling.csv")
net = df.groupby(["method", "k", "network"]).acc.mean().reset_index()
fig, ax = plt.subplots(figsize=(7, 4.5))
style = {"C": ("#2a6fdb", "C: 프레임별 (원래 79%)"), "A": ("#e07b39", "A: 10초 평균 (원래 68%)")}
for m, (col, lab) in style.items():
    d = net[net.method == m]
    for _, g in d.groupby("network"):
        g = g.sort_values("k")
        ax.plot(g.k, g.acc * 100, color=col, alpha=0.12, lw=1)
    mean = d.groupby("k").acc.mean() * 100
    ax.plot(mean.index, mean.values, "o-", color=col, lw=2.5, label=lab)
    for k, v in mean.items():
        if k in (1, 10, 60):
            ax.annotate(f"{v:.0f}%", (k, v), textcoords="offset points", xytext=(6, -12 if m == "A" else 6), color=col, fontsize=9)
ax.axhline(25, color="gray", ls="--", lw=1)
ax.text(40, 26.5, "우연 25%", color="gray", fontsize=9)
ax.set_xscale("log")
ks = [1, 3, 6, 10, 20, 30, 60]
ax.set_xticks(ks); ax.set_xticklabels([f"{k}\n({60 // k}개씩)" for k in ks], fontsize=8)
ax.set_xlabel("가짜 전극 수 k (전극 하나에 섞인 뉴런 수)")
ax.set_ylabel("4분류 정확도 (%)")
ax.set_ylim(15, 100)
ax.set_title("뉴런을 섞어 읽을수록 정확도는 꾸준히 떨어진다", fontsize=11)
ax.legend(frameon=False, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(HERE.parent / "figures" / "m4_pooling_accuracy.png", dpi=160)
fig.savefig(HERE.parent / "figures" / "m4_pooling_accuracy.pdf")
print("saved")
