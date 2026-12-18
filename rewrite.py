"""Plan locally by default. Add --live only when ready to spend API credits."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import quote

ROUTE = "/api/stealthify/runs"
PROFILE = dict(model="super", qualityMode="quality", outputFormat="text", rephrase=True)


def split(text):
    """Find low-cost paragraph breaks across a whole scene, including the tail."""
    if not text.strip():
        raise ValueError("Empty scene")
    paragraphs = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text.strip())
    costs, prior = [0], [0]
    sizes = [len(p.split()) for p in paragraphs]
    for end in range(1, len(paragraphs) + 1):
        words, best = 0, float("inf")
        for start in reversed(range(end)):
            words += sizes[start]
            if words > 440 and start < end - 1:
                break
            penalty = (words - 239)**2 + 50 * max(200 - words, words - 275, 0)**2
            if costs[start] + penalty < best:
                best, cut = costs[start] + penalty, start
        costs.append(best)
        prior.append(cut)
    end, chunks = len(paragraphs), []
    while end:
        chunks.append("\n\n".join(paragraphs[prior[end]:end]))
        end = prior[end]
    return chunks[::-1]


def request(key, token, body, job):
    headers = {"api-token": token, "Content-Type": "application/json"}
    conn = http.client.HTTPSConnection("www.stealthgpt.ai", timeout=60)
    try:
        if job:
            conn.request("GET", ROUTE + "/" + quote(job, safe=""), headers=headers)
        else:
            headers["idempotency-key"] = "scene-" + key
            conn.request("POST", ROUTE, body, headers)
        response = conn.getresponse()
        if response.status not in (200, 202):
            raise ValueError(f"StealthGPT returned HTTP {response.status}")
        data = response.read()
        if token.encode() in data:
            raise ValueError("Unexpected credential in response")
        return json.loads(data)
    finally:
        conn.close()


def save(path, text):
    tmp = path.with_suffix(".pending")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def passage(cache, name, index, text, token):
    body = json.dumps(dict(PROFILE, text=text), sort_keys=True).encode()
    key = hashlib.sha256(f"{name}/{index}/".encode() + body).hexdigest()
    path = cache / (key + ".json")
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if state.get("result"):
        return state["result"]
    if not token:
        return None
    job = state.get("runId")
    for _ in range(150):
        if job:
            time.sleep(4)
        reply = request(key, token, body, job)
        if not reply.get("runId") or (job and reply["runId"] != job):
            raise ValueError("Missing or mismatched run ID")
        job = reply["runId"]
        state = {"runId": job}
        if reply.get("status") == "completed":
            result = (reply.get("result") or "").strip()
            if not result:
                raise ValueError("Empty API result")
            state["result"] = result
        save(path, json.dumps(state, ensure_ascii=False))
        if "result" in state:
            return state["result"]
        if reply.get("status") not in ("queued", "running"):
            raise ValueError(f"{name} passage {index} stopped. Review the run in your dashboard.")
    raise ValueError("Polling paused. Repeat the same command to resume.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--live", action="store_true", help="send text to StealthGPT")
    args = parser.parse_args(argv)
    draft, raw = args.draft.resolve(), args.raw.resolve()
    if draft == raw:
        raise ValueError("Choose a separate output folder")
    cache = raw / ".runs"
    scenes = {}
    for file in sorted(draft.glob("*.txt")):
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"Expected a regular text file at {file}")
        parts = split(file.read_text(encoding="utf-8-sig"))
        cached = [passage(cache, file.name, i, s, None) for i, s in enumerate(parts, 1)]
        dest = raw / file.name
        if dest.exists() or dest.is_symlink():
            if dest.is_symlink() or not all(cached) or dest.read_text(encoding="utf-8") != "\n\n".join(cached) + "\n":
                raise ValueError(f"Will not overwrite {dest}. Choose a fresh output folder.")
        scenes[file.name] = parts
        print(file.name, "words per passage", [len(s.split()) for s in parts],
              "cached", len(parts) - cached.count(None))
    if not scenes:
        raise ValueError("No .txt scene files found")
    print(len(scenes), "scenes,", sum(map(len, scenes.values())), "passages")
    if not args.live:
        print("Dry run. No files written or text sent.")
        return
    token = os.environ.get("STEALTHGPT_API_KEY", "").strip()
    if not token or not token.isascii() or any(c.isspace() for c in token):
        raise ValueError("Set STEALTHGPT_API_KEY in your environment")
    cache.mkdir(parents=True, exist_ok=True)
    for name, parts in scenes.items():
        if (raw / name).exists():
            continue
        results = [passage(cache, name, i, s, token) for i, s in enumerate(parts, 1)]
        save(raw / name, "\n\n".join(results) + "\n")
        print("Saved", name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise SystemExit(str(exc)) from None
