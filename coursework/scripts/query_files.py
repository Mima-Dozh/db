"""Доступ к общему загрузчику SQL при запуске python scripts/<script>.py."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.common.queries import load_sql as load_sql  # noqa: E402
