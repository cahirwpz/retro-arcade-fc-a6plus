"""6502 opcode lengths and VT-family opcode bit swaps."""

SWAPS: dict[str, tuple[tuple[int, int], ...]] = {
    "none": (),
    "d5_d6": ((5, 6),),
    "d1_d4": ((1, 4),),
    "d4_d5": ((4, 5),),
    "d6_d7": ((6, 7),),
    "d6_d7_d1_d2": ((6, 7), (1, 2)),
    "d4_d5_d1_d2": ((4, 5), (1, 2)),
}
# Documented 6502 opcodes longer than one byte; da65 emits the rest as one byte.
_TWO_BYTES = frozenset(
    bytes.fromhex(
        "0105060910111516212425262930313536414546495051555661656669707175"
        "76818485869091949596a0a1a2a4a5a6a9b0b1b4b5b6c0c1c4c5c6c9d0d1d5d6"
        "e0e1e4e5e6e9f0f1f5f6"
    )
)
_THREE_BYTES = frozenset(
    bytes.fromhex(
        "0d0e191d1e202c2d2e393d3e4c4d4e595d5e6c6d6e797d7e8c8d8e999dacadae"
        "b9bcbdbecccdced9dddeecedeef9fdfe"
    )
)


def swap_opcode(byte: int, swap_name: str) -> int:
    """Apply a VT-family CPU opcode bit-swap to a standard 6502 opcode."""
    if swap_name not in SWAPS:
        raise ValueError(f"unsupported opcode_swap: {swap_name!r}")
    for a, b in SWAPS[swap_name]:
        if (byte >> a ^ byte >> b) & 1:
            byte ^= 1 << a | 1 << b
    return byte


def length(opcode: int) -> int:
    return 1 + (opcode in _TWO_BYTES) + 2 * (opcode in _THREE_BYTES)
