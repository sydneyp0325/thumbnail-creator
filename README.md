# thumbnail-creator

A Claude Code skill that makes YouTube thumbnails from a video, with you in the loop.

1. **Transcribe**: Whisper Large V3 on your Mac (or an existing transcript).
2. **Pitch**: 3 written thumbnail concepts in a style distilled from outlier thumbnails of channels you pick.
3. **Build**: the picked concept, made from a KIE.ai-generated background/objects, a real photo of you cut out with Apple Vision (on-device), and headline text rendered in your brand font and colors by headless Chrome.
4. **Review**: a local Frame.io-style review page with pinned notes, versions, and a preview of the thumbnail in a YouTube feed next to real outlier thumbnails. Revise until you click **Approve**, which saves a 1280x720 JPG (under 2 MB) and a PNG to the project's `THUMBNAIL` folder.

It also studies channels: `thumb.py research @channel ...` ranks each channel's videos by outlier score (views ÷ the channel's median), pulls the top thumbnails, and builds numbered contact sheets for Claude to distill into `references/style-guide.md`.

## Setup
- macOS 14+ (Apple Vision subject lift), Python 3, Google Chrome, `ffmpeg`, `yt-dlp`.
- Optional, for transcription: `whisper-cli` (whisper.cpp) with `~/.cache/whisper-cpp/ggml-large-v3.bin`.
- A [KIE.ai](https://kie.ai) API key: `KIE_API_KEY=...` in `.env` (see `.env.example`) or in your environment.
- Install as a skill: clone into `~/.claude/skills/scalr-thumbnail-creator` (or symlink it there). The folder name is the command name.
- Photos and research live in a `THUMBNAIL ASSETS` folder (`PHOTOS/`, `STYLE RESEARCH/`), found in Google Drive's `Content OS` or set with `THUMB_ASSETS=/path`.

Make it yours: change `brand.json` (colors, model), `assets/fonts`, and the branding section of `references/style-guide.md`.

## Use
In Claude Code: `/scalr-thumbnail-creator /path/to/video.mp4`.

Built for [@sydneypoeira](https://www.youtube.com/@sydneypoeira). Inter font © The Inter Project Authors, SIL Open Font License.
