# Host setup

Bootstrap the local build, emulator and analysis environment without `sudo` inside `.venv`.

## Prerequisites

On Debian or Ubuntu, install the base host packages:

```sh
sudo apt install git git-lfs python3 python3-venv make gcc
git lfs install
```

For optional VT369 emulation (`nintendulator`), also install `wine`, `7zip` and `curl`.
For card images (`make card`), install `mtools`.
For optional plain-NES smoke tests (`make smoke-nes`), install `mame`.

## Activate and verify

Run once per shell from the repository root:

```sh
source ./activate
make check
```

`source ./activate` creates `.venv`, builds pinned `cc65` and installs Git hooks.
When `wine`, `7zip` and `curl` are present, it also installs `nintendulator`.

## Next steps

- Build ROMs and TF card images: see [Homebrew](../src/README.md).
- Inspect private dumps, disassemble banks or survey registers: see [Host tools](../tools/README.md).
- Read VT369 SoC and board technical docs: see [Documentation guide](../docs/README.md).
