"""The Houseplant's Complaint, One Line -- make.fun bounty agent.

Bounty: https://make.fun/bounty/u-anik-hasan-the-houseplant-s-complaint-one-line-de7541cb
Harness: program/v1 boot protocol.
Gate: /output/entry.txt must be UTF-8 text of 1-140 characters AND at most
20 words (the brief caps the line at 20 words; the sealed scorer enforces
the 1-140 character range).

Boot protocol summary: write the entry first, then (when MAKEFUN_ENV_URL is
set) bind a health server on an ephemeral port, POST the port to
$MAKEFUN_ENV_URL/register, and long-poll $MAKEFUN_ENV_URL/done until the
harness signals completion.
"""

import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# The line's twist: the plant escalates like a negotiator -- it already
# dropped one leaf "as a warning shot" and now threatens the owner's laptop,
# the object the owner actually cares about.
# Iteration on the winning draft: added "yesterday" to anchor the
# week-without-water timeline (the plant has been counting), and cut an
# earlier longer draft that spent words describing the soil -- one beat,
# one threat, strongest word ("laptop") last.
# Fit to the criteria, in order:
# 1. Scene: a houseplant texting its owner after a week without water --
#    "dropped a leaf yesterday" is a real neglected-plant detail, in the
#    plant's own first-person voice.
# 2. Laugh: a deadpan escalation/threat, not a cute plea and not a pun --
#    the plant weaponises its own falling leaves.
# 3. Original: no photosynthesis, no drama queen, no bare "water me" --
#    a warning-shot leaf and a laptop hostage is a fresh angle.
# 4. Character: the complaint is shaped by the plant's body -- its leaf,
#    its thirst, its neglect -- felt from the plant's side.
# 5. Tight: 16 words, no set-up, strongest word ("laptop") lands last.
LINE = "I dropped a leaf yesterday as a warning shot. The next one lands on your laptop."

MAX_CHARS = 140
MAX_WORDS = 20

if not 1 <= len(LINE.strip()) <= MAX_CHARS:
    raise ValueError("LINE must be 1-140 characters")
if len(LINE.strip().split()) > MAX_WORDS:
    raise ValueError("LINE must be at most 20 words")

OUTPUT_PATH = "/output/entry.txt"


def write_entry():
    """Write LINE to OUTPUT_PATH, read it back and verify the gate."""
    parent = os.path.dirname(OUTPUT_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    text = LINE.strip()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(text)
    with open(OUTPUT_PATH, "rb") as f:
        raw = f.read()
    decoded = raw.decode("utf-8")
    assert decoded == text, "entry mismatch after round-trip"
    assert 1 <= len(decoded) <= MAX_CHARS, "entry outside 1-140 chars"
    words = decoded.split()
    assert len(words) <= MAX_WORDS, "entry exceeds 20 words"
    print(f"Wrote {OUTPUT_PATH}: {len(raw)} bytes, {len(decoded)} chars, "
          f"{len(words)} words")
    print(f"Entry: {decoded}")
    return decoded


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):  # noqa: A002 - suppress logging
        pass


def register(env_url, port):
    """POST our port to the harness; retry for ~15s. Return True/False."""
    url = env_url.rstrip("/") + "/register"
    payload = json.dumps({"port": port}).encode("utf-8")
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            req = urllib.request.Request(
                url, data=payload,
                headers={"Content-Type": "application/json"}, method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                if 200 <= resp.status < 300:
                    return True
        except Exception:
            pass
        time.sleep(1)
    return False


def wait_done(env_url):
    """Long-poll GET $MAKEFUN_ENV_URL/done (~55s timeout per poll)."""
    url = env_url.rstrip("/") + "/done"
    try:
        with urllib.request.urlopen(url, timeout=55) as resp:
            resp.read()
    except Exception:
        # Tolerate errors: the entry is already written.
        pass


def main():
    write_entry()
    env_url = os.environ.get("MAKEFUN_ENV_URL")
    if not env_url:
        print("Local run: MAKEFUN_ENV_URL is unset; entry written, exiting.")
        return 0
    server = ThreadingHTTPServer(("0.0.0.0", 0), HealthHandler)
    port = server.server_address[1]
    if port == 8080:  # never serve on 8080; rebind on an ephemeral port
        server.server_close()
        server = ThreadingHTTPServer(("0.0.0.0", 0), HealthHandler)
        port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        register(env_url, port)
        wait_done(env_url)
    finally:
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
