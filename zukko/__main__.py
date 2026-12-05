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
    args = p.parse_args(argv)
    cfg = config.load()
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
