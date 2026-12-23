# Contributing to rEVOluTion

Thanks for your interest in rEVOluTion! This is an early-stage jailbreak for
brand-new hardware, so reports, requests, and programs from the community are
all genuinely helpful.

## Bug Reports

Bugs are expected at this stage. Please report them with the **bug** label in
the [**Issues**](../../issues) tab rather than by direct contact — it may take
a few days for a report to be seen and fixed.

Include:
- What you were doing when it happened
- The error / crash report (press `[enter]` on the error screen to expand it)
- Your calculator model and OS version, if known

## Testing

Running the demos on a real Evo and reporting what works (or doesn't) is one of
the most useful things you can do right now. Note your OS version — behavior can
differ between firmware revisions.

## Feature Requests

Very welcome. Open an issue with the **enhancement** label and describe what
you'd like to see. Keep the hardware in mind — not everything is possible with
~80K of free RAM and MicroPython.

## Code Contributions

Not accepted at this time. rEVOluTion is in active early development and the
codebase changes too fast to take outside PRs. This will likely change once
things stabilize.

## Writing Programs

Want to build something that runs on rEVOluTion? Start here:

- **[TEMPLATE.py](TEMPLATE.py)** — a commented skeleton to copy and edit
- **[docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)** — your first program in 5 minutes
- **[docs/CREATEUI.md](docs/CREATEUI.md)** — drawing / UI API reference
- **[docs/FRAMEBUFFER.md](docs/FRAMEBUFFER.md)** — direct pixel control

Programs are discovered automatically: name the file a single unused letter
(B–Z) or with an `EC` suffix, and include a `CODE` attribute. See the
[Write your own](README.md#write-your-own) section of the README for the full
contract.

## Security

Found an issue in the exploit chain itself? Report it via Issues. This is a
calculator jailbreak — responsible disclosure to TI is not expected.

## Review Times

Please allow 1–7 days for review. If I decide not to implement a request, I'll
follow up with the reasoning and suggest other ways you might reach your goal.
