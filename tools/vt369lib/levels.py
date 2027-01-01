"""Evidence levels of the facts in hwref/, and the claim that carries one.

LEVELS lists the labels from weakest to strongest; nothing else defines the order.
checks/evidence.py enforces them, and docs/references.md explains them to readers.
"""

from __future__ import annotations

from dataclasses import dataclass

LEVELS = {  # label: wording in generated tables
    "unconfirmed": "Unconfirmed",
    "emulator": "Emulator",
    "nes": "NES",
    "dump": "Dump",
    "observed": "Observed on hardware",
}


@dataclass(frozen=True)
class Claim:
    """What one register, bit field or memory region asserts, and on what grounds."""

    evidence: str
    proof: tuple[str, ...] = ()  # source numbers such as "R16"
    downgrade: str = ""
    desc: str = ""
