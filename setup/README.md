# Host setup

Bootstrap the local build, emulator and analysis environment without `sudo` inside `.venv`.

## Prerequisites

On Debian or Ubuntu, install the base host packages:

```sh
sudo apt install git git-lfs python3 python3-venv make gcc
git lfs install
```

For optional VT369 emulation (`nintendulator`), also install `wine`, `7zip` and `curl`.
For optional plain-NES smoke tests (`make smoke-nes`), install `mame`.

## Activate and verify

Run once per shell from the repository root:

```sh
source ./activate
make check
```

`source ./activate` creates `.venv`, builds pinned `cc65`, installs Git hooks and puts `vt369` on `PATH`.
It also lets Python import `tools/vt369lib`, which `checks/` needs.
When `wine`, `7zip` and `curl` are present, it also installs `nintendulator`.

## Next steps

- Build ROMs and TF card images: see [Homebrew](../src/README.md).
- Inspect private dumps, disassemble banks or inject ROMs: see [Host tools](../tools/README.md).
- Read VT369 SoC and board technical docs: see [Documentation guide](../docs/README.md).
