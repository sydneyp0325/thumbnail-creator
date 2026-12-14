#!/usr/bin/env python3
"""Frame.io-style thumbnail review for one project. Local only (127.0.0.1), nothing leaves the Mac.

Usage: review_server.py "<project>" [first_port]   (default 8790; takes the next free port)

Prints REVIEW_URL=... once listening. Notes save to THUMBNAIL/_work/notes.json as Sydney types them.
"Send notes" prints SUBMIT_JSON={"status": "notes", ...} and exits.
"Approve" exports the approved version to THUMBNAIL/<video name>-THUMBNAIL.jpg (YouTube's 1280x720, under 2 MB)
and a lossless .png next to it, then prints SUBMIT_JSON={"status": "approved", ...} and exits.
Run it in the background: the exit is the signal to pick the work back up.
"""
import json
import random
import re
import socket
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thumb import SKILL, assets_dir, resolve_project, work  # noqa: E402

PAGE = SKILL / "assets" / "review.html"
SAFE = re.compile(r"^v\d+(-small)?\.png$")
LOCK = threading.Lock()


def now():
    return datetime.now().isoformat(timespec="seconds")


def export(project: Path, video: Path, w: Path, version: int):
    src = w / f"v{version}.png"
    dest_dir = project / "THUMBNAIL"
    stem = re.sub(r"-FINAL$", "", video.stem)
    jpg, png = dest_dir / f"{stem}-THUMBNAIL.jpg", dest_dir / f"{stem}-THUMBNAIL.png"
    for q in (2, 3, 4, 6, 8):              # YouTube's limit is 2 MB
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-q:v", str(q), str(jpg)], check=True)
        if jpg.stat().st_size < 2_000_000:
            break
    png.write_bytes(src.read_bytes())
    return jpg, png


def main():
    project, video = resolve_project(sys.argv[1])
    w = work(project)
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8790
    notes_f = w / "notes.json"
    research = assets_dir() / "STYLE RESEARCH"
    idx = json.loads((research / "index.json").read_text()) if (research / "index.json").exists() else []
    feed = random.Random(project.name).sample(idx, min(7, len(idx)))
    done = threading.Event()
    result = {}

    def notes():
        return json.loads(notes_f.read_text()) if notes_f.exists() else []

    def save(n):
        tmp = notes_f.with_suffix(".tmp"); tmp.write_text(json.dumps(n, indent=1)); tmp.replace(notes_f)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json"):
            b = body if isinstance(body, bytes) else body.encode()
            self.send_response(code); self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(b)))
            self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/state":
                vf = w / "versions.json"
                meta = json.loads((w / "meta.json").read_text()) if (w / "meta.json").exists() else {}
                ap = w / "approved.json"
                return self.send(200, json.dumps({
                    "meta": meta, "versions": json.loads(vf.read_text()) if vf.exists() else [], "notes": notes(),
                    "approved": json.loads(ap.read_text()) if ap.exists() else None,
                    "feed": [{"n": k, "title": e["title"], "channel": e["channel"], "views": e["views"]} for k, e in enumerate(feed)]}))
            m = re.match(r"^/file/(.+)$", path)
            if m and SAFE.match(m.group(1)) and (w / m.group(1)).exists():
                return self.send(200, (w / m.group(1)).read_bytes(), "image/png")
            m = re.match(r"^/ref/(\d+)$", path)
            if m and int(m.group(1)) < len(feed):
                return self.send(200, (research / feed[int(m.group(1))]["file"]).read_bytes(), "image/jpeg")
            self.send(404, "{}")

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with LOCK:
                n = notes()
                if self.path == "/api/note":
                    nid = body.get("id") or uuid.uuid4().hex[:8]
                    if body.get("delete"):
                        n = [x for x in n if x["id"] != nid]
                    else:
                        x = next((x for x in n if x["id"] == nid), None)
                        if not x:
                            x = {"id": nid, "created": now()}; n.append(x)
                        for k in ("version", "x", "y", "text", "pin_label"):
                            if k in body:
                                x[k] = body[k]
                    save(n)
                    return self.send(200, json.dumps({"id": nid}))
                if self.path == "/api/submit":
                    v = int(body["version"])
                    open_ = [x for x in n if not x.get("reply") and x.get("text", "").strip()]
                    if body.get("status") == "approved":
                        jpg, png = export(project, video, w, v)
                        (w / "approved.json").write_text(json.dumps({"version": v, "at": now(), "jpg": str(jpg)}))
                        result.update({"status": "approved", "version": v, "exported": str(jpg), "png": str(png),
                                       "unsent_notes": [x["text"] for x in open_ if x.get("version") == v]})
                    else:
                        result.update({"status": "notes", "version": v, "open_notes": len(open_)})
                    self.send(200, json.dumps(result))
                    done.set()
                    return
            self.send(404, "{}")

    srv = None
    for p in range(port, port + 50):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), H); break
        except OSError:
            continue
    if not srv:
        sys.exit("STEP_FAILED: no free port")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"REVIEW_URL=http://127.0.0.1:{srv.server_address[1]}/", flush=True)
    done.wait()
    import time; time.sleep(0.5)
    print("SUBMIT_JSON=" + json.dumps(result), flush=True)
    srv.shutdown()


if __name__ == "__main__":
    socket.setdefaulttimeout(30)
    main()
