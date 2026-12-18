# Optional book export

Run this offline from the kit directory with Python 3.10 or later.

```sh
python3 export.py Edited --title 'My Book' --author 'A Name'
```

Save one scene per UTF-8 file, beginning with `Edited/01.txt`, `Edited/02.txt` and `Edited/03.txt`. Use blank lines between paragraphs. Omit chapter headings. The exporter groups each three scenes into a numbered chapter and keeps any shorter final chapter.

- Open **Export/Book.html** in a browser. Choose Print → Save as PDF. Use the document’s 6 × 9 inch page size if available and disable browser headers and footers. Review the page breaks before saving.
- Open **Export/Book.epub** in an ebook reader. The title page and linked contents are included.

The exporter uses standard serif fonts and labels the book as English. It leaves existing books intact. Add `--out SecondEdition` to create another edition.

Run `python3 -B test_export.py` to test 36 sample scenes. For your own 36-scene manuscript, use `python3 -B test_export.py Edited` to compare story paragraphs in both formats with the originals, excluding generated headings.
