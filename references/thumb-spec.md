# thumb.json: the thumbnail spec

`THUMBNAIL/_work/thumb.json` describes one thumbnail; `thumb.py build` renders it at 1280x720. Positions are **fractions
of the frame** (0-1; x of 1280, y of 720) or pixels if greater than 1.5. Colors take hex or `accent` / `dark` / `light`.
File paths are relative to `THUMBNAIL/_work/` or absolute. Layers, back to front: background → images (z 1) →
people (z 2) → text (z 3) → shapes (z 4) → html (z 5). Set `"z"` on any element to reorder it; for the word-behind-head
layout give the text `"z": 1`.

```json
{
  "title": "Working title, shown under the thumbnail in the review feed preview",
  "concept": "B: Word behind head",
  "changes": "v2: bigger face, moved text up (what changed vs last version, shown in the review page)",
  "background": {"image": "images/bg.png", "color": "dark", "position": "center", "dim": 0.15, "blur": 0,
                 "gradient": "linear-gradient(to top, rgba(11,11,12,.95) 0%, rgba(11,11,12,0) 45%)"},
  "images": [{"file": "images/dashboard.png", "x": 0.55, "y": 0.18, "w": 0.4, "rotate": -4, "radius": 18,
              "shadow": true, "border": "light", "border_px": 6}],
  "people": [{"cutout": "/…/THUMBNAIL ASSETS/_cutouts/IMG_2041-…-subject.png", "x": 0.30, "height": 0.95, "bottom": 0,
              "outline": "light", "outline_px": 5, "glow": "accent", "glow_px": 50, "shadow": true,
              "brightness": 1.05, "contrast": 1.08, "saturate": 1.0}],
  "texts": [{"text": "KILLER\nHOOKS", "x": 0.52, "y": 0.10, "w": 0.45, "h": 0.5, "size": 150, "align": "left",
             "color": "light", "accent_words": [], "box_words": ["HOOKS"], "word_box": "accent", "word_box_text": "light",
             "underline_words": [], "underline": "accent", "serif_words": [],
             "stroke": null, "stroke_px": 4, "shadow": true, "uppercase": true, "rotate": 0, "fit": true, "line_height": 0.92}],
  "shapes": [{"type": "arrow", "from": [0.62, 0.55], "to": [0.78, 0.72], "curve": 0.25, "color": "light", "width": 8},
             {"type": "ring", "x": 0.8, "y": 0.4, "rx": 0.07, "ry": 0.05, "color": "accent", "width": 10}],
  "html": "<div style='position:absolute;left:60px;top:40px;font:700 36px Didot;font-style:italic;color:#F4F4F2'>escape hatch</div>"
}
```

Notes
- **people.x** is the person's horizontal *center*; **height** is the cutout's height as a fraction of 720 (above 1.0 crops
  it at the bottom, which reads as "closer"); **bottom** is the gap from the bottom edge (negative pushes it below the frame).
- **outline**: a thin white sticker edge (classic, but use it sparingly; the research mostly uses a clean cutout with a
  shadow and glow). **glow**: a soft colored rim behind the person, usually accent on dark backgrounds.
- **text.w / h**: the box the text must fit in; it auto-shrinks (`"fit": false` to stop that) and QA warns below 60px.
- `\n` in text forces line breaks. Use them: break where the meaning breaks.
- Word styles match whole words, case-insensitive: `accent_words` (blue text), `box_words` (solid box behind the word),
  `underline_words` (blue hand-drawn swoosh), `serif_words` (italic Didot, not uppercased).
- `background.gradient` is a CSS background layered over the image, for the black bottom fade behind a bottom title.
- QA (printed by build): text off-frame, text in the duration-badge corner, more than 6 words, text over most of the person,
  text shrunk too small.
