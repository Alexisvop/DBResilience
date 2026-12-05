---
name: DBResilience
description: A provenance record for seventeen PostgreSQL reliability claims, bound by one red custody ribbon.
colors:
  ribbon-red: "#a8201a"
  ribbon-red-deep: "#7c1510"
  ribbon-red-light: "#cf5a4c"
  ruby-wash: "#ecc8bc"
  archival-buff: "#ebe2cd"
  buff-deep: "#e1d5bb"
  buff-light: "#f2ebdb"
  ledger-rule: "#cbbb9a"
  iron-gall-ink: "#29231d"
  ledger-taupe: "#5d5446"
  unwoven-thread: "#7a7266"
  stamp-ink: "#5f584e"
typography:
  display:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "clamp(2.5rem, 5vw, 4.6rem)"
    fontWeight: 600
    lineHeight: 0.98
    letterSpacing: "-0.018em"
  headline:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "clamp(2.2rem, 4.2vw, 3.6rem)"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "1.55rem"
    fontWeight: 600
    lineHeight: 1.15
  title-italic:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "1.7rem"
    fontWeight: 400
    lineHeight: 1.05
  body:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.55
    fontFeature: "\"onum\", \"pnum\""
  label:
    fontFamily: "Ibarra Real Nova, Iowan Old Style, Georgia, serif"
    fontSize: "1.02rem"
    fontWeight: 600
    letterSpacing: "0.08em"
    fontFeature: "\"c2sc\", \"smcp\", \"lnum\", \"tnum\""
  typed:
    fontFamily: "Courier Prime, Courier New, monospace"
    fontSize: "0.86em"
    fontWeight: 400
    letterSpacing: "0em"
    fontFeature: "\"tnum\", \"lnum\""
rounded:
  none: "0px"
  knot: "50%"
spacing:
  space-1: "4px"
  space-2: "8px"
  space-3: "12px"
  space-4: "16px"
  space-5: "24px"
  space-6: "32px"
  space-7: "48px"
  space-8: "72px"
  space-9: "112px"
  gutter: "clamp(20px, 4vw, 64px)"
  rail: "272px"
components:
  button-ribbon:
    backgroundColor: "{colors.ribbon-red}"
    textColor: "{colors.buff-light}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0 40px 0 26px"
    height: "52px"
  button-ribbon-hover:
    backgroundColor: "{colors.ribbon-red-deep}"
    textColor: "{colors.buff-light}"
  control:
    backgroundColor: "{colors.buff-light}"
    textColor: "{colors.iron-gall-ink}"
    rounded: "{rounded.none}"
    padding: "0 12px"
    height: "44px"
  control-play:
    backgroundColor: "{colors.ribbon-red}"
    textColor: "{colors.buff-light}"
    rounded: "{rounded.none}"
    padding: "0 24px 0 16px"
    height: "44px"
  chip:
    backgroundColor: "transparent"
    textColor: "{colors.iron-gall-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0 16px"
    height: "40px"
  chip-selected:
    backgroundColor: "{colors.ruby-wash}"
    textColor: "{colors.ribbon-red}"
  lang-toggle-active:
    backgroundColor: "{colors.ribbon-red}"
    textColor: "{colors.buff-light}"
    padding: "6px 14px"
    height: "36px"
  accession-card:
    backgroundColor: "{colors.buff-light}"
    textColor: "{colors.iron-gall-ink}"
    rounded: "{rounded.none}"
    padding: "16px"
  run-card:
    backgroundColor: "{colors.buff-light}"
    textColor: "{colors.iron-gall-ink}"
    rounded: "{rounded.none}"
    padding: "16px 16px 12px"
  verdict-knot:
    rounded: "{rounded.knot}"
    size: "14px"
---

# Design System: DBResilience

## Overview

**Creative North Star: "The Provenance Ribbon"**

The page is a museum provenance record, not a case study. One red custody ribbon is the single structural device: it runs through the whole record phase by phase, and its weave tells the reader how much each claim can bear. Solid silk where a claim passed, two hairline threads where it passed with limitations, an unwoven dashed gray where it was not verified. Everything else (ledger rows, accession cards, bookmark tabs, the archive stamp) is the stationery of a registrar who keeps failed attempts in the file.

The ground is laid archival paper: a warm buff with faint chain lines and fibre noise, never white. Type is a Spanish ledger serif set solid, in small caps and in italic, with a typewriter face reserved for the accession data. Density is that of a catalogue: generous section breathing (72px rhythm) around tightly ruled rows. Depth is flat; nothing floats. Motion is ink being drawn: a ribbon scaling in along its path, a fold opening, never a loop.

**Key Characteristics:**
- One red, used as custody line, primary action, focus and verdict ink; no second accent.
- Verdicts carried redundantly by ribbon form, knot glyph and the literal verdict word.
- Square, ruled, hairline-framed surfaces; the only curves are knots and the stamp.
- Serif everywhere except machine facts, which are typed in Courier Prime.
- Flat paper with no shadows; hierarchy comes from rules, red and type.

## Colors

A two-temperature archive: warm buff paper and brown-black ink, crossed by a single saturated ribbon red.

### Primary
- **Ribbon Red** (ribbon-red): the custody ribbon, the PASS knot, section titles, the hero headline, the primary ribbon button, active nav, selection and every focus outline. It is the only accent.
- **Deep Ribbon** (ribbon-red-deep): the shadowed edge of the silk, hover state of red actions, and ledger values in the replay facts.
- **Ribbon Sheen** (ribbon-red-light): the thin highlight stroke inside the silk and the bookmark's woven line. Never used for text.
- **Ruby Wash** (ruby-wash): a translucent tint (mixed at 45 to 70 percent) for selected chips, the current replay event and a targeted ledger row. Never a solid fill.

### Neutral
- **Archival Buff** (archival-buff): the page ground, carrying the laid-paper texture.
- **Light Buff** (buff-light): text on red, and the faint fill of accession cards, run cards, lab plates and controls.
- **Deep Buff** (buff-deep): reserved paper tone for deeper stock.
- **Ledger Rule** (ledger-rule): every hairline rule, frame and tick. A non-text colour only.
- **Iron-Gall Ink** (iron-gall-ink): body text and titles that are not red.
- **Ledger Taupe** (ledger-taupe): secondary text, intros, captions, small-caps field labels.
- **Unwoven Thread** (unwoven-thread): the NOT VERIFIED ribbon, its dashed knot and caveat dashes. Strokes only, never text; 3.7:1 on Archival Buff, above the 3:1 floor for graphics.
- **Stamp Ink** (stamp-ink): the archive stamp ring, the failed-run frame, future replay events and quiet small text (NOT VERIFIED, null measurements, short hashes). It measures 5.4:1 on Archival Buff and 4.8:1 on Deep Buff, so it passes AA for small text.

### Named Rules
**The One Ribbon Rule.** Ribbon Red is the only accent. Hierarchy that is not red is made with ink, taupe, rules and type, never with a second hue.

**The Form Before Colour Rule.** A verdict is always encoded by form, glyph and text together: ribbon weave (solid silk, twin hairlines, dashed unwoven gray), knot glyph (filled, ringed with a core, dashed open ring, cross for FAIL) and the literal verdict word. Colour alone never carries a verdict.

**The Paper Is Never White Rule.** The ground is Archival Buff with its chain lines; light surfaces are Light Buff mixed translucently over it.

## Typography

**Display Font:** Ibarra Real Nova (with Iowan Old Style, Georgia, serif), self-hosted via @fontsource in 400, 400 italic, 600 and 700.
**Body Font:** Ibarra Real Nova.
**Label/Mono Font:** Courier Prime (with Courier New, monospace), self-hosted via @fontsource in 400 and 700.

**Character:** A Spanish ledger serif doing all the talking in three registers (solid for claims, italic for commentary, small caps for labels), against a typewritten accession card for anything a machine produced.

### Hierarchy
- **Display** (600, clamp 2.5 to 4.6rem, 0.98): the hero headline only, in Ribbon Red, with its second clause in 400 italic ink. Max 21ch.
- **Headline** (600, clamp 2.2 to 3.6rem, 1.05): section titles in Ribbon Red, each under a bookmark tab.
- **Title** (600, 1.55rem, 1.15): scenario titles in ledger rows; lab names step up to 2rem.
- **Title Italic** (400 italic, 1.7rem): phase titles, preceded inline by a small-caps phase number in red.
- **Body** (400, 1.125rem, 1.55; 1.0625rem under 640px): old-style proportional figures, measures of 60 to 72ch. Intros at 1.15rem in taupe.
- **Label** (600, about 1.02rem, all small caps, 0.08em tracking, lining tabular figures): verdict words, chips, nav, field labels, counts.
- **Typed** (Courier Prime 400/700, 0.86em, tabular lining figures): scenario IDs, run IDs, LSNs, SHA-256 hashes, file paths, measured values, UTC timestamps and replay offsets.

### Named Rules
**The Typed Accession Rule.** Courier Prime is reserved for IDs, LSNs, hashes, paths, values and timestamps. Prose, headings, labels and verdict words are always the serif.

**The Small-Caps Label Rule.** Labels are set in true small caps of the serif with letter-spacing, not in uppercase sans and not as text-transform. Uppercase appears only in the stamp's ring text.

**The Not Measured Rule.** A null measurement is set in serif italic, never as a typed zero.

## Layout

A two-column registrar's desk: a 272px sticky left rail (bookmark mark, section nav threaded on a hairline with circular stops, accession card, stamp) and a fluid main column with a clamp(20px, 4vw, 64px) gutter. Sections are separated by a 1px rule of red at 40 percent and padded 72px top and bottom; the spacing scale is 4, 8, 12, 16, 24, 32, 48, 72, 112px.

The scenario record is a four-column ruled ledger (thread 40px, ID 108px, body, verdict 210px). At 1180px the verdict moves above the body; at 960px the rail collapses into a sticky top bar (translucent buff with a 6px blur, horizontally scrolling nav with a fade mask) and the accession card and stamp move under the hero; at 640px the ledger becomes thread plus a single stacked column and the custody ribbon scrolls horizontally at a fixed 900px with an edge fade and a swipe hint. Labs alternate plate and label left and right, then stack.

## Elevation & Depth

Flat. There is no box-shadow anywhere in the system. Depth is conveyed by paper tone (translucent Light Buff fills over the buff ground), hairline frames in Ledger Rule, and the silk's own drawn sheen and shade strokes. The only blur is the collapsed mobile rail's backdrop.

### Named Rules
**The Flat Archive Rule.** Surfaces sit on the paper; they are framed by a 1px rule, never lifted by a shadow.

## Shapes

Square corners on every rectangle: buttons, chips, controls, cards, plates, toggles. Curves are reserved for things that are physically round: verdict knots, nav and event stops, and the archive stamp. The ribbon form language supplies the remaining silhouettes: the primary button's swallow-tail notch (a 14px V cut on the trailing edge) and the bookmark tab's notched tail. Failed runs and missing evidence use dashed outlines; a failed run's status is framed and rotated by 2 degrees like a hand stamp.

## Components

### Bookmark Tab
A small silk bookmark (14 by 30 viewBox, notched tail, a faint sheen thread) hangs from the top rule above each section title and above the brand mark in the rail and footer. It marks place; it carries no text.

### Ribbon Button (primary)
- **Shape:** square, with a 14px swallow-tail notch cut into the trailing edge.
- **Primary:** Ribbon Red fill, Light Buff label in small caps at 0.12em tracking, 52px tall, a trailing arrow icon.
- **Hover / Active:** fill deepens to Deep Ribbon over 160ms; press scales to 0.97.
- **Quiet link (secondary):** plain underlined serif text with an arrow, 44px tall.

### Replay Controls
Square 44px buttons in Light Buff with a Ledger Rule frame and small-caps labels; hover turns frame and text red; press scales to 0.97; disabled drops to 40 percent. The play control is the one filled red control.

### Chips (filter)
Square, 40px, 1px Ledger Rule frame on transparent paper, a small-caps verdict label with knot glyph and a taupe count. Hover darkens the frame to taupe; selected takes a red frame and a Ruby Wash tint. Focus is a 2px red outline at 2px offset.

### Verdict Knots
Round glyphs that sit on the thread and beside every verdict word. PASS is a filled red disc; PASS WITH LIMITATIONS is a red ring with a red core; NOT VERIFIED is a dashed open ring in Unwoven Thread; FAIL is a red cross. On the custody ribbon, knots scale to 1.45 on hover, focus or selection, and their typed ID label turns red and bold.

### Custody Ribbon
The signature. A full-width SVG ribbon folding through four phases, 17 knots on it. Its weave changes by verdict: solid silk (an 11px red stroke with a sheen and a shade line), twin 1.4px red hairlines, or two dashed gray threads (5/4 and 2/6 dash). Phase folds are marked by Ledger Rule strokes with an italic phase name and a small-caps red phase number. On load the ribbon inks in left to right (scaleX, 640ms, ease-out).

### Ruled Ledger Rows
Scenario entries are rows separated by a Ledger Rule hairline at 70 percent, with the ribbon continuing vertically through the first column in the same three weaves and a knot at each row. Filtered-out rows collapse to a dim, compact line rather than disappearing. Key-value ledgers (replay facts, fencing) set the label in ink on the left and the typed value right-aligned in Deep Ribbon.

### Accession and Run Cards
Square cards with a 1px Ledger Rule frame over a translucent Light Buff fill, 16px padding. Field labels in small-caps taupe, values in ink or typed. A failed run's frame is dashed in Stamp Ink, and its status is framed and tilted.

### Stamp
A round archive stamp, rotated -9 degrees at 88 percent opacity: a broken outer ring, a thin inner ring, uppercase serif text set on the circle and a typed red count of failed runs. It certifies that failed attempts are retained. One per view.

### Replay Track
A true-time-scale SVG track for recorded recoveries. Past events are inked as solid silk (the ink rectangle scales over 600ms), the current event is a filled red node with a thick buff ring and a typed label, future events remain a hairline red thread. Time ticks and spans are typed; the zero tick is a dashed red line. A side list of events mirrors the track with red stops, and the detail panel opens with a 240ms fold (opacity plus a 6px rise).

### Navigation
The rail nav is a small-caps list threaded on a vertical hairline with 10px circular stops; the current section fills its stop red and scales it to 1.15. The language switch is a pair of square framed buttons; the active language is filled red. On mobile the nav becomes a horizontal strip with a 2px red underline for the current item.

## Do's and Don'ts

### Do:
- **Do** encode every verdict with ribbon form, knot glyph and the verdict word together.
- **Do** keep Courier Prime to IDs, LSNs, hashes, paths, values and timestamps; set everything else in Ibarra Real Nova.
- **Do** set labels in true small caps with 0.06 to 0.12em tracking.
- **Do** frame surfaces with a 1px Ledger Rule hairline on square corners.
- **Do** keep motion to ink drawing and fold opening with the ease-out curve, 160 to 640ms, and collapse it under reduced motion.
- **Do** show failed runs and null measurements explicitly: dashed stamp-ink frames and an italic "Not measured".

### Don't:
- **Don't** introduce a second accent hue; hierarchy that is not red comes from ink, taupe and rules.
- **Don't** use shadows to lift cards; the archive is flat paper.
- **Don't** round rectangle corners; only knots, stops and the stamp are round.
- **Don't** set Unwoven Thread or Ledger Rule as text colour.
- **Don't** loop any animation.
- **Don't** put a white or cool-gray ground under the record.
