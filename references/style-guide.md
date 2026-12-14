# Thumbnail style guide (SCALR AI)

Distilled 2026-12-13 from 90 outlier thumbnails (each one's views ÷ its channel's median) from three channels Sydney picked:
Kallaway (@kallawaymarketing), Nick Saraev (@nicksaraev), Jack Mason (@longevitypenguin). The source images and numbered
contact sheets are in Content OS › THUMBNAIL ASSETS › STYLE RESEARCH (`_sheets/index.txt` maps `#n` to channel, title, views).
Refresh with `thumb.py research <channels>`, then re-read the sheets and rewrite this file. Don't patch it line by line.

The goal isn't to copy any one creator. Take the patterns they all share and render them in Sydney's brand.

## What the outliers have in common

1. **One idea, readable in half a second.** 1-4 words of text, max 5. The text names the *topic or the tension*
   ("KILLER HOOKS", "It's Not Luck", "Content is Easy", "$500k at 23"), never the full title. The title does the explaining.
   Thumbnail text and title must not repeat each other.
2. **A big, calm face looking straight at the lens.** The face takes up 35-55% of the frame height, with the eyes in the upper
   third. Expressions are *composed*: a slight smirk, a raised brow, a hand on the chin, a knowing look. Almost none are
   mouth-open shock faces. That fits Sydney's calm, analytical register, so lean into it.
3. **One visual object that *is* the concept.** A rising curve with platform icons on it (#2, #8, #12), a fishhook in a
   brain (#3, #10), a story arc drawn on graph paper (#1, #18, #29), app icons held up like trophies (#4, #37), a real
   dashboard or UI (#36, #40, #74). The object carries the meaning; the face carries the trust.
4. **High contrast, few colors.** A near-white or near-black field, a person, and **one** accent color used on 1 word or
   1 graphic line. The accent is never spread around.
5. **Depth tricks that make it pop:** the big headline word sits *behind* the head (#5 "HOOK", #31 "CONTENTPRENEUR",
   #71 "WAKE UP"); the bottom fades to black so the white text reads; there's a soft vignette or glow behind the person.
6. **Mixed type for emphasis:** heavy sans for the base word plus one word set differently: an italic serif ("KILLER
   *HOOKS*", "feels like *cheating*", "Hook *Masterclass*"), a solid color box behind the word ("**Addicting**" in a blue
   pill, "basically [cheating]"), or a hand-drawn underline swoosh ("Storytelling" underlined in blue).
7. **Hand-drawn annotations:** a thin arrow or a handwritten label pointing at the key thing ("We are here →", "23 y/o
   Founder"). Use at most one per thumbnail.
8. **Nothing in the bottom-right corner**, where YouTube puts the duration badge.

## The layouts that recur (pick one per concept)

| Code | Layout | When | Examples |
|---|---|---|---|
| **L1 Face + Curve** | Person on the left or center, a growth line or arc drawn across a light grid with icons on it, short text upper right | Results, change, "this is where it's going" | #2, #8, #12, #18 |
| **L2 Word Behind Head** | One giant word (Inter Black, 200-300px) across the full width, the person cut out in front covering part of it, 1 small qualifier line | One-concept videos, masterclasses | #5, #31, #71 |
| **L3 Face + Object** | Person on one side (often pointing or holding something), one hero object on the other (UI card, app icon, prop), 2-4 words above | Tools, systems, "how I do X" | #4, #11, #44, #64, #77 |
| **L4 Bottom Title** | Person centered and big, concept visual behind them, title at the bottom over a black fade, 1 word highlighted | Educational deep dives | #1, #6, #29, #30, #33 |
| **L5 Split Contrast** | Left vs right (normal vs addictive, before vs after), labels on both sides, face in the middle | Contrarian takes, "most people do X" | #7 |
| **L6 Big Number** | A number in a solid box (red/orange in the research, **blue in ours**) plus 2-3 words, face on the right | Only when the number is real and said in the video | #41, #43 |

## In SCALR AI branding

- **Colors:** dark `#0B0B0C`, light `#F4F4F2`, accent `#3CADFF` (blue). The blue does the job red and orange do in the
  research: one word, one line, one ring. Platform/tool icons keep their real colors; that's fine and adds pop.
  Default to a **light grid/paper field** (Kallaway's best performers) or a **deep near-black field with a soft blue rim
  light**. Alternate between them across videos so the channel doesn't look identical.
- **Type:** Inter Black for every headline. For the "one different word" trick, use (in order of preference) a blue
  word box (`box_words`), the blue underline swoosh (`underline_words`), or the accent color (`accent_words`). An italic
  serif word (`serif_words`, Didot) is allowed but use it sparingly, about one in four thumbnails, since Inter Black is the brand.
  Text is white on dark, `#0B0B0C` on light. Uppercase for 1-2 word punches; sentence case for 3-5 word phrases.
- **Sydney:** a real photo, cut out, with a subtle shadow, never AI-generated. A calm, direct, confident gaze; a knowing half-smile;
  a pointing hand when there's an object to point at. Size the face so it's still recognisable at 168px wide.
- **Backgrounds and objects:** generated with KIE. Keep them clean, photographic or crisp 3D, with negative space where the
  text goes. Never let the generated image contain text; text is always rendered by the template.
- **Voice rules still apply:** no hype, no income promises, no invented numbers. A number goes on a thumbnail only if Sydney
  says it in the video *and* it's Sydney's own verified result (see CLAUDE.md for which numbers are confirmed). No results claims that would need the disclaimer. Contrarian is good
  ("Stop Prompting", "AI Isn't the Strategy"), clickbait that the video doesn't pay off is not.

## Checklist before showing a version
- [ ] Reads at phone size (look at `v<N>-small.png`): face recognisable, every word legible.
- [ ] 1-5 words, one idea, doesn't repeat the title.
- [ ] One accent use only. Bottom-right corner clear.
- [ ] Face not covered by text; eyes in the upper half.
- [ ] Stands out against the reference thumbnails in the review page's feed preview (contrast, not sameness).
