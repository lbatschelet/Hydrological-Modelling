# Render Ex4 conceptual model (Graphviz → PDF + PNG).

from __future__ import annotations

import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
DOT = Path("/opt/homebrew/bin/dot")
PDFTOPPM = Path("/opt/homebrew/bin/pdftoppm")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    src = HERE / "conceptual_model.dot"
    pdf = FIGURES / "conceptual_model.pdf"
    png_stem = FIGURES / "conceptual_model"
    subprocess.run([str(DOT), "-Tpdf", str(src), "-o", str(pdf)], check=True)
    subprocess.run(
        [str(PDFTOPPM), "-png", "-r", "160", "-singlefile", str(pdf), str(png_stem)],
        check=True,
    )
    print(f"Saved: {pdf}")
    print(f"Saved: {png_stem}.png")


if __name__ == "__main__":
    main()
