# Logo Designer

An interactive logo designer written in Python with the built-in `turtle` module, made as a
programming mini project.

Logos are built from filled polygons whose edges are straight lines or cubic Bézier curves.
You can watch each logo being drawn and coloured, transform it step by step using 3×3
homogeneous-coordinate matrices, save it to a data file, and export it as a PNG.

| Original | Transformed |
|---|---|
| <img src="docs/alliance.png" width="250"> | <img src="docs/alliance_transformed.png" width="250"><br>rotate 45° |
| <img src="docs/farrer.png" width="250"> | <img src="docs/farrer_transformed.png" width="250"><br>shear 0.5 in x |
| <img src="docs/nuhs.png" width="250"> | <img src="docs/nuhs_transformed.png" width="250"><br>scale 1.5 × 0.75, reflect in y |

## Features

- **Two input modes:** load logos from a text file, or draw your own by typing points
  (each polygon closes itself; choose line or curve for every edge)
- **Animated drawing:** the pen traces each outline, then fills it in with its colour
- **Transformations:** translate, rotate, scale, shear, reflect, applied one at a time with a
  live preview and undo. All steps are combined into a single matrix, and
  rotate/scale/shear/reflect act about the logo's centre
- **Save** logos and their transformations to a file, then load them again later
- **Export to PNG** (1000×1000, transparent background), written using only the standard library
- **Input checking everywhere:** invalid input is explained and asked for again, never a crash

## Requirements

- Python 3.8 or newer, with Tkinter (which `turtle` needs). There are no third-party packages.
  - Windows and the python.org installer for macOS already include Tkinter.
  - Homebrew Python: `brew install python-tk`
  - Debian/Ubuntu: `sudo apt install python3-tk`

## Run

```bash
python3 logo_designer.py
```

Type your answers in the terminal. The logo appears in the turtle window.

```
1) Load a logo from a file   2) Draw your own logo   q) Quit
```

After a logo is shown you can transform it with these keys: `t` translate, `r` rotate,
`s` scale, `h` shear, `f` reflect, `l` load the logo's saved transformations, `u` undo,
`d` done. You are then offered the choice to save the data and to download a PNG.

## Data file format (`logos.txt`)

```
logo <name>                  start a logo
polygon <colour>             start a filled polygon (turtle colour name or #hex)
x,y x,y                      straight edge
x,y x,y x,y x,y              cubic Bézier edge (start, control 1, control 2, end)
transform rotate 45          optional: translate dx dy | rotate deg | scale sx sy |
                                       shear shx shy | reflect x|y
end                          end of the logo
```

Lines starting with `#` are comments. Each edge must start where the previous one ended.

## Tests

```bash
python3 -m unittest
```

## Project structure

```
logo_designer.py        the program
logos.txt               logo data (3 logos)
test_logo_designer.py   unit tests (file format, matrices, PNG writer)
docs/                   images used in this README
```

## Constraints followed

The program uses only `turtle` for display, with no classes, `lambda`, `eval`, `numpy` or `json`, as
the project brief requires.

*Logos are trademarks of their respective owners and are reproduced here only as a
student exercise.*
