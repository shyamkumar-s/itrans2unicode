# Quick Start

ITRANS → Devanagari / Tamil / Telugu / Kannada / Malayalam in about a minute.
Full details in [README.md](README.md).

## 1. Set up

> **Python 3.11 or older is required.** `aksharamukha` 2.3 breaks on Python
> 3.12+ (`ImportError: cannot import name 'Str' from 'ast'`). The `.venv/` in
> this directory is Python 3.14 and does not work — recreate it.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Check it works

```bash
python itrans2unicode.py --demo
```

## 3. Convert something

```console
$ python itrans2unicode.py "dharma"                 # Tamil is the default
த₄ர்ம

$ python itrans2unicode.py -s Telugu "dharma"
ధర్మ

$ python itrans2unicode.py -s Devanagari "dharma"
धर्म

$ python itrans2unicode.py -a "namaste"             # all five scripts
Devanagari नमस्ते
Tamil      நமஸ்தே
Telugu     నమస్తే
Kannada    ನಮಸ್ತೇ
Malayalam  നമസ്തേ
```

Devanagari needs no special handling — it is `aksharamukha`'s home ground, and
it doubles as the reference rendering to check the other four against.

## The six commands you'll actually use

```bash
python itrans2unicode.py --help                      # every option, with examples
python itrans2unicode.py -s Kannada "yoga"           # one script
python itrans2unicode.py -a "bhagavad gItA"          # all five, labelled
python itrans2unicode.py -s Tamil -f in.txt -o out.txt   # whole file
echo "shiva" | python itrans2unicode.py -s Malayalam     # from a pipe
python itrans2unicode.py --fonts                     # what font to display it in
```

Multi-line input is converted line by line, so line breaks and blank lines
survive intact.

## Vedic swaras

Accents use the standard ITRANS notation and need nothing switched on:

| Type | For | Renders as |
| --- | --- | --- |
| `\_` (or `` \` ``) | anudātta, low tone | a line below the letter |
| `\'` | udātta / svarita | a line above the letter |
| `\''` (or `\"`) | double svarita | two lines above |

```console
$ python itrans2unicode.py -a "ga\_Napa\'ti"
Devanagari ग॒णप॑ति
Tamil      க॒₃ணப॑தி
Telugu     గ॒ణప॑తి
Kannada    ಗ॒ಣಪ॑ತಿ
Malayalam  ഗ॒ണപ॑തി
```

**Quote the input** so your shell doesn't eat the backslashes — `"ga\_Napa\'ti"`,
and `r"ga\_Napa\'ti"` from Python.

For a whole Vedic text, add `--danda` so the `.` and `..` verse separators come
out as `।` and `॥` instead of ASCII dots (Devanagari already gets them either
way):

```bash
python itrans2unicode.py -s Telugu --danda -f ganapati.itrans.txt
```

## Typing the input

Both ITRANS conventions work and can be mixed in the same string — ITRANS-99
`kRRiShNa` and ITRANS-2003 `kR^iShNa` give byte-identical output.

| Sound | Type either |
| --- | --- |
| vocalic ṛ (ऋ) | `RRi` or `R^i` |
| ca (च) | `cha`, or a bare `ca` |
| cha (छ) | `Cha`, `chha`, or a bare `Ca` |
| retroflex ṣ (ष) | `Sh`, `shh`, or a bare `S` |
| velar nasal ṅ (ङ) | `~N` (**not** `.N`) |
| anunasika-g (ग्ं) | `g.hM`, or `g` + U+0303 combining tilde → `g̃` |

An uppercase `H` after `c`, `C`, `s` or `S` is read as if you had typed a
lowercase one, so `paSHca` and `paShcha` are the same input.

## Three things that surprise people

**Tamil e and o always come out long.** Sanskrit has only the long ones, so
`ते` and `तॆ` are one syllable spelled two ways — but Tamil's `தென்` and `தே`
are different words, and `aksharamukha` maps `E`/`O` onto the short `ெ`/`ொ`.
Tamil output is therefore lengthened to `ே`/`ோ` whichever spelling you type:
`dEva` and `deva` both give `தே₃வ`. `ai` and `au` are untouched. The other four
scripts follow your input as typed.

**Tamil output has subscript digits.** `₂ ₃ ₄` mark the aspirated and voiced
stops that the Tamil script has no separate letters for — `ga` → `க₃`,
`gha` → `க₄`. This is the standard `TamilSubScript` convention, not a bug.
Devanagari, Telugu, Kannada, and Malayalam have native letters for all of them,
so they need no subscripts.

**Boxes instead of letters** mean your font lacks coverage, not that the
conversion failed. `ꣴ` (Vedic Extensions), `ৼ` (a Bengali character used in
Tamil output), and the swara marks `॑` `॒` `᳚` (Devanagari / Vedic Extensions,
placed on southern letters) are the usual culprits — install the matching Noto
fonts.

## Pick the right font

The system default is the wrong choice for four of the five scripts once accents
are involved, and **a swara mark sitting on the wrong letter is almost always
the font, not the conversion** — a mark can be correctly attached and still be
*drawn* over the next letter.

| Script | Use | Avoid for accented text |
| --- | --- | --- |
| Devanagari | ITF Devanagari or Kohinoor Devanagari; Sanskrit 2003 / Siddhanta if you need `᳚` | Devanagari Sangam MN (the default) |
| Tamil | Arial Unicode MS | **Tamil Sangam MN** (the default), Grantha Sangam MN |
| Telugu | Arial Unicode MS | Telugu Sangam MN, Telugu MN |
| Kannada | Noto Sans Kannada — already installed, handles all three marks | — |
| Malayalam | Arial Unicode MS | Malayalam Sangam MN, Malayalam MN |

Tamil Sangam MN is the classic trap: it anchors the udātta `॑` but not the
anudātta `॒`, so in one and the same line one mark sits right and the other
slides onto the next letter. Full table and reasoning in
[README.md](README.md#fonts), or:

```bash
python itrans2unicode.py --fonts                # the table above, per script
python itrans2unicode.py --inspect "ka\_viM"    # which letter owns each mark
python check_swara_fonts.py --probe probe.html  # what your fonts really draw
```

`--inspect` answers from the codepoints, so it is independent of any font. The
probe measures real rendering in your browser. `check_swara_fonts.py` needs
`pip install fonttools`.

## Using it from Python

```python
from itrans2unicode import itrans_to_script

itrans_to_script("kR^iShNa", "Devanagari")      # 'कृष्ण'
itrans_to_script("kR^iShNa", "Telugu")          # 'కృష్ణ'
itrans_to_script("kR^iShNa", "Tamil")           # 'க்௫ஷ்ண'
itrans_to_script(r"ga\_Napa\'ti", "Telugu")     # 'గ॒ణప॑తి'
itrans_to_script("hariH ..", "Tamil", danda=True)   # 'ஹரி꞉ ॥'
```

Valid targets: `"Devanagari"`, `"Tamil"`, `"Telugu"`, `"Kannada"`,
`"Malayalam"` — anything else raises `ValueError`.

---

## Credits

Developer: Shyam Kumar Sundarakumar &lt;shyamkumar.s@gmail.com&gt; ·
Co-developer: Claude (Anthropic). See [README.md](README.md#credits).

MIT licensed — see [LICENSE](LICENSE).
