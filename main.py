#!/usr/bin/env python3
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.tui.app import GreekTutorApp


def main():
    app = GreekTutorApp()
    app.run()


if __name__ == "__main__":
    main()
