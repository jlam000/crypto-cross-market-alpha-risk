"""Full reproducible pipeline for Paper #11: Cross-Market Crypto Factor Allocation."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    for script in [
        ROOT / "scripts" / "02_build_panel_and_backtest.py",
        ROOT / "scripts" / "02b_statistical_inference.py",
        ROOT / "scripts" / "02c_integrate_p14_p15.py",
        ROOT / "scripts" / "03_make_figures.py",
    ]:
        subprocess.run([sys.executable, str(script)], check=True)


if __name__ == "__main__":
    main()
