---
name: scalr-thumbnail-creator
description: Sydney's YouTube thumbnail maker for @sydneypoeira. Sydney calls /scalr-thumbnail-creator and drops the path to a video inside a Content OS project folder; this transcribes it (Whisper, on this Mac), pitches 3 written thumbnail concepts in a style distilled from top outlier thumbnails, and after Sydney picks one, builds it: a KIE.ai-generated background/objects, a real cut-out photo of Sydney from the THUMBNAIL ASSETS photo bank, Inter Black text in SCALR brand colors. Then it opens a Frame.io-style review pane (pinned notes, versions, feed preview next to competitors) for revisions until Sydney clicks Approve, which saves the JPG to the project's THUMBNAIL folder. Also studies new YouTube channels to refresh the thumbnail style. Use whenever Sydney mentions a thumbnail, YouTube thumbnail, thumbnail ideas or concepts, notes on a thumbnail, or wants to study/copy the thumbnail style of channels, even without the word "scalr-thumbnail-creator". Use instead of graphics-designer for anything on Sydney's channel. Not for video editing, reels, carousels or ad creative.
---

# scalr-thumbnail-creator

## Goal
From one video, a finished 1280x720 YouTube thumbnail that Sydney approved in the review pane, saved as
`<project>/THUMBNAIL/<video name>-THUMBNAIL.jpg` (plus a lossless .png).

`<skill>` = this skill's folder. Every script takes quoted paths (Drive paths have spaces). Run `python3 "<skill>/scripts/thumb.py" ...`.

## Where things live
- **Project:** a Content OS project folder (LONG FORM / SHORT FORM, from PROJECT TEMPLATE). Sydney drops the video's path
  (RAW INPUTS or FINAL OUTPUTS) or the project folder; `thumb.py start` finds the project. Work files go in
  `THUMBNAIL/_work/`. Never change RAW INPUTS, DRAFTS or FINAL OUTPUTS: those belong to the video editor.
- **THUMBNAIL ASSETS** (Content OS › THUMBNAIL ASSETS, Google Drive):
  - `PHOTOS/`: Sydney's real photos for thumbnails; `photos.json` tags each one (expression, gaze, pose, framing).
  - `STYLE RESEARCH/`: the studied thumbnails, `index.json`, `_sheets/` (numbered contact sheets + `index.txt`).
  - `_cutouts/`: cached cut-outs.
- **Style:** `references/style-guide.md` (layouts L1-L6, branding rules, checklist). **Spec:** `references/thumb-spec.md`.
- **Brand rules:** `SCALR AI/CLAUDE.md` and `SCALR AI/reference/voice-guide.md`.
- KIE key: `KIE_API_KEY` in `<skill>/.env`, or in `scalr-video-editor/.env` (shared with the other SCALR skills).

## Workflow

### 1. Start
`thumb.py start "<video path>"` prints PROJECT, VIDEO, TRANSCRIPT. It reuses the video editor's
`TRANSCRIPTIONS/transcript.txt` when there is one; otherwise it runs Whisper Large V3 here (about 1 minute of compute per 5-10 min of
video, so run it in the background for long videos). No path given: ask once for it, and nothing else.

### 2. Understand the video, then pitch 3 concepts (written, no images yet)
Read the transcript in full, `references/style-guide.md`, and the voice guide. Work out: the one promise of the video,
the tension or contrarian angle, the payoff the viewer gets, and any concrete objects, tools or numbers Sydney actually says.

Check the photo bank (`thumb.py photos`) so each concept names a real photo, or a moment in the video when the bank has
nothing that fits. If it prints UNTAGGED, read the photo sheet it makes and add a tag line per photo to `photos.json`
first (expression, gaze direction, pose/hands, framing, outfit, background). Tags make picking photos fast later.

Send Sydney exactly this, three concepts with **different angles** (e.g. curiosity, contrast/contrarian, outcome/system),
each built on a different layout from the style guide:

```
THUMBNAIL CONCEPTS: <project name>
What the video delivers: <one line>

A · <angle name> (L2 Word Behind Head)
Text: "<1-5 words>"  (box on "<word>")
Sydney: <photo #/file or "frame at 4:12">, <expression>, <position/size>
Visual: <background + the one object that carries the idea>
Why it gets the click: <one line, tied to the title/promise>
Suggested title pairing: <title idea that doesn't repeat the text>

B · ...
C · ...

My pick: <letter>, because <one line>. Reply with a letter, a mix ("A's text on C's layout"), or changes.
```

Stop there and end the turn. Build nothing until Sydney picks one or says go.

### 3. Build the picked concept
1. **Photo.** Pick from the bank by tags. If the bank is empty or nothing fits, `thumb.py frames "<project>"` pulls 24
   frames plus a contact sheet; read it, pick the sharpest frame with the right expression (eyes open, mouth closed or
   mid-smile, face not blurred), and pull a sharper frame near that time with ffmpeg if needed. Tell Sydney when you used
   a video frame because the bank had nothing that fit; it's a hint to add that kind of shot.
2. **Cut out.** `thumb.py cutout "<photo>"` → `CUTOUT=<png>`. Read the PNG. If it grabbed a chair or desk, redo
   with `--mode person`, but person mode cuts a *hole* wherever a mic, mic arm or object crosses the body. With a
   mic in front of the torso (typical for frames from the video), keep subject mode and push the person down
   (`"bottom": -0.25` or so) so the mic falls below the frame, or pick a frame where nothing crosses the body.
   If hair edges are bad on a busy photo, pick another photo.
3. **Generate the background and objects** with KIE. Write `THUMBNAIL/_work/images.json`:
   `[{"name": "bg", "prompt": "...", "aspect": "16:9"}, {"name": "obj", "prompt": "...", "aspect": "1:1"}]`, then
   `thumb.py images "<project>"`. Prompt recipe: the scene, its style (clean photographic or crisp 3D render), the
   palette (near-black #0B0B0C with soft #3CADFF rim light, or off-white #F4F4F2 paper/grid), **where the empty space is**
   (e.g. "left 45% empty for a person, upper right clear for text"), and always "no text, no letters, no logos, no
   people". Objects: "isolated on a plain white background" (or ask for a transparent-looking render), and cut them out
   with `thumb.py cutout --mode subject` if they need to float. Read every image; regenerate any with stray text, the
   wrong palette, or clutter where the person or text goes (`--only bg`). Use the real logo/UI screenshot over a generated
   one whenever Sydney has it; it's the real thing. `KIE_CREDITS_LOW` = stop and tell Sydney the balance and what's needed.
4. **Compose.** Write `THUMBNAIL/_work/thumb.json` (see `references/thumb-spec.md`), then `thumb.py build "<project>"`.
   It renders `v<N>.png` and `v<N>-small.png` and prints QA warnings.
5. **Look at it like a viewer.** Read `v<N>.png` *and* `v<N>-small.png`. Run the style guide's checklist. Fix QA warnings
   and anything off (face too small, text fighting the face, muddy contrast), then rebuild. Only Sydney's review sees
   versions after this point, so get v1 right; aim for 1-3 internal rebuilds.

### 4. Review pane
Start the review server in the background (`run_in_background: true`):
```bash
python3 "<skill>/scripts/review_server.py" "<project>"
```
Read its `REVIEW_URL=` line and open it in the browser pane (`preview_start` with that url). It's local only; nothing
goes to an outside Frame.io account. The page shows the thumbnail big, pinned notes (Sydney clicks the image to pin one), general notes,
version history, and the thumbnail in a YouTube feed and phone list next to real outlier thumbnails from the research.
Tell Sydney in 1-2 lines what you built and that it's in the pane, then end the turn. When Sydney clicks **Send notes**
or **Approve**, the server prints `SUBMIT_JSON={...}` and exits, which brings you back.

### 5. Apply notes
`thumb.py notes "<project>"` lists the open notes: version, where the pin is (fractions + area like "right-top"), and
text. Read them like a designer would ("face is lost" = bigger face or more contrast; "too busy" = cut an element).
Change `thumb.json` (and regenerate only the images a note is about), set `"changes"` to a one-line summary, rebuild,
look at it again, then answer every note: `thumb.py reply "<project>" <id> "Done: <what changed>"`, or
`"Didn't change: <why>"` when a note conflicts with a rule (e.g. an unconfirmed number). Restart the review server
(same command); the open page picks up the new version by itself. Repeat until Sydney approves.

A note that sets a standing preference ("always…", "never…", "I hate X") goes into `references/style-guide.md`
under *Sydney's standing preferences* (create the section if it isn't there), so every later thumbnail follows it.

### 6. Approve
The Approve button exports the approved version to `THUMBNAIL/<video name>-THUMBNAIL.jpg` (under YouTube's 2 MB) and a
`.png`, and the server prints `SUBMIT_JSON={"status": "approved", "exported": ...}`. If it carried notes that weren't
sent, apply them, rebuild, tell Sydney, and have Sydney approve the new version (restart the server). Confirm the saved path in one line.

## Studying channels (refreshing the style)
When Sydney gives channels to study ("analyze these thumbnails", "copy the style of X"):
`thumb.py research <url|@handle> ... [--per 30]`. It ranks each channel's last 150 long-form videos by outlier score
(views ÷ that channel's median), downloads the top thumbnails and makes numbered 3x3 sheets. Read **every** sheet, look at
what the high-outlier ones share versus the low ones, and rewrite `references/style-guide.md` in the same structure:
shared patterns, layout table with `#n` examples, how it maps to SCALR branding, checklist. Keep the *Sydney's standing
preferences* section. Tell Sydney the 3-5 biggest takeaways in chat.

## Rules
- Sydney's face is always a real photo, never AI-generated or AI-altered beyond light/contrast. Generated images never
  contain text; all text comes from the template, in Inter Black (Didot italic only as the occasional accent word).
- Text on a thumbnail follows the brand voice: no hype, no income promises, no numbers Sydney didn't say or that aren't
  confirmed in CLAUDE.md, no client names. Unconfirmed claims ("$4.5M in 180 days") never go on a thumbnail.
- Never copy a researched thumbnail outright (its exact composition, wording, or another creator's face or brand).
  Use the patterns, in SCALR branding.
- Nothing goes in THUMBNAIL except through Approve. Never touch the video editor's folders. Keep SCALR assets out of other
  businesses' work.
- Ask before: deleting anything in Drive, spending more than ~100 KIE credits on one thumbnail, or changing the style guide
  for anything other than a research refresh or a standing preference.

## Lessons learned
(Add one line per lesson from Sydney's notes.)
