"""Built-in resume template wrapper (formal series).

The renderer lives in :mod:`resume_template_kit` so the formal templates
share one tested, print-first implementation.
"""

import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from resume_template_kit import render_editorial


def render(resume_data: dict) -> str:
    return render_editorial(resume_data)
