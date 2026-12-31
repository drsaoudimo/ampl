"""اختبارات المحلّل اللفظي والمترجم الذاتي (Self-Hosted Lexer & Compiler)."""

from pathlib import Path

from ampl.compiler import compile_program
from ampl.lexer import Lexer
from ampl.vm import VirtualMachine


ROOT = Path(__file__).resolve().parent.parent
LEXER_MPL = (ROOT / "selfhost" / "lexer.mpl").read_text(encoding="utf-8")
COMPILER_MPL = (ROOT / "selfhost" / "compiler.mpl").read_text(encoding="utf-8")


def _load_vm(source: str) -> VirtualMachine:
    res = compile_program(source, run=False)
    assert res.success, f"فشلت ترجمة الملف الذاتي: {res.findings}"
    vm = VirtualMachine()
    vm.verbose = False
    vm.load(res.bytecode, res.functions)
    return vm


def _call_mpl(source: str, func_name: str, arg: str):
    vm = _load_vm(source)
    vm.run()
    vm.stack.append(arg)
    vm._call(func_name, 1)
    return vm.stack.pop()


def _py_tokens(src: str) -> list[tuple[str, str]]:
    return [(t.kind, t.value) for t in Lexer(src, "diff").tokenize()]


def test_selfhost_lexer_matches_python_lexer():
    cases = [
        "تعريف س = ٥ + 10\nعرض س",
        "x myVar foo_bar",
        "42 3.14 1_000 0xFF 0b1010 0o17",
        "+ - × ÷ = ≠ ≤ ≥ ^ √ ( ) [ ] , ، ; :",
        "تعريف دالة عند تحقق قيد عرض",
        "# تعليق\n42 /* تعليق كتلي */ 43",
        '"نص عربي" \'نص لاتيني\'',
        '"سطر\\nجديد"',
    ]
    vm = _load_vm(LEXER_MPL)
    vm.run()
    for src in cases:
        vm.stack.append(src)
        vm._call("تحليل_لفظي", 1)
        got = [(t[0], t[1]) for t in vm.stack.pop()]
        assert got == _py_tokens(src), f"اختلاف عند: {src!r}"


def test_selfhost_lexer_errors():
    vm = _load_vm(LEXER_MPL)
    vm.run()
    for bad in ('"نص غير مغلق', "/* تعليق غير مغلق", "@"):
        vm.stack.append(bad)
        vm._call("تحليل_لفظي", 1)
        tokens = vm.stack.pop()
        assert any(t[0] == "ERROR" for t in tokens), f"لم يُكتشف الخطأ في: {bad!r}"


def test_selfhost_compiler_arithmetic_and_vars():
    src = (
        "تعريف س = 10\n"
        "متغير ص = 20\n"
        "س = س + 5\n"
        "عرض (س + ص) × 2\n"
        "عرض ٥ + ١٠\n"
        "عرض 2 ^ 5\n"
        "عرض -7\n"
        "عرض 10 % 3\n"
        "عرض 1 ÷ 3\n"
    )
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", src)
    assert errors == []
    assert output == ["70", "15", "32", "-7", "1", "1/3"]


def test_selfhost_compiler_strings_and_logic():
    src = (
        'تعريف أ = "مرحبا"\n'
        'تعريف ب = " بالعالم"\n'
        "عرض أ + ب\n"
        "تحقق أن أ ≠ ب\n"
        "تحقق أن 5 أكبر من 3 و 2 أصغر من 4\n"
        "تحقق أن 10 يساوي 10\n"
    )
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", src)
    assert errors == []
    assert output == ["مرحبا بالعالم"]


def test_selfhost_compiler_reports_errors():
    _, div0_errs = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", "عرض 10 ÷ 0")
    assert any("صفر" in e for e in div0_errs)

    _, undef_errs = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", "عرض غير_معرف")
    assert any("غير معرف" in e for e in undef_errs)

    _, assert_errs = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", "تحقق أن 2 + 2 = 5")
    assert any("التحقق" in e for e in assert_errs)

    _, lex_errs = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", "عرض @")
    assert len(lex_errs) > 0


def test_selfhost_compiler_control_flow_and_loops():
    src = (
        "تعريف س = 5\n"
        "عند س > 3 نفذ\n"
        '    عرض "كبير"\n'
        "وإلا\n"
        '    عرض "صغير"\n'
        "تعريف ع = 0\n"
        "عندما ع < 3 نفذ\n"
        "    ع = ع + 1\n"
        "عرض ع\n"
        "تعريف مجموع = 0\n"
        "لكل ط من 1 حتى 5 نفذ\n"
        "    مجموع = مجموع + ط\n"
        "عرض مجموع\n"
    )
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", src)
    assert errors == []
    assert output == ["كبير", "3", "15"]


def test_selfhost_compiler_recursive_functions():
    src = (
        "دالة عاملي(ن) =\n"
        "    عند ن ≤ 1 نفذ\n"
        "        استدعاء 1\n"
        "    وإلا\n"
        "        استدعاء ن × عاملي(ن - 1)\n"
        "دالة فيب(ن) =\n"
        "    عند ن ≤ 1 نفذ\n"
        "        استدعاء ن\n"
        "    وإلا\n"
        "        استدعاء فيب(ن - 1) + فيب(ن - 2)\n"
        "عرض عاملي(5)\n"
        "عرض فيب(7)\n"
    )
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", src)
    assert errors == []
    assert output == ["120", "13"]


def test_selfhost_compiler_vectors_and_builtins():
    src = (
        'تعريف قائمة = متجه("أ", "ب")\n'
        'إضافة(قائمة, "ج")\n'
        "تعيين(قائمة, 1, \"د\")\n"
        "عرض طول_متجه(قائمة)\n"
        "عرض عنصر(قائمة, 1)\n"
        'عرض ضم(عنصر(قائمة, 0), عنصر(قائمة, 2))\n'
    )
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", src)
    assert errors == []
    assert output == ["3", "د", "أج"]


def test_selfhost_bootstrap_lexer():
    lexer_src = (ROOT / "selfhost" / "lexer.mpl").read_text(encoding="utf-8")
    output, errors = _call_mpl(COMPILER_MPL, "تشغيل_برنامج", lexer_src)
    assert errors == []
    assert output == [
        "KEYWORD: تعريف",
        "IDENT: س",
        "SYMBOL: =",
        "NUMBER: 5",
        "SYMBOL: +",
        "NUMBER: 10",
        "NEWLINE: \n",
        "KEYWORD: عرض",
        "IDENT: س",
        "EOF: ",
    ]

