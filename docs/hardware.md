# Hardware

This page identifies the console for hardware hackers and homebrew authors.
Evidence labels follow [references](references.md#evidence).

**Table 1.** Identified hardware

| Item | Finding | Evidence |
| --- | --- | --- |
| Product | Retro Arcade FC A6Plus, Powkiddy A6 Plus | Retail / owner |
| SoC | VT36x, VT369 candidate | Strong inference; R1, R3 |
| CPU | 6502-compatible code in reference firmware | Strong inference; R1 |
| Display | [Panel and interface](panel.md) | Observed; reference code |
| Storage | [Flash](firmware.md), [TF card](sd-card.md) | Reference dump; owner slot |
| Video out | Analog AV | Retail listing; R5 |

The MAME driver identifies the set as `a6plus`. It selects the VT36x
configuration and the VT369 SoC model (R1). This does not prove the
physical die marking or rule out variants.

The owner's console has a TF slot and runs its internal menu. The
LCD connector and damage were observed on 2026-12-29. No local PCB
trace map or chip photograph is committed.

## Development implications

The first target is a conventional NES program (see [homebrew](../src/README.md)).
Test the stock loader before using VT-specific graphics or audio modes.
MAME and other emulators model useful behavior, not a hardware guarantee.
