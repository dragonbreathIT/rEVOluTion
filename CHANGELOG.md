# Changelog

All notable changes to rEVOluTion are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planned
- Expanded program discovery (beyond single-letter / `EC`-suffix aliases)
- Ecosystem docs: getting-started guide, install walkthrough, program template
- Additional example programs

## [1.0.0] — 2026-12-23

First public release — the first public jailbreak for the TI-84 Evo.
(Launcher build: v4.1.)

### Exploit chain
- Native ARM Cortex-M33 code execution via a pure-Python exploit chain —
  no hardware mods, USB exploits, or bootloader patches
- Stage 1: `memoryview` use-after-free with heap spraying
- Stage 2: arbitrary read/write across the full 1.5 MB SRAM address space
- Stage 3: native ARM Thumb-2 execution at 156 MHz via MicroPython type-structure redirection
- Stage 4: direct framebuffer control through LCDC UPBASE redirect (RGB565, column-major)
- Persistent storage via TI list packing — survives reboots

### Launcher (A.py)
- Auto-initializing exploit with 3 retries on boot
- Menu UI with `<` arrow-pointer selection and status bar
- Automatic program discovery (single-letter `B`–`Z` aliases and `EC` suffix)
- Program caching via `store_list` / `recall_list` — instant on subsequent boots
- `2nd` key rescans the Archive; flash animation on program launch
- ARW health check after each program run
- Settings screen (about, hidden-program management) and expandable crash report

### Examples
- `B` — Hello / framebuffer gradient demo
- `G` — Snake (full framebuffer game)
- `I` — System Info (live hardware readout)

### Documentation
- README with feature overview, install steps, and the exploit writeup
- `CREATEUI.md` — UI structure and drawing API reference
- `FRAMEBUFFER.md` — direct framebuffer rendering guide
- `CONTRIBUTING.md` — bug reports, feature requests, and program-writing pointers

[Unreleased]: https://github.com/dragonbreathIT/rEVOluTion/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/dragonbreathIT/rEVOluTion/releases/tag/v1.0.0
