"""Shared test configuration.

Force a non-interactive Matplotlib backend *before* the package (which imports
``matplotlib.pyplot`` at import time) is loaded, so the plotting tests run
headless in CI.
"""
import matplotlib

matplotlib.use("Agg")
