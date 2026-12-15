# Locally runnable tests: python3 tests/test_registry.py
# Stubs the small genlayer surface the contract uses, then exercises the
# real contract code: first entry, a semantic-duplicate verdict, a
# distinct entry, bounds, capacity and the audit trail. The LLM verdict
# itself is stubbed here; on Studionet validators produce it.
import importlib.util
import json
import py_compile
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "contracts" / "semantic_duplicate_registry.py"

verdicts = []  # queued stub LLM answers


class Address:
    def __init__(self, value):
        self.as_hex = value if isinstance(value, str) else value.as_hex


def _identity(fn):
    return fn


gl = types.ModuleType("genlayer")
gl.contract = types.SimpleNamespace(Contract=object)
gl.public = types.SimpleNamespace(view=_identity, write=_identity)
gl.storage = types.SimpleNamespace(TreeMap=dict)
gl.message = types.SimpleNamespace(
    sender_address=Address("0x1111111111111111111111111111111111111111")
)
gl.vm = types.SimpleNamespace(UserError=ValueError)
gl.nondet = types.SimpleNamespace(exec_prompt=lambda prompt: verdicts.pop(0))
gl.eq_principle = types.SimpleNamespace(
    prompt_comparative=lambda fn, rule: fn()
)
gl_types = types.ModuleType("genlayer.types")
gl_types.Address = Address
gl_types.u256 = int
gl_types.__all__ = ["Address", "u256"]
gl.types = gl_types
sys.modules["genlayer"] = gl
sys.modules["genlayer.types"] = gl_types

spec = importlib.util.spec_from_file_location("registry", CONTRACT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

failures = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name)


def fresh(max_entries=10):
    c = mod.SemanticDuplicateRegistry.__new__(mod.SemanticDuplicateRegistry)
    c.entries, c.submissions = {}, {}
    c.__init__("Bounty ideas", "Hackathon bounty proposals", max_entries)
    return c


def main():
    py_compile.compile(str(CONTRACT), doraise=True)
    src = CONTRACT.read_text()
    check("compiles, v0.4.0 header", src.splitlines()[0] == "# v0.4.0")
    check("no frontend/wallet code", "emit_transfer" not in src and "payable" not in src)

    c = fresh()
    c.register("Offline mesh payments",
               "Let phones pay each other over a Bluetooth mesh when the "
               "mobile network is down, settling later on-chain.")
    check("first entry accepted without LLM", c.entry_count == 1 and not verdicts)

    verdicts.append(json.dumps({"reasoning": "Same Bluetooth mesh payment idea, reworded.",
                                "duplicate": True, "duplicate_of": 1}))
    c.register("Pay without signal",
               "A phone-to-phone Bluetooth network for sending money during "
               "outages, with on-chain settlement once back online.")
    sub = json.loads(c.get_submission(2))
    check("paraphrase rejected as duplicate of 1",
          c.entry_count == 1 and sub["duplicate"] and sub["duplicate_of"] == 1
          and "reworded" in sub["reasoning"])

    verdicts.append(json.dumps({"reasoning": "Different problem: water quality.",
                                "duplicate": False, "duplicate_of": 0}))
    c.register("River sensor bounty",
               "Pay locals to maintain low-cost river water quality sensors "
               "and publish the readings every hour.")
    check("distinct entry accepted", c.entry_count == 2)
    check("audit trail keeps all 3 submissions", c.submission_count == 3)
    check("get_entries returns accepted only", len(json.loads(c.get_entries())) == 2)
    check("missing entry is empty string", c.get_entry(99) == "")

    for name, fn in [
        ("short title rejected", lambda: c.register("x", "y" * 30)),
        ("short summary rejected", lambda: c.register("Valid title", "too short")),
        ("long summary rejected", lambda: c.register("Valid title", "y" * 601)),
        ("max_entries bound", lambda: fresh(51)),
    ]:
        try:
            fn(); check(name, False)
        except ValueError:
            check(name, True)

    verdicts.append(json.dumps({"reasoning": "bad id", "duplicate": True, "duplicate_of": 9}))
    try:
        c.register("Another idea", "Something long enough to pass the summary bound.")
        check("verdict naming missing entry rejected", False)
    except ValueError:
        check("verdict naming missing entry rejected", True)

    small = fresh(1)
    small.register("Only entry", "The single accepted entry in a tiny registry.")
    try:
        small.register("Second idea", "A perfectly distinct second proposal here.")
        check("full registry rejected", False)
    except ValueError:
        check("full registry rejected", True)

    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
