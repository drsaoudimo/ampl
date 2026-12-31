"""اختبارات انحدار للإصلاحات P1–P5 (التسميات الفريدة، مقارنة النصوص، nargs، المتجهات، تصنيف الحروف)."""

from ampl.compiler import compile_program
from ampl.mathcore.exact import BigInt, Rational
from ampl.stdlib import array_std, text_std


def run(src: str):
    return compile_program(src, run=True)


# --- P1: unique labels per control-flow construct ---

def test_multiple_sequential_ifs():
    src = (
        "تعريف س = 2\n"
        "عند س = 1 نفذ\n"
        '    عرض "واحد"\n'
        "وإلا\n"
        '    عرض "غير واحد"\n'
        "عند س = 2 نفذ\n"
        '    عرض "اثنان"\n'
        "وإلا\n"
        '    عرض "غير اثنان"\n'
    )
    r = run(src)
    assert r.success
    assert r.output == ["غير واحد", "اثنان"]


def test_multiple_while_loops():
    src = (
        "تعريف أ = 0\n"
        "عندما أ < 3 نفذ\n"
        "    أ = أ + 1\n"
        "تعريف ب = 0\n"
        "عندما ب < 4 نفذ\n"
        "    ب = ب + 1\n"
        "عرض أ\n"
        "عرض ب\n"
    )
    r = run(src)
    assert r.success
    assert r.output == ["3", "4"]


def test_nested_for_loops():
    src = (
        "تعريف مجموع = 0\n"
        "لكل من 1 حتى 3\n"
        "    تعريف داخل = 0\n"
        "    عندما داخل < 2 نفذ\n"
        "        داخل = داخل + 1\n"
        "        مجموع = مجموع + 1\n"
        "عرض مجموع\n"
    )
    r = run(src)
    assert r.success
    assert r.output == ["6"]


# --- P2: string comparison ---

def test_string_equality_and_ordering():
    src = (
        'عند "أ" = "أ" نفذ\n'
        '    عرض "eq"\n'
        'عند "أ" ≠ "ب" نفذ\n'
        '    عرض "neq"\n'
        'عند "a" < "b" نفذ\n'
        '    عرض "lt"\n'
        'عند "b" > "a" نفذ\n'
        '    عرض "gt"\n'
        'عند "a" ≤ "a" نفذ\n'
        '    عرض "le"\n'
        'عند "b" ≥ "a" نفذ\n'
        '    عرض "ge"\n'
        'عند "5" = 5 نفذ\n'
        '    عرض "bad"\n'
        "وإلا\n"
        '    عرض "diff_type"\n'
        'عند "5" ≠ 5 نفذ\n'
        '    عرض "diff_type_neq"\n'
    )
    r = run(src)
    assert r.success
    assert r.output == ["eq", "neq", "lt", "gt", "le", "ge", "diff_type", "diff_type_neq"]


# --- P3: nargs passed inside function bodies ---

def test_variadic_builtins_inside_function():
    src = (
        "دالة دمج(أ, ب) = ضم(أ, \"-\", ب)\n"
        "دالة قص(ن) = جزء_نص(ن, 0, 2)\n"
        'عرض دمج("مرحبا", "عالم")\n'
        'عرض قص("أبجد")\n'
    )
    r = run(src)
    assert r.success
    assert r.output == ["مرحبا-عالم", "أب"]


# --- P4: strings / nested vectors / booleans as vector elements & BigInt/Rational indices ---

def test_vector_mixed_elements_and_nested():
    v = array_std.make_vector("نص", True, [1, 2], 3)
    assert v == ["نص", True, [1, 2], BigInt(3)]
    array_std.push(v, "آخر")
    assert v[-1] == "آخر"
    array_std.set(v, BigInt(0), "محدّث")
    assert array_std.get(v, Rational(0, 1)) == "محدّث"
    array_std.set(v, Rational(2, 1), ["a", "b"])
    assert array_std.get(v, BigInt(2)) == ["a", "b"]


def test_vector_strings_in_ampl():
    src = (
        'تعريف ل = متجه("أ", "ب")\n'
        'إضافة(ل, "ج")\n'
        "تعيين(ل, 1, \"د\")\n"
        "عرض عنصر(ل, 0)\n"
        "عرض عنصر(ل, 1)\n"
        "عرض عنصر(ل, 2)\n"
    )
    r = run(src)
    assert r.success
    assert r.output == ["أ", "د", "ج"]


# --- P5: code_point + unicode category ---

def test_char_classification_builtins():
    assert text_std.code_point("ا") == 0x0627
    assert text_std.code_point("A") == 65
    assert text_std.code_point("") == -1
    assert text_std.code_point("اب") == -1
    assert text_std.category("ا") == "Lo"
    assert text_std.category("٥") == "Nd"
    assert text_std.category("\u064E") == "Mn"
    assert text_std.category("") == ""
    assert text_std.category("اب") == ""

    src = (
        'عرض رمز_حرف("A")\n'
        'عرض فئة_حرف("ا")\n'
        'عرض تكرار("أ", 3)\n'
    )
    r = run(src)
    assert r.success
    assert r.output == ["65", "Lo", "أأأ"]
