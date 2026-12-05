"""Build a critical 5-slide PDF for the final presentation (~8 min)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.image import imread

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
OUT = FIGURES / "final_presentation_5slides.pdf"

# Verified numbers from the current calibrated run (mf=1.5, TT=0.5, k_ros=0.2).
ROWS = [
    ("Ex03 lumped flowerpot", "0.44 / 0.41", "0.34 / 0.19", "0.53 / 0.54", "9"),
    ("3 cover HRUs (no bands)", "0.63 / 0.64", "0.57 / 0.58", "0.64 / 0.67", "12"),
    ("3 cover × 4 elev bands", "0.57 / 0.60", "0.58 / 0.59", "0.61 / 0.64", "13"),
]


def _page(fig, title: str) -> None:
    fig.text(0.06, 0.94, title, fontsize=18, fontweight="bold", va="top", color="#1a1a1a")
    fig.text(0.06, 0.035, "Hydrological Modelling — final  ·  Thur @ Jonschwil-Mühlau (2303)", fontsize=8, color="0.45")
    fig.text(0.94, 0.035, "8′ talk", fontsize=8, color="0.45", ha="right")


def slide_model(pdf: PdfPages) -> None:
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    _page(fig, "1 · What we model")

    fig.text(
        0.06,
        0.86,
        "Pathways unit (x12): interception -> snow (+ROS) -> soil -> overflow / interflow / GW",
        fontsize=11,
        color="0.25",
    )

    img = imread(FIGURES / "conceptual_model.png")
    ax = fig.add_axes([0.04, 0.10, 0.62, 0.72])
    ax.imshow(img)
    ax.axis("off")

    bullets = [
        "Storages: I, SWE, soil, GW  (fast store off)",
        "Space: 3 cover × 4 elev bands",
        "Calibrated: only mf, TT, k_ros",
        "Cover soil params fixed a priori",
        "Not in: sublimation, deep loss G,",
        "  infil. capacity, channel routing",
    ]
    y = 0.78
    for line in bullets:
        fig.text(0.68, y, "•  " + line, fontsize=11, va="top", color="#1a1a1a")
        y -= 0.07

    fig.text(
        0.68,
        0.28,
        "Critical: this is still a\nconceptual model — more\nboxes ≠ better peaks.",
        fontsize=10,
        color="#7a3b00",
        style="italic",
        va="top",
    )
    pdf.savefig(fig)
    plt.close(fig)


def slide_structure(pdf: PdfPages) -> None:
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    _page(fig, "2 · Structure test (honest)")

    fig.text(
        0.06,
        0.86,
        "Same forcing & snow/ROS pick where applicable. Cal / Val = 1983–2009 / 2010–2020.",
        fontsize=11,
        color="0.35",
    )

    ax = fig.add_axes([0.08, 0.28, 0.84, 0.50])
    ax.axis("off")
    col_labels = ["Model", "NSE cal/val", "Nash-Log", "KGE", "Feb’20 Qmax\n(obs 31)"]
    table = ax.table(
        cellText=ROWS,
        colLabels=col_labels,
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.0, 2.2)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("0.85")
        if r == 0:
            cell.set_facecolor("#f0f0f0")
            cell.set_text_props(fontweight="bold")
        elif r == 2:  # cover wins bulk skill
            cell.set_facecolor("#eef6ee")
        elif r == 3:
            cell.set_facecolor("#fff7e8")

    fig.text(0.06, 0.22, "Takeaways", fontsize=12, fontweight="bold")
    notes = [
        "Cover HRUs clearly beat the Ex03 flowerpot (process + spatial split).",
        "Elevation bands do NOT improve NSE/KGE here — cover-only is better on bulk skill.",
        "Bands only nudge the Feb 2020 peak (13 vs 12 mm/d); still far from 31 mm/d.",
        "So: bands are hydrologically motivated, but not the skill lever on this gauge/setup.",
    ]
    y = 0.17
    for line in notes:
        fig.text(0.06, y, "•  " + line, fontsize=11, va="top")
        y -= 0.035
    pdf.savefig(fig)
    plt.close(fig)


def slide_performance(pdf: PdfPages) -> None:
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    _page(fig, "3 · Performance — and where it breaks")

    fig.text(
        0.06,
        0.86,
        "Chosen model for hand-in: cover × bands (process story). Metrics below = that model.",
        fontsize=11,
        color="0.35",
    )

    # metric cards
    cards = [
        ("Val NSE", "0.60"),
        ("Val Nash-Log", "0.59"),
        ("Val KGE", "0.64"),
        ("Bias", "−0.12\n(too wet)"),
    ]
    for i, (lab, val) in enumerate(cards):
        x0 = 0.06 + i * 0.23
        ax = fig.add_axes([x0, 0.62, 0.20, 0.18])
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("0.85")
        ax.text(0.5, 0.62, val, ha="center", va="center", fontsize=16, fontweight="bold")
        ax.text(0.5, 0.18, lab, ha="center", va="center", fontsize=10, color="0.35")

    ax1 = fig.add_axes([0.06, 0.10, 0.42, 0.46])
    ax1.imshow(imread(FIGURES / "event_better_2010-07-09_2010-08-02.png"))
    ax1.axis("off")
    ax1.set_title("Better window (summer 2010)", fontsize=10, loc="left")

    ax2 = fig.add_axes([0.52, 0.10, 0.42, 0.46])
    ax2.imshow(imread(FIGURES / "event_bad_2020-01-28_2020-02-12.png"))
    ax2.axis("off")
    ax2.set_title("Bad window — ROS (MeteoSwiss), peak still missed", fontsize=10, loc="left")

    fig.text(
        0.06,
        0.575,
        "Val slightly > Cal: periods differ; not proof of generalisation. Peak events remain the weak point.",
        fontsize=10,
        color="#7a3b00",
        style="italic",
    )
    pdf.savefig(fig)
    plt.close(fig)


def slide_balance_sens(pdf: PdfPages) -> None:
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    _page(fig, "4 · Water balance & sensitivity")

    # WB
    fig.text(0.06, 0.84, "Water balance (val 2010–2020)", fontsize=13, fontweight="bold")
    fig.text(
        0.06,
        0.78,
        "ΣP = ΣQ + ΣET + ΔS   with  S = I + SWE + soil + fast + GW",
        fontsize=11,
        color="0.3",
        family="monospace",
    )

    ax = fig.add_axes([0.10, 0.42, 0.38, 0.28])
    parts = [0.802, 0.193, 0.005]
    labels = ["Q 80%", "ET 19%", "ΔS ~0.5%"]
    colors = ["#2b7ea1", "#6a9a6a", "#c5c5c5"]
    ax.pie(parts, labels=labels, colors=colors, startangle=90, wedgeprops=dict(width=0.45, edgecolor="white"))
    ax.set_title("Closure: residual ≈ 0  (OK)", fontsize=11)

    fig.text(0.06, 0.36, "P = 18933 mm · Q = 15176 · ET = 3658 · ΔS = 99 · residual = 0.000", fontsize=10, color="0.35")

    # Sensitivity
    fig.text(0.55, 0.84, "Sensitivity (cal grid)", fontsize=13, fontweight="bold")
    fig.text(0.55, 0.78, "One-at-a-time among calibrated params only", fontsize=10, color="0.4")

    axb = fig.add_axes([0.55, 0.38, 0.38, 0.35])
    names = ["TT", "mf", "k_ros"]
    deltas = [0.084, 0.038, 0.020]
    bars = axb.barh(names[::-1], deltas[::-1], color=["#2b7ea1", "#7aa6c2", "#b7c9d6"])
    axb.set_xlabel("Δ fitness on cal (½ NSE + ½ Nash-Log)")
    axb.set_xlim(0, 0.1)
    axb.spines["top"].set_visible(False)
    axb.spines["right"].set_visible(False)
    for bar, d in zip(bars, deltas[::-1]):
        axb.text(d + 0.002, bar.get_y() + bar.get_height() / 2, f"{d:.3f}", va="center", fontsize=10)

    fig.text(0.55, 0.28, "Best pick: mf=1.5, TT=0.5 °C, k_ros=0.2", fontsize=11, fontweight="bold")
    warnings = [
        "Scope limit: soil/cover params were NOT in the grid —",
        "  “TT most sensitive” only among {mf, TT, k_ros}.",
        "k_ros helps ROS windows overall; Feb 2020 stays SWE-limited.",
    ]
    y = 0.22
    for line in warnings:
        fig.text(0.55, y, line, fontsize=10, color="#7a3b00", va="top")
        y -= 0.04
    pdf.savefig(fig)
    plt.close(fig)


def slide_limits(pdf: PdfPages) -> None:
    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    _page(fig, "5 · Strengths, limits, what we’d do next")

    fig.text(0.06, 0.82, "Strengths", fontsize=14, fontweight="bold", color="#1f5a3a")
    strengths = [
        "Mass-conserving pathways (WB closes).",
        "Clear process split: snow/ROS, overflow, interflow, GW.",
        "Spatial structure matches the catchment story (cover + relief).",
        "Cover HRUs give a real skill jump vs Ex03 lumped.",
    ]
    y = 0.76
    for s in strengths:
        fig.text(0.06, y, "•  " + s, fontsize=12, va="top")
        y -= 0.055

    fig.text(0.06, 0.50, "Limitations (be explicit in Q&A)", fontsize=14, fontweight="bold", color="#7a3b00")
    limits = [
        "Peaks / ROS extremes still badly underestimated (SWE gone, fast path too weak).",
        "Bands add complexity without bulk-metric gain on this setup.",
        "Calibration incomplete: cover soil params fixed; equifinality likely.",
        "PET = CAMELS pet_sim; no sublimation / deep loss G.",
        "Bias ≈ −12%: systematically too wet.",
    ]
    y = 0.44
    for s in limits:
        fig.text(0.06, y, "•  " + s, fontsize=12, va="top")
        y -= 0.05

    fig.text(0.06, 0.14, "If we continued", fontsize=12, fontweight="bold")
    fig.text(
        0.06,
        0.09,
        "Keep cover HRUs; treat bands as optional. Recalibrate soil/overflow on peaks. Diagnose SWE per band before claiming ROS fixes.",
        fontsize=11,
        color="0.25",
    )
    pdf.savefig(fig)
    plt.close(fig)


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
            "pdf.fonttype": 42,
        }
    )
    with PdfPages(OUT) as pdf:
        slide_model(pdf)
        slide_structure(pdf)
        slide_performance(pdf)
        slide_balance_sens(pdf)
        slide_limits(pdf)
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    main()
