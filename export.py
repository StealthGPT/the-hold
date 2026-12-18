"""Export plain-text scenes to printable HTML and EPUB 3. Python 3.10+, offline."""
import argparse
import io
import re
import uuid
import zipfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

CSS = """
body { margin: 0 auto; max-width: 35em; padding: 1em; font: 1.1em/1.5 serif }
header { text-align: center; padding: 18% 0 }
header h1 { font-size: 2.4em; margin-bottom: .3em }
nav, section { margin-top: 3em; break-before: page; page-break-before: always }
h1, h2, hr { break-after: avoid; page-break-after: avoid }
li { margin: .35em 0 }
a { color: inherit }
p { margin: 0; orphans: 2; widows: 2 }
p + p { text-indent: 1.25em }
hr { border: 0; border-top: 1px solid; width: 3em; margin: 1.5em auto }
@page { size: 6in 9in; margin: .7in }
@media print {
  body { font-size: 11pt; line-height: 1.4; padding: 0 }
  a { text-decoration: none }
  section h2 { padding-top: .5in; margin-bottom: .4in }
}
"""


def chapters(folder):
    files = [p for p in folder.iterdir() if p.suffix.lower() == '.txt']
    expected = [folder / f'{i:02d}.txt' for i in range(1, len(files) + 1)]
    if not files or set(expected) != set(files):
        raise ValueError('Use consecutive files 01.txt, 02.txt, …')
    scenes = []
    for file in expected:
        if file.is_symlink() or not file.is_file():
            raise ValueError(f'Expected a regular file at {file}')
        text = file.read_text(encoding='utf-8-sig').strip()
        if not text:
            raise ValueError(f'Empty scene in {file}')
        paragraphs = re.split(r'\n[ \t]*\n+', text)
        scenes.append('\n'.join(f'<p>{escape(p)}</p>' for p in paragraphs))
    return ['\n<hr/>\n'.join(scenes[i:i + 3]) for i in range(0, len(scenes), 3)]


def render(folder, title, author):
    title, author = escape(title.strip()), escape(author.strip())
    if not title or not author:
        raise ValueError('Enter both a title and an author')
    parts = chapters(folder)
    front = f'<header><h1>{title}</h1><div>{author}</div></header>'
    sections = [f'<section id="c{i}"><h2>Chapter {i}</h2>\n{s}</section>'
                for i, s in enumerate(parts, 1)]

    def contents(epub):
        links = ''.join(f'<li><a href="{f"c{i}.xhtml" if epub else f"#c{i}"}">Chapter {i}</a></li>'
                        for i in range(1, len(parts) + 1))
        tag = ' epub:type="toc"' if epub else ''
        return f'<nav{tag}><h2>Contents</h2><ol>{links}</ol></nav>'

    web = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>'
           f'<meta name="viewport" content="width=device-width, initial-scale=1"/>'
           f'<title>{title}</title><style>{CSS}</style></head><body>'
           + front + contents(False) + '\n'.join(sections) + '</body></html>')
    pages = [('title', title, front), ('toc', 'Contents', contents(True))]
    pages.extend((f'c{i}', f'Chapter {i}', s) for i, s in enumerate(sections, 1))
    files = {'book.css': CSS}
    manifest = '<item id="style" href="book.css" media-type="text/css"/>'
    spine = ''
    for key, label, body in pages:
        files[key + '.xhtml'] = (
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            f'lang="en" xml:lang="en"><head><title>{label}</title>'
            '<link rel="stylesheet" type="text/css" href="book.css"/></head>'
            f'<body>{body}</body></html>')
        prop = ' properties="nav"' if key == 'toc' else ''
        manifest += f'<item id="{key}" href="{key}.xhtml" media-type="application/xhtml+xml"{prop}/>'
        spine += f'<itemref idref="{key}"/>'
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    files['book.opf'] = f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:uuid:{uuid.uuid4()}</dc:identifier>
<dc:title>{title}</dc:title><dc:creator>{author}</dc:creator><dc:language>en</dc:language>
<meta property="dcterms:modified">{stamp}</meta></metadata>
<manifest>{manifest}</manifest><spine>{spine}</spine></package>"""
    container = """<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('mimetype', 'application/epub+zip', zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container)
        for name, content in files.items():
            if not name.endswith('.css'):
                ET.fromstring(content)
            z.writestr('EPUB/' + name, content)
    return web, buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--title', required=True)
    parser.add_argument('--author', required=True)
    parser.add_argument('--out', type=Path, default=Path('Export'))
    args = parser.parse_args()
    try:
        web, epub = render(args.folder, args.title, args.author)
        args.out.mkdir(parents=True, exist_ok=True)
        html_file, epub_file = args.out / 'Book.html', args.out / 'Book.epub'
        if html_file.exists() or epub_file.exists():
            raise ValueError('Books already exist. Choose another folder with --out')
        with html_file.open('x', encoding='utf-8') as f:
            f.write(web)
        with epub_file.open('xb') as f:
            f.write(epub)
        print(html_file, epub_file, sep='\n')
    except (OSError, ValueError, ET.ParseError) as e:
        parser.error(str(e))


if __name__ == '__main__':
    main()
