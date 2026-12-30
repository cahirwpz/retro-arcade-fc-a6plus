"""Run da65 against tracked segment .info maps without modifying source dumps.

Each tracked .info file under disasm/ defines GLOBAL bounds (STARTADDR,
INPUTOFFS, INPUTSIZE) and references shared .inc symbol files via ASMINC.
"""

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import firmware
import sdcard

REPO_ROOT = Path(__file__).resolve().parent.parent
DISASM_DIR = REPO_ROOT / "disasm"
REFERENCE_FLASH_BYTES = 8 * 1024 * 1024

_GLOBAL_RE = re.compile(r"\bGLOBAL\s*\{([^}]*)\}\s*;", re.IGNORECASE | re.DOTALL)
_ASMINC_RE = re.compile(
    r'\bASMINC\s*\{[^}]*\bFILE\s+"([^"]+)"[^}]*\}\s*;', re.IGNORECASE | re.DOTALL
)
_FIELD_RE = {
    "start_addr": re.compile(r"\bSTARTADDR\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
    "input_offs": re.compile(r"\bINPUTOFFS\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
    "input_size": re.compile(r"\bINPUTSIZE\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
}
_EQUATE_RE = re.compile(r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*:?=\s*([^;]+?)(?:;(.*))?$")


@dataclass(frozen=True)
class Segment:
    name: str
    info_path: Path
    start_addr: int
    input_offs: int
    input_size: int
    asmincs: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "info": self.info_path.name,
            "start_addr": f"${self.start_addr:04x}",
            "input_offs": f"{self.input_offs:#x}",
            "input_size": f"{self.input_size:#x}",
            "asmincs": list(self.asmincs),
        }


def _parse_da65_int(token: str) -> int:
    if token.startswith("$"):
        return int(token[1:], 16)
    return int(token, 10)


def validate_inc(path: Path) -> None:
    """Verify every equate line has a non-empty inline ';' comment.

    Pinned da65 (eebf54af) passes NULL to SetComment() when an ASMINC equate
    has no trailing comment, causing a crash.
    """
    text = path.read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        match = _EQUATE_RE.match(raw)
        if not match:
            raise ValueError(f"{path.name}:{lineno}: unsupported ASMINC line")
        comment = match.group(2)
        if comment is None or not comment.strip():
            raise ValueError(
                f"{path.name}:{lineno}: missing inline ';' comment (da65 ASMINC crash)"
            )


def parse_segment(info_path: Path) -> Segment:
    """Parse GLOBAL bounds and ASMINC paths from a da65 .info file."""
    text = info_path.read_text(encoding="utf-8")
    glob = _GLOBAL_RE.search(text)
    if not glob:
        raise ValueError(f"{info_path.name}: missing GLOBAL block")
    body = glob.group(1)
    values: dict[str, int] = {}
    for key, pattern in _FIELD_RE.items():
        match = pattern.search(body)
        if not match:
            raise ValueError(f"{info_path.name}: missing {key.upper()} in GLOBAL")
        values[key] = _parse_da65_int(match.group(1))
    if values["input_size"] <= 0:
        raise ValueError(f"{info_path.name}: INPUTSIZE must be positive")
    if not 0 <= values["start_addr"] <= 0xFFFF:
        raise ValueError(f"{info_path.name}: STARTADDR out of 16-bit range")
    if values["start_addr"] + values["input_size"] > 0x10000:
        raise ValueError(f"{info_path.name}: segment overflows 6502 address space")
    asmincs = tuple(_ASMINC_RE.findall(text))
    return Segment(
        name=info_path.stem,
        info_path=info_path,
        start_addr=values["start_addr"],
        input_offs=values["input_offs"],
        input_size=values["input_size"],
        asmincs=asmincs,
    )


def list_segments(disasm_dir: Path = DISASM_DIR) -> list[Segment]:
    if not disasm_dir.is_dir():
        raise ValueError(f"disassembly map directory not found: {disasm_dir}")
    return [parse_segment(p) for p in sorted(disasm_dir.glob("*.info"))]


def find_da65() -> Path:
    venv_bin = REPO_ROOT / ".venv" / "bin" / "da65"
    if venv_bin.is_file():
        return venv_bin
    found = shutil.which("da65")
    if found:
        return Path(found)
    raise ValueError(
        "da65 executable not found; run 'source ./activate' or install cc65"
    )


def _validate_image(
    image_path: Path, segments: list[Segment], *, allow_unknown: bool
) -> Path:
    resolved = image_path.resolve()
    with sdcard.open_regular(resolved) as stream:
        size = sdcard.regular_size(stream)
        needed = max(s.input_offs + s.input_size for s in segments)
        if size < needed:
            raise ValueError(
                f"image too small ({size:#x} bytes); need at least {needed:#x}"
            )
        if not allow_unknown:
            data = sdcard.read_at(stream, 0, size)
            if not firmware.identify(data)["matches_reference"]:
                raise ValueError(
                    "unknown flash fingerprint; pass --allow-unknown to disassemble"
                )
    return resolved


def _run_da65(
    image_path: Path,
    segment: Segment,
    *,
    da65_bin: Path,
    cwd: Path,
) -> str:
    for rel in segment.asmincs:
        inc_path = (cwd / rel).resolve()
        if not inc_path.is_file():
            raise ValueError(f"{segment.info_path.name}: missing ASMINC file {rel}")
        validate_inc(inc_path)
    cmd = [str(da65_bin), "-i", str(segment.info_path.resolve()), str(image_path)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit status {proc.returncode}"
        raise ValueError(f"da65 failed on {segment.name}: {detail}")
    return proc.stdout


def render(
    image_path: Path,
    segment_name: str,
    *,
    disasm_dir: Path = DISASM_DIR,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    allow_unknown: bool = False,
) -> str:
    segments = {s.name: s for s in list_segments(disasm_dir)}
    if segment_name not in segments:
        known = ", ".join(sorted(segments))
        raise ValueError(f"unknown segment '{segment_name}'; known: {known}")
    seg = segments[segment_name]
    resolved = _validate_image(image_path, [seg], allow_unknown=allow_unknown)
    exe = da65_bin if da65_bin is not None else find_da65()
    return _run_da65(resolved, seg, da65_bin=exe, cwd=cwd)


def write_listings(
    image_path: Path,
    segment_names: list[str] | None,
    output_dir: Path,
    *,
    disasm_dir: Path = DISASM_DIR,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    force: bool = False,
    allow_unknown: bool = False,
) -> list[dict]:
    all_segments = {s.name: s for s in list_segments(disasm_dir)}
    if segment_names is None:
        selected = [all_segments[name] for name in sorted(all_segments)]
    else:
        selected = []
        for name in segment_names:
            if name not in all_segments:
                known = ", ".join(sorted(all_segments))
                raise ValueError(f"unknown segment '{name}'; known: {known}")
            selected.append(all_segments[name])
    if not selected:
        raise ValueError("no segments selected")

    resolved = _validate_image(image_path, selected, allow_unknown=allow_unknown)
    exe = da65_bin if da65_bin is not None else find_da65()

    targets = [(seg, output_dir / f"{seg.name}.s") for seg in selected]
    if not force:
        for _, dst in targets:
            if dst.exists():
                raise ValueError(f"output already exists: {dst} (use --force)")

    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[dict] = []
    for seg, dst in targets:
        listing = _run_da65(resolved, seg, da65_bin=exe, cwd=cwd)
        dst.write_text(listing, encoding="utf-8")
        written.append(
            {
                "segment": seg.name,
                "output": str(dst),
                "bytes": len(listing.encode("utf-8")),
            }
        )
    return written
