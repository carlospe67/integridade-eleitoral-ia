"""Gera figura didática de nivelamento visual (300 DPI) mostrando como IF, LOF e One-Class SVM enxergam os mesmos dados."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM


def main() -> None:
    rng = np.random.default_rng(42)
    # Mesmo conjunto didático 2D para os 3 algoritmos:
    # 1 nuvem principal densa + 1 subgrupo mais espalhado + 5 pontos atípicos claros
    c1 = rng.normal(loc=[-1.2, -0.6], scale=0.45, size=(70, 2))
    c2 = rng.normal(loc=[1.6, 1.0], scale=0.55, size=(45, 2))
    outliers = np.array([
        [-2.7, 1.9],
        [0.1, 2.3],
        [3.1, -1.3],
        [-2.3, -2.1],
        [2.9, 2.4],
    ])
    X = np.vstack([c1, c2, outliers])

    xx, yy = np.meshgrid(np.linspace(-3.5, 3.8, 220), np.linspace(-2.8, 3.1, 220))
    grid = np.c_[xx.ravel(), yy.ravel()]

    if_model = IsolationForest(contamination=0.05, random_state=42, n_estimators=200).fit(X)
    lof_model = LocalOutlierFactor(n_neighbors=15, contamination=0.05, novelty=True).fit(X)
    svm_model = OneClassSVM(kernel="rbf", nu=0.06, gamma="scale").fit(X)

    models = [
        (
            "A) Isolation Forest (Árvores de Isolamento)",
            "Isola pontos afastados com poucos\ncortes aleatórios nos eixos",
            if_model,
            if_model.decision_function(grid).reshape(xx.shape),
            if_model.predict(X),
        ),
        (
            "B) Local Outlier Factor (Densidade Local)",
            "Compara a densidade de cada ponto com\na de seus k vizinhos nos atributos",
            lof_model,
            lof_model.decision_function(grid).reshape(xx.shape),
            lof_model.predict(X),
        ),
        (
            "C) One-Class SVM (Fronteira RBF)",
            "Ajusta uma fronteira não linear em\nvolta da região principal dos dados",
            svm_model,
            svm_model.decision_function(grid).reshape(xx.shape),
            svm_model.predict(X),
        ),
    ]

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 5.2), sharex=True, sharey=True)

    for ax, (title, subtitle, _, Z, preds) in zip(axes, models):
        ax.contourf(xx, yy, Z, levels=np.linspace(Z.min(), 0, 6), cmap=plt.cm.Reds_r, alpha=0.22)
        ax.contourf(xx, yy, Z, levels=[0, Z.max()], colors=["#d6eaf8"], alpha=0.35)
        ax.contour(xx, yy, Z, levels=[0], linewidths=2.2, colors="#1f4e79", linestyles="--")

        normal_mask = preds == 1
        out_mask = preds == -1
        ax.scatter(X[normal_mask, 0], X[normal_mask, 1], c="#2980b9", s=34, alpha=0.82, edgecolors="white", linewidth=0.5, label="Dentro do padrão")
        ax.scatter(X[out_mask, 0], X[out_mask, 1], c="#c0392b", s=85, marker="D", edgecolors="black", linewidth=0.9, label="Sinalizado como atípico")

        # Ilustra cortes retilíneos no Painel A para reforçar a intuição do Isolation Forest
        if "Isolation Forest" in title:
            for xcut in (-2.05, 2.55):
                ax.axvline(xcut, color="#7f8c8d", linestyle=":", linewidth=1.1, alpha=0.75)
            for ycut in (1.75, -1.65):
                ax.axhline(ycut, color="#7f8c8d", linestyle=":", linewidth=1.1, alpha=0.75)

        ax.set_title(title, fontsize=11.5, fontweight="bold", color="#143352", pad=30)
        ax.text(0.5, 1.015, subtitle, transform=ax.transAxes, ha="center", va="bottom", fontsize=9.2, color="#444444")
        ax.set_xlabel("Atributo Padronizado 1 (ex.: HHI)")
        ax.grid(True, linestyle=":", alpha=0.45)

    axes[0].set_ylabel("Atributo Padronizado 2 (ex.: Δ HHI)")
    handles, labels = axes[0].get_legend_handles_labels()
    from matplotlib.lines import Line2D
    handles.append(Line2D([0], [0], color="#1f4e79", lw=2.2, linestyle="--", label="Fronteira de decisão do detector"))
    labels.append("Fronteira de decisão do detector")
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=True, fontsize=10, bbox_to_anchor=(0.5, -0.04))

    fig.suptitle(
        "Exemplo Didático (Dados Ilustrativos 2D): Três Mecanismos Distintos Sobre os Mesmos Pontos",
        fontsize=13.5,
        fontweight="bold",
        color="#143352",
        y=1.05,
    )
    fig.tight_layout()

    out_path = Path(r"d:\TD_Mitre\projeto de IA\ai-course\projeto_eleitoral\outputs\final_3models\figures\fig_nivelamento_3modelos.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Figura didática salva em: {out_path}")


if __name__ == "__main__":
    main()
