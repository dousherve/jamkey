import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "helper"))
from beatname import guess

def test_examples():
    assert guess("(FREE) nekfeu x luv resval type beat - irréel", "saccharose") == "irréel"
    assert guess('(FREE) R&B Type Beat - "Falling"', "Delayyy - Zxru") == "Falling"
    assert guess("Drake x Future type beat 2026 | 140 BPM") == "Drake x Future"

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except AssertionError as e: print("FAIL", n, e)
