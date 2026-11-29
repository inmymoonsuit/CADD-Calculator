# Getting started

> To install the app, see [Installing](installing.md): a Windows installer, a macOS .dmg,
> and a Linux AppImage, from each release. To run it from source instead, read on.

## Run from source

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Get the code and start the app:

```bash
git clone https://github.com/inmymoonsuit/CADD-Calculator.git
cd CADD-Calculator
uv sync --extra gui
uv run caddcalc-gui
```

## The desktop app

* The **welcome screen** opens first, while the app starts, and the main window appears
  behind it a moment later. Its **ⓘ** shows About: the version, the license, and the
  disclaimer. Close it with **Esc** or the **✕** at its upper right to use the
  calculators; drag its top bar to move it. In the main window, **Help > Welcome Screen**
  shows it again, **Help > About** shows About, and **File > Exit** closes the app.
* The window opens centred, sized to fit your screen, and follows Windows' text size
  (Settings > Accessibility > Text size), read when the app starts.
* Pick a calculator on the left, or pick a family, such as **Sheet Metal**, to see the
  settings its calculators share. Rest the pointer on one to see what it does; when the
  list is too narrow for a name, the tip gives the whole name too. Drag the line between
  the list and the page to widen either.
* Choose a **Method**. Its status, such as "unverified · reproduces legacy", shows
  beside it, and its list shows each method's.
* Type the inputs. Each input with a unit has a **unit picker** after it: the number is
  read in the unit it shows. You can type fractions, mixed numbers and arithmetic:
  `1/8`, `1-3/16`, `2 × 1 3/16`. Results update as you type, and invalid fields are
  outlined in red. A unit typed into the field, such as `3 mm`, is refused, with a
  button that moves it into the picker. See [Units and precision](units-and-precision.md).
* A value you type can say where it came from: its **Source** button opens a note under
  the field, such as `AISC 360-22, §A3`, shown beside the input in the work. It's one
  line of at most 120 characters, kept for the session only. The button is off while the
  field takes a family value or its default, since there's no value of yours to note.
  The note goes with its value: clearing the field, or a copy of the family value or a
  course example taking its place, clears it too.
* Switching a picker re-reads the number you typed in the new unit, so `25` stays 25,
  now in millimeters; switching back is the undo. A value you didn't type, such as a
  default, keeps its size and is shown converted. Your first switch of a length's
  picker on a calculator carries to its other lengths' pickers.
* Results show in their own fields, in the units the **Show in** picker above them
  sets, such as `in`, `in 1/16` or `mm`; until you choose, it follows your inputs'
  units. Click a field's copy button to copy its value, or
  **Copy all** for every result as spreadsheet rows; see
  [Results and copying](results.md) for the other forms and the keyboard.
* **Load course example** fills a calculator's inputs with the course's example values.
* Family settings, such as Sheet Metal thickness, fill the fields that share them until
  you type over them, each with its own unit picker; see
  [Family settings](calculators/sheet-metal.md#family-settings).

## Preferences

**File > Preferences…** sets how the app looks: **Match system** (the default) follows
your computer's light or dark setting, or choose **Light** or **Dark**. A choice applies
at once and is saved, so the app opens the same way next time. It's kept in one small
file on your computer; [Removing the app](installing.md#removing-the-app) says where.

## The command line

```bash
uv run caddcalc list                                   # all calculators
uv run caddcalc show sheet_metal.bend_allowance         # inputs, outputs, methods
uv run caddcalc run sheet_metal.bend_allowance T=0.1046 R=0.156 A=90 --method course
uv run caddcalc run sheet_metal.segment_flat_length T=3mm R=4mm FVD=50mm A1=90 A2=90 --output-set mm
uv run caddcalc run sheet_metal.bend_allowance A=45 --output-set in_64   # to the nearest 1/64"
uv run caddcalc run geometry.circle --unit d=ft_in d=10-2 --output-set ft_in
uv run caddcalc run structural.cantilever_point_load E=29000 Fa=24 --source "E=AISC 360-22, §A3"
uv run caddcalc run sheet_metal.truncated_cone_layout --json        # machine-readable
```

**A value says its unit:** `T=3mm`, `A=90°`, `L=10'-2"`. A number with none is in the
input's default unit, which `caddcalc show` lists, inches and degrees for every
sheet-metal and geometry input. `--unit NAME=ID` reads an input as a field picked in that
unit or form does, with its arithmetic and its forms, `--unit L=ft_in L=10-2`; its text
then names no unit. A unit there may be any of its spellings, `--unit A=in2` or `--unit
"A=sq in"` for `in²`; a form is named by its id, `ft_in` or `dms`. A value with a set of
allowed values, such as a fineness, takes its label too: `F=1/16` or `F=16`. `--output-set` chooses the units the results show in, from the sets
`caddcalc show` lists (the first is the default), and `--output-unit KEY=ID` a result
with its own picker, named by its key or symbol as an input is. Each option is given
once per input or result, and `--output-set` once; `--unit` can go before, between or
after the inputs. Each input is shown in the unit it was given in. Numbers use "."
as their decimal mark, in any language.

Inputs can be given by symbol (`T`) or key (`thickness`). Anything you leave out uses the
default shown by `caddcalc show`. A name is matched exactly first, then in any case, but
only where it can mean one thing: a triangle's `a` is a side and `A` an angle, and since
its `B` is an angle the calculator gives, `B=30` is refused rather than read as side `b`.
An input given twice, or one the method doesn't use, is refused too, with the method's
inputs, so nothing you typed is silently dropped.

**A value you give can say where it came from:** `--source NAME=TEXT`, as in `--source
"E=AISC 360-22, §A3"`, puts your note beside that input, in the inputs list and in
`--json`'s `source.note`: `E = 29000 ksi (entered, source: AISC 360-22, §A3)`. It's for any
input you give, on any calculator, once per input; a blank note is none. A note is one
line of at most 120 characters. Like every input, it's kept only for that run and never
saved.

## Language and number format

The desktop app follows your system's display language and regional format, each read
when it starts, so a change applies the next time it starts. English outside the US
gets British spelling ("millimetre"). The whole window is in one language: the first of
your display languages the app has words for, or US English, with the menus and
buttons Qt provides, such as Undo and Copy, in the same one. The command line writes in the language of
`--lang`, or of `CADDCALC_LANG`, `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` or `LANG`, the first
that's set; its numbers always use ".", for scripts.
