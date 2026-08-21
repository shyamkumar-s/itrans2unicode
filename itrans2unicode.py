"""
ITRANS (99/2003) -> Devanagari / Tamil / Telugu / Kannada / Malayalam
============================================================================

SOURCE SCHEME
-------------
aksharamukha exposes a single "Itrans" source scheme that already reconciles
BOTH major ITRANS conventions -- you can freely mix either style and get the
same result:

    Sound              ITRANS-99     ITRANS-2003     (both accepted)
    -----              ---------     -----------
    vocalic ṛ (ऋ)       RRi           R^i
    vocalic ṝ (ॠ)       RRI           R^I
    retroflex ṣ (ष)     Sh / shh      Sh
    velar nasal ṅ (ङ)   .N            ~N   (".N" is NOT ṅa in either -- see note)

This was verified directly (not assumed) -- see the test block at the end of
this file's accompanying demonstration for proof both spellings converge to
the same output.

WHY TAMIL NEEDS EXTRA WORK BUT THE OTHER FOUR SCRIPTS DON'T
---------------------------------------------------------------
Devanagari is the script Sanskrit is normally written in, so it needs nothing
at all: aksharamukha's Itrans -> Devanagari path is the scheme's home ground,
down to the danda punctuation and the Vedic accents. It is included here as
the reference rendering -- the one to compare against when a southern-script
output looks doubtful.

Telugu, Kannada, and Malayalam all descend from scripts that historically
wrote the full Sanskrit varga system, so they each have a DEDICATED letter
for every one of the 4 stops in a row (ka/kha/ga/gha, ca/cha/ja/jha, etc.),
for śa, and for both the independent vowel ऋ and its attached matra form.
aksharamukha converts these directly and correctly with zero extra work.

Tamil script, by contrast, historically merged all 4 stops in a row into a
single letter (since Tamil phonology doesn't distinguish them), so writing
Sanskrit accurately in Tamil requires the numeric-subscript convention
(TamilSubScript) plus the 3 additional hand-built fixes from the earlier
IAST->Tamil script (vocalic ṛ, geminated ga, and the custom anunasika-g
marker) -- all reused here unchanged, just re-pointed at the "Itrans" source
scheme instead of "IAST".

Tamil also needs one vowel fix the other scripts do not. Tamil distinguishes
short e/o (kuṟil ெ ொ) from long e/o (neḍil ே ோ) phonemically, whereas Sanskrit
has only the long ones -- so ते and तॆ are two Devanagari spellings of a single
Sanskrit syllable, but தென் and தே are two different Tamil words. aksharamukha
maps ITRANS "e"/"o" to the long forms but "E"/"O" (and "^e"/"^o") to the short
ones, which silently changes the syllable when an e-text spells the ordinary
long vowel with a capital. Tamil output is therefore always neḍil -- see
_TAMIL_LENGTHEN_VOWELS below.

VEDIC SWARAS
------------
The standard ITRANS accent notation is supported end to end:

    \\_  or  \\`     anudaatta (low tone)      -> U+0952, a line below
    \\'             udaatta / svarita         -> U+0951, a line above
    \\'' or  \\"     double svarita            -> U+1CDA, two lines above

aksharamukha's Itrans parser already reads these, and U+0951/U+0952 are
script-neutral by Unicode's design, so they are the correct output codepoints
in all five target scripts -- there is nothing per-script to map them onto.
For Devanagari they are simply the block's own marks; Telugu, Kannada and
Malayalam borrow them and therefore need no extra work either.

Tamil does need one fix. Because its aspirated/voiced stops are spelled
<letter><subscript digit> and a subscript digit is a *spacing* character, it
ends the grapheme cluster -- so aksharamukha's default placement puts the tone
mark on the digit ("க₃॒") rather than on the letter. _relocate_tamil_swaras
swaps the pair to "க॒₃". See that function for the confirming UAX #29 detail.

A TONE MARK THAT LOOKS MISPLACED IS USUALLY THE FONT
----------------------------------------------------
A mark can be attached to the correct letter and still be DRAWN over the next
one, which looks exactly like a transliteration bug. A font positions a
combining mark either through a GPOS MarkBasePos lookup naming both the mark
and the base letter, or by shipping the mark as a zero-width glyph drawn
pre-positioned; a font can support one mark and not another. On macOS, Tamil
Sangam MN -- the default Tamil face -- pairs U+0951 with Tamil letters but not
U+0952, so the udaatta lands correctly while the anudaatta is drawn about
two-thirds of a letter-width to the right. Arial Unicode MS places both
correctly.

Use --inspect to see which letter each mark attached to (font-independent), and
the companion check_swara_fonts.py, whose --probe option measures what your
fonts actually draw.

WHICH FONT TO SET THE OUTPUT IN
-------------------------------
Pick per script; the system default is the wrong answer for four of the five.
See the "Fonts" section of README.md for the full table and the reasoning, and
--fonts for the short version. The one-line summary is: install the Noto Sans
family for your script (the Noto Indic fonts carry U+0951/U+0952/U+1CDA and
anchor them properly), and for accented Devanagari prefer a Vedic-specific face
such as Sanskrit 2003 or Siddhanta. Verify with check_swara_fonts.py rather
than trusting any list, this one included -- coverage differs per platform and
per release.

ITRANS SPELLINGS WORTH KNOWING
------------------------------
Real Vedic e-texts use several conventions that aksharamukha does not accept
as-is, all normalised on input here (see _preprocess_itrans):

  * short spellings of the palatal and retroflex series -- a bare "c" for ca
    ("candra"), a bare "C" for cha, a bare "S" for retroflex ṣ ("jyeSTha",
    "viSNu"). aksharamukha wants the explicit "h" and otherwise leaves a stray
    Latin letter in the output next to an unattached independent vowel.
  * an uppercase "H" after c/C/s/S ("paSHca"), treated as a shift-key slip
    rather than a visarga -- which is what it silently became before.
  * "g.hM" for the anunasika-g (ग्ं) -- the explicit-virama marker ".h" plus an
    anusvāra. This is the same sound as the ANUNASIKA_G_MARKER below, so both
    spellings are routed through the same per-script table.

INSTALL
-------
    pip install aksharamukha --break-system-packages

AUTHORS
-------
    Shyam Kumar Sundarakumar <shyamkumar.s@gmail.com> -- developer
    Claude (Anthropic) -- co-developer

LICENSE
-------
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
import re
import sys
import textwrap
import unicodedata

from aksharamukha import transliterate

SOURCE_SCHEME = "Itrans"
# Devanagari first: it is the reference rendering, and the one every other row
# in the demonstration tables is most easily read against.
TARGET_SCRIPTS = ("Devanagari", "Tamil", "Telugu", "Kannada", "Malayalam")

# ===========================================================================
# VEDIC SWARAS (ACCENT / TONE MARKS)
# ===========================================================================
# aksharamukha's "Itrans" parser already understands the standard ITRANS Vedic
# accent notation, so there is no input-side work to do. It emits these
# codepoints (verified, not assumed -- see the --demo swara section):
#
#     ITRANS         Unicode                                    renders as
#     ------         -------                                    ----------
#     \_   or  \`    U+0952 DEVANAGARI STRESS SIGN ANUDATTA     line below
#     \'             U+0951 DEVANAGARI STRESS SIGN UDATTA       line above
#     \''  or  \"    U+1CDA VEDIC TONE DOUBLE SVARITA           two lines above
#
# U+0951/U+0952 sit in the Devanagari block, but Unicode intends them for use
# across Indic scripts -- there is no Tamil/Telugu/Kannada/Malayalam-specific
# equivalent to map them onto, so those same codepoints are the correct output
# for every target script.
#
# For Devanagari, Telugu, Kannada and Malayalam that is the whole story: the
# mark is emitted at the end of the akshara, stays inside the syllable's
# grapheme cluster, and therefore renders on the letter. Tamil needs one
# positional fix -- see _relocate_tamil_swaras below.
_SWARA_MARKS = (
    "॑"  # udatta / svarita        (line above)
    "॒"  # anudatta                (line below)
    "॓"  # grave accent
    "॔"  # acute accent
    "᳚"  # double svarita          (two lines above)
    "᳛"  # triple svarita
)
_SWARA_CLASS = f"[{_SWARA_MARKS}]"

# ===========================================================================
# TAMIL-ONLY MACHINERY (identical logic to the IAST->Tamil script, just
# re-pointed at the "Itrans" source scheme -- see that script for the full
# rationale behind each fix)
# ===========================================================================

# The subscript digits the TamilSubScript convention appends to a consonant to
# pick out the aspirated/voiced members of a varga row (ka/kha/ga/gha).
_TAMIL_SUBSCRIPTS = "₂₃₄"  # ₂ ₃ ₄

# 1) Vocalic-ṛ vowel (ऋ) -> ௫ (Tamil digit five, repurposed).
#    aksharamukha renders vocalic ṛ as the digraph "ருʼ" -- literally "ru" plus
#    a modifier apostrophe -- in BOTH positions: as the independent vowel
#    (RRiShi -> ருʼஷி) and as the matra on a consonant (kRRiShNa -> க்ருʼஷ்ண).
#    Both are replaced by the single ௫ glyph, so the matra keeps only the
#    preceding virama:  RRiShi -> ௫ஷி  and  kRRiShNa -> க்௫ஷ்ண.
#
#    A swara mark can land INSIDE the digraph, between "ரு" and the "ʼ"
#    (RRi\_ -> ரு॒ʼ), which would hide it from a naive match. The accent is
#    captured so it can be carried across onto the ௫.
_VOCALIC_R_PATTERN = re.compile(
    f"ரு({_SWARA_CLASS}*)ʼ"  # ரு <swaras> ʼ
)
_VOCALIC_R_GLYPH = "௫"  # ௫

# 2) Geminated voiced "ga+ga" cluster (ग्ग्) -> ꣴ (a single Vedic ligature),
#    collapsing aksharamukha's default two-letter spelling. Any vowel sign
#    that fell between the two letters is preserved.
#
#    A swara on the cluster is emitted after the trailing subscript digit, so
#    it falls outside this pattern and survives untouched; _relocate_tamil_
#    swaras then attaches it to the ꣴ. This is why gemination must run BEFORE
#    the relocation pass.
_GEMINATED_GA_PATTERN = re.compile(r"க்₃க([ா-ௌ]*)₃")
_GEMINATED_GA_GLYPH = "ꣴ"  # ꣴ

# 3) Swara placement around the subscript digits.
#    aksharamukha appends the swara mark after the whole akshara, which for a
#    subscripted Tamil consonant means after the digit:  ga\_ -> க ₃ ॒
#    A subscript digit is a spacing character (General_Category No), so it
#    TERMINATES the Tamil grapheme cluster: a combining mark placed after it
#    attaches to the digit, and the tone line renders under the little ₃
#    instead of under க. Swapping the two puts the mark back inside the
#    letter's own cluster, where it belongs:  க ₃ ॒  ->  க ॒ ₃
#    (Confirmed with UAX #29 grapheme segmentation: "க₃॒" splits as
#     [க][₃॒] whereas "க॒₃" splits as [க॒][₃].)
_TAMIL_SWARA_AFTER_SUBSCRIPT = re.compile(
    f"([{_TAMIL_SUBSCRIPTS}]+)({_SWARA_CLASS}+)"
)

# 4) e/o are always LONG (neḍil / dīrgha) in Tamil output.
#    Sanskrit has exactly one e and one o, and both are long -- the short
#    ऎ/ऒ pair exists in Devanagari only as an add-on for writing Dravidian
#    languages, so "te" and "tE" are not a Sanskrit contrast at all: ते and
#    तॆ are two spellings of the same syllable. Tamil is different. There the
#    short/long distinction is real and phonemic (kuṟil தென் "then" vs neḍil
#    தே "thē"), so the choice cannot be left to whichever ITRANS spelling the
#    e-text happened to use.
#
#    That matters because aksharamukha reads the two spellings as a contrast:
#    "e"/"o" give the long ே/ோ but "E"/"O" (and "^e"/"^o") give the SHORT
#    ெ/ொ. A Vedic e-text that writes "tE" meaning the ordinary long e -- a
#    natural assumption, since ITRANS uses capitals for the long a/i/u --
#    therefore comes out as a Tamil kuṟil, i.e. a different syllable. Since no
#    Sanskrit source can need the short vowel, we lengthen unconditionally
#    rather than trying to guess intent per spelling: both the independent
#    letters and the vowel signs are mapped up to their neḍil counterparts.
#
#    Only the plain e/o are affected. ஐ (ai) and ஔ (au) are single
#    codepoints of their own here -- aksharamukha does not spell them as
#    ெ + ா style two-part sequences -- so they cannot be caught by accident.
_TAMIL_LENGTHEN_VOWELS = str.maketrans({
    "எ": "ஏ",  # U+0B8E TAMIL LETTER E      -> U+0B8F TAMIL LETTER EE
    "ஒ": "ஓ",  # U+0B92 TAMIL LETTER O      -> U+0B93 TAMIL LETTER OO
    "ெ": "ே",  # U+0BC6 TAMIL VOWEL SIGN E  -> U+0BC7 TAMIL VOWEL SIGN EE
    "ொ": "ோ",  # U+0BCA TAMIL VOWEL SIGN O  -> U+0BCB TAMIL VOWEL SIGN OO
})


def _relocate_tamil_swaras(text: str) -> str:
    """Move swara marks off Tamil subscript digits and back onto the letter."""
    return _TAMIL_SWARA_AFTER_SUBSCRIPT.sub(
        lambda m: m.group(2) + m.group(1), text
    )


def _lengthen_tamil_vowels(text: str) -> str:
    """Map short (kuṟil) Tamil e/o onto their long (neḍil) counterparts."""
    return text.translate(_TAMIL_LENGTHEN_VOWELS)


def _convert_and_postprocess_tamil(text: str) -> str:
    """Run aksharamukha (ITRANS->Tamil), then apply the ṛ/gemination/vowel/swara fixes."""
    raw = transliterate.process(
        SOURCE_SCHEME, "Tamil", text, post_options=["TamilSubScript"]
    )
    # Order-independent of the three fixes below: it rewrites vowels only,
    # and none of their patterns pivot on a short-vs-long vowel distinction.
    raw = _lengthen_tamil_vowels(raw)
    raw = _VOCALIC_R_PATTERN.sub(
        lambda m: _VOCALIC_R_GLYPH + m.group(1), raw
    )
    raw = _GEMINATED_GA_PATTERN.sub(lambda m: _GEMINATED_GA_GLYPH + m.group(1), raw)
    # Must come last: the two patterns above match on aksharamukha's own
    # <letter><subscript><swara> ordering.
    raw = _relocate_tamil_swaras(raw)
    return raw


# ===========================================================================
# ANUNASIKA-G MARKER: bare "g" + anusvāra with NO vowel between (ग्ं)
# ===========================================================================
# No romanization scheme (IAST, ITRANS, etc.) has a way to write this --
# anusvāra normally only ever follows a vowel. As before, we define a custom
# INPUT marker: type "g̃" (an ordinary "g" + a combining tilde, i.e.
# "g̃") anywhere you need this sound. Each target script gets its own
# rendering:
#   - Tamil: the dedicated glyph ৼ (BENGALI LETTER VEDIC ANUSVARA),
#     exactly as specified for the Tamil-only script.
#   - Devanagari / Telugu / Kannada / Malayalam: these scripts CAN natively
#     represent a bare consonant + anusvāra directly (they have their own
#     virama and anusvāra signs), so we build the literal sequence instead of
#     needing a borrowed glyph.
ANUNASIKA_G_MARKER = "g̃"  # g̃  <- type this in your ITRANS input

_ANUNASIKA_G_BY_SCRIPT = {
    "Devanagari": "ग" + "्" + "ं",          # ग + ् + ं  -> ग्ं
    "Tamil": "ৼ",                                    # ৼ
    "Telugu": "గ" + "్" + "ం",              # గ + ్ + ం  -> గ్ం
    "Kannada": "ಗ" + "್" + "ಂ",             # ಗ + ್ + ಂ  -> ಗ್ಂ
    "Malayalam": "ഗ" + "്" + "ം",           # ഗ + ് + ം  -> ഗ്ം
}
# NOTE: only "g" is covered, matching what was specifically requested.
# To support other consonants, add more entries following the same pattern
# (script's own <consonant><virama><anusvara>) and extend the marker regex.

# Real-world Vedic ITRANS files write this sound the standard ITRANS way
# instead: ".h" is the explicit-virama marker and "M" (or ".n"/".m") is the
# anusvāra, so "g.hM" already means ग्ं. Devanagari/Telugu/Kannada/Malayalam
# happen to come out right on their own, but Tamil does not -- aksharamukha
# spells it "க்₃ம்ʼ" rather than the required ৼ. Accepting "g.hM" as an alias
# for the marker routes both spellings through the same table.
_ITRANS_ANUNASIKA_G = re.compile(r"g\.h(?:M|\.n|\.m)")

# ===========================================================================
# INPUT NORMALISATION
# ===========================================================================
# aksharamukha's Itrans scheme spells the palatal affricate and the retroflex
# sibilant with an explicit "h", and passes any other spelling through
# untouched, so a shorter spelling survives into the output as a stray Latin
# letter followed by an unattached independent vowel: "ca" -> "cஅ" instead of
# "ச", "viSNu" -> "விSணு" instead of "விஷ்ணு". Vedic e-texts routinely use the
# short spellings, so normalise them here.
#
#   ITRANS-native (what aksharamukha wants)  also accepted after this pass
#   ---------------------------------------  --------------------------------
#   cha -> ச / చ    (च)                      ca,  cHa
#   Cha -> ச₂ / ఛ   (छ)                      Ca,  CHa
#   Sha -> ஷ / ష    (ष)                      Sa,  SHa
#
# The lookahead is the whole safety property: a "c"/"S" that is ALREADY
# followed by an "h" is left alone, so every spelling that worked before these
# rules existed still means exactly what it meant. They can only add coverage
# for a bare letter, never reinterpret an existing digraph. In particular
# "cha" stays च and "Cha"/"chha" stay छ.
#
# The uppercase-H forms are folded in first. Without that, "paSHca" took the
# bare-S branch and produced "பஷ்꞉cஅ" -- the "H" read as a visarga, i.e. a
# silently wrong output rather than a visible stray letter.
_UPPER_H_DIGRAPH = re.compile(r"([cCsS])H")
_BARE_RETROFLEX_S = re.compile(r"S(?!h)")
_BARE_PALATAL_C = re.compile(r"([cC])(?!h)")


def _preprocess_itrans(text: str) -> str:
    """Rewrite accepted ITRANS spelling variants into the forms we handle."""
    text = _UPPER_H_DIGRAPH.sub(lambda m: m.group(1) + "h", text)
    text = _BARE_RETROFLEX_S.sub("Sh", text)
    text = _BARE_PALATAL_C.sub(lambda m: m.group(1) + "h", text)
    text = _ITRANS_ANUNASIKA_G.sub(ANUNASIKA_G_MARKER, text)
    return text


# ===========================================================================
# DANDA PUNCTUATION
# ===========================================================================
# ITRANS writes the verse separators as a lone "." (danda) and ".." (double
# danda). aksharamukha converts them on the Devanagari path but leaves them as
# ASCII dots for the four southern scripts, so a converted Vedic text ends up
# with stray full stops. । and ॥ are script-neutral punctuation used across
# Indic scripts, so we can substitute them directly -- opt in with danda=True.
# On Devanagari the flag is a harmless no-op: aksharamukha has already replaced
# the dots, so there is nothing left for these patterns to match.
_DOUBLE_DANDA_PATTERN = re.compile(r"(?<!\S)\.\.(?!\S)")
_SINGLE_DANDA_PATTERN = re.compile(r"(?<!\S)\.(?!\S)")


def _apply_danda(text: str) -> str:
    """Replace standalone "." / ".." in the output with । / ॥."""
    text = _DOUBLE_DANDA_PATTERN.sub("॥", text)  # ॥
    text = _SINGLE_DANDA_PATTERN.sub("।", text)  # ।
    return text


def itrans_to_script(text: str, target: str, danda: bool = False) -> str:
    """
    Convert ITRANS (99 or 2003, either spelling convention) into one of
    Devanagari, Tamil, Telugu, Kannada, or Malayalam.

    Parameters
    ----------
    text : str
        Input string in ITRANS, e.g. "dharma", "kR^iShNa" or "kRRiShNa"
        (both vocalic-r spellings work identically). Include "g̃" (g +
        combining tilde) -- or the equivalent standard ITRANS spelling
        "g.hM" -- anywhere you need the anunasika-g sound (ग्ं).

        Vedic accents are written the usual ITRANS way and need no special
        handling: "\\_" (or "\\`") for anudātta, "\\'" for udātta/svarita,
        and "\\''" (or '\\"') for the double svarita. So
        "ga\\_Napa\\'tig.hM" converts accents and all.
    target : str
        One of "Devanagari", "Tamil", "Telugu", "Kannada", "Malayalam".
    danda : bool, optional
        When True, a standalone "." / ".." in the input becomes । / ॥ in the
        output instead of being left as ASCII dots. Defaults to False, which
        preserves the dots verbatim. Devanagari output already carries the
        danda whichever way this is set.

    Returns
    -------
    str
        The transliterated text. For Tamil this includes subscript digits
        (₂/₃/₄) marking aspirated/voiced stops plus the ௫/ꣴ/ৼ overrides, and
        every e/o comes out as the long neḍil ே/ோ whichever ITRANS spelling
        the input used; for Devanagari/Telugu/Kannada/Malayalam it's a direct
        conversion (their scripts already have distinct letters for every
        Sanskrit consonant, so no subscripts or overrides are needed there)
        plus the ग्ं marker rendering. Vedic swara marks are placed so that
        they attach to the letter they accent in all five scripts.
    """
    if target not in TARGET_SCRIPTS:
        raise ValueError(f"target must be one of {TARGET_SCRIPTS}, got {target!r}")

    text = _preprocess_itrans(text)

    if ANUNASIKA_G_MARKER in text:
        glyph = _ANUNASIKA_G_BY_SCRIPT[target]
        parts = text.split(ANUNASIKA_G_MARKER)
        converted_parts = [
            _convert_and_postprocess_tamil(p) if target == "Tamil"
            else transliterate.process(SOURCE_SCHEME, target, p)
            for p in parts
        ]
        result = glyph.join(converted_parts)
    elif target == "Tamil":
        result = _convert_and_postprocess_tamil(text)
    else:
        result = transliterate.process(SOURCE_SCHEME, target, text)

    return _apply_danda(result) if danda else result


def run_demo() -> None:
    """Print the four built-in demonstration tables (see the --demo flag)."""
    # -----------------------------------------------------------------
    # DEMONSTRATION 1: one consonant from each of the 5 places of
    # articulation, across all 5 target scripts.
    # -----------------------------------------------------------------
    consonant_classes = {
        "Velars   (kaṇṭhya)":      ["ka", "kha", "ga", "gha", "~Na"],
        "Palatals (tālavya)":      ["cha", "Cha", "ja", "jha", "~na"],
        "Retroflexes (mūrdhanya)": ["Ta", "Tha", "Da", "Dha", "Na"],
        "Dentals  (dantya)":       ["ta", "tha", "da", "dha", "na"],
        "Labials  (oṣṭhya)":       ["pa", "pha", "ba", "bha", "ma"],
    }

    print("=" * 78)
    print("ITRANS -> DEVANAGARI / TAMIL / TELUGU / KANNADA / MALAYALAM")
    print("=" * 78)

    header = f"{'ITRANS':<8}" + "".join(f"{s:<14}" for s in TARGET_SCRIPTS)
    for class_name, syllables in consonant_classes.items():
        print(f"\n{class_name}")
        print("-" * len(class_name))
        print(header)
        for syl in syllables:
            row = f"{syl:<8}"
            for script in TARGET_SCRIPTS:
                row += f"{itrans_to_script(syl, script):<14}"
            print(row)

    # -----------------------------------------------------------------
    # DEMONSTRATION 2: full word/phrase examples across all 5 scripts.
    # -----------------------------------------------------------------
    print("\n" + "=" * 78)
    print("FULL WORD / PHRASE EXAMPLES")
    print("=" * 78)

    examples = ["dharma", "kR^iShNa", "yoga", "saMskRRitam", "bhagavad gItA", "namaste"]
    for word in examples:
        print(f"\n  ITRANS: {word}")
        for script in TARGET_SCRIPTS:
            print(f"    {script:<10} -> {itrans_to_script(word, script)}")

    # -----------------------------------------------------------------
    # DEMONSTRATION 3: ITRANS-99 vs ITRANS-2003 spelling equivalence.
    # -----------------------------------------------------------------
    print("\n" + "=" * 78)
    print("ITRANS-99 vs ITRANS-2003 SPELLING EQUIVALENCE (Tamil shown)")
    print("=" * 78)

    spelling_pairs = [
        ("kRRiShNa", "kR^iShNa"),    # 99 vs 2003: vocalic ṛ
        ("RRiShi", "R^iShi"),        # 99 vs 2003: independent vocalic ṛ
        ("viShNu", "vishhNu"),       # 2003 vs 99: retroflex ṣ
    ]
    for a, b in spelling_pairs:
        oa = itrans_to_script(a, "Tamil")
        ob = itrans_to_script(b, "Tamil")
        match = "✓ identical" if oa == ob else "✗ DIFFERS"
        print(f"  {a:<12} -> {oa:<14}  |  {b:<12} -> {ob:<14}   {match}")

    # -----------------------------------------------------------------
    # DEMONSTRATION 4: the 4 custom overrides, across all scripts where
    # each is relevant.
    # -----------------------------------------------------------------
    print("\n" + "=" * 78)
    print("CUSTOM OVERRIDE DEMONSTRATION")
    print("=" * 78)

    print("\nśa (श) -- native letter in every script, no override anywhere needed:")
    for script in TARGET_SCRIPTS:
        print(f"  {script:<10} shiva -> {itrans_to_script('shiva', script)}")

    print("\nVocalic-ṛ (ऋ) -- only Tamil needs the ௫ override, in both the "
          "independent and the matra position; the other 4 scripts have "
          "dedicated letters for each:")
    for script in TARGET_SCRIPTS:
        indep = itrans_to_script("RRiShi", script)
        matra = itrans_to_script("kRRiShNa", script)
        print(f"  {script:<10} RRiShi -> {indep:<8}  kRRiShNa -> {matra}")

    print("\nGeminated ga (ग्ग्) -- only Tamil collapses to ꣴ; "
          "the other 4 scripts render it as a normal, unambiguous conjunct:")
    for script in TARGET_SCRIPTS:
        print(f"  {script:<10} gga -> {itrans_to_script('gga', script)}")

    print("\nAnunasika-g marker 'g̃' (ग्ं) -- rendered natively in every script:")
    for script in TARGET_SCRIPTS:
        print(f"  {script:<10} sag\u0303ma -> {itrans_to_script('sag' + chr(0x0303) + 'ma', script)}")

    print("\nLong (neḍil) e/o in Tamil -- Sanskrit has no short e/o, but Tamil "
          "spells\nthe two differently, so every Tamil e/o is emitted long "
          "however the ITRANS\ninput spelled it. The other four scripts follow "
          "the input instead, so their\n'te' and 'tE' rows differ where "
          "Tamil's agree:")
    print(f"{'ITRANS':<10}" + "".join(f"{s:<14}" for s in TARGET_SCRIPTS))
    for syl in ["te", "tE", "t^e", "to", "tO", "t^o", "E", "O", "ai", "au"]:
        row = f"{syl:<10}"
        for script in TARGET_SCRIPTS:
            row += f"{itrans_to_script(syl, script):<14}"
        print(row)
    for a, b in (("dEva", "deva"), ("lOka", "loka"), ("kEna", "kena")):
        ta, tb = itrans_to_script(a, "Tamil"), itrans_to_script(b, "Tamil")
        print(f"  Tamil      {a:<8} -> {ta:<8} ({b} -> {tb}) "
              f"{'same' if ta == tb else 'DIFFERENT'}")

    print("\nShort input spellings, accepted so that a missing 'h' does not "
          "leave a stray Latin letter in the output. Each short spelling gives "
          "the same result as the explicit one aksharamukha wants:")
    for short, explicit in (("ca", "cha"), ("Ca", "Cha"),
                            ("candra", "chandra"), ("paSHca", "paShcha")):
        for script in ("Tamil", "Telugu"):
            got, want = (itrans_to_script(short, script),
                         itrans_to_script(explicit, script))
            print(f"  {script:<10} {short:<8} -> {got:<14} "
                  f"({explicit} -> {want}) "
                  f"{'same' if got == want else 'DIFFERENT'}")


    # -----------------------------------------------------------------
    # DEMONSTRATION 5: Vedic swaras (accent marks).
    # -----------------------------------------------------------------
    print("\n" + "=" * 78)
    print("VEDIC SWARA (ACCENT) DEMONSTRATION")
    print("=" * 78)

    print("\nThe ITRANS accent notations, and the Unicode mark each produces:")
    for notation, label, codepoint in [
        (r"\_",  "anudaatta (low tone), line below",   "U+0952"),
        (r"\`",  "anudaatta, alternate spelling",      "U+0952"),
        (r"\'",  "udaatta / svarita, line above",      "U+0951"),
        (r"\''", "double svarita, two lines above",    "U+1CDA"),
        (r'\"',  "double svarita, alternate spelling", "U+1CDA"),
    ]:
        print(f"  {notation:<6} {label:<38} {codepoint}")

    print("\nAccented syllables across all 5 scripts. Note that the mark "
          "attaches to the\nletter itself, not to the Tamil subscript digit:")
    print(f"{'ITRANS':<16}" + "".join(f"{s:<14}" for s in TARGET_SCRIPTS))
    for syl in [r"ka\_", r"ka\'", r"ga\_", r"gha\'", r"ga\''", r"de\_vii"]:
        row = f"{syl:<16}"
        for script in TARGET_SCRIPTS:
            row += f"{itrans_to_script(syl, script):<14}"
        print(row)

    print("\nA full accented Vedic line (the opening of the Ganapati prayer), "
          "including\nthe anunasika-g written the standard ITRANS way as "
          "'g.hM':")
    vedic_line = r"ga\_Naanaa\''M tvaa ga\_Napa\'tig.hM havaamahe"
    print(f"  ITRANS: {vedic_line}")
    for script in TARGET_SCRIPTS:
        print(f"    {script:<10} -> {itrans_to_script(vedic_line, script)}")

    print("\nVerse separators: in the four southern scripts '.' and '..' stay "
          "as ASCII\ndots by default and become the danda / double danda under "
          "--danda. Devanagari\nalready gets them from aksharamukha either way:")
    separated = r"hari\'H AUM .."
    print(f"  ITRANS: {separated}")
    for script in TARGET_SCRIPTS:
        plain = itrans_to_script(separated, script)
        withd = itrans_to_script(separated, script, danda=True)
        print(f"    {script:<10} -> {plain:<20} | --danda -> {withd}")

    print("\nIf a tone mark above looks like it is sitting on the FOLLOWING\n"
          "letter, that is the font, not the conversion. A mark can be\n"
          "correctly attached and still be drawn over its neighbour -- on\n"
          "macOS, Tamil Sangam MN does this to the anudaatta while placing the\n"
          "udaatta correctly, which is why only one of the two ever looks\n"
          "wrong. Three ways to check rather than guess:\n"
          "    itrans2unicode.py --inspect \"ka\\_viM\"    (what the data says)\n"
          "    check_swara_fonts.py --probe probe.html  (what your fonts draw)\n"
          "    itrans2unicode.py --fonts                (what to use instead)")


# ===========================================================================
# FONT RECOMMENDATIONS
# ===========================================================================
# Correct output is not the same as correct rendering, and the system default
# face is the wrong choice for four of the five scripts once accents are
# involved. Each entry below is (script, everyday, accented, on macOS, avoid):
#
#   everyday  plain transliteration, no swaras -- pick for legibility
#   accented  what to install when the text carries ॑ ॒ ᳚; these families ship
#             the marks AND anchor them to the script's letters
#   on macOS  the best of what is already on a stock install
#   avoid     covers the letters but misplaces or drops the marks
#
# The "on macOS" and "avoid" columns are measured, not recalled: they come from
# check_swara_fonts.py plus its --probe page on a stock macOS 15 install (see
# the "Fonts" section of README.md for the numbers). The "accented" column is a
# recommendation to verify locally after installing -- coverage moves between
# releases, and the same family name can mean different things per platform.
# Re-run check_swara_fonts.py -s <script> and trust that over this table.
_FONT_NOTES = (
    (
        "Devanagari",
        "Noto Sans Devanagari, Noto Serif Devanagari",
        "Sanskrit 2003, Siddhanta -- built for Vedic Sanskrit, and the only "
        "way to get ᳚ (U+1CDA)",
        "ITF Devanagari or Kohinoor Devanagari; both anchor ॑ and ॒",
        "Devanagari Sangam MN (the system default) for accented text",
    ),
    (
        "Tamil",
        "Noto Sans Tamil, Noto Serif Tamil",
        "Noto Sans Tamil, plus Noto Sans Bengali for the ৼ and a Vedic "
        "Extensions face for the ꣴ",
        "Arial Unicode MS -- places both ॑ and ॒ correctly",
        "Tamil Sangam MN and Grantha Sangam MN: they anchor ॑ but not ॒, so "
        "the anudatta alone slides onto the next letter",
    ),
    (
        "Telugu",
        "Noto Sans Telugu, Noto Serif Telugu",
        "Noto Sans Telugu",
        "Arial Unicode MS -- the only stock face that carries ॑ and ॒ at all",
        "Telugu Sangam MN / Telugu MN for accented text: no tone marks, so "
        "every one of them falls back to another font and loses its anchor",
    ),
    (
        "Kannada",
        "Noto Sans Kannada (bundled with macOS)",
        "Noto Sans Kannada -- carries ॑ ॒ ᳚ and anchors all three",
        "Noto Sans Kannada; nothing to install",
        "nothing -- Kannada is the one script that works out of the box",
    ),
    (
        "Malayalam",
        "Noto Sans Malayalam; Rachana or Meera for traditional orthography",
        "Noto Sans Malayalam",
        "Arial Unicode MS -- the only stock face that carries ॑ and ॒ at all",
        "Malayalam Sangam MN / Malayalam MN for accented text: no tone marks, "
        "so they all fall back and lose their anchor",
    ),
)

_FONT_INTRO = """\
Vedic tone marks are the hard part. ॑ (U+0951) and ॒ (U+0952) live in the
Devanagari block and ᳚ (U+1CDA) in Vedic Extensions, so on the four southern
scripts every one of them is a mark borrowed from another block -- which is
exactly the case fonts are least likely to have anchored. A font can carry the
glyph, draw it, and still put it over the NEXT letter.

Two independent things therefore have to be true of your font: it must contain
the mark, and it must position that mark against the letters of your script.
"""

_FONT_OUTRO = """\
The stock-macOS rows are measured with check_swara_fonts.py and its --probe
page, not recalled. Re-measure on your own machine rather than trusting any
list, this one included:

    check_swara_fonts.py -s Tamil            which fonts pair which marks
    check_swara_fonts.py --probe probe.html  what they actually draw

The double svarita ᳚ is the standing gap: outside Kannada, no font on a stock
macOS install has the glyph alongside these scripts at all, so it always falls
back and always lands wrong until you install a face with Vedic Extensions
coverage. A terminal set to a programming font falls back for every one of
these marks, so the terminal is the worst place to judge placement.
"""


def print_font_notes() -> None:
    """Print the per-script font recommendations (see the --fonts flag)."""
    print("=" * 78)
    print("FONTS FOR THE OUTPUT")
    print("=" * 78)
    print()
    print(_FONT_INTRO)
    for script, everyday, accented, on_macos, avoid in _FONT_NOTES:
        print(script)
        for label, value in (
            ("everyday", everyday),
            ("accented", accented),
            ("on macOS", on_macos),
            ("avoid", avoid),
        ):
            # Hanging indent so a long entry still fits an 78-column terminal.
            print(textwrap.fill(
                value, width=78,
                initial_indent=f"  {label:<10}", subsequent_indent=" " * 12,
            ))
        print()
    print(_FONT_OUTRO)


# ===========================================================================
# COMMAND-LINE INTERFACE
# ===========================================================================

_EPILOG = """\
examples:
  # convert a word to a single script
  itrans2unicode.py -s Telugu "kR^iShNa"

  # all five scripts at once, labelled
  itrans2unicode.py -a "bhagavad gItA"

  # the Devanagari reference rendering
  itrans2unicode.py -s Devanagari "bhagavad gItA"

  # read from a file, write the result to another
  itrans2unicode.py -s Tamil -f hymn.txt -o hymn.tamil.txt

  # read from stdin (pipe or heredoc)
  echo "namaste" | itrans2unicode.py -s Malayalam

  # a Vedic text with swaras and danda verse separators
  itrans2unicode.py -s Telugu --danda -f ganapati.itrans.txt

  # print the built-in demonstration tables
  itrans2unicode.py --demo

  # check which letter each tone mark actually attached to
  itrans2unicode.py --inspect "ka\\_viM"

  # which font to display the output in, per script
  itrans2unicode.py --fonts

input notes:
  Both ITRANS conventions are accepted and may be mixed freely: ITRANS-99
  "kRRiShNa" and ITRANS-2003 "kR^iShNa" produce identical output.

  Vedic swaras use the standard ITRANS accent notation, and carry through to
  every target script:
      \\_  or  \\`     anudaatta (low tone)     line below the letter
      \\'             udaatta / svarita        line above the letter
      \\'' or  \\"     double svarita           two lines above
  e.g.  ga\\_Napa\\'ti

  The short spellings of the palatal and retroflex series are accepted, since
  the "h" that aksharamukha wants is often left out in real e-texts:
      bare "c"  -> ca  (cha)     "candra" == "chandra"
      bare "C"  -> cha (chha)    "Ca"     == "Cha" == "chha"
      bare "S"  -> retroflex sha "jyeSTha" == "jyeShTha"
  An uppercase "H" after c/C/s/S is treated as a shift-key slip rather than a
  visarga, so "paSHca" == "paShcha". A letter already followed by an "h" is
  never touched, so "cha" still means ca and "Cha"/"chha" still mean cha.

  For the anunasika-g sound (g + virama + anusvara), which no romanization
  scheme can otherwise express, type either the standard ITRANS spelling
  "g.hM" or the marker "g" + U+0303 COMBINING TILDE.

  If a tone mark looks like it landed on the following letter, check the data
  before suspecting the conversion: --inspect names the letter each mark
  attached to, independently of any font. Fonts are usually the culprit -- on
  macOS, Tamil Sangam MN draws the anudaatta about two-thirds of a letter to
  the right while placing the udaatta correctly. check_swara_fonts.py reports
  which installed fonts can position these marks, and its --probe option
  measures what actually renders.

fonts:
  The system default face is the wrong choice for four of the five scripts once
  accents are involved. --fonts prints a per-script recommendation, including
  which stock macOS faces to avoid and why.

authors:
  Shyam Kumar Sundarakumar <shyamkumar.s@gmail.com> -- developer
  Claude (Anthropic) -- co-developer

license:
  MIT. Copyright (c) 2026 Shyam Kumar Sundarakumar. See the LICENSE file.
"""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="itrans2unicode.py",
        description=(
            "Transliterate ITRANS (99 or 2003) text into Devanagari, Tamil, "
            "Telugu, Kannada, or Malayalam. Devanagari is the reference "
            "rendering and needs no special handling; Tamil output uses the "
            "TamilSubScript convention plus custom overrides for vocalic r, "
            "geminated ga, and anunasika-g, and emits e/o as the long nedil "
            "vowels whichever ITRANS spelling the input used."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "text",
        nargs="*",
        help="ITRANS text to convert; multiple arguments are joined with spaces. "
             "Omit to read from --file, or from stdin when it is piped.",
    )
    parser.add_argument(
        "-s", "--script",
        choices=TARGET_SCRIPTS,
        default="Tamil",
        help="target script (default: %(default)s)",
    )
    parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="convert to all five target scripts, labelling each line",
    )
    parser.add_argument(
        "-f", "--file",
        metavar="PATH",
        help="read ITRANS input from PATH ('-' means stdin) instead of arguments",
    )
    parser.add_argument(
        "-o", "--output",
        metavar="PATH",
        help="write output to PATH instead of stdout",
    )
    parser.add_argument(
        "--danda",
        action="store_true",
        help="render a standalone '.' / '..' as the danda । / double danda ॥ "
             "instead of leaving ASCII dots (useful for Vedic verse text). "
             "No-op for Devanagari, which already gets them",
    )
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="instead of plain output, report which letter each combining mark "
             "attached to, with codepoints. Use this to check a tone mark that "
             "LOOKS misplaced on screen: fonts covering both a southern script "
             "and the Vedic marks are rare, and a mark the font lacks renders "
             "displaced even when it is on the correct letter.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="print the built-in demonstration tables and exit",
    )
    parser.add_argument(
        "--fonts",
        action="store_true",
        help="print the per-script font recommendations and exit -- which face "
             "to display each script in, which stock macOS faces misplace the "
             "tone marks, and what to install for accented text",
    )
    parser.add_argument(
        "--list-scripts",
        action="store_true",
        help="print the supported target scripts and exit",
    )
    return parser


def _read_input(args: argparse.Namespace, parser: argparse.ArgumentParser) -> str:
    """Resolve the input text from positional args, --file, or stdin."""
    if args.text and args.file:
        parser.error("give either positional text or --file, not both")
    if args.text:
        return " ".join(args.text)
    if args.file and args.file != "-":
        try:
            with open(args.file, encoding="utf-8") as handle:
                return handle.read()
        except OSError as exc:
            parser.error(f"cannot read {args.file}: {exc}")
    if args.file == "-" or not sys.stdin.isatty():
        return sys.stdin.read()
    parser.error("no input given; pass text, use --file, pipe stdin, or try --demo")


# ===========================================================================
# ATTACHMENT INSPECTOR
# ===========================================================================
# Vedic tone marks on southern scripts are badly served by fonts (see the
# _SWARA_CLASS notes), so a mark that IS on the right letter can still look
# like it is sitting on the next one. That makes "is the output wrong, or is
# my font wrong?" a question you cannot answer by looking. --inspect answers
# it from the codepoints instead.
#
# The rule it applies is the whole of what determines attachment: a combining
# mark attaches to the nearest preceding non-mark character. So we group the
# string into <base><marks...> runs and print the base each mark landed on.
# (This is deliberately narrower than full UAX #29 cluster segmentation --
# it is not trying to model conjuncts, only mark ownership.)
_ATTACHING_CATEGORIES = frozenset({"Mn", "Mc", "Me"})


def _attaches_to_previous(ch: str) -> bool:
    """True if ch is a combining mark, or a modifier letter we emit as one."""
    if unicodedata.category(ch) in _ATTACHING_CATEGORIES:
        return True
    # U+02BC MODIFIER LETTER APOSTROPHE is spacing (Lm), but we emit it as the
    # Tamil anusvara/aytham marker, i.e. as part of the akshara before it.
    return ch == "ʼ"


def _group_by_base(text: str):
    """Yield (base, [attached marks]) pairs in order."""
    groups = []
    for ch in text:
        if groups and _attaches_to_previous(ch):
            groups[-1][1].append(ch)
        else:
            groups.append((ch, []))
    return groups


def _describe(ch: str) -> str:
    return f"U+{ord(ch):04X}  {unicodedata.name(ch, '<unnamed>')}"


def inspect_output(source: str, script: str, danda: bool = False) -> str:
    """Render a per-letter attachment report for one line of ITRANS input."""
    converted = itrans_to_script(source, script, danda)
    lines = [f"{script}: {converted}", ""]
    for base, marks in _group_by_base(converted):
        if base == " ":
            lines.append("  (space)")
            continue
        lines.append(f"  {base}{''.join(marks)}".ljust(12) + _describe(base))
        for mark in marks:
            note = ""
            if mark in _SWARA_MARKS:
                note = f"   <-- tone mark, attached to {base!r}"
            lines.append(" " * 12 + _describe(mark) + note)
    return "\n".join(lines)


def _convert(text: str, args: argparse.Namespace) -> str:
    """Convert text line by line, preserving the original line structure."""
    # Drop the single trailing newline that files and pipes normally end with,
    # so it doesn't become a spurious empty final line. Interior blank lines
    # are still preserved verbatim.
    if text.endswith("\n"):
        text = text[:-1]

    out = []
    for line in text.split("\n"):
        if not line.strip():
            out.append(line)
            continue
        if args.inspect:
            scripts = TARGET_SCRIPTS if args.all else (args.script,)
            for script in scripts:
                out.append(inspect_output(line, script, args.danda))
                out.append("")
            continue
        if args.all:
            for script in TARGET_SCRIPTS:
                out.append(
                    f"{script:<10} {itrans_to_script(line, script, args.danda)}"
                )
        else:
            out.append(itrans_to_script(line, args.script, args.danda))
    return "\n".join(out)


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.list_scripts:
        for script in TARGET_SCRIPTS:
            print(script)
        return 0

    if args.fonts:
        print_font_notes()
        return 0

    if args.demo:
        run_demo()
        return 0

    result = _convert(_read_input(args, parser), args)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(result if result.endswith("\n") else result + "\n")
        except OSError as exc:
            parser.error(f"cannot write {args.output}: {exc}")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
