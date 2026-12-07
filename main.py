#!/usr/bin/env python3
"""
Crystal Structure & Miller Indices Visualizer
---------------------------------------------
Entry point. Sets TkAgg backend and launches the GUI.
"""

import os
import sys


def main():
    if not os.environ.get('DISPLAY') and sys.platform.startswith('linux'):
        print("Warning: DISPLAY not set. The GUI may not open.")
        print("If you are on SSH, try: ssh -X user@host")

    try:
        import matplotlib
        matplotlib.use('TkAgg', force=True)
        from crystal_viewer import CrystalViewer

        app = CrystalViewer()
        app.run()
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure all .py modules are present and the venv is active.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
