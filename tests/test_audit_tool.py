"""Run the maintenance tool's own self-tests in the suite, so CI covers them."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'tools'))

from audit_report_definitions import InventoryTests  # noqa: E402,F401  collected by pytest and unittest
