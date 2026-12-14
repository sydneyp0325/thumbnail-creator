#!/usr/bin/env python3
"""scalr-thumbnail-creator: every step except the review page (review_server.py).

  thumb.py research <channel-url-or-@handle> [...] [--per 30] [--scan 150]
        pull each channel's biggest outlier videos (views vs the channel's median) and their thumbnails into
        THUMBNAIL ASSETS/STYLE RESEARCH, plus numbered 3x3 contact sheets to study.
  thumb.py sheets                       rebuild the research contact sheets from what's already downloaded
  thumb.py start <video>                find the project, get a transcript (reuses TRANSCRIPTIONS/transcript.txt,
                                        else Whisper Large V3 on this Mac). Prints PROJECT=, TRANSCRIPT=.
  thumb.py photos [--sheet]             list the photo bank (THUMBNAIL ASSETS/PHOTOS) with tags from photos.json;
                                        --sheet writes a numbered contact sheet of every photo.
  thumb.py frames <project> [--n 24]    pull N evenly spaced full-res frames from the video, plus a contact sheet
  thumb.py cutout <image> [--mode subject|person]   cut the person out (cached in THUMBNAIL ASSETS/_cutouts)
  thumb.py images <project> [--only a,b] [--force] [--model M]
                                        generate the images listed in THUMBNAIL/_work/images.json with KIE.ai
  thumb.py build <project>              render THUMBNAIL/_work/thumb.json -> THUMBNAIL/_work/v<N>.png (1280x720)
  thumb.py notes <project>              list open review notes
  thumb.py reply <project> <note-id> "<reply>"   answer a note (marks it done)

Exit codes with a prefix (ASK_SYDNEY:, KIE_CREDITS_LOW:, NO_CHROME:) are questions for Sydney, not failures.
"""
import argparse
import base64
import json
import os
import re
import shutil
import ssl
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
BRAND = json.loads((SKILL / "brand.json").read_text())
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
W, H = 1280, 720
CHROME_PATHS = [os.environ.get("CHROME", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"]
KIE = "https://api.kie.ai/api/v1"
IMAGE_MODELS = {
    "gpt-image-2": {"model": "gpt-image-2-text-to-image", "res": ("resolution", "2K"), "extra": {}, "credits": 10},
    "nano-banana-pro": {"model": "nano-banana-pro", "res": ("resolution", "2K"), "extra": {"output_format": "png"}, "credits": 18},
    "seedream-5.5": {"model": "seedream/5-5-text-to-image", "res": ("size", "2K"), "extra": {"output_format": "png"}, "credits": 6.3},
}
WHISPER_MODEL = Path.home() / ".cache" / "whisper-cpp" / "ggml-large-v3.bin"


# ---------- helpers ----------
def die(code, msg):
    sys.exit(f"{code}: {msg}")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ssl_ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context(cafile="/etc/ssl/cert.pem")


def fetch(url, dest: Path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60, context=ssl_ctx()) as r:
        dest.write_bytes(r.read())


def content_os():
    for r in sorted((Path.home() / "Library" / "CloudStorage").glob("GoogleDrive-*")):
        p = r / "My Drive" / "Content OS"
        if p.is_dir():
            return p
    return None


def assets_dir():
    """THUMBNAIL ASSETS: PHOTOS (Sydney's real photos), STYLE RESEARCH (studied thumbnails), _cutouts (cache)."""
    if os.environ.get("THUMB_ASSETS"):
        a = Path(os.environ["THUMB_ASSETS"])
    else:
        co = content_os()
        if not co:
            die("ASK_SYDNEY", "can't find Content OS in Google Drive for desktop (~/Library/CloudStorage/GoogleDrive-*/My Drive/Content OS).")
        a = co / "THUMBNAIL ASSETS"
    for s in ("PHOTOS", "STYLE RESEARCH", "_cutouts"):
        (a / s).mkdir(parents=True, exist_ok=True)
    return a


def resolve_project(path: str):
    """A video file or project folder -> (project folder, video file). The project is the nearest folder up
    that holds THUMBNAIL or RAW INPUTS (a Content OS project); otherwise the video's own folder."""
    p = Path(path.replace("\\ ", " ").strip().strip("'\"")).expanduser()
    if not p.exists():
        die("ASK_SYDNEY", f"nothing at {p}")
    p = p.resolve()
    start = p if p.is_dir() else p.parent
    project = next((d for d in [start, *list(start.parents)[:4]]
                    if (d / "THUMBNAIL").is_dir() or (d / "RAW INPUTS").is_dir()), start)
    if p.is_file():
        if p.suffix.lower() not in VIDEO_EXT:
            die("ASK_SYDNEY", f"{p.name} isn't a video ({', '.join(sorted(VIDEO_EXT))})")
        return project, p
    meta = project / "THUMBNAIL" / "_work" / "meta.json"
    if meta.exists():
        return project, Path(json.loads(meta.read_text())["video"])
    # a folder: prefer a FINAL OUTPUTS export, else the longest video in RAW INPUTS, else any video in it
    for sub in ("FINAL OUTPUTS", "RAW INPUTS", "."):
        vids = [v for v in (project / sub).glob("*") if v.suffix.lower() in VIDEO_EXT and not v.name.startswith(".")]
        vids = [v for v in vids if "-TRIAL-" not in v.name and "-HOOK-" not in v.name]
        if vids:
            return project, max(vids, key=duration)
    die("ASK_SYDNEY", f"no video in {project}. Drop the path to the video file itself.")


def work(project: Path):
    w = project / "THUMBNAIL" / "_work"
    (w / "images").mkdir(parents=True, exist_ok=True)
    return w


def duration(v: Path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def chrome():
    for p in CHROME_PATHS:
        if p and Path(p).exists():
            return p
    die("NO_CHROME", "Google Chrome is not installed (needed to render the thumbnail). Install it or set CHROME=/path.")


def run_chrome(args, timeout=120):
    with tempfile.TemporaryDirectory() as prof:
        return run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={W},{H}", "--allow-file-access-from-files", "--virtual-time-budget=6000",
                    "--no-first-run", "--no-default-browser-check", f"--user-data-dir={prof}"] + args, timeout=timeout)


def contact_sheets(items, out_dir: Path, prefix: str, cols=3, rows=3, tw=640, th=360):
    """items: [(label, image path)]. Writes <prefix>-01.jpg ... (cols x rows tiles, each letterboxed and labelled)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob(f"{prefix}-*.jpg"):
        old.unlink()
    font = SKILL / "assets" / "fonts" / "Inter-Black.ttf"
    per, sheets = cols * rows, []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (label, img) in enumerate(items):
            lab = str(label).replace("\\", "").replace(":", "\\:").replace("'", "")
            vf = (f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=0x222222,"
                  f"drawtext=fontfile='{font}':text='{lab}':x=10:y=10:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=8")
            r = run(["ffmpeg", "-y", "-v", "error", "-i", str(img), "-vf", vf, "-frames:v", "1", f"{tmp}/{i:05d}.png"])
            if r.returncode:
                run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x222222:s={tw}x{th}", "-frames:v", "1", f"{tmp}/{i:05d}.png"])
        for s in range(0, len(items), per):
            chunk = sorted(Path(tmp).glob("*.png"))[s:s + per]
            listf = Path(tmp) / f"list{s}.txt"
            listf.write_text("".join(f"file '{c}'\n" for c in chunk))
            out = out_dir / f"{prefix}-{s // per + 1:02d}.jpg"
            run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listf),
                 "-vf", f"tile={cols}x{rows}:color=0x111111", "-frames:v", "1", "-q:v", "3", str(out)])
            sheets.append(out)
    return sheets


# ---------- research ----------
def channel_url(c: str):
    c = c.strip().rstrip("/")
    if c.startswith("@"):
        c = "https://www.youtube.com/" + c
    if not c.startswith("http"):
        c = "https://www.youtube.com/@" + c
    c = re.sub(r"/(videos|shorts|streams|featured|playlists)$", "", c)
    return c + "/videos"


def cmd_research(channels, per, scan):
    a = assets_dir() / "STYLE RESEARCH"
    idx_f = a / "index.json"
    index = json.loads(idx_f.read_text()) if idx_f.exists() else []
    have = {e["id"] for e in index}
    for c in channels:
        url = channel_url(c)
        print(f"scanning {url} (last {scan} videos)", flush=True)
        r = run(["yt-dlp", "--flat-playlist", "-J", "--playlist-end", str(scan), url], timeout=300)
        if r.returncode:
            print(f"  RESEARCH_FAILED {c}: {r.stderr.strip()[-300:]}"); continue
        data = json.loads(r.stdout)
        chan = data.get("channel") or data.get("uploader") or data.get("title") or c
        handle = re.sub(r"[^\w.-]+", "_", (data.get("uploader_id") or chan).lstrip("@"))
        vids = [e for e in data.get("entries") or [] if e.get("id") and e.get("view_count")]
        if not vids:
            print(f"  no videos with view counts for {c}"); continue
        med = statistics.median(e["view_count"] for e in vids) or 1
        top = sorted(vids, key=lambda e: e["view_count"], reverse=True)
        # biggest outliers first: a thumbnail that beat its own channel's median is the one worth studying
        top = sorted(top[:max(per * 2, per)], key=lambda e: e["view_count"] / med, reverse=True)[:per]
        d = a / handle
        d.mkdir(exist_ok=True)
        got = 0
        for e in top:
            f = d / f"{e['id']}.jpg"
            if not f.exists():
                for q in ("maxresdefault", "hqdefault"):
                    try:
                        fetch(f"https://i.ytimg.com/vi/{e['id']}/{q}.jpg", f); break
                    except Exception:  # noqa: BLE001 (maxres is missing on older videos)
                        continue
            if not f.exists():
                continue
            got += 1
            row = {"id": e["id"], "channel": chan, "handle": handle, "title": e.get("title", ""),
                   "views": e["view_count"], "outlier": round(e["view_count"] / med, 1), "file": f"{handle}/{f.name}"}
            if e["id"] in have:
                index = [row if x["id"] == e["id"] else x for x in index]
            else:
                index.append(row); have.add(e["id"])
        print(f"  {chan}: {got} thumbnails (channel median {int(med):,} views)", flush=True)
    idx_f.write_text(json.dumps(index, indent=1))
    cmd_sheets()


def cmd_sheets():
    a = assets_dir() / "STYLE RESEARCH"
    index = json.loads((a / "index.json").read_text()) if (a / "index.json").exists() else []
    if not index:
        die("ASK_SYDNEY", "no research yet: run research with channel links first")
    index.sort(key=lambda e: (e["handle"], -e["outlier"]))
    for k, e in enumerate(index, 1):
        e["n"] = k
    (a / "index.json").write_text(json.dumps(index, indent=1))
    sheets = contact_sheets([(f"#{e['n']} {e['outlier']}x", a / e["file"]) for e in index], a / "_sheets", "sheet")
    lines = [f"#{e['n']:<4} {e['outlier']:>5}x  {e['views']:>11,}  {e['channel'][:24]:<24}  {e['title']}" for e in index]
    (a / "_sheets" / "index.txt").write_text("\n".join(lines) + "\n")
    print(f"RESEARCH {len(index)} thumbnails from {len({e['handle'] for e in index})} channels")
    print(f"SHEETS {len(sheets)} in {a / '_sheets'} (9 per sheet, labelled #n and outlier score)")
    print(f"INDEX {a / '_sheets' / 'index.txt'}")


# ---------- start (transcript) ----------
def cmd_start(path):
    project, video = resolve_project(path)
    w = work(project)
    meta_f = w / "meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    meta.update({"project": str(project), "video": str(video), "name": project.name,
                 "duration": round(duration(video), 1)})
    meta.setdefault("created", datetime.now().isoformat(timespec="seconds"))
    meta_f.write_text(json.dumps(meta, indent=1))
    out = w / "transcript.txt"
    editor_t = project / "TRANSCRIPTIONS" / "transcript.txt"
    if out.exists() and out.stat().st_size > 50:
        src = "cached"
    elif editor_t.exists() and editor_t.stat().st_size > 50:
        shutil.copy(editor_t, out); src = "TRANSCRIPTIONS/transcript.txt"
    else:
        if not shutil.which("whisper-cli") or not WHISPER_MODEL.exists():
            die("ASK_SYDNEY", f"no transcript and Whisper isn't set up (whisper-cli + {WHISPER_MODEL}). "
                              "Run the video editor's transcribe once, or paste what the video is about.")
        print(f"transcribing {video.name} ({meta['duration'] / 60:.1f} min) with Whisper Large V3...", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
            r = run(["whisper-cli", "-m", str(WHISPER_MODEL), "-f", str(wav), "-l", "en", "-t", "8", "-nt",
                     "-otxt", "-of", str(Path(tmp) / "t")])
            if r.returncode or not (Path(tmp) / "t.txt").exists():
                die("STEP_FAILED", f"whisper: {r.stderr.strip()[-400:]}")
            txt = re.sub(r"[ \t]+", " ", (Path(tmp) / "t.txt").read_text()).strip()
            out.write_text(txt + "\n")
        src = "Whisper Large V3"
    words = len(out.read_text().split())
    print(f"PROJECT={project}\nVIDEO={video}\nTRANSCRIPT={out}  ({words} words, from {src})\nWORK={w}")


# ---------- photos / frames / cutout ----------
def bank():
    a = assets_dir()
    tags_f = a / "PHOTOS" / "photos.json"
    tags = json.loads(tags_f.read_text()) if tags_f.exists() else {}
    photos = sorted(p for p in (a / "PHOTOS").rglob("*") if p.suffix.lower() in IMG_EXT and not p.name.startswith("."))
    return a, photos, tags, tags_f


def cmd_photos(sheet):
    a, photos, tags, tags_f = bank()
    if not photos:
        print(f"PHOTO_BANK_EMPTY {a / 'PHOTOS'}  (use frames from the video for now, and ask Sydney to drop photos there)")
        return
    untagged = []
    for k, p in enumerate(photos, 1):
        rel = str(p.relative_to(a / "PHOTOS"))
        t = tags.get(rel)
        if not t:
            untagged.append(rel)
        print(f"#{k:<3} {rel}  ::  {t or 'UNTAGGED'}")
    if untagged:
        print(f"UNTAGGED {len(untagged)}: look at the sheet and add them to {tags_f} as "
              '{"file.jpg": "expression, gaze, pose, framing, outfit, light/dark bg"}')
    if sheet or untagged:
        sheets = contact_sheets([(f"#{k}", p) for k, p in enumerate(photos, 1)], a / "PHOTOS" / "_sheets", "photos",
                                cols=4, rows=3, tw=400, th=500)
        print("PHOTO_SHEETS " + "  ".join(str(s) for s in sheets))


def cmd_frames(project_path, n):
    project, video = resolve_project(project_path)
    w = work(project)
    d = w / "frames"
    shutil.rmtree(d, ignore_errors=True); d.mkdir()
    dur = duration(video)
    if not dur:
        die("STEP_FAILED", f"can't read {video}")
    for k in range(n):
        t = dur * (k + 0.5) / n
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "2",
             str(d / f"f{k + 1:02d}-{int(t // 60)}m{int(t % 60):02d}s.jpg")])
    frames = sorted(d.glob("f*.jpg"))
    sheets = contact_sheets([(f.stem.split("-")[0], f) for f in frames], d, "sheet", cols=4, rows=3, tw=480, th=270)
    print(f"FRAMES {len(frames)} in {d}\nSHEETS " + "  ".join(str(s) for s in sheets))
    print("Need a sharper moment near one of these? ffmpeg -ss <seconds> -i <video> -frames:v 1 <out.jpg>")


def cutout_bin():
    here = Path(__file__).resolve().parent
    b, src = here / "cutout.bin", here / "cutout.swift"
    if not b.exists() or b.stat().st_mtime < src.stat().st_mtime:
        r = run(["swiftc", "-O", "-swift-version", "5", str(src), "-o", str(b)])
        if r.returncode:
            die("STEP_FAILED", f"couldn't compile cutout.swift: {r.stderr[-600:]}")
    return b


def cmd_cutout(img, mode):
    src = Path(img).expanduser().resolve()
    if not src.exists():
        die("ASK_SYDNEY", f"no image at {src}")
    cache = assets_dir() / "_cutouts"
    stamp = int(src.stat().st_mtime)
    out = cache / f"{re.sub(r'[^\w.-]+', '_', src.stem)}-{stamp}-{mode}.png"
    if not out.exists():
        r = run([str(cutout_bin()), str(src), str(out), mode])
        if r.returncode == 3:
            die("NO_PERSON", f"no person found in {src.name}; try --mode person or another photo")
        if r.returncode:
            die("STEP_FAILED", r.stderr.strip()[-400:])
    print(f"CUTOUT={out}")


# ---------- images (KIE.ai) ----------
def kie_key():
    """KIE_API_KEY from the environment, this skill's .env, or the video editor's .env next to it."""
    if os.environ.get("KIE_API_KEY"):
        return os.environ["KIE_API_KEY"]
    envs = [SKILL / ".env", SKILL.parent / "scalr-video-editor" / ".env"]
    for env in envs:
        for line in (env.read_text().splitlines() if env.exists() else []):
            if line.strip().startswith("KIE_API_KEY="):
                v = line.split("=", 1)[1].strip().strip('"').strip("'")
                if v:
                    return v
    die("ASK_SYDNEY", f"no KIE_API_KEY. Add KIE_API_KEY=<key> (kie.ai > API keys) to {envs[0]}; never paste it in chat.")


def kie(method, path, key, body=None):
    req = urllib.request.Request(KIE + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60, context=ssl_ctx()) as r:
        data = json.loads(r.read())
    if data.get("code") != 200:          # KIE answers HTTP 200 with the real status in "code"
        raise RuntimeError(f"KIE {data.get('code')}: {data.get('msg')}")
    return data["data"]


def cmd_images(project_path, model_override, only, force):
    """_work/images.json: [{"name": "bg", "prompt": "...", "aspect": "16:9", "model": "..."}]"""
    project, _ = resolve_project(project_path)
    w = work(project)
    spec_f = w / "images.json"
    if not spec_f.exists():
        die("ASK_SYDNEY", f"write {spec_f} first")
    jobs = json.loads(spec_f.read_text())
    img_dir = w / "images"
    todo = [j for j in jobs if (j["name"] in only) or (not only and (force or not list(img_dir.glob(j["name"] + ".*"))))]
    if not todo:
        print("IMAGES_OK (nothing to generate; --force or --only to redo)"); return
    key = kie_key()
    default = model_override or BRAND.get("image_model", "gpt-image-2")
    est = sum(IMAGE_MODELS[model_override or j.get("model") or default]["credits"] for j in todo)
    try:
        bal = float(kie("GET", "/chat/credit", key))
        if bal < est:
            die("KIE_CREDITS_LOW", f"KIE balance {bal:g} credits, this needs ~{est:g} (~${est * 0.005:.2f}). Top up at kie.ai.")
    except (RuntimeError, ValueError, TypeError):
        pass
    pending, failed = {}, []
    for j in todo:
        m = IMAGE_MODELS[model_override or j.get("model") or default]
        inp = {"prompt": j["prompt"], "aspect_ratio": j.get("aspect", "16:9"), m["res"][0]: m["res"][1], **m["extra"]}
        try:
            tid = kie("POST", "/jobs/createTask", key, {"model": m["model"], "input": inp})["taskId"]
        except Exception as e:  # noqa: BLE001
            failed.append(f"{j['name']}: not submitted ({e})"); continue
        pending[tid] = j
        print(f"submitted {j['name']} ({m['model']}, {inp['aspect_ratio']})", flush=True)
    credits, deadline = 0.0, time.time() + 600
    while pending and time.time() < deadline:
        time.sleep(4)
        for tid, j in list(pending.items()):
            try:
                rec = kie("GET", f"/jobs/recordInfo?taskId={tid}", key)
            except Exception as e:  # noqa: BLE001 (transient)
                print(f"  poll {j['name']}: {e}"); continue
            if rec.get("state") == "success":
                url = json.loads(rec.get("resultJson") or "{}").get("resultUrls", [None])[0]
                for old in img_dir.glob(j["name"] + ".*"):
                    old.unlink()
                ext = (Path(url.split("?")[0]).suffix or ".png").lower()
                fetch(url, img_dir / f"{j['name']}{ext}")
                credits += float(rec.get("creditsConsumed") or 0)
                print(f"  got {j['name']}{ext}", flush=True)
                del pending[tid]
            elif rec.get("state") == "fail":
                failed.append(f"{j['name']}: {rec.get('failCode')} {rec.get('failMsg')}"); del pending[tid]
    failed += [f"{j['name']}: still running at KIE after 10 minutes" for j in pending.values()]
    print(f"KIE_CREDITS {credits:g}  (~${credits * 0.005:.2f})")
    if failed:
        print("IMAGES_FAILED (KIE doesn't charge for failed images)\n" + "\n".join("  " + f for f in failed))
        sys.exit(1)
    print("IMAGES_OK")


# ---------- build ----------
def data_uri(p: Path):
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
            ".ttf": "font/ttf", ".svg": "image/svg+xml"}.get(p.suffix.lower(), "application/octet-stream")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def cmd_build(project_path):
    project, _ = resolve_project(project_path)
    w = work(project)
    spec_f = w / "thumb.json"
    if not spec_f.exists():
        die("ASK_SYDNEY", f"write {spec_f} first (see references/thumb-spec.md)")
    spec = json.loads(spec_f.read_text())

    def resolve_file(f):
        p = Path(f).expanduser()
        p = p if p.is_absolute() else w / p
        if not p.exists():
            die("MISSING_FILE", f"{f} (looked at {p})")
        return data_uri(p)

    # inline every file so Chrome needs no file access, and the render is exactly what's in the spec
    s = json.loads(json.dumps(spec))
    if (s.get("background") or {}).get("image"):
        s["background"]["image"] = resolve_file(s["background"]["image"])
    for key in ("people", "images"):
        for el in s.get(key) or []:
            el["src"] = resolve_file(el.get("cutout") or el.get("file"))
    tpl = (SKILL / "assets" / "template.html").read_text()
    fonts = "".join(f"@font-face{{font-family:'{n}';src:url({data_uri(SKILL / 'assets' / 'fonts' / f)})}}"
                    for n, f in (("Inter Black", "Inter-Black.ttf"),))
    brand = {k: BRAND[k] for k in ("accent", "dark", "light")}
    html = (tpl.replace("/*FONTS*/", fonts)
               .replace("__SPEC__", json.dumps(s).replace("</", "<\\/"))
               .replace("__BRAND__", json.dumps(brand)))
    page = w / "render.html"
    page.write_text(html)
    out = run_chrome(["--dump-dom", page.as_uri() + "?check=1"]).stdout
    m = re.search(r'<pre id="qa">QA_START(.*?)QA_END</pre>', out, re.S)
    warnings = [x for x in (m.group(1).strip().splitlines() if m else ["QA did not run: open render.html in Chrome to see the script error"]) if x.strip()]
    versions_f = w / "versions.json"
    versions = json.loads(versions_f.read_text()) if versions_f.exists() else []
    n = (versions[-1]["version"] + 1) if versions else 1
    png = w / f"v{n}.png"
    run_chrome([f"--screenshot={png}", page.as_uri()])
    if not png.exists():
        die("STEP_FAILED", "Chrome didn't write the screenshot")
    small = w / f"v{n}-small.png"   # roughly what a phone feed shows
    run(["ffmpeg", "-y", "-v", "error", "-i", str(png), "-vf", "scale=320:-1", str(small)])
    shutil.copy(spec_f, w / f"v{n}.json")
    versions.append({"version": n, "created": datetime.now().isoformat(timespec="seconds"),
                     "concept": spec.get("concept", ""), "title": spec.get("title", ""), "changes": spec.get("changes", "")})
    versions_f.write_text(json.dumps(versions, indent=1))
    print(f"BUILT v{n}: {png}\nSMALL {small}")
    if warnings:
        print("QA_WARNINGS\n" + "\n".join("  " + x for x in warnings))
    else:
        print("QA_OK")


# ---------- notes ----------
def notes_file(project_path):
    project, _ = resolve_project(project_path)
    return work(project) / "notes.json"


def cmd_notes(project_path):
    f = notes_file(project_path)
    notes = json.loads(f.read_text()) if f.exists() else []
    open_ = [x for x in notes if not x.get("reply")]
    for x in open_:
        pin = f" at ({x['x']:.2f}, {x['y']:.2f}) [{x.get('pin_label', '')}]" if x.get("x") is not None else " (whole thumbnail)"
        print(f"{x['id']}  v{x['version']}{pin}: {x['text']}")
    print(f"OPEN_NOTES {len(open_)}")


def cmd_reply(project_path, nid, text):
    f = notes_file(project_path)
    notes = json.loads(f.read_text()) if f.exists() else []
    for x in notes:
        if x["id"] == nid:
            x["reply"] = text
            x["replied"] = datetime.now().isoformat(timespec="seconds")
            f.write_text(json.dumps(notes, indent=1)); print(f"REPLIED {nid}"); return
    die("NO_NOTE", nid)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("research"); r.add_argument("channels", nargs="+"); r.add_argument("--per", type=int, default=30)
    r.add_argument("--scan", type=int, default=150)
    sp.add_parser("sheets")
    s = sp.add_parser("start"); s.add_argument("video")
    p = sp.add_parser("photos"); p.add_argument("--sheet", action="store_true")
    f = sp.add_parser("frames"); f.add_argument("project"); f.add_argument("--n", type=int, default=24)
    c = sp.add_parser("cutout"); c.add_argument("image"); c.add_argument("--mode", choices=["subject", "person"], default="subject")
    i = sp.add_parser("images"); i.add_argument("project"); i.add_argument("--model", choices=sorted(IMAGE_MODELS))
    i.add_argument("--only", default=""); i.add_argument("--force", action="store_true")
    b = sp.add_parser("build"); b.add_argument("project")
    n = sp.add_parser("notes"); n.add_argument("project")
    rp = sp.add_parser("reply"); rp.add_argument("project"); rp.add_argument("id"); rp.add_argument("text")
    x = ap.parse_args()
    if x.cmd == "research": cmd_research(x.channels, x.per, x.scan)
    elif x.cmd == "sheets": cmd_sheets()
    elif x.cmd == "start": cmd_start(x.video)
    elif x.cmd == "photos": cmd_photos(x.sheet)
    elif x.cmd == "frames": cmd_frames(x.project, x.n)
    elif x.cmd == "cutout": cmd_cutout(x.image, x.mode)
    elif x.cmd == "images": cmd_images(x.project, x.model, [v for v in x.only.split(",") if v.strip()], x.force)
    elif x.cmd == "build": cmd_build(x.project)
    elif x.cmd == "notes": cmd_notes(x.project)
    elif x.cmd == "reply": cmd_reply(x.project, x.id, x.text)
