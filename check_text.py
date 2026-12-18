"""Minimal offline example from the article. Run in the unzipped kit folder."""
from zipfile import ZipFile
import json

with ZipFile("The_Hold_Detector_Evidence.zip") as z:
    book = z.read("Prose.txt")
    a = z.read("GPTZero/01-06.txt")
    b = z.read("GPTZero/07-12.txt")
    result = json.loads(z.read("Pangram.json"))
    assert a + b"\n\n" + b == book
    assert result["text"].split() == book.decode().split()
    print(len(book.split()), result["headline"])
