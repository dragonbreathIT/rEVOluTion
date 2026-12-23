# Installing rEVOluTion

Getting rEVOluTion onto your TI-84 Evo takes about five minutes.

## What you need

- A **TI-84 Evo**
- The included **USB-C cable**
- A computer running **Chrome or Edge** — TI Connect Evo is web-based and uses
  WebUSB/WebHID, so Firefox and Safari won't work
- **rEVOluTion.zip** — [download it here](https://github.com/dragonbreathIT/rEVOluTion/raw/main/rEVOluTion.zip)

> The Evo dropped the old TI Connect CE desktop app. Everything now runs in the
> browser, which actually makes this easier than it used to be.

## Step 1 — Download and extract

Grab `rEVOluTion.zip` from the link above and extract it. You'll get two files:

- **`A.py`** — the rEVOluTion launcher (browse-and-run menu)
- **`_R.py`** — the rEViVE runtime (shared jailbreak module)

Both files are required. `A.py` is the launcher; `_R.py` is the engine that makes
everything work. Programs can also `import _R` directly to run standalone without
the launcher.

## Step 2 — Connect your calculator

1. Plug the Evo into your computer with the USB-C cable.
2. In Chrome or Edge, open **TI Connect Evo**: https://connectevo.ti.com/ticevo/en/
3. Click to connect and pick your calculator when the browser prompts you.

## Step 3 — Send both files

Drag **both** `A.py` and `_R.py` into the file list to send them to the calculator.
Put them in **Archive** so they persist across reboots.

> If a `.py` file is ever rejected at transfer, make sure its name is **8
> characters or fewer, letters and digits only** — that's the on-calc name limit.

## Step 4 — Run it

On the calculator: **[prgm] → Python App → A → [enter]**.

rEVOluTion boots, runs the exploit chain (auto-retrying up to 3×), and opens the
program menu.

## Step 5 — Exit

Press **[clear]** to quit. Framebuffer programs may need two presses.

---

## Adding more programs

Send any program file the same way — drag it into TI Connect Evo. **Put programs
in Archive** so they persist across reboots and don't eat into RAM. The launcher
auto-discovers any program whose filename is a single unused letter (**B–Z**) or
ends in **EC**. Press **2nd** in the menu to rescan after adding files.

Grab the demos from [`examples/`](../examples/) to start:
`B` (gradient), `G` (Snake), `I` (System Info).

## Troubleshooting

| Problem | Fix |
|---|---|
| No device prompt / won't connect | You must use **Chrome or Edge** — TI Connect Evo needs WebUSB/WebHID. |
| Transfer rejected | Name ≤ 8 chars, letters/digits only, `.py` extension. |
| "Exploit failed" after retries | **Reboot the calculator** and run `A` again. The exploit depends on a clean heap state, and a fresh boot gives it the best shot. |
| Menu shows no programs | Make sure program files are single letters **B–Z** (or end in **EC**), then press **2nd** to rescan. |
| Crash / "ARW CORRUPT" | Press **[enter]** on the error screen to expand the crash report, and include those details in a [bug report](../CONTRIBUTING.md). |

## A note on OS versions

Evo firmware is new and behavior can differ between revisions. If something
misbehaves, note your OS version (it's in the calculator's settings, and the
**System Info** example prints it) when you file a report.

> **Developing programs?** TI Connect Evo ships with a computer emulator that's
> great for testing your program's drawing and logic. The jailbreak itself,
> though, is meant for real hardware — don't expect the exploit to run in the
> emulator.
