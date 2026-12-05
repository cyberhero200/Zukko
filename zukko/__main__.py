"""Run Zukko:  python -m zukko          (window)
              python -m zukko --cli    (console, for very old/slow PCs or servers)
"""

from __future__ import annotations

import argparse
import sys

from . import NAME, VERSION, config


def cli(cfg: dict, voice: bool) -> None:
    import threading
    from .assistant import Assistant

    done = threading.Event()

    def emit(kind, text):
        if kind == "bot" and text:
            print("%s: %s" % (cfg.get("name", NAME), text))
        elif kind == "status" and voice and text:
            print("  [%s]" % text)
        elif kind == "exit":
            done.set()

    a = Assistant(cfg, emit)
    print("%s %s — yozing (chiqish uchun: xayr)" % (NAME, VERSION))
    if voice and a.start_listening():
        print("Mikrofon yoqildi. \"%s\" deb chaqiring." % cfg.get("name", NAME))
    while not done.is_set():
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text:
            a._handle(text)  # synchronous in the console
    a.shutdown()


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="zukko", description="%s — o'zbek tilidagi oflayn yordamchi" % NAME)
    p.add_argument("--cli", action="store_true", help="oynasiz, konsolda ishlash")
    p.add_argument("--no-voice", action="store_true", help="mikrofon va ovozsiz (faqat matn)")
    p.add_argument("--download-model", action="store_true", help="o'zbek nutq modelini yuklab olish")
    p.add_argument("--lang", choices=["uz", "en"], help="til / language")
    p.add_argument("--version", action="version", version="%s %s" % (NAME, VERSION))
    p.add_argument("--install-update", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--wait-pid", type=int, default=0, help=argparse.SUPPRESS)
    p.add_argument("--cleanup-volume", default="", help=argparse.SUPPRESS)
    args, _unknown = p.parse_known_args(argv)  # macOS may add -psn_... arguments
    from . import safety
    crashed = safety.setup()
    cfg = config.load()
    if crashed:
        cfg["_safe_mode"] = True
    if args.lang:
        from .i18n import set_lang
        cfg["language"] = args.lang
        set_lang(args.lang)
    if args.no_voice:
        cfg["speak"] = False

    if args.download_model:
        from .listener import download_model
        download_model(lambda pct: print("\r%d%%" % pct, end="", flush=True), cfg)
        print("\nTayyor!")
        return
    if args.cli:
        cli(cfg, voice=not args.no_voice)
        return
    try:
        from .gui import main as gui_main
        from . import install_helper

        def ask_install():
            import tkinter as tk
            from tkinter import messagebox
            from .i18n import t
            r = tk.Tk()
            r.withdraw()
            ok = messagebox.askyesno(NAME, t("inst_ask"))
            r.destroy()
            return ok

        if install_helper.move_to_applications_if_needed(ask_install, silent=args.install_update,
                                                         wait_pid=args.wait_pid):
            return
        if args.cleanup_volume:
            install_helper.eject(args.cleanup_volume)
        install_helper.cleanup_after_install(cfg)
        if not cfg.get("onboarded"):
            from .onboarding import run as onboarding_run
            onboarding_run(cfg)
    except ImportError:  # no tkinter on this system
        print("Oyna (tkinter) topilmadi, konsol rejimida ishlayman.", file=sys.stderr)
        cli(cfg, voice=not args.no_voice)
        return
    gui_main(cfg)


if __name__ == "__main__":
    main()
