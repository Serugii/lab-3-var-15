import os

# Без дисплея (CI) використовуємо неінтерактивний бекенд matplotlib.
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib  # noqa: E402

matplotlib.use("Agg", force=True)
