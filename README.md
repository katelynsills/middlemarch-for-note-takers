# Middlemarch for note-takers

Print-ready US Letter (8.5 × 11 in) PDFs of *Middlemarch*, with a wide outer margin for notes.

## Build

```
python3 build.py               # 2 paperback volumes, Books I–IV and V–VIII (default)
python3 build.py --volumes 8   # 8 volumes, one per Book, as first published
python3 build.py --volumes 4   # 4 volumes of two Books each
python3 build.py --volumes 1   # one volume
python3 build.py --only 3      # just volume 3
python3 build.py --binding coil        # covers without a spine, for coil binding
```

Each volume gets an interior PDF and a `-cover.pdf` in `output/`. The build needs XeLaTeX (already installed through TeX Live).

## What's where

- `source/se.html`: the text, from Standard Ebooks (public domain).
- `fonts/`: EB Garamond, under the SIL Open Font License (`fonts/OFL.txt`).
- `cover.tex`: the cover design.
- `template.tex`: the page design. Margins, type size and line spacing are at the top.
- `build.py`: converts the text to LaTeX and runs XeLaTeX. Set `NOTES_PAGES` to change the
  number of ruled pages at the end of each volume.

## Page design

- Text column 4.6 in wide, 12 pt EB Garamond, slightly open line spacing.
- Margins: 1 in at the spine, 2.9 in at the outer edge, 1.1 in at the top, 1.4 in at the bottom.
- Running heads give the Book on left-hand pages and the chapter on right-hand pages.
- Each chapter starts on a new page. Each Book opens with a title page on the right.
- Each Book ends with at least 4 ruled Notes pages, and the next Book starts on a right-hand
  page, so a bound volume can be cut apart at the Book boundaries.

## Printing at Lulu

- Size US Letter (8.5 × 11 in), coil bound, black and white ink. Use 60# uncoated paper
  (cream or white): coated paper smudges when you write on it.
- The interior PDFs are trim size with no bleed; Lulu adds the bleed itself.
- Covers are one spread, back cover on the left, 17.25 × 11.25 in with 0.125 in bleed on every
  side. Coil-bound books have no spine. After you upload an interior, Lulu shows a cover
  template: if its size differs, change `spine_width` in `build.py` to match and rebuild.
- For paperback, the spine is pages ÷ 444 + 0.06 in. Spine text appears only when the spine
  is at least 0.5 in wide, because Lulu wants 0.125 in clear on each side of it.
