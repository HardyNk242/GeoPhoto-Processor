#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bootstrap.py - First-run setup for GeoPhoto Processor.

Checks the requirements, installs whatever is missing (Pillow) FOR the user,
then launches the application. It is only run when a requirement is missing;
once everything is in place, the launcher opens the app directly.

Run automatically by Launch_GeoPhotoProcessor.bat.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE / "GeoPhotoProcessor.pyw"


def available(module: str) -> bool:
    try:
        importlib.import_module(module)
        return True
    except Exception:
        return False


def ensure_pip() -> bool:
    if available("pip"):
        return True
    try:
        subprocess.check_call([sys.executable, "-m", "ensurepip", "--default-pip"])
        return True
    except Exception:
        return False


def run_pip(*packages: str) -> bool:
    cmd = [sys.executable, "-m", "pip", "install", *packages]
    print("  > " + " ".join(cmd))
    return subprocess.call(cmd) == 0


def fail(message: str) -> None:
    print("\n[ERROR] " + message)
    try:
        input("\nPress Enter to close...")
    except EOFError:
        pass
    sys.exit(1)


def main() -> None:
    print("=" * 62)
    print("  GeoPhoto Processor - first-run setup / verification")
    print("=" * 62)
    print("Python : " + sys.version.split()[0] + "   (" + sys.executable + ")")

    # 1) tkinter cannot be installed with pip: it ships inside Python itself.
    if not available("tkinter"):
        fail("This Python has no 'tkinter' module.\n"
             "Reinstall Python from https://python.org with the 'tcl/tk and IDLE'\n"
             "option ticked, or use your Anaconda Python instead.")
    print("tkinter: OK")

    # 2) Pillow: required, and installable for the user.
    if available("PIL"):
        print("Pillow : OK")
    else:
        print("Pillow : missing  ->  downloading and installing it for you...")
        if not ensure_pip():
            fail("pip is not available and could not be set up automatically.")
        if not run_pip("Pillow"):
            fail("Could not install Pillow.\n"
                 "Check your internet connection and run the launcher again.")
        if not available("PIL"):
            fail("Pillow was installed but still cannot be loaded.")
        print("Pillow : installed successfully.")

    # 3) The application file must be next to this script.
    if not APP.exists():
        fail("GeoPhotoProcessor.pyw was not found next to this setup file:\n"
             + str(HERE))

    # 4) Launch the app with pythonw (no console window), then quit.
    print("\nAll requirements satisfied - launching the application...")
    pyw = Path(sys.executable).with_name("pythonw.exe")
    launcher = str(pyw) if pyw.exists() else sys.executable
    try:
        subprocess.Popen([launcher, str(APP)], close_fds=True)
    except Exception as exc:
        fail("Could not launch the application:\n" + str(exc))


if __name__ == "__main__":
    main()
