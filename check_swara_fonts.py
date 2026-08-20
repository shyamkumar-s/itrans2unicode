#!/usr/bin/env python3
"""
Find fonts that can actually RENDER Vedic tone marks on your target script.

Why this script exists
======================
itrans2unicode.py emits the Vedic tone marks as U+0951 (udatta), U+0952
(anudatta) and U+1CDA (double svarita). Those are the correct codepoints for
every target script -- they carry Script=Inherited with Script_Extensions
covering Taml, Telu, Knda and Mlym, so Unicode explicitly sanctions them
outside Devanagari. (On Devanagari, U+0951/U+0952 are simply the block's own
marks, which is why it is the easiest case and still not a guaranteed one.)

Being correct in the data is not the same as looking correct on screen. A tone
mark can be in the output, on the right letter, and still be DRAWN over the
following letter. When that happens it looks exactly like a transliteration
bug, and it is not one.

Two things have to go right, and they are independent:

  1. The font contains a glyph for the mark (the codepoint is in its cmap).
     Miss this and the renderer substitutes the mark from some other font,
     which loses the attachment entirely.

  2. The font positions that glyph against the base letter you are using.
     There are two different ways a font can manage this:

       a. a GPOS MarkBasePos lookup that covers the mark AND the base letter
          in the SAME subtable -- the modern, resolution-independent way; or
       b. a mark glyph drawn pre-positioned at a fixed offset with zero
          advance width -- the old way, which needs no GPOS at all.

     (a) is statically provable from the font tables, so this script reports
     it. (b) is not: it lives in the glyph outlines. A font that fails (a) may
     still render perfectly via (b) -- Arial Unicode MS does exactly that.

So a font that PAIRS a mark with your base letter is a safe bet, and a font
that does not is merely UNPROVEN, not condemned. Checking the unproven ones
means measuring real shaped output, which is what --probe is for: it writes a
small HTML page that measures, in your browser, whether the mark's ink stays
within the base letter's advance width or spills past it onto the next letter.

The trap this catches
=====================
macOS ships Tamil Sangam MN as the default Tamil face. It pairs U+0951 with
Tamil bases but NOT U+0952. The result, in one and the same line, is an udatta
that sits correctly above its letter and an anudatta drawn roughly two-thirds
of a letter-width to the right -- appearing to belong to the next letter.
Arial Unicode MS, which proves nothing via GPOS, places both correctly.

Use itrans2unicode.py --inspect to confirm what the data says, and this script
plus --probe to find a font that will show it faithfully.

Requires fontTools (pip install fonttools). Independent of the main script.

Authors
=======
Shyam Kumar Sundarakumar <shyamkumar.s@gmail.com> -- developer
Claude (Anthropic) -- co-developer

License
=======
MIT. Copyright (c) 2026 Shyam Kumar Sundarakumar. See the LICENSE file
alongside this script for the full text.
"""

__author__ = "Shyam Kumar Sundarakumar <shyamkumar.s@gmail.com>"
__credits__ = [
    "Shyam Kumar Sundarakumar <shyamkumar.s@gmail.com> (developer)",
    "Claude (Anthropic) (co-developer)",
]
__copyright__ = "Copyright (c) 2026 Shyam Kumar Sundarakumar"
__license__ = "MIT"

import argparse
import glob
import html
import logging
import os
import sys

try:
    from fontTools.ttLib import TTCollection, TTFont
except ImportError:  # pragma: no cover
    sys.exit("this script needs fontTools:  pip install fonttools")

# Quiet the "extra bytes in post.stringData" chatter many system fonts provoke;
# it says nothing about tone-mark support.
logging.disable(logging.WARNING)

# The marks itrans2unicode.py can emit.
SWARA_MARKS = (
    (0x0951, "udatta", "line above"),
    (0x0952, "anudatta", "line below"),
    (0x1CDA, "double svarita", "two lines above"),
)

# One representative base letter per script -- the "ka" of each, which is
# enough to tell whether a font covers the script and pairs marks against it.
SCRIPT_BASES = (
    ("Tamil", 0x0B95),
    ("Telugu", 0x0C15),
    ("Kannada", 0x0C95),
    ("Malayalam", 0x0D15),
    ("Devanagari", 0x0915),
)

# Reported unless --script narrows it. Devanagari is included because it is a
# target script too, and because it is the one place where the marks are NOT
# borrowed from another block -- so a font that fails there is failing at its
# easiest case, which is worth seeing next to the southern results.
DEFAULT_SCRIPTS = ("Devanagari", "Tamil", "Telugu", "Kannada", "Malayalam")

FONT_DIRS = (
    # macOS
    "/System/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
    "/Library/Fonts",
    "~/Library/Fonts",
    # Linux
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    "~/.fonts",
    "~/.local/share/fonts",
    # Windows
    "C:/Windows/Fonts",
)

FONT_EXTS = ("ttf", "otf", "ttc", "otc")

GPOS_MARK_TO_BASE = 4  # GPOS LookupType 4 = MarkBasePos

# Verdicts, worst to best.
ABSENT = "absent"
UNPROVEN = "unproven"
PAIRED = "paired"


def find_font_files(extra_dirs=()):
    """Every font file under the platform's font directories."""
    paths = []
    for directory in tuple(extra_dirs) + FONT_DIRS:
        root = os.path.expanduser(directory)
        if not os.path.isdir(root):
            continue
        for ext in FONT_EXTS:
            for pattern in (ext, ext.upper()):
                paths += glob.glob(
                    os.path.join(root, "**", f"*.{pattern}"), recursive=True
                )
    return sorted(set(paths))


def open_faces(path):
    """Yield every face in a font file, transparently handling collections."""
    try:
        if path.lower().endswith((".ttc", ".otc")):
            yield from TTCollection(path, lazy=True).fonts
        else:
            yield TTFont(path, lazy=True)
    except Exception:
        return


def mark_base_pairs(font):
    """(mark glyphs, base glyphs) for each MarkBasePos subtable in the font.

    Attachment needs both the mark and the base in the SAME subtable, so the
    pairing has to be kept per-subtable rather than flattened into two sets.
    """
    if "GPOS" not in font:
        return ()
    table = font["GPOS"].table
    if table is None or table.LookupList is None:
        return ()
    pairs = []
    for lookup in table.LookupList.Lookup:
        if lookup.LookupType != GPOS_MARK_TO_BASE:
            continue
        for subtable in lookup.SubTable or ():
            marks = getattr(subtable, "MarkCoverage", None)
            bases = getattr(subtable, "BaseCoverage", None)
            if marks is not None and bases is not None:
                pairs.append((frozenset(marks.glyphs), frozenset(bases.glyphs)))
    return tuple(pairs)


def describe_face(path, font):
    """Report dict for one face, or None if it carries no tone mark at all."""
    try:
        cmap = font.getBestCmap()
    except Exception:
        cmap = None
    if not cmap:
        return None

    mark_glyphs = {name: cmap.get(cp) for cp, name, _ in SWARA_MARKS}
    if not any(mark_glyphs.values()):
        return None

    pairs = mark_base_pairs(font)
    try:
        family = font["name"].getDebugName(1) or os.path.basename(path)
    except Exception:
        family = os.path.basename(path)

    # verdict[(script, mark)] -> ABSENT / UNPROVEN / PAIRED
    verdict = {}
    scripts = []
    for script, base_cp in SCRIPT_BASES:
        base_glyph = cmap.get(base_cp)
        if base_glyph is None:
            continue
        scripts.append(script)
        for _, mark, _ in SWARA_MARKS:
            glyph = mark_glyphs[mark]
            if glyph is None:
                verdict[(script, mark)] = ABSENT
            elif any(glyph in ms and base_glyph in bs for ms, bs in pairs):
                verdict[(script, mark)] = PAIRED
            else:
                verdict[(script, mark)] = UNPROVEN

    return {
        "family": family,
        "file": os.path.basename(path),
        "scripts": scripts,
        "verdict": verdict,
    }


PROBE_TEMPLATE = """<!doctype html>
<meta charset="utf-8">
<title>Vedic tone mark placement probe</title>
<style>
  body {{ font-family: -apple-system, system-ui, sans-serif; margin: 2rem auto;
         max-width: 60rem; line-height: 1.5; color: #16181f; background: #fff; }}
  @media (prefers-color-scheme: dark) {{
    body {{ color: #e6e8ef; background: #14161c; }}
    td, th {{ border-color: #333 !important; }}
    tr.ok  {{ background: #102a20 !important; }}
    tr.bad {{ background: #2e1512 !important; }}
  }}
  h1 {{ font-size: 1.4rem; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 0.85rem; }}
  th, td {{ border: 1px solid #ccd; padding: 0.35rem 0.6rem; text-align: left; }}
  th {{ background: #eef; font-size: 0.72rem; text-transform: uppercase;
        letter-spacing: 0.06em; }}
  @media (prefers-color-scheme: dark) {{ th {{ background: #20242e; }} }}
  tr.ok  {{ background: #eafaf1; }}
  tr.bad {{ background: #fdeceb; }}
  .sample {{ font-size: 2.4rem; line-height: 1.9; }}
  code {{ font-family: ui-monospace, Menlo, monospace; }}
  .lead {{ max-width: 62ch; }}
</style>
<h1>Vedic tone mark placement probe</h1>
<p class="lead">Measured in <em>this</em> browser with <em>this</em> machine's fonts.
For each font, script and mark, the probe compares where the mark's ink ends
against the base letter's advance width. Ink that runs past the advance is
drawn over the <strong>next</strong> letter — the symptom that looks like a
transliteration bug. Rows are only meaningful when the font really covers both
the script and the mark; a row whose font lacks either will silently show some
fallback font's behaviour, so those are marked <code>substituted</code>.</p>
<div id="out">Measuring…</div>
<script>
var FONTS  = {fonts};
var MARKS  = {marks};
var BASES  = {bases};
var HAVE   = {have};   // "family|script|mark" -> true when the font covers both
var SIZE   = 100, TOL = 2;

function metrics(ctx, str, font) {{
  ctx.font = SIZE + 'px "' + font + '"';
  var t = ctx.measureText(str);
  return {{ adv: t.width, right: t.actualBoundingBoxRight,
           asc: t.actualBoundingBoxAscent, desc: t.actualBoundingBoxDescent }};
}}

(function () {{
  var ctx = document.createElement('canvas').getContext('2d');
  var rows = [];
  FONTS.forEach(function (font) {{
    Object.keys(BASES).forEach(function (script) {{
      var base = metrics(ctx, BASES[script], font);
      Object.keys(MARKS).forEach(function (mark) {{
        var both = metrics(ctx, BASES[script] + MARKS[mark], font);
        var overhang = both.right - base.adv;
        var inked = Math.abs(both.desc - base.desc) > 0.5 ||
                    Math.abs(both.asc - base.asc) > 0.5 ||
                    Math.abs(both.right - base.right) > 0.5;
        var covered = HAVE[font + "|" + script + "|" + mark] === true;
        var verdict, cls;
        if (!covered)          {{ verdict = "substituted";        cls = ""; }}
        else if (!inked)       {{ verdict = "no ink rendered";    cls = "bad"; }}
        else if (overhang > TOL) {{ verdict = "SPILLS onto next letter"; cls = "bad"; }}
        else                   {{ verdict = "stays on its letter"; cls = "ok"; }}
        rows.push(
          '<tr class="' + cls + '"><td>' + font + '</td><td>' + script +
          '</td><td>' + mark + '</td>' +
          '<td class="sample" style="font-family:\\'' + font + '\\'">' +
          BASES[script] + MARKS[mark] + '</td>' +
          '<td>' + base.adv.toFixed(1) + '</td>' +
          '<td>' + both.right.toFixed(1) + '</td>' +
          '<td>' + overhang.toFixed(1) + '</td>' +
          '<td>' + verdict + '</td></tr>');
      }});
    }});
  }});
  document.getElementById('out').innerHTML =
    '<table><thead><tr><th>Font</th><th>Script</th><th>Mark</th><th>Sample</th>' +
    '<th>Advance</th><th>Ink right</th><th>Overhang</th><th>Verdict</th>' +
    '</tr></thead><tbody>' + rows.join('') + '</tbody></table>';
}})();
</script>
"""


def write_probe(path, reports, scripts_wanted):
    """Write the browser probe page for the faces worth measuring."""
    families, have = [], {}
    mark_chars = {name: chr(cp) for cp, name, _ in SWARA_MARKS}
    base_chars = {s: chr(cp) for s, cp in SCRIPT_BASES if s in scripts_wanted}

    for report in reports:
        family = report["family"]
        if family.startswith("."):  # skip system fallback faces
            continue
        useful = False
        for script in base_chars:
            for mark in mark_chars:
                state = report["verdict"].get((script, mark))
                if state in (PAIRED, UNPROVEN):
                    have[f"{family}|{script}|{mark}"] = True
                    useful = True
        if useful and family not in families:
            families.append(family)

    import json

    page = PROBE_TEMPLATE.format(
        fonts=json.dumps(sorted(families)),
        marks=json.dumps(mark_chars, ensure_ascii=False),
        bases=json.dumps(base_chars, ensure_ascii=False),
        have=json.dumps(have, ensure_ascii=False),
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(page)
    return len(families)


_SYMBOL = {PAIRED: "PAIRED  ", UNPROVEN: "unproven", ABSENT: "absent  "}


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="check_swara_fonts.py",
        description=(
            "Report which installed fonts can position the Vedic tone marks "
            "U+0951 / U+0952 / U+1CDA on Devanagari, Tamil, Telugu, Kannada "
            "and Malayalam text, and optionally write a browser probe that "
            "measures the placement for real."
        ),
        epilog=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-d", "--dir", action="append", default=[], metavar="PATH",
        help="also scan PATH for fonts (repeatable)",
    )
    parser.add_argument(
        "-s", "--script", action="append", default=[],
        choices=[name for name, _ in SCRIPT_BASES],
        help="restrict the report to this script (repeatable)",
    )
    parser.add_argument(
        "--probe", metavar="PATH",
        help="write an HTML page that measures real mark placement in a browser; "
             "open it to resolve every 'unproven' result",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="list every face carrying a tone mark, not just the summary",
    )
    args = parser.parse_args(argv)

    paths = find_font_files(args.dir)
    if not paths:
        print("no font files found; pass --dir to point at a font directory")
        return 1

    reports = []
    for path in paths:
        for face in open_faces(path):
            report = describe_face(path, face)
            if report is not None:
                reports.append(report)

    wanted = tuple(args.script) if args.script else DEFAULT_SCRIPTS

    print(f"scanned {len(paths)} font files; "
          f"{len(reports)} faces carry at least one tone mark\n")

    if args.verbose:
        print("=" * 78)
        print("EVERY FACE CARRYING A TONE MARK")
        print("=" * 78)
        seen = set()
        for report in sorted(reports, key=lambda r: r["family"]):
            key = (report["family"], tuple(sorted(report["verdict"].items())))
            if key in seen:
                continue
            seen.add(key)
            print(f"\n  {report['family']}  [{report['file']}]")
            for script in wanted:
                if script not in report["scripts"]:
                    continue
                states = ", ".join(
                    f"{mark}={report['verdict'][(script, mark)]}"
                    for _, mark, _ in SWARA_MARKS
                )
                print(f"    {script:11} {states}")

    print("=" * 78)
    print("PLACEMENT BY SCRIPT")
    print("  PAIRED   = font pairs this mark with this script's letters in a GPOS")
    print("             MarkBasePos lookup. Reliable.")
    print("  unproven = font has the glyph but no such pairing. May still render")
    print("             correctly via pre-positioned glyph metrics -- measure it")
    print("             with --probe before trusting or rejecting it.")
    print("=" * 78)

    gaps = []
    for script in wanted:
        print(f"\n{script}")
        for _, mark, where in SWARA_MARKS:
            paired, unproven = set(), set()
            for report in reports:
                if report["family"].startswith("."):
                    continue
                state = report["verdict"].get((script, mark))
                if state == PAIRED:
                    paired.add(report["family"])
                elif state == UNPROVEN:
                    unproven.add(report["family"])
            print(f"  {mark} ({where})")
            for family in sorted(paired):
                print(f"      PAIRED    {family}")
            for family in sorted(unproven - paired):
                print(f"      unproven  {family}")
            if not paired and not unproven:
                gaps.append(f"{script}/{mark}")
                print("      none      no installed font even has this glyph "
                      f"alongside {script}")

    print("\n" + "-" * 78)
    if gaps:
        print("No font installed has the glyph at all for: " + ", ".join(gaps))
        print("Those marks cannot render correctly until you install a font with")
        print("Vedic coverage for the script.")
    if args.probe:
        count = write_probe(args.probe, reports, wanted)
        print(f"\nWrote probe for {count} font families to {args.probe}")
        print("Open it in a browser to see measured placement, including every")
        print("'unproven' row above.")
    else:
        print("\nRe-run with --probe PATH to measure what actually renders.")
    print("Confirm what the data itself says with:  itrans2unicode.py --inspect")
    return 0


if __name__ == "__main__":
    sys.exit(main())
