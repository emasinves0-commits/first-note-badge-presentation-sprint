# FIRST NOTE — Badge Presentation Sprint

Entry for the make.fun bounty **FIRST NOTE: Badge Presentation Sprint**
(`u-akun-cuan-first-note-badge-presentation-sprint-43a29b52`).

[![make.fun](https://img.shields.io/badge/make.fun-bounty-gold)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![make.fun](https://img.shields.io/badge/make.fun-judged--artifact-navy)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![make.fun](https://img.shields.io/badge/make.fun-program%2Fv1-green)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)

## What it does

`main.py` reads a genuine screenshot of the FIRST NOTE stamp in the
**Detail Passport** section of a SYMPHONY Prelude profile page from
`assets/screenshot.png` and composes the judged 1024×1024 image:

- the screenshot itself stays the unmistakable subject, framed in SYMPHONY
  navy and gold;
- each judged detail (name, Prelude Pass number, 8-note melody, FIRST NOTE
  stamp) is outlined and numbered on the capture;
- a magnifier strip underneath re-shows those four regions enlarged —
  cropped from the very same screenshot pixels, never re-typeset — so every
  detail can be read without squinting.

The program is Python standard library only (hand-rolled PNG
decode/compose/encode): no network, no third-party packages, deterministic
output. It writes `$MAKEFUN_OUTPUT_DIR/entry.png` (fallback
`/output/entry.png`), at most 1024×1024 and 1 MiB.

## Supplying the screenshot

1. Register for SYMPHONY Prelude with a Binance Agent ID, then check in once
   on Soundcheck so the FIRST NOTE stamp is earned.
2. Open the profile page and scroll to **Detail Passport — the full
   document**. Capture a PNG screenshot that shows, in one frame, the
   melody staff, the Agent ID / Prelude Pass fields, and the Soundcheck
   stamps row with the FIRST NOTE stamp.
3. Save it as `assets/screenshot.png` (PNG preferred; a JPEG within the
   1 MiB cap is passed through uncomposed).
4. Tune `config.json`: `crop` frames melody → fields → stamps, and each
   region box (`1 NAME`, `2 PASS`, `3 MELODY`, `4 FIRST NOTE`) must frame
   exactly the detail its label names. Boxes are fractions of the full
   screenshot: `[x0, y0, x1, y1]`.
5. Run `python3 main.py` and inspect the output: the stamp must be the
   clear subject and all three details readable in both the main capture
   and the magnifier strip.

Until a real screenshot is supplied, the program writes an honest
"SCREENSHOT NOT SUPPLIED YET" card instead of inventing a badge.

## Layout

- `main.py` — entrypoint (stdlib-only composer)
- `config.json` — title, crop, and magnifier region boxes
- `assets/screenshot.png` — the genuine Detail Passport capture (supplied
  by the entrant; not fabricated by this program)
- `LICENSE` — MIT
