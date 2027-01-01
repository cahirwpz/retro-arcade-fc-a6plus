"""Tests of the hwref/ loader, its checks and the generated headers."""

import dataclasses
import unittest

import hwref
from vt369lib import hwdb

SOURCES = {
    "R1": {"kind": "emulator"},
    "R2": {"kind": "dump", "console": "board"},
}
FIELDS = [
    {"mask": 0x80, "name": "T_ON", "desc": "on"},
    {
        "mask": 0x03,
        "mask_name": "T_MODE",
        "values": [{"name": "T_FAST", "value": 2}],
    },
]


def tiny(**reg: object) -> hwdb.Hwref:
    """One register on the main CPU, and a register on the SPU at the same address."""
    base = {"addr": 0x4100, "evidence": "dump", "proof": ["R2"], "desc": "test"}
    modules = {
        "mod": {"bus": "cpu", "header": ["Title."], "reg": {"T_REG": base | reg}},
        "spu": {"bus": "spu", "header": [], "reg": {"S_REG": dict(base)}},
    }
    regs = {
        name: raw | {"name": name, "module": module, "bus": doc["bus"]}
        for module, doc in modules.items()
        for name, raw in doc["reg"].items()
    }
    memory = {"region": {}, "host": {}, "entry": {}}
    return hwdb.Hwref(modules, regs, memory, {}, SOURCES, {"board": {}})


class CheckTests(unittest.TestCase):
    def refuses(self, text: str, **reg: object) -> None:
        (error,) = hwdb.check(tiny(**reg))
        self.assertIn(text, error)

    def test_accepts_the_same_address_on_another_bus(self) -> None:
        self.assertEqual(hwdb.check(tiny(fields=FIELDS)), [])

    def test_refuses_what_ca65_accepts(self) -> None:
        self.refuses("overlaps", fields=[{"mask": 3}, {"mask": 2}])
        bad = {"mask": 1, "values": [{"name": "X", "value": 2}]}
        self.refuses("outside mask $01", fields=[bad])
        hw = tiny()
        hw.regs["TWIN"] = hw.regs["T_REG"] | {"name": "TWIN"}
        self.assertEqual(hwdb.check(hw), ["TWIN: same address as T_REG"])

    def test_refuses_labels_without_their_proof(self) -> None:
        self.refuses("unknown evidence", evidence="sure")
        self.refuses("unknown source R9", proof=["R9"])
        self.refuses("kind 'dump'", proof=["R1"])
        self.refuses("kind 'run'", evidence="observed")
        self.refuses("$01", fields=[{"mask": 1, "evidence": "emulator"}])
        hw = dataclasses.replace(tiny(), consoles={})
        self.assertEqual(hwdb.check(hw), ["R2: board is not in consoles.toml"])


class DecodeTests(unittest.TestCase):
    def test_names_bits_values_and_leftovers(self) -> None:
        for value, text in (
            (0x82, "T_ON | T_FAST"),
            (0x01, "T_MODE=$01"),
            (0x10, "unk=$10"),
            (0x00, "0"),
        ):
            self.assertEqual(hwdb.decode(FIELDS, value), text)
        whole = [{"mask": 0xFF, "values": [{"name": "T_KEY", "value": 0x5A}]}]
        self.assertEqual(hwdb.decode(whole, 0x5A), "T_KEY")
        self.assertIsNone(hwdb.decode(whole, 0x5B))

    def test_finds_registers_by_name_and_address(self) -> None:
        hw = tiny()
        for text in ("t_reg", "$4100"):
            self.assertEqual(hwdb.find_reg(hw, text)["name"], "T_REG")
        with self.assertRaisesRegex(ValueError, "unknown register"):
            hwdb.find_reg(hw, "nope")


class RenderTests(unittest.TestCase):
    def test_headers(self) -> None:
        presets = [{"name": "T_ALL", "expr": ["T_ON", "T_FAST"]}]
        hw = tiny(fields=FIELDS, presets=presets)
        hw.spu_ops["spu_phx"] = {"opcode": 0xC2, "mode": "imp", "desc": "push X"}
        hw = dataclasses.replace(hw, memory=hwdb.load().memory)
        files = {p.name: text for p, text in hwref.render(hw, hwdb.ROOT).items()}
        self.assertIn("T_REG = $4100 ; test\n", files["cpu_all.inc"])
        self.assertNotIn("S_REG", files["cpu_all.inc"])
        for line in (
            "; Title.",
            "T_REG = $4100 ; test",
            "T_ON   = %10000000     ; on",
            "T_FAST = %00000010",
            "T_ALL  = T_ON | T_FAST",
        ):
            self.assertIn(f"{line}\n", files["mod.inc"])
        self.assertNotIn("T_ON", files["cpu_all.inc"])  # da65 reads it as an address
        self.assertIn("S_REG = $4100 ; test\n", files["spu_hw.inc"])
        self.assertIn(".byte   $C2", files["spu_hw.inc"])


if __name__ == "__main__":
    unittest.main()
