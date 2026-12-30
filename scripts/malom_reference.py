"""Generate private GPL reference translation units from the verified pin only."""
import re
from malom_acquire import B, REV, ROOT, prepare

prepare()
root = B / ("malom-" + REV)
src = root / "Malom_megoldas"
out = B / "reference"
out.mkdir(exist_ok=True)
for path in src.iterdir():
    if path.suffix not in (".h", ".cpp"):
        continue
    s = path.read_bytes()
    if path.name == "log.h":
        s = re.sub(rb"System::Diagnostics::Debug::Write.*", b"(void)buf;", s)
    if path.name == "hash.cpp":
        s = s.replace(b"delete ", b"delete[] ")
        # Capture first lookup before the optional redirect.
        s = s.replace(b"eval_elem_sym2 e = s->get_eval_inner(h1);",
                      b"extern int first_slot; first_slot=h1; eval_elem_sym2 e = s->get_eval_inner(h1);")
    if path.name == "symmetries.h":
        s = s.replace(b"int inv[];", b"extern int inv[];")
    (out / path.name).write_bytes(s)

# Convert the GUI comparison and undo functions mechanically. Replace managed
# references, methods on boxed integers and property calls with native syntax.
w = (root / "Wrappers/wrappers.h").read_bytes().decode("latin1")
gui = w[w.index("public value struct gui_eval_elem2 :"):w.index("virtual String^ ToString() override {", w.index("sec_val akey1()"))]
gui = re.sub(r"public value struct gui_eval_elem2 : .*?\{", "struct gui_eval_elem2 {", gui)
gui = gui.replace("private:", "public:").replace("Sector^", "Sector*").replace("Sector ^", "Sector *")
gui = gui.replace("s->sval()", "s->sval").replace("s ? s->s :", "s ? s :")
gui = gui.replace("static bool ignore_DD", "inline static bool ignore_DD")
gui = re.sub(r"([\w.]+)\.CompareTo\(([\w.]+)\)", r"sign(\1 - \2)", gui)
gui = re.sub(r"\s*static bool operator[^\n]+", "", gui)
(out / "gui.h").write_bytes((w[:w.index("#pragma once")] + gui + "};\n").encode("latin1"))

rules = (root / "Malom3/Rules.vb").read_text(encoding="utf-8-sig")
player = (root / "Malom3/PerfectPlayer.vb").read_text(encoding="utf-8-sig")
moves = player[player.index("    Public Enum MoveType"):player.index("    Private Function MakeMoveInState")]
gen = rules[:rules.index("        For i = 0 To 15\n            For j = 0 To 2\n                MoraMillPos")]
gen += """
        MillPos = StdLaskerMillPos
        InvMillPos = StdLaskerInvMillPos
        BoardGraph = StdLaskerBoardGraph
    End Sub
    Public Const MaxKSZ As Integer = 9
"""
gen += rules[rules.index("    Public Function Malome"):rules.index("    Public Function TudL")]
gen += moves.replace("Structure Move\n", "Structure Move\n", 1)
gen += (ROOT / "tests/malom_driver.vb").read_text()
(out / "generator.vb").write_text(gen, encoding="utf-8-sig")
