# Middlemarch for note-takers

Print-ready US Letter (8.5 × 11 in) PDFs of *Middlemarch*, with a wide outer margin for notes.

<p>
  <img src="images/volumes.jpg" width="49%" alt="The two printed volumes in dark green covers with gold rules: Books I–IV and Books V–VIII">
  <img src="images/open-book.jpg" width="49%" alt="Volume One open at Chapter XXII, showing the wide outer margins">
</p>

The first print, ordered from Lulu in December 2026. The PDFs are in the
[first-print release](../../releases/tag/first-print).

## Build

You need Python 3 and a TeX distribution with XeLaTeX and the memoir, fontspec, microtype,
xcolor, tikz and geometry packages. Full TeX Live or MacTeX has all of them; BasicTeX may lack
memoir. The fonts and the text are in this repository, so nothing else is downloaded.

```
python3 build.py                    # 2 volumes, Books I–IV and V–VIII (default)
python3 build.py --volumes 8        # 8 volumes, one per Book, as first published
python3 build.py --volumes 4        # 4 volumes of two Books each
python3 build.py --volumes 1        # one volume
python3 build.py --only 1           # just volume 1 of the 2-volume edition
python3 build.py --volumes 8 --only 3   # just Book III
python3 build.py --binding coil     # covers without a spine, for coil binding
python3 build.py --spine 0.98       # set the spine width yourself, in inches
```

Each volume gets an interior PDF and a `-cover.pdf` in `output/`.

## What's where

- `source/se.html`: the text, from Standard Ebooks.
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

- Choose US Letter (8.5 × 11 in), paperback (perfect bound) and black-and-white ink. Use 60#
  uncoated paper, cream or white: coated paper smudges when you write on it. The copies in the
  [first-print release](../../releases/tag/first-print) were printed this way.
- For coil binding, build with `--binding coil` and choose coil bound at Lulu instead.
- The interior PDFs are trim size with no bleed. Lulu adds the bleed itself.
- Each cover is one spread with the back cover on the left. Counting 0.125 in of bleed on
  every side, it is 11.25 in tall and 17.25 in plus the spine wide. Coil-bound covers have no
  spine, so they are 17.25 in wide.
- The build sets the paperback spine to pages ÷ 444 + 0.06 in. After you upload an interior,
  Lulu shows its cover size. If Lulu's spine differs, rebuild with `--spine` set to Lulu's
  width.
- The spine gets the title only when it is at least 0.5 in wide, because Lulu wants 0.125 in
  clear on each side of spine text.

## License and credits

- The scripts and LaTeX templates are under the MIT License (`LICENSE`).
- `source/se.html` is the [Standard Ebooks](https://standardebooks.org/ebooks/george-eliot/middlemarch)
  edition of *Middlemarch*. The text is in the US public domain, and Standard Ebooks
  dedicates its own work to the public domain under CC0. Outside the US, check your local
  copyright law.
- The fonts are [EB Garamond](https://github.com/octaviopardo/EBGaramond12) by Georg Duffner
  and Octavio Pardo, under the SIL Open Font License 1.1 (`fonts/OFL.txt`).
