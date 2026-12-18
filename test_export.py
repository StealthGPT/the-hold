"""Offline export checks. Optionally pass the folder of 36 edited scenes."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import export

SOURCE = Path(sys.argv.pop()) if __name__ == '__main__' and len(sys.argv) == 2 and not sys.argv[-1].startswith('-') else None


def paragraphs(xml):
    return [p.text for p in ET.fromstring(xml).findall('.//{*}p')]


class ExportTest(unittest.TestCase):
    def test_book(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = SOURCE or Path(temp)
            if SOURCE is None:
                for n in range(1, 37):
                    (folder / f'{n:02}.txt').write_text(
                        f'“Scene {n}” & <rain>\n\nNext paragraph.', encoding='utf-8')
            web, data = export.render(folder, 'A & B', 'Jane <Doe>')
            expected = [p for n in range(1, 37) for p in
                        (folder / f'{n:02}.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')]
            self.assertEqual(paragraphs(web), expected)
            self.assertEqual(web.count('<hr/>'), 24)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(z.infolist()[0].filename, 'mimetype')
                self.assertEqual(z.infolist()[0].compress_type, zipfile.ZIP_STORED)
                self.assertEqual(z.read('mimetype'), b'application/epub+zip')
                opf = ET.fromstring(z.read('META-INF/container.xml')).find('.//{*}rootfile')
                package = ET.fromstring(z.read(opf.get('full-path')))
                manifest = {n.get('id'): n.get('href') for n in package.find('{*}manifest')}
                for f in manifest.values():
                    self.assertIn('EPUB/' + f, z.namelist())
                order = [manifest[e.get('idref')] for e in package.find('{*}spine')]
                nav = ET.fromstring(z.read('EPUB/toc.xhtml'))
                self.assertEqual(order[2:], [a.get('href') for a in nav.findall('.//{*}a')])
                self.assertEqual(len(order[2:]), 12)
                self.assertEqual([p for f in order for p in paragraphs(z.read('EPUB/' + f))], expected)

    def test_gap_and_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / '02.txt').write_text('Hello', encoding='utf-8')
            with self.assertRaises(ValueError):
                export.chapters(path)
            (path / '01.txt').touch()
            with self.assertRaises(ValueError):
                export.chapters(path)


if __name__ == '__main__':
    unittest.main()
