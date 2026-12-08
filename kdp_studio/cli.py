"""KDP Studio — command line interface.

Usage:
  python3 -m kdp_studio.cli check --interior FILE --trim 8.5x11 --pages 110
                                  --ink color --paper white [--bleed]
  python3 -m kdp_studio.cli check-cover FILE --trim 8.5x11 --pages 110
                                  --ink color --paper white
  python3 -m kdp_studio.cli cover-calc --trim 8.5x11 --pages 110
                                  --ink color --paper white
  python3 -m kdp_studio.cli royalty --price 14.99 --pages 110 --ink color
  python3 -m kdp_studio.cli fix-bleed SRC.pdf OUT.pdf [--trim 8.5x11]
  python3 -m kdp_studio.cli metadata --title T --subtitle S --desc D
                                  --keyword K1 --keyword K2 ...

Every `check` prints a verdict. A PASS means the file matches KDP's
written rules — Amazon's own review is always the final word.
"""
import argparse
import sys

from . import rules, verify, fix, cover


def _parse_trim(s):
    w, h = s.lower().replace("in", "").split("x")
    return float(w), float(h)


def cmd_check(args):
    results = verify.check_interior(
        args.interior, *(_parse_trim(args.trim)), pages=args.pages,
        bleed=args.bleed, ink=args.ink, paper=args.paper)
    print(verify.format_report(f"INTERIOR: {args.interior}", results))
    return 0 if not any(r["level"] == "FAIL" for r in results) else 1


def cmd_check_cover(args):
    try:
        results = verify.check_cover(
            args.cover, *(_parse_trim(args.trim)), pages=args.pages,
            ink=args.ink, paper=args.paper, color_mode=args.color_mode)
    except ValueError as e:
        print(f"Error: {e}")
        return 2
    print(verify.format_report(f"COVER: {args.cover}", results))
    return 0 if not any(r["level"] == "FAIL" for r in results) else 1


def cmd_cover_calc(args):
    try:
        w, h, s, s_in = cover.dimensions(*_parse_trim(args.trim),
                                         pages=args.pages, ink=args.ink,
                                         paper=args.paper,
                                         color_mode=args.color_mode)
    except ValueError as e:
        print(f"Error: {e}")
        return 2
    print(f"Trim: {args.trim} in   Pages: {args.pages}   "
          f"Ink: {args.ink}   Paper: {args.paper}"
          + (f"   Color mode: {args.color_mode}" if args.ink == "color" else ""))
    print(f"Spine: {s_in:.4f}\" ({s:.2f} pt)")
    print(f"Cover PDF: {w:.1f} x {h:.1f} pt  "
          f"({w/72:.4f} x {h/72:.4f} in)")
    print(f"Spine text allowed: {'yes' if args.pages >= 80 else 'no (<80 pp)'}")
    return 0


def cmd_royalty(args):
    roy, cost, note = rules.print_royalty_usd(
        args.price, args.pages, ink=args.ink)
    print(f"Price: ${args.price:.2f}   Printing: ${cost:.2f} ({note})")
    print(f"Royalty: ${roy:.2f} per copy")
    if args.ink == "color" and args.price < 14.99:
        print("WARNING: a color book priced under $14.99 earns very little.")
    return 0


def cmd_fix_bleed(args):
    out = fix.fix_bleed(args.src, args.out, *_parse_trim(args.trim))
    print(f"Fixed file: {out}")
    print("Now run: check --interior <file> --bleed, and confirm the "
          "pixel audit shows 0 issues before uploading.")
    return 0


def cmd_metadata(args):
    results = rules.check_metadata(args.title, args.subtitle, args.desc,
                                   args.keyword, args.category)
    print(verify.format_report("METADATA", [
        {"level": lvl, "message": msg} for lvl, msg in results]))
    return 0 if not any(lvl == "FAIL" for lvl, _ in results) else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="kdp-studio",
                                description="KDP book design + review toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="review an interior PDF")
    c.add_argument("--interior", required=True)
    c.add_argument("--trim", default="8.5x11")
    c.add_argument("--pages", type=int, required=True)
    c.add_argument("--ink", default="black", choices=["black", "color"])
    c.add_argument("--paper", default="white")
    c.add_argument("--bleed", action="store_true")
    c.set_defaults(func=cmd_check)

    c = sub.add_parser("check-cover", help="review a cover PDF")
    c.add_argument("cover")
    c.add_argument("--trim", default="8.5x11")
    c.add_argument("--pages", type=int, required=True)
    c.add_argument("--ink", default="black", choices=["black", "color"])
    c.add_argument("--paper", default="white")
    c.add_argument("--color-mode", default="standard",
                   choices=["standard", "premium"], dest="color_mode")
    c.set_defaults(func=cmd_check_cover)

    c = sub.add_parser("cover-calc", help="compute cover dimensions")
    c.add_argument("--trim", default="8.5x11")
    c.add_argument("--pages", type=int, required=True)
    c.add_argument("--ink", default="black", choices=["black", "color"])
    c.add_argument("--paper", default="white")
    c.add_argument("--color-mode", default="standard",
                   choices=["standard", "premium"], dest="color_mode")
    c.set_defaults(func=cmd_cover_calc)

    c = sub.add_parser("royalty", help="printing cost + royalty")
    c.add_argument("--price", type=float, required=True)
    c.add_argument("--pages", type=int, required=True)
    c.add_argument("--ink", default="black", choices=["black", "color"])
    c.set_defaults(func=cmd_royalty)

    c = sub.add_parser("fix-bleed", help="rebuild a trim PDF as bleed (v5)")
    c.add_argument("src")
    c.add_argument("out")
    c.add_argument("--trim", default="8.5x11")
    c.set_defaults(func=cmd_fix_bleed)

    c = sub.add_parser("metadata", help="check title/description/keywords")
    c.add_argument("--title", required=True)
    c.add_argument("--subtitle", default="")
    c.add_argument("--desc", default="")
    c.add_argument("--keyword", action="append", default=[])
    c.add_argument("--category", action="append", default=[])
    c.set_defaults(func=cmd_metadata)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
