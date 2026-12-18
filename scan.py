"""Freeze scene text, plan requests offline, or run explicitly selected paid scans."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import time

GPT_MODEL = "2026-11-04-base"
PANGRAM = "text.external-api.pangram.com"
GPTZERO = "api.gptzero.me"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def prepare(folder, per):
    paths = sorted(folder.glob("*.txt"))
    if not paths or per < 1 or any(not f.stem.isdecimal() for f in paths):
        raise ValueError("Use consecutive scene files 01.txt, 02.txt, ... and a positive chapter size.")
    paths.sort(key=lambda f: int(f.stem))
    if [int(f.stem) for f in paths] != list(range(1, len(paths)+1)):
        raise ValueError("Check scene numbers for gaps or duplicates.")
    if any(f.is_symlink() or not f.is_file() for f in paths):
        raise ValueError("Use regular scene files.")
    scenes = [f.read_text(encoding="utf-8-sig").strip() for f in paths]
    if not all(scenes):
        raise ValueError("Empty scene.")
    join = "\n\n".join
    chapters = [join(scenes[i:i+per]) for i in range(0, len(scenes), per)]
    # Two equal chapter groups for The Hold. Split longer books again if needed.
    def halves(start, end):
        text = join(chapters[start:end])
        if len(text) <= 150000:
            return [(f"{start+1:02}-{end:02}", text)]
        if end-start == 1:
            raise ValueError("One chapter exceeds 150,000 characters. Reduce --per-chapter.")
        mid = (start + end) // 2
        return halves(start, mid) + halves(mid, end)
    parts = halves(0, len(chapters))
    prose = join(scenes)
    if join(text for _, text in parts) != prose:
        raise ValueError("Split changed the text.")
    return prose, parts


def api(host, path, token, body=None):
    conn = http.client.HTTPSConnection(host, timeout=240)
    try:
        data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
        conn.request("POST" if data else "GET", path, data,
                     {"x-api-key": token, "Content-Type": "application/json"})
        res = conn.getresponse()
        blob = res.read()
        if res.status not in (200, 201, 202) or token.encode() in blob:
            raise ValueError(f"Check {host} response in your account (HTTP {res.status}).")
        return json.loads(blob)
    finally:
        conn.close()


def cached(file, fetch):
    """Never automatically repeat a POST whose outcome is unknown."""
    if not file.exists():
        lock = file.with_suffix(".started")
        try:
            lock.touch(exist_ok=False)
        except FileExistsError:
            raise ValueError(f"Unconfirmed submission at {lock}. Check your account before retrying.")
        value = fetch()
        tmp = file.with_suffix(".partial")
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(file)
        lock.unlink()
    return json.loads(file.read_text(encoding="utf-8"))


def pangram(folder, prose, token):
    item = {"id": "book-" + sha(prose)[:12], "text": prose}
    def run():
        receipt = cached(folder / "receipt.json", lambda: api(
            PANGRAM, "/bulk", token, {"items": [item], "model": "pangram-4"}))
        job = receipt["bulk_id"]
        if receipt.get("failed_items") or not re.fullmatch(r"[A-Za-z0-9_-]+", job):
            raise ValueError("Check Pangram bulk receipt.")
        path = "/bulk/" + job
        for _ in range(200):
            status = api(PANGRAM, path, token)
            if status["bulk_id"] != job or status["status"] in ("partial", "failed"):
                raise ValueError("Pangram job failed or mismatched. Check the receipt.")
            if status["status"] == "succeeded":
                reply = api(PANGRAM, path + "/results?offset=0&limit=100", token)
                row, = reply["items"]
                if reply["bulk_id"] != job or row["id"] != item["id"]:
                    raise ValueError("Unexpected bulk result.")
                return row["result"]
            time.sleep(5)
        raise ValueError("Polling paused. Rerun to resume this job.")
    # Only the receipt submits a paid job. Subsequent calls are GETs.
    file = folder / "Pangram.json"
    if not file.exists():
        data = run()
        tmp = file.with_suffix(".partial")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(file)
    result = json.loads(file.read_text(encoding="utf-8"))
    if result["text"].split() != prose.split():
        raise ValueError("Pangram returned different prose.")
    print("Pangram", result["version"], result["headline"], "human segments",
          result["num_human_segments"], "of", len(result["windows"]),
          "humanizer flags", sum(bool(w["is_humanized"]) for w in result["windows"]))


def gptzero(folder, parts, token, model):
    for label, text in parts:
        payload = {"document": text, "modelVersion": model}
        file = folder / f"GPTZero-{label}-{sha(model)[:12]}.json"
        data = cached(file, lambda: api(GPTZERO, "/v2/predict/text", token, payload))
        doc, = data["documents"]
        if doc["inputText"] != text:
            raise ValueError("GPTZero returned different prose.")
        probs = doc["class_probabilities"]
        print("GPTZero", data.get("neatVersion", data.get("version")), label,
              doc["predicted_class"], "human probability", f"{probs['human']:.2%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edited", type=Path)
    parser.add_argument("--per-chapter", type=int, default=3)
    parser.add_argument("--live", choices=["gptzero", "pangram", "both"])
    parser.add_argument("--gpt-model", default=GPT_MODEL)
    args = parser.parse_args()
    prose, parts = prepare(args.edited, args.per_chapter)
    n = len(prose.split())
    print("Book", n, "words,", len(prose), "characters, SHA-256", sha(prose))
    print("Pangram, one bulk item. Estimated 100-word units", (n+99)//100)
    for label, text in parts:
        print("GPTZero chapters", label, len(text.split()), "words,", len(text), "characters")
    if not args.live:
        print("Local preview only. No files written or text sent.")
        return
    services = ["gptzero", "pangram"] if args.live == "both" else [args.live]
    if "pangram" in services and n > 100000:
        raise ValueError("Split this book into smaller volumes for Pangram bulk.")
    keys = {}
    for service in services:
        name = service.upper()+"_API_KEY"
        key = os.environ.get(name, "").strip()
        if not key or not key.isascii() or any(s.isspace() for s in key):
            raise ValueError("Set " + name + " in the environment.")
        keys[service] = key
    folder = Path("Scans") / sha(prose)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Prose.txt").write_bytes(prose.encode())
    for label, text in parts:
        (folder / f"{label}.txt").write_bytes(text.encode())
    if "gptzero" in services:
        gptzero(folder, parts, keys["gptzero"], args.gpt_model)
    if "pangram" in services:
        pangram(folder, prose, keys["pangram"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, http.client.HTTPException) as exc:
        raise SystemExit(str(exc)) from None
