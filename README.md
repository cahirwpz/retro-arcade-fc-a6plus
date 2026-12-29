# retro-arcade-fc-a6plus

Hardware notes, analysis tools and original homebrew for the Retro Arcade FC A6Plus.
Also sold as Powkiddy A6 Plus.

The goal is to turn a cheap VT36x-based arcade console into a homebrew target.
The SoC model is a strong inference, not a physical chip identification.
See [hardware](docs/hardware.md) for what we know.

## Start here

- [Documentation guide](docs/README.md): board, LCD, firmware and card.
- [Tools](tools/README.md): inspect dumps and replace a ROM in a card image.
- [Homebrew](src/README.md): build the first MMC3 test.
- [Working rules](AGENTS.md): evidence, scope and checks.

## Quick start

On Debian or Ubuntu, install the host prerequisites:

```sh
sudo apt install git python3 python3-venv make gcc
source ./activate
make check
```

`source ./activate` creates `.venv`, builds pinned `cc65`, installs Git
hooks and puts `a6plus` on `PATH`.
The ROM builds under `build/`. Hardware execution remains unverified.

The tool commands also work without the Python virtual environment via
`python3 tools/a6plus.py`.

```sh
a6plus flash private/flash.u3
a6plus lcd private/flash.u3
a6plus card private/card.img
```

## Scope

We keep original documentation, tools and homebrew source. We do not
distribute stock firmware, ROMs, extracted files or PCB design material.
See [LICENSE](LICENSE).
