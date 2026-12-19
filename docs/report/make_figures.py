#!/usr/bin/env python3
"""Figures du rapport TITAN DRIVE X1.

Les courbes sont lues dans les artefacts produits par les essais
(simulation/results, validation/, simulation/twin, simulation/ai) ; aucune
valeur n'est saisie à la main.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import rcParams
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#1b1b1b"
GRAY = "#6d6d6d"
ACCENT = "#2f4f6f"
LIGHT = "#a7b0ba"

rcParams.update({
    "font.family": "serif",
    "font.serif": ["P052", "Palatino", "DejaVu Serif"],
    "mathtext.fontset": "custom",
    "mathtext.rm": "P052",
    "mathtext.it": "P052:italic",
    "mathtext.bf": "P052:bold",
    "mathtext.fallback": "cm",
    "font.size": 9,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "axes.linewidth": 0.7,
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.size": 3.0,
    "ytick.major.size": 3.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
    "legend.fontsize": 8,
    "legend.handlelength": 2.2,
    "figure.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
})

W = 5.95  # largeur utile du texte (15,2 cm)


def save(fig, name):
    path = OUT / name
    fig.savefig(path)
    plt.close(fig)
    print("written", path)


def traj(sid):
    return pd.read_csv(ROOT / "simulation/results/csv" / f"{sid}.csv")


# ---------------------------------------------------------------- architecture
def figure_architecture():
    fig = plt.figure(figsize=(W, 2.95))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    def box(x, y, w, h, text, fs=7.4):
        ax.add_patch(Rectangle((x, y), w, h, fill=True, facecolor="white",
                               edgecolor=INK, linewidth=0.7, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, color=INK, zorder=3, linespacing=1.25)

    def arrow(x1, y1, x2, y2, color=INK, lw=0.7):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=7, linewidth=lw,
                                     color=color, shrinkA=0, shrinkB=0,
                                     zorder=1))

    def line(pts, color=INK, lw=0.7):
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=color, linewidth=lw, zorder=1,
                solid_capstyle="butt")

    # chaîne de puissance
    box(1, 45, 11, 9, "24 V DC", 7.6)
    box(16, 45, 16, 9, "Filtrage\nfusible, TVS, DC-link", 7.0)
    box(36, 45, 18, 9, "Pont en H\n4 MOSFET", 7.2)
    box(58, 45, 17, 9, "Moteur DC\n$R$, $L$, $K_e$, $J$", 7.2)
    box(79, 45, 11, 9, "Charge", 7.6)
    arrow(12, 49.5, 16, 49.5)
    arrow(32, 49.5, 36, 49.5)
    arrow(54, 49.5, 58, 49.5)
    arrow(75, 49.5, 79, 49.5)

    # capteurs
    box(16, 30, 16, 8, "Diviseur de bus", 7.0)
    box(36, 30, 18, 8, "Shunt 10 m$\\Omega$ + INA240A1", 7.0)
    box(58, 30, 17, 8, "Codeur\n1000 ppr", 7.0)
    arrow(24, 45, 24, 38, color=GRAY)
    arrow(48, 45, 48, 38, color=GRAY)
    arrow(66.5, 45, 66.5, 38, color=GRAY)

    # calculateur
    ax.add_patch(Rectangle((10, 4), 80, 18, fill=True, facecolor="white",
                           edgecolor=INK, linewidth=0.7, zorder=2))
    ax.text(11.5, 19.4, "STM32G474RE", fontsize=7.8, color=INK, zorder=3,
            style="italic")
    box(12, 7, 16, 9.5, "Boucle courant\n20 kHz", 7.0)
    box(31, 7, 16, 9.5, "Boucle vitesse\n1 kHz", 7.0)
    box(50, 7, 16, 9.5, "Gestion\ndes défauts", 7.0)
    box(69, 7, 16, 9.5, "Télémétrie\nCAN", 7.0)

    # capteurs -> calculateur
    arrow(24, 30, 24, 22)
    arrow(45, 30, 45, 22)
    arrow(66.5, 30, 66.5, 22)

    # commande de l'étage de puissance
    line([(34, 16.5), (34, 41.5), (40, 41.5)])
    arrow(40, 41.5, 40, 45)
    ax.text(39.4, 42.0, "PWM 20 kHz", fontsize=6.9, color=INK, ha="right",
            va="bottom")

    # bus de terrain
    arrow(90, 11.75, 93.5, 11.75)
    ax.text(94, 11.75, "bus CAN\n500 kbit/s", fontsize=7.0, color=INK,
            va="center", linespacing=1.3)

    save(fig, "fig_architecture.pdf")


# ------------------------------------------------------------------ puissance
def figure_power_stage():
    fig = plt.figure(figsize=(W, 2.5))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    def wire(pts, lw=0.8):
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=INK, linewidth=lw, solid_capstyle="butt",
                zorder=1)

    def box(x, y, w, h, text, fs=7.0):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor=INK,
                               linewidth=0.7, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, zorder=3)

    # rails
    wire([(8, 52), (92, 52)], lw=0.9)
    wire([(8, 6), (92, 6)], lw=0.9)
    ax.text(6, 52, "+24 V", fontsize=7.2, ha="right", va="center")
    ax.text(6, 6, "0 V", fontsize=7.2, ha="right", va="center")

    # condensateur de liaison
    wire([(14, 52), (14, 45)])
    wire([(10.6, 45), (17.4, 45)], lw=1.5)
    wire([(10.6, 43), (17.4, 43)], lw=1.5)
    wire([(14, 43), (14, 6)])
    ax.text(18.2, 44, "470 $\\mu$F", fontsize=6.8, va="center")

    # bras du pont
    for x, y, name in ((44, 43, "Q1"), (44, 19, "Q3"), (72, 43, "Q2"),
                       (72, 19, "Q4")):
        box(x - 5, y - 4, 10, 8, name, 7.2)
        wire([(x, y + 4), (x, 52)])
        wire([(x, y - 4), (x, 6)])
    wire([(44, 23), (44, 39)])
    wire([(72, 23), (72, 39)])

    # moteur
    ax.add_patch(plt.Circle((58, 31), 5.4, facecolor="white", edgecolor=INK,
                            linewidth=0.8, zorder=2))
    ax.text(58, 31, "M", fontsize=9.5, ha="center", va="center", zorder=3)
    wire([(44, 31), (52.6, 31)])
    wire([(63.4, 31), (72, 31)])

    # shunt de mesure
    box(50, 4.4, 16, 3.2, "Rsh 10 m$\\Omega$", 6.8)

    # commandes de grille
    for x, y, label, side in ((44, 43, "GH1", -1), (44, 19, "GL1", -1),
                              (72, 43, "GH2", -1), (72, 19, "GL2", -1)):
        x0 = x - 5
        wire([(x0, y), (x0 - 5, y)], lw=0.7)
        ax.text(x0 - 5.6, y, label, fontsize=6.6, ha="right", va="center")

    save(fig, "fig_power_stage.pdf")


# ------------------------------------------------------------------- réponses
def figure_step():
    a, b = traj("SIM01"), traj("SIM02")
    fig, axes = plt.subplots(2, 1, figsize=(W, 3.35), sharex=True,
                             gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.12})
    ax1, ax2 = axes

    for df, lab, col, ls in ((a, "SIM01, à vide", INK, "-"),
                             (b, "SIM02, charge nominale", ACCENT, "-")):
        m = df["time_s"] <= 1.2
        ax1.plot(df.loc[m, "time_s"], df.loc[m, "speed_rpm"], color=col,
                 linewidth=0.9, linestyle=ls, label=lab)
        ax2.plot(df.loc[m, "time_s"], df.loc[m, "current_A"], color=col,
                 linewidth=0.9, linestyle=ls, label=lab)

    ax1.plot(a.loc[a["time_s"] <= 1.2, "time_s"],
             a.loc[a["time_s"] <= 1.2, "speed_ref_rpm"], color=LIGHT,
             linewidth=0.8, linestyle=(0, (4, 2)), label="consigne")
    ax1.set_ylabel("vitesse (tr/min)")
    ax1.set_ylim(0, 3150)
    ax1.legend(loc="lower right", ncol=3, handletextpad=0.5, columnspacing=1.2)

    ax2.axhline(5.0, color=GRAY, linewidth=0.6, linestyle=(0, (1, 2)))
    ax2.text(0.99, 5.06, "limite de référence 5 A", fontsize=7, color=GRAY,
             ha="right", va="bottom")
    ax2.set_ylabel("courant (A)")
    ax2.set_xlabel("temps (s)")
    ax2.set_ylim(-0.4, 5.9)
    ax2.set_xlim(0, 1.2)

    save(fig, "fig_step.pdf")


def figure_fault():
    df = traj("SIM20")
    met = json.loads((ROOT / "simulation/results/csv/SIM20_metrics.json").read_text())
    t_fault = float(met["fault_detection_time_s"])
    m = df["time_s"] <= 1.3

    fig, axes = plt.subplots(2, 1, figsize=(W, 3.3), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12})
    ax1, ax2 = axes

    ax1.plot(df.loc[m, "time_s"], df.loc[m, "speed_rpm"], color=INK, linewidth=0.9)
    ax1.set_ylabel("vitesse (tr/min)")
    ax1.set_ylim(-60, 3300)

    ax2.plot(df.loc[m, "time_s"], df.loc[m, "current_A"], color=INK, linewidth=0.9)
    ax2.axhline(6.0, color=GRAY, linewidth=0.6, linestyle=(0, (1, 2)))
    ax2.text(0.012, 6.1, "seuil de surintensité 6 A", fontsize=7, color=GRAY)
    ax2.set_ylabel("courant (A)")
    ax2.set_xlabel("temps (s)")
    ax2.set_xlim(0, 1.3)
    ax2.set_ylim(-0.3, 6.9)

    for ax in axes:
        ax.axvline(t_fault, color=ACCENT, linewidth=0.7, linestyle=(0, (4, 2)))
    axes[0].annotate("verrouillage OVERCURRENT\n%.1f ms" % (t_fault * 1e3),
                     xy=(t_fault, 1500), xytext=(t_fault + 0.12, 1900),
                     fontsize=7.2, color=ACCENT,
                     arrowprops=dict(arrowstyle="-", color=ACCENT, linewidth=0.6))
    axes[0].axvspan(0.8, 1.3, color="#f0f0f0", zorder=0)
    axes[0].text(0.81, 150, "rotor bloqué", fontsize=7, color=GRAY)

    save(fig, "fig_fault.pdf")


# ------------------------------------------------------------------------ SIL
def figure_sil():
    df = pd.read_csv(ROOT / "validation/SIL_comparison.csv")
    summ = json.loads((ROOT / "validation/SIL_summary.json").read_text())
    err = df["c_speed_rpm"] - df["python_speed_rpm"]

    fig, axes = plt.subplots(1, 2, figsize=(W, 2.35),
                             gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.32})
    ax1, ax2 = axes

    ax1.plot(df["time_s"], df["python_speed_rpm"], color=LIGHT, linewidth=2.4,
             label="référence Python")
    ax1.plot(df["time_s"], df["c_speed_rpm"], color=INK, linewidth=0.8,
             linestyle=(0, (4, 2)), label="contrôleur C compilé")
    ax1.set_xlabel("temps (s)")
    ax1.set_ylabel("vitesse (tr/min)")
    ax1.set_xlim(0, 0.4)
    ax1.legend(loc="lower right")

    ax2.plot(df["time_s"], err * 1e3, color=INK, linewidth=0.8)
    ax2.axhline(0.0, color=GRAY, linewidth=0.5)
    ax2.set_xlabel("temps (s)")
    ax2.set_ylabel(r"écart de vitesse ($10^{-3}$ tr/min)")
    ax2.set_ylim(-6.5, 6.5)
    peak = ("%.1f" % (summ["max_abs_speed_error_rpm"] * 1e3)).replace(".", ",")
    ax2.text(0.03, 0.9, r"écart maximal $%s\times10^{-3}$ tr/min" % peak,
             transform=ax2.transAxes, fontsize=7.2, color=GRAY, va="top")

    save(fig, "fig_sil.pdf")


# ---------------------------------------------------------------------- jumeau
def figure_twin():
    df = pd.read_csv(ROOT / "simulation/twin/digital_twin_comparison.csv")
    summ = json.loads((ROOT / "simulation/twin/digital_twin_summary.json").read_text())
    m = (df["time_s"] >= 0.1) & (df["time_s"] <= 0.8)

    fig, axes = plt.subplots(2, 1, figsize=(W, 3.2), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1], "hspace": 0.12})
    ax1, ax2 = axes

    ax1.plot(df.loc[m, "time_s"], df.loc[m, "true_speed_rpm"], color=INK,
             linewidth=1.6, label="vitesse réelle (modèle)")
    ax1.plot(df.loc[m, "time_s"], df.loc[m, "kalman_speed_rpm"], color=ACCENT,
             linewidth=0.8, linestyle=(0, (4, 2)), label="estimation de Kalman")
    ax1.plot(df.loc[m, "time_s"], df.loc[m, "perturbed_speed_rpm"], color=GRAY,
             linewidth=0.9, linestyle=(0, (1, 2)),
             label="modèle perturbé ($R$ +10 %, $J$ −10 %)")
    ax1.set_ylabel("vitesse (tr/min)")
    ax1.legend(loc="lower right")

    ax2.plot(df.loc[m, "time_s"], df.loc[m, "kalman_speed_rpm"] - df.loc[m, "true_speed_rpm"],
             color=ACCENT, linewidth=0.8, linestyle=(0, (4, 2)))
    ax2.plot(df.loc[m, "time_s"], df.loc[m, "kalman_speed_rpm"] - df.loc[m, "true_speed_rpm"],
             color=ACCENT, linewidth=0.8, linestyle=(0, (4, 2)))
    ax2.axhline(0.0, color=INK, linewidth=0.5)
    ax2.set_xlabel("temps (s)")
    ax2.set_ylabel("erreur d'estimation (tr/min)")
    ax2.set_ylim(-6.0, 6.0)
    ax2.text(0.015, 0.9, "erreur RMS : %.2f tr/min" %
             summ["kalman_speed_rms_error_rpm"], transform=ax2.transAxes,
             fontsize=7.2, color=GRAY, va="top")

    save(fig, "fig_twin.pdf")


# ---------------------------------------------------------------- diagnostic
def figure_confusion():
    pred = pd.read_csv(ROOT / "simulation/ai/test_predictions.csv")
    labels = ["NORMAL", "OVERLOAD", "OVERTEMPERATURE", "OVERVOLTAGE",
              "UNDERVOLTAGE", "CURRENT_SENSOR_FAULT", "ROTOR_BLOCKED",
              "PARAMETER_DEGRADATION"]
    short = ["normal", "surcharge", "surchauffe", "sur tension", "sous tension",
             "capteur I", "rotor bloqué", "dérive param."]
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for _, row in pred.iterrows():
        if row["label"] in labels and row["predicted"] in labels:
            cm[labels.index(row["label"]), labels.index(row["predicted"])] += 1

    fig, ax = plt.subplots(figsize=(4.55, 3.7))
    norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    ax.imshow(norm, cmap="Greys", vmin=0, vmax=1)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j] == 0:
                continue
            ax.text(j, i, "%d" % cm[i, j], ha="center", va="center", fontsize=7.2,
                    color="white" if norm[i, j] > 0.55 else INK)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(short, rotation=45, ha="right", fontsize=7.2)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(short, fontsize=7.2)
    ax.set_xlabel("classe estimée")
    ax.set_ylabel("classe réelle")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(labels), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(labels), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.0)
    ax.tick_params(which="minor", length=0)

    save(fig, "fig_confusion.pdf")


# ------------------------------------------------------------ dispersion
def figure_monte_carlo():
    mc = pd.read_csv(ROOT / "simulation/results/monte_carlo.csv")
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.hist(mc["steady_state_error_pct"], bins=18, color=LIGHT, edgecolor=INK,
            linewidth=0.5)
    mean = mc["steady_state_error_pct"].mean()
    ax.axvline(mean, color=INK, linewidth=0.8, linestyle=(0, (4, 2)))
    ax.text(mean + 0.015, ax.get_ylim()[1] * 0.9,
            "moyenne %.2f %%" % mean, fontsize=7.2, color=INK)
    ax.set_xlabel("erreur statique de vitesse (%)")
    ax.set_ylabel("réalisations")
    save(fig, "fig_monte_carlo.pdf")


def figure_sensitivity():
    s = pd.read_csv(ROOT / "simulation/results/parametric_sensitivity.csv")
    piv = s.pivot_table(index="J_scale", columns="R_scale",
                        values="settling_time_2pct_s")
    fig, ax = plt.subplots(figsize=(4.3, 2.9))
    data = piv.values * 1e3
    im = ax.imshow(data, cmap="Greys", aspect="auto", origin="lower")
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            if np.isnan(v):
                continue
            ax.text(j, i, "%.0f" % v, ha="center", va="center", fontsize=7.4,
                    color="white" if v > np.nanmax(data) * 0.62 else INK)
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels(["%.2f" % c for c in piv.columns], fontsize=7.6)
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(["%.2f" % i for i in piv.index], fontsize=7.6)
    ax.set_xlabel("facteur sur $R$")
    ax.set_ylabel("facteur sur $J$")
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label("temps de stabilisation (ms)", fontsize=8)
    cb.ax.tick_params(labelsize=7.4, length=2)
    cb.outline.set_visible(False)
    save(fig, "fig_sensitivity.pdf")


if __name__ == "__main__":
    figure_architecture()
    figure_power_stage()
    figure_step()
    figure_fault()
    figure_sil()
    figure_twin()
    figure_confusion()
    figure_monte_carlo()
    figure_sensitivity()
