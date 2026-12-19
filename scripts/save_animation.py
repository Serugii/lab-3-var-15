"""Зберігає анімацію GUI у GIF (для звіту/презентації) без відкриття вікна.

Приклад: python scripts/save_animation.py --method rk4 --n 5 --out output/rk4_n5.gif
         python scripts/save_animation.py --preset 1 --method euler --n 5 --out output/stability_n5.gif
"""
import _bootstrap  # noqa: F401

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

from odelab.gui import ALL_KEY, N_CHOICES, SolverApp  # noqa: E402
from odelab.problem import PRESETS  # noqa: E402
from odelab.solvers import available_solvers  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--n", type=int, choices=N_CHOICES, default=5)
    parser.add_argument("--method", default="rk4", choices=[s.key for s in available_solvers()] + [ALL_KEY])
    parser.add_argument("--preset", type=int, default=0, choices=range(len(PRESETS)))
    parser.add_argument("--fps", type=float, default=3.0)
    parser.add_argument("--dpi", type=int, default=70)
    parser.add_argument("--out", default="output/animation.gif")
    args = parser.parse_args()

    app = SolverApp(preset=args.preset, n=args.n, mode=args.method)
    images = []
    for idx in range(len(app.frames)):
        app.idx = idx
        app.draw_frame(idx)
        app.fig.set_dpi(args.dpi)
        app.fig.canvas.draw()
        rgba = bytes(app.fig.canvas.buffer_rgba())
        w, h = app.fig.canvas.get_width_height()
        images.append(Image.frombuffer("RGBA", (w, h), rgba).convert("P", palette=Image.ADAPTIVE))
    plt.close(app.fig)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    durations = [int(1000 / args.fps)] * len(images)
    durations[-1] = 2000                                  # затримка на останньому кадрі
    images[0].save(out, save_all=True, append_images=images[1:], duration=durations, loop=0)
    print(f"Збережено {len(images)} кадрів → {out}")


if __name__ == "__main__":
    main()
