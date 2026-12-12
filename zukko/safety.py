"""Keep Zukko running: crash log, crash detection and a safe mode.

* Every Python error and even hard crashes (via faulthandler) are written to
  ~/.zukko/zukko.log, so problems can be fixed instead of guessed.
* If the last run did not close normally, the next start uses safe mode:
  optional extras (global shortcuts, macOS glass) are switched off for that run.
"""

from __future__ import annotations

import atexit
import datetime as _dt
import faulthandler
import os
import platform
import sys
import traceback

from . import VERSION, config

LOG = config.DATA_DIR / "zukko.log"
FLAG = config.DATA_DIR / "running.flag"
_log_file = None


def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (_dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def setup() -> bool:
    """Start logging; return True if the previous run crashed."""
    global _log_file
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if LOG.exists() and LOG.stat().st_size > 1_000_000:
            LOG.replace(LOG.with_suffix(".old.log"))
        _log_file = open(LOG, "a", encoding="utf-8")
        faulthandler.enable(_log_file)
    except Exception:
        pass
    log("Zukko %s start (%s %s, Python %s)" % (VERSION, platform.system(), platform.machine(), platform.python_version()))

    def hook(exc_type, exc, tb):
        log("Uncaught error:\n" + "".join(traceback.format_exception(exc_type, exc, tb)))
        sys.__excepthook__(exc_type, exc, tb)
    sys.excepthook = hook
    try:   # background work (Studio, meetings, downloads) runs in threads: log their errors too
        import threading

        def thread_hook(args):
            if args.exc_type is not SystemExit:
                log("Error in thread %s:\n" % getattr(args.thread, "name", "?") +
                    "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
        threading.excepthook = thread_hook
    except Exception:
        pass

    crashed = FLAG.exists()
    if crashed:
        log("Previous run did not close normally -> safe mode")
    try:
        FLAG.write_text(str(os.getpid()))
    except OSError:
        pass
    atexit.register(finish)
    return crashed


def finish() -> None:
    try:
        FLAG.unlink()
    except OSError:
        pass
    log("Zukko closed normally")


def tk_errors(root) -> None:
    """Log errors in button/timer callbacks instead of losing them."""
    def report(exc, val, tb):
        log("UI error:\n" + "".join(traceback.format_exception(exc, val, tb)))
    root.report_callback_exception = report
