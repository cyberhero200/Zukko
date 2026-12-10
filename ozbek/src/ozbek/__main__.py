"""Command line:  ozbek lat "Салом"  ·  ozbek cyr "Salom"  ·  ozbek son 2026  ·  ozbek stt ovoz.wav"""

from __future__ import annotations

import argparse
import sys

from . import __version__, num_to_words, spell_numbers, to_cyrillic, to_latin, words_to_number


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ozbek", description="O'zbek tili vositalari / Uzbek language tools")
    p.add_argument("--version", action="version", version="ozbek " + __version__)
    sub = p.add_subparsers(dest="cmd")
    for name, helptext in (("lat", "kirill → lotin"), ("cyr", "lotin → kirill"), ("son", "son ⇄ so'z"),
                           ("spell", "matndagi raqamlarni so'z bilan yozish")):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("text", nargs="*", help="matn (bo'sh bo'lsa stdin'dan o'qiladi)")
    stt = sub.add_parser("stt", help="ovozni matnga (.wav, oflayn)")
    stt.add_argument("files", nargs="+")
    stt.add_argument("--lang", default="uz", choices=["uz", "en", "ru", "auto"])
    a = p.parse_args(argv)
    if a.cmd is None:
        p.print_help()
        return 1
    if a.cmd == "stt":
        from .stt import Transcriber
        t = Transcriber(progress=lambda pc: print("\rmodel: %d%%" % pc, end="", file=sys.stderr))
        for f in a.files:
            print(t.transcribe_file(f, a.lang))
        return 0
    text = " ".join(a.text) if a.text else sys.stdin.read()
    if a.cmd == "lat":
        print(to_latin(text))
    elif a.cmd == "cyr":
        print(to_cyrillic(text))
    elif a.cmd == "spell":
        print(spell_numbers(text))
    else:
        t = text.strip()
        print(num_to_words(int(t)) if t.lstrip("-").isdigit() else words_to_number(t))
    return 0


if __name__ == "__main__":
    sys.exit(main())
