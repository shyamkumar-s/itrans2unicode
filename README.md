# itrans2unicode

Transliterate **ITRANS** romanization (either the ITRANS-99 or the ITRANS-2003
convention, freely mixed) into **Devanagari**, **Tamil**, **Telugu**,
**Kannada**, or **Malayalam** Unicode.

Built on [aksharamukha](https://github.com/virtualvinodh/aksharamukha), with a
handful of hand-built overrides that make Tamil output able to represent
Sanskrit sounds the Tamil script does not natively distinguish.

```console
$ python itrans2unicode.py -a "bhagavad gItA"
Devanagari भगवद् गीता
Tamil      ப₄க₃வத்₃ கீ₃தா
Telugu     భగవద్ గీతా
Kannada    ಭಗವದ್ ಗೀತಾ
Malayalam  ഭഗവദ് ഗീതാ
```

For a 60-second setup, see [QUICK_START.md](QUICK_START.md).

---

## Contents

- [Requirements](#requirements)
- [Install](#install)
- [Command-line usage](#command-line-usage)
- [Library usage](#library-usage)
- [Input conventions](#input-conventions)
- [Vedic swaras](#vedic-swaras)
- [How each script is handled](#how-each-script-is-handled)
  - [Tamil e and o are always long](#tamil-e-and-o-are-always-long)
- [The four custom overrides](#the-four-custom-overrides)
- [Fonts](#fonts)
  - [The best font for each script](#the-best-font-for-each-script)
  - [What the output needs beyond the letters](#what-the-output-needs-beyond-the-letters)
  - [When a tone mark looks like it is on the wrong letter](#when-a-tone-mark-looks-like-it-is-on-the-wrong-letter)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)
- [License](#license)

---

## Requirements

- **Python 3.8 – 3.11**
- `aksharamukha` (see `requirements.txt`)

`check_swara_fonts.py`, the optional font diagnostic described under
[Fonts](#fonts), additionally needs `fonttools`.
It does not import `aksharamukha` and runs independently of the converter, so
it works on any Python version:

```bash
pip install fonttools
```

> [!IMPORTANT]
> **Python 3.12+ does not work.** `aksharamukha` 2.3 — the current release —
> contains `from ast import Str` in `PreProcess.py`, and `ast.Str` was removed
> from the standard library in Python 3.12. Importing it on 3.12 or newer fails
> with `ImportError: cannot import name 'Str' from 'ast'`. Use Python 3.11 or
> older until upstream fixes this. See
> [Troubleshooting](#troubleshooting) for the exact error and workarounds.
>
> The `.venv/` currently checked into this directory is built on Python 3.14 and
> is therefore **non-functional**; recreate it as shown below.

## Install

```bash
# create a 3.11 (or older) virtualenv
python3.11 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Verify:

```bash
python itrans2unicode.py --demo
```

`aksharamukha` emits a couple of harmless `SyntaxWarning: "is" with a literal`
warnings from its own source on first import. Silence them with
`PYTHONWARNINGS=ignore` if they get in the way.

## Command-line usage

```
usage: itrans2unicode.py [-h] [-s {Devanagari,Tamil,Telugu,Kannada,Malayalam}]
                         [-a] [-f PATH] [-o PATH] [--danda] [--inspect]
                         [--demo] [--fonts] [--list-scripts]
                         [text ...]
```

| Option | Meaning |
| --- | --- |
| `text ...` | ITRANS text to convert; multiple arguments are joined with spaces |
| `-s`, `--script` | Target script — `Devanagari`, `Tamil` (default), `Telugu`, `Kannada`, `Malayalam` |
| `-a`, `--all` | Convert to all five scripts, labelling each output line |
| `-f`, `--file PATH` | Read input from `PATH` (`-` means stdin) instead of arguments |
| `-o`, `--output PATH` | Write to `PATH` instead of stdout |
| `--danda` | Render a standalone `.` / `..` as danda `।` / double danda `॥`. A no-op for Devanagari, which already gets them |
| `--inspect` | Report which letter each combining mark attached to, with codepoints, instead of plain output — see [When a tone mark looks like it is on the wrong letter](#when-a-tone-mark-looks-like-it-is-on-the-wrong-letter) |
| `--demo` | Print the built-in demonstration tables and exit |
| `--fonts` | Print the per-script font recommendations and exit — see [Fonts](#fonts) |
| `--list-scripts` | Print the supported target scripts and exit |
| `-h`, `--help` | Full help, including examples and input notes |

Input is read from positional arguments, or `--file`, or piped stdin — in that
order of precedence. Passing both positional text and `--file` is an error.
Multi-line input is converted **line by line**, so line structure and blank
lines are preserved.

### Examples

Single script (Tamil is the default):

```console
$ python itrans2unicode.py "kR^iShNa"
க்௫ஷ்ண

$ python itrans2unicode.py -s Telugu "kR^iShNa"
కృష్ణ

$ python itrans2unicode.py -s Devanagari "kR^iShNa"
कृष्ण
```

All five at once:

```console
$ python itrans2unicode.py -a "saMskRRitam"
Devanagari संस्कृतम्
Tamil      ஸம்ʼஸ்க்௫தம்
Telugu     సంస్కృతం
Kannada    ಸಂಸ್ಕೃತಂ
Malayalam  സംസ്കൃതം
```

Whole files:

```bash
python itrans2unicode.py -s Tamil -f hymn.itrans.txt -o hymn.tamil.txt
```

Pipelines:

```console
$ echo "namaste" | python itrans2unicode.py -s Malayalam
നമസ്തേ
```

An accented Vedic text, with verse separators turned into danda:

```console
$ python itrans2unicode.py -s Telugu --danda -f ganapati.itrans.txt
ఓం గ॒ణానాం᳚ త్వా గ॒ణప॑తిగ్ం హవామహే క॒విం క॑వీ॒నాము॑ప॒మశ్ర॑వస్తమం ।
```

## Library usage

The module is importable; the CLI is a thin wrapper over one function.

```python
from itrans2unicode import itrans_to_script, TARGET_SCRIPTS, ANUNASIKA_G_MARKER

itrans_to_script("dharma", "Devanagari")       # 'धर्म'
itrans_to_script("dharma", "Telugu")           # 'ధర్మ'
itrans_to_script("dharma", "Tamil")            # 'த₄ர்ம'

itrans_to_script(r"ga\_Napa\'ti", "Telugu")    # 'గ॒ణప॑తి'   — swaras included
itrans_to_script("hariH ..", "Telugu", danda=True)   # 'హరిః ॥'

TARGET_SCRIPTS      # ('Devanagari', 'Tamil', 'Telugu', 'Kannada', 'Malayalam')
ANUNASIKA_G_MARKER  # 'g̃'  (g + U+0303)
```

`itrans_to_script(text, target, danda=False)` raises `ValueError` if `target` is
not one of `TARGET_SCRIPTS`. Use raw strings (`r"..."`) for accented input so
Python doesn't eat the backslashes.

Also public: `run_demo()` prints the demonstration tables, `print_font_notes()`
prints the [font recommendations](#fonts), and `main(argv=None)` runs the CLI
programmatically and returns an exit code.

## Input conventions

`aksharamukha`'s single `Itrans` source scheme reconciles both major ITRANS
conventions, so **you can mix the two spellings freely and get identical
output**:

| Sound | ITRANS-99 | ITRANS-2003 |
| --- | --- | --- |
| vocalic ṛ (ऋ) | `RRi` | `R^i` |
| vocalic ṝ (ॠ) | `RRI` | `R^I` |
| retroflex ṣ (ष) | `Sh` / `shh` | `Sh` |
| velar nasal ṅ (ङ) | `.N` | `~N` |

This is verified, not assumed — `--demo` includes an equivalence check:

```
kRRiShNa     -> க்௫ஷ்ண          |  kR^iShNa     -> க்௫ஷ்ண           ✓ identical
RRiShi       -> ௫ஷி             |  R^iShi       -> ௫ஷி              ✓ identical
viShNu       -> விஷ்ணு          |  vishhNu      -> விஷ்ணு           ✓ identical
```

> [!NOTE]
> `.N` is **not** ṅa in either convention — it is the anusvāra-style nasal. Use
> `~N` for ङ.

### Spellings normalised on input

`aksharamukha` spells the palatal affricate and the retroflex sibilant with an
explicit `h`, and passes any other spelling straight through — so a shorter
spelling ends up in the output as a stray Latin letter next to an unattached
independent vowel (`ca` → `cஅ`, `viSNu` → `விSணு`). Real Vedic e-texts use the
short spellings constantly, so they are rewritten before conversion:

| Spelling | Read as | Note |
| --- | --- | --- |
| bare `c` | ca (च) | `ca` = `cha`, `candra` = `chandra`, `vacana` = `vachana`. |
| bare `C` | cha (छ) | `Ca` = `Cha` = `chha`. |
| bare `S` | retroflex ṣ (ष) | `jyeSTha` = `jyeShTha`, `viSNu` = `viShNu`. |
| `cH` `CH` `sH` `SH` | as if lowercase `h` | An uppercase `H` after these letters is treated as a shift-key accident, not a visarga: `paSHca` = `paShcha`, `sHa` = `sha`. |
| `g.hM` | anunasika-g (ग्ं) | `.h` is the explicit-virāma marker and `M` the anusvāra, so this is the same sound as the `g̃` marker — see [The four custom overrides](#the-four-custom-overrides). `g.h.n` and `g.h.m` work too. |

Each rule fires only on a letter that is **not** already followed by an `h`, so
no spelling that worked before can change meaning. `cha` still means च, and
`Cha` and `chha` still mean छ.

> [!NOTE]
> Two consequences worth knowing. A literal Latin `c`, `C` or `S` will not
> survive into the output — that was never usable anyway, since every other
> Latin letter is transliterated too. And if one of your sources uses `SH` for
> श rather than ष, that reading is the opposite of the rule above; the `s`/`S`
> distinction is what carries the meaning here.

## Vedic swaras

Vedic accents are written with the standard ITRANS accent notation and carry
through to all five target scripts. Nothing needs enabling.

| ITRANS | Accent | Unicode | Renders as |
| --- | --- | --- | --- |
| `\_` or `` \` `` | anudātta (low tone) | U+0952 `DEVANAGARI STRESS SIGN ANUDATTA` | a line below the letter |
| `\'` | udātta / svarita | U+0951 `DEVANAGARI STRESS SIGN UDATTA` | a line above the letter |
| `\''` or `\"` | double (dīrgha) svarita | U+1CDA `VEDIC TONE DOUBLE SVARITA` | two lines above |

```console
$ python itrans2unicode.py -a "ga\_Napa\'ti"
Devanagari ग॒णप॑ति
Tamil      க॒₃ணப॑தி
Telugu     గ॒ణప॑తి
Kannada    ಗ॒ಣಪ॑ತಿ
Malayalam  ഗ॒ണപ॑തി
```

From a shell, quote the input (`"..."`) so the backslashes reach the script;
from Python, use a raw string (`r"ga\_Napa\'ti"`).

### Why the output is Devanagari codepoints in every script

U+0951 and U+0952 live in the Devanagari block, but Unicode intends them for
use **across** Indic scripts — there is no Tamil, Telugu, Kannada, or Malayalam
equivalent to map them onto. So the same codepoints are the correct output for
all five, and that is what you get. On the Devanagari path they are simply the
block's own marks; the southern scripts borrow them.

That borrowing is invisible in the data and very visible on screen — it is the
whole reason [Fonts](#fonts) is the longest section of this README.

### The one thing Tamil needs

Devanagari, Telugu, Kannada, and Malayalam need no extra work: the mark is
emitted at the end of the akshara, stays inside the syllable's grapheme cluster,
and so renders on the letter.

Tamil is different, because its aspirated and voiced stops are spelled
`<letter><subscript digit>`. A subscript digit is a **spacing** character
(`General_Category=No`), so it *ends* the Tamil grapheme cluster — and a
combining mark placed after it attaches to the digit rather than to the letter.
`aksharamukha`'s default placement therefore hangs the tone line under the tiny
`₃`:

| | Codepoints | UAX #29 clusters | Result |
| --- | --- | --- | --- |
| Default | `க` `₃` `॒` | `[க]` `[₃॒]` | mark on the **digit** ✗ |
| Fixed | `க` `॒` `₃` | `[க॒]` `[₃]` | mark on the **letter** ✓ |

`_relocate_tamil_swaras` swaps the pair, so `ga\_` gives `க॒₃`. Syllables
without a subscript digit were already correct and are left alone.

### Verse separators

ITRANS writes verse separators as a lone `.` (danda) and `..` (double danda).
`aksharamukha` converts these on the Devanagari path but leaves them as ASCII
dots for the four southern scripts, which leaves stray full stops in a converted
Vedic text. Pass `--danda` (or `danda=True`) to get `।` and `॥` instead:

```console
$ python itrans2unicode.py -s Telugu "hari\'H AUM .."
హరిః॑ ఓం ..

$ python itrans2unicode.py -s Telugu --danda "hari\'H AUM .."
హరిః॑ ఓం ॥
```

It is off by default so existing behaviour is unchanged. Only a `.` or `..`
standing alone between whitespace is touched, so ITRANS markers that contain a
dot (`.h`, `.n`, `~N`) are unaffected. For Devanagari the flag changes nothing —
`aksharamukha` has already replaced the dots, so there is nothing left to match.

### A worked example

Running the opening of the Ganapati prayer (Ṛgveda 2.23.1) through all five
scripts:

```console
$ python itrans2unicode.py -a --danda \
    "AUM ga\_Naanaa\''M tvaa ga\_Napa\'tig.hM havaamahe ."
Devanagari ॐ ग॒णानां᳚ त्वा ग॒णप॑तिग्ं हवामहे ।
Tamil      ௐ க॒₃ணானாம்᳚ʼ த்வா க॒₃ணப॑திৼ ஹவாமஹே ।
Telugu     ఓం గ॒ణానాం᳚ త్వా గ॒ణప॑తిగ్ం హవామహే ।
Kannada    ಓಂ ಗ॒ಣಾನಾಂ᳚ ತ್ವಾ ಗ॒ಣಪ॑ತಿಗ್ಂ ಹವಾಮಹೇ ।
Malayalam  ഓം ഗ॒ണാനാം᳚ ത്വാ ഗ॒ണപ॑തിഗ്ം ഹവാമഹേ ।
```

The Devanagari line doubles as a check on the other four: it is the rendering
these texts are normally published in, so if a southern-script line looks wrong,
compare it against that row before suspecting the conversion.

Note `g.hM` → `ৼ` in Tamil and `గ్ం`/`ಗ್ಂ`/`ഗ്ം` natively elsewhere, and the
double svarita on `naanaa\''M`.

## How each script is handled

Devanagari needs nothing at all. It is the script Sanskrit is normally written
in, and `Itrans` → `Devanagari` is `aksharamukha`'s home ground — the accents,
the danda punctuation and every conjunct come out right unassisted. It is
included as the **reference rendering**: the row to compare against when a
southern-script output looks doubtful.

Telugu, Kannada, and Malayalam descend from scripts that historically wrote the
full Sanskrit varga system, so each has a dedicated letter for all four stops in
every row (ka/kha/ga/gha, ca/cha/ja/jha, …), for śa, and for both the
independent vowel ऋ and its attached mātrā. `aksharamukha` converts these
directly and correctly with **zero extra work** too.

The Tamil script, by contrast, historically merged all four stops in a row into
a single letter, since Tamil phonology doesn't distinguish them. Writing
Sanskrit accurately in Tamil therefore needs the **numeric-subscript
convention** (`aksharamukha`'s `TamilSubScript` post-option) plus three
hand-built overrides. Tamil's vowels need one rule of their own as well — see
[Tamil e and o are always long](#tamil-e-and-o-are-always-long) below.

Subscript digits mark the members of each varga row that Tamil has no separate
letter for:

| ITRANS | Devanagari | Tamil | Telugu | Kannada | Malayalam |
| --- | --- | --- | --- | --- | --- |
| `ka` | क | க | క | ಕ | ക |
| `kha` | ख | க**₂** | ఖ | ಖ | ഖ |
| `ga` | ग | க**₃** | గ | ಗ | ഗ |
| `gha` | घ | க**₄** | ఘ | ಘ | ഘ |
| `~Na` | ङ | ங | ఙ | ಙ | ങ |

The same `₂`/`₃`/`₄` pattern applies to the palatal, retroflex, dental, and
labial rows. Run `--demo` for the complete five-row table.

### Tamil e and o are always long

Sanskrit has exactly one `e` and one `o`, and both are long. Devanagari's short
`ऎ`/`ऒ` exist only as an add-on for writing Dravidian languages, so `ते` and
`तॆ` are two spellings of the *same* Sanskrit syllable — there is nothing to
choose between them. Tamil is not like that. Its short/long (kuṟil/neḍil)
distinction is phonemic and changes the word: `தென்` *then* against `தே` *thē*.

`aksharamukha` reads the ITRANS spellings as a contrast — `e`/`o` give the long
`ே`/`ோ`, but `E`/`O` (and `^e`/`^o`) give the **short** `ெ`/`ொ`. Since ITRANS
uses capitals for the long `A`/`I`/`U`, an e-text that writes `tE` for an
ordinary long `e` is doing something natural, and would silently come out as a
different Tamil syllable. Because no Sanskrit source can *need* the short
vowel, Tamil output is lengthened unconditionally rather than guessed at:

| ITRANS | Devanagari | Tamil | Telugu | Kannada | Malayalam |
| --- | --- | --- | --- | --- | --- |
| `te` | ते | தே | తే | ತೇ | തേ |
| `tE` | तॆ | தே | తె | ತೆ | തെ |
| `to` | तो | தோ | తో | ತೋ | തോ |
| `tO` | तॊ | தோ | తొ | ತೊ | തൊ |

Both the independent letters (`எ`→`ஏ`, `ஒ`→`ஓ`) and the vowel signs
(`ெ`→`ே`, `ொ`→`ோ`) are mapped up, so `dEva` = `deva` = `தே₃வ` and
`lOka` = `loka` = `லோக`. `ai` (`ஐ`) and `au` (`ஔ`) are single codepoints of
their own and are never touched.

Note that this is Tamil-only. Telugu, Kannada and Malayalam have the same
short/long distinction, but they are left following the input spelling, as the
`tE`/`tO` rows above show.

## The four custom overrides

Three are Tamil-only; the fourth applies to every script.

### 1. Vocalic ṛ (ऋ) → `௫`

`aksharamukha` renders vocalic ṛ as the digraph `ருʼ` — literally `ru` plus a
modifier apostrophe — in **both** positions: as the independent vowel
(`RRiShi` → `ருʼஷி`) and as the mātrā on a consonant (`kRRiShNa` → `க்ருʼஷ்ண`).
Both are replaced with the single glyph `௫` (U+0BEB, Tamil digit five,
repurposed), so the mātrā keeps only its preceding virama.

```
independent   Tamil  RRiShi   -> ௫ஷி      Devanagari  ऋषि      Telugu  ఋషి      Kannada  ಋಷಿ      Malayalam  ഋഷി
mātrā         Tamil  kRRiShNa -> க்௫ஷ்ண    Devanagari  कृष्ण    Telugu  కృష్ణ    Kannada  ಕೃಷ್ಣ    Malayalam  കൃഷ്ണ
```

The other four scripts have dedicated letters for both forms, so they need no
override.

### 2. Geminated `ga` + `ga` (ग्ग्) → `ꣴ`

The default two-letter Tamil spelling is collapsed into the single Vedic
ligature `ꣴ` (U+A8F4). Any vowel sign that fell between the two letters is
preserved.

```
Tamil  gga -> ꣴ         Devanagari  ग्ग    Telugu  గ్గ    Kannada  ಗ್ಗ    Malayalam  ഗ്ഗ
```

### 3. śa (श) — no override needed anywhere

Listed for completeness: every one of the five scripts has a native letter, so
nothing is patched.

```
Tamil  shiva -> ஶிவ     Devanagari  शिव    Telugu  శివ    Kannada  ಶಿವ    Malayalam  ശിവ
```

### 4. The anunasika-g marker `g̃` (ग्ं) — all scripts

No romanization scheme — IAST, ITRANS, or otherwise — can write a bare `g`
carrying an anusvāra with no vowel between them, because anusvāra normally only
ever follows a vowel. So this project defines a **custom input marker**: type an
ordinary `g` followed by U+0303 COMBINING TILDE (`g̃`) anywhere you need that
sound.

Each target script renders it its own way:

| Script | Rendering | Why |
| --- | --- | --- |
| Devanagari | `ग्ं` | native consonant + virāma + anusvāra |
| Tamil | `ৼ` (U+09FC, Bengali Vedic anusvāra) | Tamil has no native way to write it; a glyph is borrowed |
| Telugu | `గ్ం` | native consonant + virāma + anusvāra |
| Kannada | `ಗ್ಂ` | native consonant + virāma + anusvāra |
| Malayalam | `ഗ്ം` | native consonant + virāma + anusvāra |

```console
$ python itrans2unicode.py -a "sag̃ma"
Devanagari सग्ंम
Tamil      ஸৼம
Telugu     సగ్ంమ
Kannada    ಸಗ್ಂಮ
Malayalam  സഗ്ംമ
```

Only `g` is covered, matching what was specifically requested. To support other
consonants, add entries to `_ANUNASIKA_G_BY_SCRIPT` following the same
`<consonant><virama><anusvara>` pattern and extend the marker handling.

## Fonts

Correct output is not the same as correct rendering, and **the system default
face is the wrong choice for four of the five scripts** once accents are
involved. `python itrans2unicode.py --fonts` prints the summary below at any
time.

Two independent things have to be true of your font:

1. it contains the mark (the codepoint is in its `cmap`), and
2. it **positions** that mark against the letters of your script.

Miss (1) and the renderer substitutes the mark from some other font, losing the
attachment entirely. Miss (2) and the mark is drawn at a default offset — which,
for a mark meant to sit over a letter, usually means over the *next* letter.

### The best font for each script

| Script | Everyday text | Accented (Vedic) text | Best on a stock macOS install | Avoid for accented text |
| --- | --- | --- | --- | --- |
| **Devanagari** | Noto Sans / Noto Serif Devanagari | **Sanskrit 2003** or **Siddhanta** — built for Vedic Sanskrit, and the only way to get `᳚` | **ITF Devanagari** or **Kohinoor Devanagari** (both anchor `॑` and `॒`) | Devanagari Sangam MN — the system default; carries the marks unanchored |
| **Tamil** | Noto Sans / Noto Serif Tamil | Noto Sans Tamil, **plus** Noto Sans Bengali for `ৼ` and a Vedic Extensions face for `ꣴ` | **Arial Unicode MS** — places both `॑` and `॒` correctly | **Tamil Sangam MN**, Grantha Sangam MN — they anchor `॑` but not `॒`, so the anudātta alone slides right |
| **Telugu** | Noto Sans / Noto Serif Telugu | Noto Sans Telugu | **Arial Unicode MS** — the only stock face carrying `॑` `॒` at all | Telugu Sangam MN, Telugu MN — no tone marks, so every one falls back |
| **Kannada** | Noto Sans Kannada *(bundled with macOS)* | **Noto Sans Kannada** — carries `॑` `॒` `᳚` and anchors all three | Noto Sans Kannada; nothing to install | — Kannada is the one script that works out of the box |
| **Malayalam** | Noto Sans Malayalam; Rachana or Meera for traditional orthography | Noto Sans Malayalam | **Arial Unicode MS** — the only stock face carrying `॑` `॒` at all | Malayalam Sangam MN, Malayalam MN — no tone marks, so they all fall back |

> [!NOTE]
> The two macOS columns are **measured**, not recalled — they come from
> `check_swara_fonts.py` and its `--probe` page on a stock macOS 15 install.
> The "accented" column is a recommendation to verify locally after installing:
> coverage moves between releases, and the same family name can mean different
> things on different platforms. Re-run `check_swara_fonts.py -s <script>` and
> trust that over this table.

Kannada is the outlier for a simple reason: macOS bundles `NotoSansKannada.ttc`
in `/System/Library/Fonts`, and the Noto Indic fonts are built with `U+0951`,
`U+0952` and `U+1CDA` anchored to the script's letters. No equivalent Noto face
ships for Devanagari, Tamil, Telugu or Malayalam — which is exactly why those
four need something installed. Installing the matching **Noto Sans _Script_**
family is the single best move for any of them.

### What the output needs beyond the letters

Even without accents, some of the output uses characters ordinary system fonts
don't cover:

- `ꣴ` (U+A8F4, Tamil geminated ga) is in the **Vedic Extensions** block.
- `ৼ` (U+09FC, Tamil anunāsika-g) is a **Bengali** character used inside Tamil
  text, so a Tamil-only font won't have it.
- `₂ ₃ ₄` subscript digits and the `ʼ` modifier letter apostrophe (both Tamil)
  need a font with reasonable Latin/symbol coverage.
- `।` `॥` (danda, under `--danda`) and `ॐ` are Devanagari-block characters used
  in every script's output.
- The swara marks `॑` `॒` (U+0951/U+0952) and `᳚` (U+1CDA) — the hard case
  above.

Boxes or question marks mean a coverage gap, not a conversion error: the
codepoints are right and nothing on disk can draw them. A mark in the *wrong
place*, by contrast, means the font has the glyph but not the anchor — a
different problem, and the subject of the next section.

### When a tone mark looks like it is on the wrong letter

This is the most confusing failure mode, because the output is right and the
screen is wrong. **A tone mark can be correctly attached to its letter and
still be drawn on top of the next one.**

Two checks, in order:

```bash
# 1. what does the data say? (font-independent)
python3 itrans2unicode.py --inspect "ka\_viM"
```

`--inspect` groups the output into `<letter><marks>` runs and names the letter
each mark attached to. A combining mark belongs to the nearest preceding
non-mark character, and nothing about the rendering changes that. If `--inspect`
shows the mark under the letter you expect, the conversion is correct and the
problem is entirely in the font.

```bash
# 2. can your fonts draw it there?
python3 check_swara_fonts.py --script Tamil
python3 check_swara_fonts.py --probe probe.html   # then open probe.html
```

A font places a combining mark by one of two unrelated mechanisms: a GPOS
`MarkBasePos` lookup naming both the mark and your base letter, or a zero-width
glyph drawn pre-positioned at a fixed offset. `check_swara_fonts.py` proves the
first from the font tables; the second is invisible to static analysis, so
`--probe` writes a page that measures real shaped output in your browser —
comparing where the mark's ink ends against the base letter's advance width.
Ink past the advance is ink in the next letter's box.

> [!WARNING]
> On macOS, **Tamil Sangam MN** — the system default Tamil face — pairs the
> udātta `॑` with Tamil letters but **not** the anudātta `॒`. In one and the
> same line the udātta sits correctly and the anudātta is drawn about
> two-thirds of a letter-width to the right, appearing to belong to the next
> letter. If you are seeing an anudātta on the wrong letter in Tamil, this is
> almost certainly why. **Arial Unicode MS** places both correctly, on all four
> southern scripts.

Measured placement of the anudātta on a stock macOS install:

| Script | Places `॒` correctly | Avoid |
| --- | --- | --- |
| Devanagari | ITF Devanagari, ITF Devanagari Marathi, Kohinoor Devanagari | Devanagari Sangam MN, Devanagari MT, Shree Devanagari 714 (glyph present, no anchor) |
| Tamil | Arial Unicode MS | Tamil Sangam MN, Grantha Sangam MN (mark spills right) |
| Telugu | Arial Unicode MS | — |
| Kannada | Noto Sans Kannada, Arial Unicode MS | — |
| Malayalam | Arial Unicode MS | — |

Devanagari is worth noting: `॑` and `॒` are its *own* block's marks, so this is
the easiest case a font can be given — and the macOS default face still ships
them without an anchor. Three bundled families do get it right, none of them the
default.

The double svarita `᳚` (U+1CDA) is the remaining gap, and it now includes
Devanagari: outside Kannada — where Noto Sans Kannada anchors it — no font in a
stock macOS install has the glyph alongside any of these five scripts at all, so
it always falls back and always lands wrong. Installing a font with Vedic
Extensions coverage for the script is the only fix; for Devanagari that means
Sanskrit 2003 or Siddhanta. A terminal set to a programming font falls back for
these marks every time, so the terminal is the worst place to judge placement.

## Troubleshooting

**`ImportError: cannot import name 'Str' from 'ast'`**

```
File ".../aksharamukha/PreProcess.py", line 3, in <module>
    from ast import Str
ImportError: cannot import name 'Str' from 'ast'
```

You are on Python 3.12+. `ast.Str` was removed in 3.12 and `aksharamukha` 2.3
still imports it. Options, best first:

1. Recreate your virtualenv on Python 3.11 or older (see [Install](#install)).
2. Patch the installed package's `PreProcess.py` to drop the unused
   `from ast import Str` line — the import is not actually used, but editing a
   third-party package in place is fragile and will be undone by reinstalls.

**`SyntaxWarning: "is" with a literal`**

Harmless, and emitted by `aksharamukha`'s own source, not this project. Suppress
with `PYTHONWARNINGS=ignore`.

**`error: give either positional text or --file, not both`**

Pick one input source. To combine a file with extra text, concatenate them
before piping into `--file -`.

**Output looks like `?????` or empty boxes**

A font-coverage issue, not a conversion error — see
[Fonts](#fonts), or run `python itrans2unicode.py --fonts`.

**The accents vanished from my input**

Your shell ate the backslashes. `\_` and `\'` must reach the script intact, so
quote the argument: `"ga\_Napa\'ti"`, not `ga\_Napa\'ti`. In Python, use a raw
string: `r"ga\_Napa\'ti"`.

**A swara appears on the subscript digit instead of the letter**

That was the pre-fix behaviour. Confirm you are running the current version —
`python itrans2unicode.py -s Tamil "ga\_"` should print `க॒₃` (mark between the
letter and the digit), not `க₃॒`. See
[The one thing Tamil needs](#the-one-thing-tamil-needs).

**I typed `tE` and Tamil gave me `தே`, not `தெ`**

Intended. Sanskrit has no short e/o, and Tamil's short/long distinction is a
real word-changing one, so Tamil output is always the long neḍil `ே`/`ோ`. See
[Tamil e and o are always long](#tamil-e-and-o-are-always-long). If you are
transliterating a Tamil-language text rather than Sanskrit and genuinely need
the kuṟil, this is the wrong tool for that text.

**A literal `S` used to appear in my output and now it's `ஷ`/`ష`**

Intended: a bare uppercase `S` is now read as retroflex ṣ, matching normal Vedic
e-text practice. See
[Spellings normalised on input](#spellings-normalised-on-input).

---

## Credits

- **Developer** — Shyam Kumar Sundarakumar &lt;shyamkumar.s@gmail.com&gt;
- **Co-developer** — Claude (Anthropic)

Transliteration is powered by
[aksharamukha](https://github.com/virtualvinodh/aksharamukha); the font
diagnostic uses [fontTools](https://github.com/fonttools/fonttools).

---

## License

Released under the [MIT License](LICENSE) — Copyright (c) 2026 Shyam Kumar
Sundarakumar. Use, modify, and redistribute freely, including commercially,
provided the copyright notice and permission notice are kept.

The dependencies carry their own terms: aksharamukha is MIT-licensed, fontTools
is MIT-licensed. Fonts recommended under [Fonts](#fonts) are not distributed
with this project and remain under their own licenses.
