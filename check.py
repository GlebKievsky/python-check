# check.py - САМОПРОВЕРКА: лабы, работа над ошибками, программы для КР.
#
# КАК:  1. Положи check.py в папку со своим файлом (lab11.py, rno2.py, sr2_2.py, программа для КР).
#       2. Сохрани свой файл (Ctrl+S), открой check.py в Spyder и нажми F5.
#       3. Если в файле несколько ячеек # %%, check.py спросит, какую проверить:
#          номер и Enter - одну ячейку, просто Enter - все.
#       4. Внизу ответа - «ГЛАВНОЕ»: исправь это, Ctrl+S в своём файле, снова F5 здесь.
#          Так по одной, пока в строке «Итог» не будет ✗ 0. Советы ! - по желанию.
#
# Что делает проверка:
#   - читает файл так, как Python 3.11 в вузе, и находит ошибки: номер строки и место под ^^^;
#   - к каждой ошибке пишет, что не так и как исправить, часто готовой строкой «Было / Стало»;
#   - ячейки # %% проверяет каждую отдельно: каждая должна работать сама по себе;
#   - проверяет спецификации функций (docstring) и запускает твои тесты test_...;
#   - проверяет, ловят ли тесты ошибки: сама чуть-чуть портит функцию и смотрит, заметят ли тесты;
#   - запускает программу во временной папке (твои файлы не трогает) и сравнивает вывод с примером.
# Проверка не заменяет твой запуск: после неё - F5 своего файла.

FILE = ""        # пусто - самый свежий .py в этой папке; другой файл: FILE = "lab12.py"
CELL = ""        # пусто - спросить, какую ячейку проверить; CELL = 3 - сразу ячейку 3; CELL = "все" - все
COLORS = None    # None - цвета сами (в Spyder есть, код - как в твоём редакторе Spyder); False - без цветов
WIDTH = 72       # ширина строк ответа: если строки в консоли ломаются - уменьши (например, 60)
CLEAR = True     # перед ответом очистить консоль Spyder, чтобы не путать со старым ответом
JOURNAL = None   # журнал времени (check_журнал.txt): None - сам, только для самостоятельных (sr2_3.py...);
                 # True - вести всегда; False - не вести


import ast, builtins, contextlib, copy, difflib, importlib, importlib.machinery, importlib.util, io, json, keyword, os
import re, shutil, subprocess, sys, tempfile, textwrap, time, tokenize, traceback, types

VERSION = "25.12.2026-4"
SELF_NAMES = {"check.py", "check_pl3.py", "check_pl4.py"}
TEMPLATE_FILES = {"veranstaltungsverwaltung.py", "studierendenverwaltung.py", "hausverwaltung.py", "mastermind.py",
                  "bruchrechner.py", "events_lib.py", "students_lib.py", "rent_lib.py"}
DATA_ENDINGS = (".pkl", ".pickle", ".dat", ".bin", ".json")
STDLIB_NAMES = {"pickle", "random", "math", "os", "sys", "time", "json", "copy", "datetime", "string", "statistics"}
THEME_WORDS = {"events", "event", "data", "tenants", "tenant", "students", "student", "entries"}
READ_INT_CODE = [              # read_int из шаблона мероприятий (events_lib.py) - для подсказки «функция пустая»
    "def read_int(prompt, minimum=1, maximum=None):",
    "    while True:",
    "        try:",
    "            value = int(input(prompt).strip())",
    "        except ValueError:",
    "            print(\"Bitte eine ganze Zahl eingeben\")",
    "            continue",
    "        if value < minimum:",
    "            print(f\"Die Zahl muss mindestens {minimum} sein\")",
    "        elif maximum is not None and value > maximum:",
    "            print(f\"Die Zahl darf höchstens {maximum} sein\")",
    "        else:",
    "            return value",
]
MUTANT_SECONDS = 12             # сколько секунд на «силу тестов» в одной ячейке
WALK_SECONDS = 40               # сколько секунд на обход меню

# функции шаблонов набора: имя -> файл шаблона (для подсказки «это функция из шаблона»)
TEMPLATE_FUNCS = {}
for _file, _names in (
        ("мероприятия/events_lib.py", "load_events events_ok save_events read_int read_float read_text read_list "
                                      "read_yes_no next_number"),
        ("мероприятия/veranstaltungsverwaltung.py", "free_places add_event register cancel has_topic total_free "
                                                    "menu_new menu_register menu_overview menu_search menu_cancel "
                                                    "menu_delete menu_statistics"),
        ("студенты/students_lib.py", "start_data load_data data_ok save_data read_grade find_name"),
        ("студенты/studierendenverwaltung.py", "add_program enroll add_grade average menu_enroll menu_grade "
                                               "menu_program menu_show menu_list"),
        ("аренда/rent_lib.py", "entries_ok"),
        ("аренда/hausverwaltung.py", "add_tenant add_entry total balance status menu_entry menu_statement"),
        ("игра/mastermind.py", "spielregeln_anzeigen geheimcode_erzeugen tipp_eingeben rueckmeldung_berechnen "
                               "spiel_durchfuehren ergebnis_ausgeben"),
        ("дроби/bruchrechner.py", "ggt kuerzen bruch_text ausgeben add sub mul div bruch_lesen rechnen")):
    for _name in _names.split():
        TEMPLATE_FUNCS.setdefault(_name, _file)

UNICODE_FIX = {"«": '"', "»": '"', "“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "‚": "'",
               "–": "-", "—": "-", "−": "-", "…": "...", "\xa0": " ", "​": "", "﻿": ""}
LATIN_TO_CYR = {"A": "А", "a": "а", "B": "В", "C": "С", "c": "с", "E": "Е", "e": "е", "H": "Н", "K": "К",
                "M": "М", "O": "О", "o": "о", "P": "Р", "p": "р", "T": "Т", "X": "Х", "x": "х", "y": "у", "Y": "У"}
CYR_TO_LAT = {v: k for k, v in LATIN_TO_CYR.items()}


# ============================================================== находки
FOUND = []                      # найденные проблемы
PASSED = []                     # что проверено и в порядке
NOTES = []                      # сводки: тесты, мутанты, сравнение с примером
SOURCES = {}                    # имя файла -> строки файла целиком
CELLS = {}                      # имя файла -> [(первая строка, последняя строка, заголовок ячейки)]
ORDER = {}                      # имя файла -> порядок вывода (проверяемый файл первый)
PROGRAM_NAME = [""]             # проверяемый файл (не модуль)
CODE_CELLS = set()              # заголовки ячеек, в которых есть код (не только комментарии)
TOP_NOTES = []                  # заметки под шапкой ответа (какой файл взят и т. п.)

# уровни: 1 - не запускается; 2 - падает или теряет данные; 3 - неверный результат (тесты, вывод, логика);
# 4 - требования задания (main, глобальные, ячейки); 5 - устойчивость (ввод, файлы); 6 - спецификации и тесты;
# 7 - оформление. Знак: ✗ - исправить обязательно, ! - посмотреть.


def add(level, sign, file, line, title, fix=(), why="", kind="", key="", node=None, span=None, before=None,
        after=None):
    """Новая находка. fix - шаги; строка, начинающаяся с 4 пробелов, - код. node - узел AST: по нему ставится
    курсор ^^^ под нужным местом строки. before/after - готовая замена строки («Было / Стало»)."""
    f = {"level": level, "sign": sign, "file": file, "line": line or 0, "lines": [line or 0], "title": title,
         "why": why, "fix": list(fix), "kind": kind, "key": key or title, "span": span, "before": before,
         "after": after}
    if node is not None and span is None and line:
        f["span"] = node_span(file, node, line)
    FOUND.append(f)
    return f


def char_col(text, byte_col):
    """Позиция в символах по позиции в байтах UTF-8 (так считает AST)."""
    try:
        return len(text.encode("utf-8")[:byte_col].decode("utf-8", errors="ignore"))
    except Exception:
        return byte_col


def node_span(file, node, line):
    """(начало, конец) узла в строке line - в символах; узел на нескольких строках - до конца строки."""
    if not hasattr(node, "col_offset") or getattr(node, "lineno", None) != line:
        return None
    text = source_line(file, line)
    start = char_col(text, node.col_offset)
    if getattr(node, "end_lineno", None) == line and node.end_col_offset is not None:
        end = char_col(text, node.end_col_offset)
    else:
        end = len(text.rstrip())
    return (start, max(end, start + 1))


def text_span(file, line, piece, occurrence=1):
    """(начало, конец) куска текста piece в строке line или None."""
    text = source_line(file, line)
    pos = -1
    for _ in range(occurrence):
        pos = text.find(piece, pos + 1)
        if pos < 0:
            return None
    return (pos, pos + len(piece))


def clip(text, limit):
    """Предложение из спецификации с точкой в конце; длинное - не длиннее limit знаков, целыми словами и с «...»."""
    text = text.strip().rstrip(".;,")
    return text + "." if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(".;,(") + "..."


def quoted(text):
    """«текст», но без двойных ёлочек: «Задача 2 «Треугольник»» читается плохо."""
    return text if "«" in text else f"«{text}»"


def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def source_line(file, n):
    lines = SOURCES.get(file, [])
    return lines[n - 1] if 0 < n <= len(lines) else ""


def cell_of(file, line):
    """Заголовок ячейки # %%, в которой стоит строка, или None."""
    for first, last, title in CELLS.get(file, []):
        if first <= line <= last:
            return title
    return None


def indent_of(line):
    return len(line) - len(line.lstrip(" \t"))


def code_and_comment(line):
    """(код, комментарий) строки; # внутри кавычек комментарием не считается."""
    quote = None
    i = 0
    while i < len(line):
        if quote:
            if line[i] == "\\":
                i += 2
                continue
            if line.startswith(quote, i):
                i += len(quote)
                quote = None
                continue
            i += 1
            continue
        if line[i] == "#":
            return line[:i].rstrip(), line[i:]
        for q in ('"""', "'''", '"', "'"):
            if line.startswith(q, i):
                quote = q
                i += len(q)
                break
        else:
            i += 1
    return line.rstrip(), ""


def with_comment(code, comment):
    return code + ("  " + comment if comment else "")


# ============================================================== вывод: цвета, ширина, отступы
# Консоль Spyder (qtconsole) понимает цвета ANSI. Яркие коды 90-97 в тёмной теме - сочные (red, lime, yellow, cyan),
# в светлой qtconsole сам заменяет их тёмными (darkred, darkgreen, ...): одни и те же коды читаются в обеих темах.
# Жёлтый так не годится (в светлой теме он gold - не видно), поэтому «!» - оранжевый из 256 цветов (#d75f00).
STYLE = {"err": "1;91", "warn": "1;38;5;166", "ok": "1;92", "head": "1;96", "cell": "1;94", "dim": "90", "code": "97",
         "bold": "1", "was": "91", "now": "1;92", "caret": "1;91", "good": "92"}
COLOR_ON = [False]
CELL_FACTS = {}                 # заголовок ячейки -> что в ней проверено и в порядке («запускается», «пример»)
ORAL_CELLS = set()              # ячейки, где только устный блиц листа (кусочки нарочно с ошибками): не проверяем


def in_spyder():
    return "spyder_kernels" in sys.modules or "ipykernel" in sys.modules


def colors_wanted():
    if COLORS is not None:
        return bool(COLORS)
    if in_spyder():
        return True                         # консоль Spyder (и Jupyter) рисует цвета сама
    try:
        if not sys.stdout.isatty():
            return False
    except Exception:
        return False
    if os.name == "nt":
        os.system("")                       # включает цвета в консоли Windows 10 и новее
    return True


def paint(text, style):
    return f"\033[{STYLE[style]}m{text}\033[0m" if COLOR_ON[0] and text else text


def mark(sign):
    return paint(sign, {"✗": "err", "!": "warn"}.get(sign, "ok"))


def wrapped(text, indent="", width=None):
    """Строки по ширине WIDTH с одинаковым отступом (цвет добавляют потом - он не должен считаться в ширину)."""
    return textwrap.wrap(text, width=width or WIDTH, initial_indent=indent, subsequent_indent=indent,
                         break_long_words=False, break_on_hyphens=False) or [indent]


def say(text, indent="", style=None):
    for line in wrapped(text, indent):
        print(paint(line, style) if style else line)


def cap(text):
    """С большой буквы - только русское слово: имя из кода (add, genders) остаётся как в коде. Не capitalize(): тот
    портит КР, JSON, None, RequestException."""
    return text[:1].upper() + text[1:] if re.match(r"[а-яё]", text) else text


def bar(char, style):
    print(paint(char * WIDTH, style))


# ============================================================== вывод: код в цветах редактора Spyder
# Код в ответе (строка с ошибкой, «Было / Стало», код в подсказках) раскрашен так же, как в редакторе Spyder: правила -
# слово в слово из Spyder (spyder/utils/syntaxhighlighters.py: make_python_patterns, PythonSH.highlight_block, ссылки -
# BaseSH.highlight_patterns), цвета - той темы, что выбрана в Spyder (Preferences - Appearance - Syntax highlighting
# theme; Spyder хранит её в ~/.spyder-py3/config/spyder.ini). Нет файла - Spyder Dark (в светлой консоли - Spyder).
# Консоль Spyder (qtconsole) рисует точные 24-битные цвета, жирный (1), курсив (3) и подчёркивание (4).
SPY_BUILTINS = (  # встроенные имена Python 3.11/3.12 (dir(builtins) без «_...»): Spyder красит их как builtin
    "ArithmeticError AssertionError AttributeError BaseException BaseExceptionGroup BlockingIOError BrokenPipeError "
    "BufferError BytesWarning ChildProcessError ConnectionAbortedError ConnectionError ConnectionRefusedError "
    "ConnectionResetError DeprecationWarning EOFError Ellipsis EncodingWarning EnvironmentError Exception "
    "ExceptionGroup False FileExistsError FileNotFoundError FloatingPointError FutureWarning GeneratorExit IOError "
    "ImportError ImportWarning IndentationError IndexError InterruptedError IsADirectoryError KeyError "
    "KeyboardInterrupt LookupError MemoryError ModuleNotFoundError NameError None NotADirectoryError NotImplemented "
    "NotImplementedError OSError OverflowError PendingDeprecationWarning PermissionError ProcessLookupError "
    "RecursionError ReferenceError ResourceWarning RuntimeError RuntimeWarning StopAsyncIteration StopIteration "
    "SyntaxError SyntaxWarning SystemError SystemExit TabError TimeoutError True TypeError UnboundLocalError "
    "UnicodeDecodeError UnicodeEncodeError UnicodeError UnicodeTranslateError UnicodeWarning UserWarning ValueError "
    "Warning ZeroDivisionError abs aiter all anext any ascii bin bool breakpoint bytearray bytes callable chr "
    "classmethod compile complex copyright credits delattr dict dir divmod enumerate eval exec exit filter float "
    "format frozenset getattr globals hasattr hash help hex id input int isinstance issubclass iter len license list "
    "locals map max memoryview min next object oct open ord pow print property quit range repr reversed round set "
    "setattr slice sorted staticmethod str sum super tuple type vars zip")
SPY_KINDS = ("keyword", "builtin", "definition", "comment", "string", "number", "instance")
SPY_THEMES = {  # цвета SPY_KINDS по порядку, как в spyder/config/appearance.py; b - жирный, i - курсив
    "spyder/dark": "c670e0 fab16c 57d6e4b 999999 b0e686i faed5c ee6772i",
    "spyder": "0000ff 900090 000000b adadadi 00aa00 800000 924900i"}
SPY_THEME_NAME = ""             # пусто - тема из настроек Spyder; проверки и предпросмотр ставят "spyder/dark", "spyder"
SPY_CACHE = {}                  # "prog" - правила, "theme" - цвета, ("states", файл) - состояние в начале каждой строки
SPY_NAME = re.compile(r"\s+(\w+)", re.S)                 # имя после def / class (IDPROG в Spyder)
SPY_LINKS = re.compile("|".join(f"(?P<{name}>{rule})" for name, rule in (  # DEFAULT_PATTERNS в Spyder: подчёркнуты
    ("file", r"file:///?(?:[\S]*)"),
    ("issue", r"(?:(?:(?:gh:)|(?:gl:)|(?:bb:))?[\w\-_]*/[\w\-_]*#\d+)|(?:(?:(?:gh-)|(?:gl-)|(?:bb-))\d+)"),
    ("mail", r"(?:mailto:\s*)?([a-z0-9_\.-]+)@([\da-z\.-]+)\.([a-z\.]{2,6})"),
    ("url", r"https?://([\da-z\.-]+)\.([a-z\.]{2,6})([/\w\.-]*)[^ ^'^\"]+"))))
CODE_START = {"specfields": 2}  # подсказки, где код - строки внутри docstring: Spyder красит их как строку
PLAIN_KINDS = {"example", "sheetcall"}     # «ожидалось / у тебя» - ответ программы, а не код: без подсветки


def spy_program():
    """Правила подсветки - как make_python_patterns в Spyder (порядок вариантов тот же: он решает, что побеждает)."""
    if "prog" in SPY_CACHE:
        return SPY_CACHE["prog"]

    def group(name, alternates):
        return "(?P<%s>" % name + "|".join(alternates) + ")"
    kwlist = keyword.kwlist + ["async", "await"]
    builtinlist = SPY_BUILTINS.split() + (["WindowsError"] if os.name == "nt" else [])
    for word in set(kwlist) & set(builtinlist):
        kwlist.remove(word)                 # True, False, None у Spyder - встроенные имена, не ключевые слова
    prefix = "r|u|R|U|f|F|fr|Fr|fR|FR|rf|rF|Rf|RF|b|B|br|Br|bR|BR|rb|rB|Rb|RB"
    sqstring = r"(\b(%s))?'[^'\\\n]*(\\.[^'\\\n]*)*'?" % prefix
    dqstring = r'(\b(%s))?"[^"\\\n]*(\\.[^"\\\n]*)*"?' % prefix
    uf_sqstring = r"(\b(%s))?'[^'\\\n]*(\\.[^'\\\n]*)*(\\)$(?!')$" % prefix
    uf_dqstring = r'(\b(%s))?"[^"\\\n]*(\\.[^"\\\n]*)*(\\)$(?!")$' % prefix
    ufe_sqstring = r"(\b(%s))?'[^'\\\n]*(\\.[^'\\\n]*)*(?!\\)$(?!')$" % prefix
    ufe_dqstring = r'(\b(%s))?"[^"\\\n]*(\\.[^"\\\n]*)*(?!\\)$(?!")$' % prefix
    sq3string = r"(\b(%s))?'''[^'\\]*((\\.|'(?!''))[^'\\]*)*(''')?" % prefix
    dq3string = r'(\b(%s))?"""[^"\\]*((\\.|"(?!""))[^"\\]*)*(""")?' % prefix
    uf_sq3string = r"(\b(%s))?'''[^'\\]*((\\.|'(?!''))[^'\\]*)*(\\)?(?!''')$" % prefix
    uf_dq3string = r'(\b(%s))?"""[^"\\]*((\\.|"(?!""))[^"\\]*)*(\\)?(?!""")$' % prefix
    number = group("number", [
        r"\b[+-]?0[xX](?:_?[0-9A-Fa-f])+[lL]?\b",
        r"\b[+-]?0[bB](?:_?[01])+[lL]?\b",
        r"\b[+-]?0[oO](?:_?[0-7])+[lL]?\b",
        r"\b[+-]?(?:0(?:_?0)*|[1-9](?:_?[0-9])*)[lL]?\b",
        r"\b((\.[0-9](?:_?[0-9])*')|\.[0-9](?:_?[0-9])*)"
        "([eE][+-]?[0-9](?:_?[0-9])*)?[jJ]?\b",            # без r - как в Spyder: \b здесь - символ backspace
        r"\b[0-9](?:_?[0-9])*([eE][+-]?[0-9](?:_?[0-9])*)?[jJ]?\b",
        r"\b[0-9](?:_?[0-9])*[jJ]\b"])
    SPY_CACHE["prog"] = re.compile("|".join([
        group("instance", [r"\bself\b", r"\bcls\b", r"^\s*@([a-zA-Z_][a-zA-Z0-9_]*)(\.[a-zA-Z_][a-zA-Z0-9_]*)*"]),
        r"\b" + group("keyword", kwlist) + r"\b",
        r"([^.'\"\\#]\b|^)" + group("builtin", builtinlist) + r"\b",
        group("comment", [r"#[^\n]*"]),
        r"(?<!\w)(?P<match_kw>match)(?!\w)(?=\s+.+:)", r"(?<!\w)(?P<case_kw>case)(?!\w)(?=\s+.+:)",
        group("uf_sqstring", [uf_sqstring]), group("uf_dqstring", [uf_dqstring]),
        group("uf_sq3string", [uf_sq3string]), group("uf_dq3string", [uf_dq3string]),
        group("ufe_sqstring", [ufe_sqstring]), group("ufe_dqstring", [ufe_dqstring]),
        group("string", [sq3string, dq3string, sqstring, dqstring]), number, group("SYNC", [r"\n"])]), re.S)
    return SPY_CACHE["prog"]


def spy_kinds(text, prev=0):
    """Как Spyder красит строку кода: вид каждого символа ("normal", "keyword", ...; «_» в конце - подчёркнут) и
    состояние для следующей строки: 1/2 - внутри ''' / \"\"\", 3/4 - внутри ' / \" (в конце строки \\), 5 - строка в
    кавычках не закрыта, 0 - обычное. Шаги и даже странности - как в PythonSH.highlight_block."""
    head = {1: "''' ", 2: '""" ', 3: "' ", 4: '" '}.get(prev, "")
    full, offset = head + text, -len(head)
    kinds = ["normal"] * len(text)

    def put(start, length, kind):
        for i in range(max(start, 0), min(start + length, len(text))):
            kinds[i] = kind
    state = 0
    for match in spy_program().finditer(full):
        for key, value in match.groupdict().items():
            if not value:
                continue
            start, end = (max(0, x + offset) for x in match.span(key))
            if key.startswith(("uf_", "ufe_")):
                put(start, end - start, "string")
                state = {"uf_sq3string": 1, "uf_dq3string": 2, "uf_sqstring": 3, "uf_dqstring": 4}.get(key, 5)
            elif key in ("match_kw", "case_kw"):
                put(start, end - start, "keyword")
            elif key != "SYNC":
                put(start, end - start, key)
                if key == "keyword" and value in ("def", "class"):
                    name = SPY_NAME.match(full, end)
                    if name:
                        put(name.start(1), name.end(1) - name.start(1), "definition")
    for match in SPY_LINKS.finditer(full):      # ссылки и почта: цвет первого символа + подчёркивание
        if any(match.groupdict().values()):
            start, end = (max(0, x + offset) for x in match.span())
            if start < len(text):
                put(start, end - start, kinds[start].rstrip("_") + "_")
    return kinds, state


def spyder_settings():
    """Раздел [appearance] файла настроек Spyder (выбранная тема подсветки и её цвета) или {}."""
    home = os.path.expanduser("~")
    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    paths = [os.path.join(base, name, "config", "spyder.ini") for base in (home, xdg)
             for name in (".spyder-py3", "spyder-py3", ".spyder-py3-dev", "spyder-py3-dev")]
    paths = [p for p in paths if os.path.isfile(p)]
    found, section = {}, ""
    if paths:
        with open(max(paths, key=os.path.getmtime), encoding="utf-8", errors="replace") as file:
            for line in file:
                line = line.strip()
                if line.startswith("["):
                    section = line
                elif section == "[appearance]" and "=" in line:
                    key, value = line.split("=", 1)
                    found[key.strip()] = value.strip()
    return found


def light_console():
    """Светлая ли консоль Spyder: свою тему Spyder сообщает ядру (%colors lightbg - светлая)."""
    try:
        return str(get_ipython().colors).lower() == "lightbg"          # noqa: F821 - есть только в Spyder/IPython
    except Exception:
        return False


def rgb_code(hex6):
    """Код цвета ANSI: в Spyder и терминалах с 24-битным цветом - точный, в остальных - ближайший из 256."""
    rgb = [int(hex6[i:i + 2], 16) for i in (0, 2, 4)]
    if in_spyder() or os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit") or "WT_SESSION" in os.environ:
        return "38;2;{};{};{}".format(*rgb)
    steps = (0, 95, 135, 175, 215, 255)
    cube = [min(range(6), key=lambda i: abs(steps[i] - c)) for c in rgb]
    gray = min(range(24), key=lambda i: abs(8 + 10 * i - sum(rgb) / 3))
    if sum((steps[i] - c) ** 2 for i, c in zip(cube, rgb)) <= sum((8 + 10 * gray - c) ** 2 for c in rgb):
        return f"38;5;{16 + 36 * cube[0] + 6 * cube[1] + cube[2]}"
    return f"38;5;{232 + gray}"


def spy_theme():
    """Вид кода -> код ANSI по теме Spyder. Обычный код - без цвета: в консоли он и так цвета обычного текста темы."""
    if "theme" in SPY_CACHE:
        return SPY_CACHE["theme"]
    try:
        conf = {} if SPY_THEME_NAME else spyder_settings()
    except Exception:
        conf = {}
    fallback = "spyder" if light_console() else "spyder/dark"
    name = SPY_THEME_NAME or conf.get("selected") or fallback
    theme = {"normal": "", "normal_": "4"}
    for kind, default in zip(SPY_KINDS, (SPY_THEMES.get(name) or SPY_THEMES[fallback]).split()):
        m = re.fullmatch(r"\(\s*'#([0-9a-fA-F]{6})'\s*,\s*(True|False)\s*,\s*(True|False)\s*\)",
                         conf.get(f"{name}/{kind}", ""))
        color, bold, italic = ((m[1], m[2] == "True", m[3] == "True") if m else
                               (default[:6], "b" in default[6:], "i" in default[6:]))
        theme[kind] = ("1;" if bold else "") + ("3;" if italic else "") + rgb_code(color)
        theme[kind + "_"] = theme[kind] + ";4"
    SPY_CACHE["theme"] = theme
    return theme


def spy_state_at(file, line):
    """Состояние подсветки в начале строки line файла: строка внутри docstring красится как строка."""
    lines = SOURCES.get(file, [])
    cached = SPY_CACHE.get(("states", file))
    if not cached or cached[0] is not lines:
        states = [0]
        for text in lines:
            states.append(spy_kinds(text, states[-1])[1])
        cached = SPY_CACHE[("states", file)] = (lines, states)
    return cached[1][line - 1] if 0 < line <= len(cached[1]) else 0


def spy_paint(text, state=0, at=None):
    """Строка кода в цветах редактора Spyder и состояние для следующей строки. at=(файл, строка) - взять состояние
    из файла (строка внутри docstring). Без цветов - текст как есть."""
    if not COLOR_ON[0]:
        return text, state
    if at:
        state = spy_state_at(*at)
    kinds, state = spy_kinds(text, state)
    theme, out, i = spy_theme(), [], 0
    while i < len(text):
        j = i
        while j < len(text) and kinds[j] == kinds[i]:
            j += 1
        piece, sgr = text[i:j], theme.get(kinds[i], "")
        out.append(f"\033[{sgr}m{piece}\033[0m" if sgr and piece.strip() else piece)
        i = j
    return "".join(out), state


def code_at(f):
    """(файл, строка), если «Было» - это строка файла: тогда подсветка «Было / Стало» берёт состояние оттуда."""
    if f["line"] and f.get("before") is not None and f["before"].strip() == source_line(f["file"], f["line"]).strip():
        return (f["file"], f["line"])
    return None


# ============================================================== вывод: находки
def merge(found):
    out = {}
    for f in found:
        k = (f["file"], f["kind"], f["key"])
        if k in out:
            if f["line"] not in out[k]["lines"]:
                out[k]["lines"].append(f["line"])
        else:
            out[k] = f
    return list(out.values())


def lines_text(f):
    lines = sorted(x for x in f["lines"] if x)
    if not lines:
        return ""
    word = "строка" if len(lines) == 1 else "строки"
    return f"{word} " + ", ".join(str(x) for x in lines[:6]) + (" ..." if len(lines) > 6 else "")


def cell_name(title):
    return "код до первой # %%" if title == "начало файла" else quoted(title)


def where(f):
    """Где находка: «ячейка «...», строка 25» / «модуль.py, строка 7» / «файл.py»."""
    cell = cell_of(f["file"], f["line"]) if f["line"] else None
    head = (f"ячейка {cell_name(cell)}" if cell != "начало файла" else cell_name(cell)) if cell else f["file"]
    if cell and f["file"] != PROGRAM_NAME[0]:
        head = f"{f['file']}, {head}"
    at = lines_text(f)
    return f"{head}, {at}" if at else head


def group_of(f):
    """Группа в списке «ещё найдено»: ячейка, модуль или None (вся программа)."""
    if f["file"] != PROGRAM_NAME[0]:
        return f"модуль {f['file']}"
    return cell_of(f["file"], f["line"]) if f["line"] else None


def show_line(f):
    """Строка кода с номером (в цветах редактора Spyder) и ^^^ под местом ошибки."""
    text = source_line(f["file"], f["line"])
    if not text.strip():
        return
    expanded = text.expandtabs(4).rstrip()
    print(paint(f"  {f['line']:>4} │", "dim") + " " + spy_paint(expanded, at=(f["file"], f["line"]))[0])
    span = f.get("span")
    if span:
        start, end = span
        prefix = text[:start].expandtabs(4)
        width = len(text[:end].expandtabs(4)) - len(prefix)
        print(paint("       │", "dim") + " " + " " * len(prefix) + paint("^" * max(1, width), "caret"))


def code_lines(codes, indent="     ", state=0, plain=False):
    """Код подсказки: строки с │ слева, в цветах Spyder; состояние переходит со строки на строку (как в редакторе:
    строки между \"\"\" - строка). plain - не код (вывод программы рядом с примером): без подсветки."""
    for code in codes:
        text, state = (paint(code, "code"), state) if plain else spy_paint(code, state)
        print(indent + paint("│", "dim") + " " + text)


def print_fix(f):
    """«Как исправить»: текст - по ширине, код (строки с 4 пробелами) - блоками в цветах Spyder."""
    block = []
    for item in f["fix"] + [""]:
        if item.startswith("    "):
            block.append(item[4:])
            continue
        if block:
            code_lines(block, "     ", CODE_START.get(f["kind"], 0), f["kind"] in PLAIN_KINDS)
            block = []
        if item:
            say(item, "   ")


def print_main(f, errors):
    """Блок «ГЛАВНОЕ» (или «СОВЕТ», если ошибок нет) - в самом низу ответа, рядом с «Итог»: Spyder показывает низ."""
    style = "err" if errors else "warn"
    header = "ГЛАВНОЕ — исправь это первым" if errors else "СОВЕТ — посмотри (не обязательно)"
    print()
    bar("━", style)
    print(paint(" " + header, style))
    bar("━", style)
    print()
    print(" " + mark(f["sign"]) + " " + paint(where(f), "bold"))
    if f["line"]:
        print()
        show_line(f)
    print()
    print(" " + paint("Что не так", "head"))
    say(cap(f["title"]) + ".", "   ")
    if f["why"]:
        say(f["why"], "   ")
    print()
    print(" " + paint("Как исправить", "head"))
    print_fix(f)
    if f.get("before") is not None and f.get("after") is not None:
        print("   " + paint("Было: ", "was") + " " + spy_paint(f["before"], at=code_at(f))[0])
        print("   " + paint("Стало:", "now") + " " + spy_paint(f["after"], at=code_at(f))[0])
    print()
    print(" " + paint("Потом:", "bold") + " Ctrl+S в своём файле → снова F5 здесь.")


def print_short(f, grouped):
    """Находка в списке «ещё найдено»: знак, строка, что не так; ниже - первая подсказка и «Стало»."""
    at = lines_text(f) if grouped else where(f)
    first = f"{at}: {f['title']}" if at else cap(f["title"])
    lines = wrapped(first, "      ")
    lines[0] = "    " + mark(f["sign"]) + " " + paint(lines[0][6:], "bold")
    for i in range(1, len(lines)):
        lines[i] = paint(lines[i], "bold")
    print("\n".join(lines))
    text = next((x for x in f["fix"] if x and not x.startswith("    ")), "")
    if text:
        say(text, "      ")
    if f.get("after") is not None:
        print("      " + paint("Стало:", "now") + " " + spy_paint(f["after"], at=code_at(f))[0])
    else:
        codes = []
        for x in f["fix"]:          # только первый блок: у следующего своё пояснение, а здесь его не видно
            if x.startswith("    "):
                codes.append(x[4:])
            elif codes:
                break
        code_lines(codes[:4], "      ", CODE_START.get(f["kind"], 0), f["kind"] in PLAIN_KINDS)
        if len(codes) > 4:
            code_lines(["..."], "      ", plain=True)


def sort_key(f):
    """Сначала не запускается, потом ✗ раньше !, уровень; несовпадение с примером - после точной находки того же
    уровня: пример показывает, что вывод не тот, а точная находка - почему."""
    return (f["level"] != 1, f["sign"] != "✗", f["level"], f.get("kind") == "example", ORDER.get(f["file"], 9),
            min(f["lines"]) or 0)


def counts(e, w):
    parts = []
    if e:
        parts.append(f"{e} {plural(e, 'ошибка', 'ошибки', 'ошибок')}")
    if w:
        parts.append(f"{w} {plural(w, 'совет', 'совета', 'советов')}")
    return ", ".join(parts)


def print_overview(found, selected):
    """Сверху: по ячейке на строку (✓ / ✗ N ошибок / ! N советов) или, если ячеек нет, что проверено."""
    prog = PROGRAM_NAME[0]
    cells = CELLS.get(prog, [])
    if cells:
        print(paint("ЯЧЕЙКИ", "head"))
        for first, last, title in cells:
            if selected is not None and title != selected:
                continue
            own = [f for f in found if f["file"] == prog and f["line"] and first <= f["line"] <= last]
            e = sum(1 for f in own if f["sign"] == "✗")
            w = len(own) - e
            name = cell_name(title)
            if e or w:
                sign, tail, style = ("✗" if e else "!"), counts(e, w), ("err" if e else "warn")
            elif title in ORAL_CELLS:
                sign, tail, style = "·", "устный блиц - не проверяю", "dim"
            elif title not in CODE_CELLS:
                sign, tail, style = "·", "только комментарии", "dim"
            else:
                sign, tail, style = "✓", ", ".join(CELL_FACTS.get(title) or ["замечаний нет"]), "good"
            if 4 + len(name) + 3 + len(tail) <= WIDTH:
                print(f"  {mark(sign) if sign != '·' else paint(sign, 'dim')} {name}" +
                      (paint(" · ", "dim") + paint(tail, style) if tail else ""))
            else:
                print(f"  {mark(sign) if sign != '·' else paint(sign, 'dim')} {name}")
                say(tail, "      ", style)
        rest = [p for p in PASSED if not p.startswith(("файл читается", "«", "Задача", "ячейка"))
                and not any(p.startswith(quoted(t)) for _, _, t in cells)]
    else:
        rest = list(PASSED)
        if rest:
            print(paint("ПРОВЕРЕНО", "head"))
    for line in rest:
        lines = wrapped(line, "    ")
        lines[0] = "  " + mark("✓") + lines[0][3:]
        print("\n".join(lines))
    for line in NOTES:
        say(line, "    ", "dim")


def print_rest(rest, errors):
    """Остальные находки, по ячейкам, с пустой строкой между ними."""
    print()
    bar("─", "dim")
    print(paint("ЕЩЁ НАЙДЕНО" if errors else "ЕЩЁ СОВЕТЫ", "head") +
          paint(" — займёшься после главного (оно в самом низу)" if errors else "", "dim"))
    bar("─", "dim")
    shown = rest[:12]
    cells = CELLS.get(PROGRAM_NAME[0], [])
    order = {t: i for i, (_, _, t) in enumerate(cells)}
    groups = []
    for f in shown:
        g = group_of(f)
        if g not in groups:
            groups.append(g)
    groups.sort(key=lambda g: (g is not None and g.startswith("модуль "), order.get(g, -1) if g else -1))
    grouped = len(groups) > 1 or (groups and groups[0] is not None)
    for g in groups:
        if grouped:
            print()
            label = g if g and g.startswith("модуль ") else (f"ячейка {cell_name(g)}" if g and g != "начало файла"
                                                              else cell_name(g) if g else PROGRAM_NAME[0])
            print("  " + paint("▸ " + label, "cell"))
        for f in shown:
            if group_of(f) == g:
                print()
                print_short(f, grouped)
    if len(rest) > 12:
        print()
        say(f"... и ещё {len(rest) - 12} - покажу, когда исправишь эти.", "    ", "dim")


def demote_symptoms(found):
    """Ячейка упала (или вывод не тот) на верхнем уровне, а в функции, которую ячейка вызвала раньше, уже найдена
    точная ошибка (return в цикле, номер по количеству...): сначала причина, падение - следствие, оно ниже."""
    trees = {}
    for f in found:
        if f["kind"] not in ("cellrun", "example") or f["sign"] != "✗" or not f["line"]:
            continue
        file = f["file"]
        if file not in trees:
            try:
                trees[file] = ast.parse("\n".join(SOURCES.get(file, [])))
            except (SyntaxError, ValueError):
                trees[file] = None
        tree = trees[file]
        if tree is None:
            continue
        defs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        none_crash = "NoneType" in " ".join(f["fix"]) + f["why"] + f["title"]
        if any(d.lineno <= f["line"] <= d.end_lineno for d in defs) and not none_crash:
            continue                                    # упала строка внутри функции - это и есть место ошибки
        span = next(((a, b) for a, b, t in CELLS.get(file, []) if a <= f["line"] <= b), (1, f["line"]))
        called = {call_name(c) for top in tree.body if not isinstance(top, ast.FunctionDef) and
                  span[0] <= top.lineno <= max(f["line"], span[1]) for c in ast.walk(top) if isinstance(c, ast.Call)}
        by_name = {d.name: d for d in defs if span[0] <= d.lineno <= span[1]}
        queue = list(called)                            # и функции, которые вызывают вызванные (bill -> order_sum)
        while queue:
            d = by_name.get(queue.pop())
            if d is None:
                continue
            for c in ast.walk(d):
                if isinstance(c, ast.Call) and call_name(c) not in called:
                    called.add(call_name(c))
                    queue.append(call_name(c))
        spans = [(d.lineno, d.end_lineno) for d in defs if d.name in called]
        causes = [o for o in found if o is not f and o["sign"] == "✗" and o["file"] == file and
                  o["kind"] not in ("cellrun", "example", "runtime") and
                  any(a <= o["line"] <= b for a, b in spans)]
        if causes:
            f["level"] = max(f["level"], min(o["level"] for o in causes) + 1)
    return found


def show_results(selected=None, clock=None):
    found = demote_symptoms(merge(FOUND))
    found.sort(key=sort_key)
    errors = sum(1 for f in found if f["sign"] == "✗")
    warnings = len(found) - errors
    print_overview(found, selected)
    finish = clock is not None and clock["phase"] != "tasks"
    if finish:                  # самостоятельная, 15-я минута прошла: вместо «ГЛАВНОЕ» - шаги финиша
        print_finish(clock, found, selected)
    elif len(found) > 1:
        print_rest(found[1:], errors)
    if finish:
        pass
    elif found:
        print_main(found[0], errors)
    else:
        print()
        bar("━", "ok")
        print(paint(" ВСЁ ЧИСТО", "ok"))
        bar("━", "ok")
        print()
        say("Замечаний нет. Теперь F5 своего файла: проверь каждый пункт и вывод рядом с примером.", " ")
    if BROKEN:
        print()
        say(f"(Часть проверок не сработала на этом файле ({len(BROKEN)}) - это ошибка самой проверки, не твоя. "
            "Остальное проверено.)", " ", "dim")
    print()
    if selected is not None and not finish:
        say(f"Проверена только ячейка {cell_name(selected)}. Все ячейки сразу - F5 и просто Enter.", " ", "dim")
    if clock is not None and not finish:
        print_clock(clock, selected, found)
    total = (paint(f"✗ {errors} {plural(errors, 'ошибка', 'ошибки', 'ошибок')}", "err" if errors else "ok") + ", " +
             paint(f"! {warnings} {plural(warnings, 'совет', 'совета', 'советов')}", "warn" if warnings else "dim"))
    print(paint("Итог:", "bold") + " " + total + (f" (ячейка {cell_name(selected)})" if selected is not None else ""))


# ============================================================== чтение файла и ячейки
CELL_MARK = re.compile(r"^\s*#\s*%%(.*)$")


def read_text(path):
    for enc in ("utf-8-sig", "cp1251", "cp1252"):
        try:
            with open(path, encoding=enc) as f:
                return f.read().replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().replace("\r\n", "\n")


def split_cells(text):
    """Ячейки # %%: [(первая строка, последняя строка, заголовок)] или [] (файл без ячеек)."""
    lines = text.split("\n")
    marks = [i for i, line in enumerate(lines) if CELL_MARK.match(line)]
    if not marks:
        return []
    cells = []
    head = [line for line in lines[:marks[0]] if line.strip() and not line.strip().startswith("#")]
    if head:
        cells.append((1, marks[0], "начало файла"))
    for k, i in enumerate(marks):
        end = marks[k + 1] if k + 1 < len(marks) else len(lines)
        title = CELL_MARK.match(lines[i]).group(1).strip()
        if title.count("«") != title.count("»") or (title[:1] in "\"'«" and title[-1:] in "\"'»" and
                                                    title.count("«") <= 1):
            title = title.strip("«»\"'")
        title = title or f"ячейка {k + 1}"
        cells.append((i + 1, end, title))
    return cells


def cell_source(text, first, last):
    """Код ячейки с пустыми строками сверху: номера строк совпадают с файлом."""
    lines = text.split("\n")
    return "\n" * (first - 1) + "\n".join(lines[first - 1:last])


# ============================================================== помощники AST
def parents_of(tree):
    parent = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent[child] = node
    return parent


def inside(node, parent, kinds):
    while node in parent:
        node = parent[node]
        if isinstance(node, kinds):
            return node
    return None


def function_of(node, parent):
    found = inside(node, parent, (ast.FunctionDef,))
    return found.name if found else None


def call_name(call):
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        return f.value.id + "." + f.attr
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def unparse(node):
    try:
        return ast.unparse(node)
    except Exception:
        return "..."


def segment(unit, node):
    """Выражение так, как оно написано в файле (с родными кавычками)."""
    try:
        text = ast.get_source_segment(unit.source, node)
    except Exception:
        text = None
    return text if text and "\n" not in text else unparse(node)


def is_input_call(node):
    """input(...) или input(...).strip().lower() ..."""
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        node = node.func.value
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "input"


def theme_twin(name, options):
    """Имя с тем же устройством, но другим словом темы: save_tours ~ save_events, tours_ok ~ events_ok."""
    parts = name.split("_")
    if len(parts) < 2:
        return None
    for option in (options if isinstance(options, (list, tuple)) else sorted(options)):
        other = option.split("_")
        if len(other) != len(parts) or option == name:
            continue
        diff = [i for i in range(len(parts)) if parts[i] != other[i]]
        if len(diff) == 1 and other[diff[0]] in THEME_WORDS:
            return option
    return None


def close_name(name, options, cutoff=0.75):
    found = difflib.get_close_matches(name, sorted(set(options) - {name}), n=1, cutoff=cutoff)
    return found[0] if found else None


def assigned_names(node):
    """Имена, которым что-то присваивается внутри узла (без вложенных def)."""
    names = set()
    stack = [node]
    while stack:
        cur = stack.pop()
        for child in ast.iter_child_nodes(cur):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    names.add(child.name)
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                names.add(child.id)
            elif isinstance(child, ast.ExceptHandler) and child.name:
                names.add(child.name)
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                for a in child.names:
                    if a.name != "*":
                        names.add((a.asname or a.name).split(".")[0])
            elif isinstance(child, ast.arg):
                names.add(child.arg)
            stack.append(child)
    return names


def is_empty(fn):
    """В функции только pass / return / строка-пояснение."""
    return all(isinstance(s, ast.Pass) or (isinstance(s, ast.Return) and s.value is None) or
               (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)) for s in fn.body)


def template_model(name):
    """Подсказка «образец - функция X в шаблоне Y» для имени как в шаблоне или с другим словом темы."""
    tmpl = name if name in TEMPLATE_FUNCS else theme_twin(name, list(TEMPLATE_FUNCS))
    return (tmpl, TEMPLATE_FUNCS[tmpl]) if tmpl else (None, None)


def params_of(fn):
    a = fn.args
    names = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    if a.vararg:
        names.append(a.vararg.arg)
    if a.kwarg:
        names.append(a.kwarg.arg)
    return names


def own_statements(fn):
    """Все узлы функции без вложенных def и class."""
    out = []
    stack = list(fn.body) if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else [fn]
    while stack:
        cur = stack.pop()
        out.append(cur)
        for child in ast.iter_child_nodes(cur):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            stack.append(child)
    return out


def functions_in(tree):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def bodies(node):
    """Списки операторов внутри узла: тело, else, finally, тела except."""
    for field in ("body", "orelse", "finalbody"):
        body = getattr(node, field, None)
        if isinstance(body, list) and body and isinstance(body[0], ast.stmt):
            yield body
    for h in getattr(node, "handlers", []) or []:
        yield h.body


MENU_WORDS = [(("поиск", "найти", "such", "search", "find"), "menu_search"),
              (("обзор", "показ", "список", "übersicht", "anzeig", "alle", "liste"), "menu_overview"),
              (("удал", "отчисл", "lösch", "delete", "exmatrik"), "menu_delete"),
              (("отмен", "abmeld", "storn", "cancel"), "menu_cancel"),
              (("статист", "statist"), "menu_statistics"),
              (("нов", "добав", "зачисл", "neu", "anlegen", "hinzuf", "immatrik"), "menu_new"),
              (("запис", "anmeld", "регистр", "buch"), "menu_register")]


def is_choice_test(test):
    return isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and len(test.ops) == 1 \
        and isinstance(test.ops[0], ast.Eq) and isinstance(test.comparators[0], ast.Constant)


def menu_label(unit, node):
    """Подпись пункта меню, в ветке которого стоит node: («4 - поиск», образец из шаблона) или (None, None)."""
    branch = inside(node, unit.parent, (ast.If,))
    while branch is not None and not is_choice_test(branch.test):
        branch = inside(branch, unit.parent, (ast.If,))
    if branch is None:
        return None, None
    key = str(branch.test.comparators[0].value)
    for c in ast.walk(unit.tree):
        if isinstance(c, ast.Constant) and isinstance(c.value, str) and \
                re.search(r"(^|\|)\s*" + re.escape(key) + r"\s*[-–:)]", c.value):
            part = re.search(r"(^|\|)\s*(" + re.escape(key) + r"\s*[-–:)][^|]*)", c.value).group(2).strip()
            low = part.lower()
            for words, model in MENU_WORDS:
                if any(w in low for w in words):
                    return part, model
            return part, None
    return None, None


# ============================================================== кусок кода для проверки
class Unit:
    """Файл программы, ячейка # %% или свой модуль. source - код с пустыми строками сверху (у ячейки), поэтому
    номера строк в AST совпадают с номерами строк файла."""

    def __init__(self, file, path, source, cell=None, kind="prog"):
        self.path = path
        self.file = file
        self.name = file[:-3]
        self.source = source
        self.cell = cell
        self.kind = kind
        self.tree = None
        self.compiled = False
        self.parent = {}
        self.funcs = {}
        self.classes = {}
        self.top = set()
        try:
            self.tree = ast.parse(source)
        except SyntaxError as exc:
            syntax_finding(file, source, exc)
            return
        except ValueError:
            add(1, "✗", file, 0, "в файле есть нулевой символ", ["Перепечатай файл или скопируй код в новый файл."],
                kind="nul")
            return
        try:
            compile(source, path, "exec")
            self.compiled = True
        except SyntaxError as exc:
            syntax_finding(file, source, exc)
        self.parent = parents_of(self.tree)
        self.funcs = {n.name: n for n in self.tree.body if isinstance(n, ast.FunctionDef)}
        self.classes = {n.name: n for n in self.tree.body if isinstance(n, ast.ClassDef)}
        for node in self.tree.body:
            self.top |= assigned_names(ast.Module(body=[node], type_ignores=[]))

    @property
    def label(self):
        return f"ячейка {quoted(self.cell)}" if self.cell else self.file


MODULES = {}                    # имя модуля -> Unit (свои модули рядом с файлом)


def module_unit(folder, name):
    if name in MODULES:
        return MODULES[name]
    path = os.path.join(folder, name + ".py")
    text = read_text(path)
    SOURCES[name + ".py"] = text.split("\n")
    unit = Unit(name + ".py", path, text, kind="module")
    MODULES[name] = unit
    ORDER.setdefault(name + ".py", len(ORDER) + 1)
    return unit


def build_context(prog, folder):
    """Контекст проверки одного куска кода: сам кусок и его свои модули."""
    ctx = {"folder": folder, "prog": prog, "mods": {}, "alias": {}, "star": [], "std_star": set(), "missing": []}
    if prog.tree is None:
        return ctx
    for node in ast.walk(prog.tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                own = os.path.join(folder, a.name + ".py")
                if os.path.exists(own) and a.name + ".py" not in SELF_NAMES:
                    ctx["mods"][a.name] = module_unit(folder, a.name)
                    ctx["alias"][a.asname or a.name] = a.name
                elif importlib.util.find_spec(a.name.split(".")[0]) is None:
                    ctx["missing"].append((node.lineno, a.name, node))
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            own = os.path.join(folder, node.module + ".py")
            if os.path.exists(own):
                ctx["mods"][node.module] = module_unit(folder, node.module)
                if any(a.name == "*" for a in node.names):
                    ctx["star"].append(node.module)
                else:
                    ctx.setdefault("from", []).append((node.module, node))
            elif importlib.util.find_spec(node.module.split(".")[0]) is None:
                ctx["missing"].append((node.lineno, node.module, node))
            elif any(a.name == "*" for a in node.names):
                try:
                    ctx["std_star"] |= {n for n in dir(importlib.import_module(node.module)) if not n.startswith("_")}
                except Exception:
                    pass
    return ctx


def own_functions(ctx):
    """Все свои функции: имя -> (узел, файл). Функции модуля со звёздочкой и from-import - по имени."""
    found = {}
    for name in ctx["star"]:
        unit = ctx["mods"][name]
        if unit.tree is not None:
            for fname, node in unit.funcs.items():
                found[fname] = (node, unit.file)
    for mod, node in ctx.get("from", []):
        unit = ctx["mods"][mod]
        if unit.tree is not None:
            for a in node.names:
                if a.name in unit.funcs:
                    found[a.asname or a.name] = (unit.funcs[a.name], unit.file)
    for fname, node in ctx["prog"].funcs.items():
        found[fname] = (node, ctx["prog"].file)
    return found


def ctx_file_of(ctx, fname):
    for unit in [ctx["prog"]] + list(ctx["mods"].values()):
        if unit.tree is not None and fname in unit.funcs:
            return unit.file
    return ctx["prog"].file


def resolve_call(call, unit, ctx, funcs):
    """Узел def для вызова своей функции или None."""
    f = call.func
    if isinstance(f, ast.Name):
        if unit is ctx["prog"]:
            return funcs.get(f.id, (None, None))[0]
        return unit.funcs.get(f.id)
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and unit is ctx["prog"]:
        mod = ctx["alias"].get(f.value.id)
        if mod and ctx["mods"][mod].tree is not None:
            return ctx["mods"][mod].funcs.get(f.attr)
    return None


def looks_like_program(unit):
    """Программа «как на PL3»: main с циклом меню (while True + input) или меню в коде."""
    if unit.tree is None:
        return False
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
            if any(isinstance(n, ast.Call) and call_name(n) == "input" for n in ast.walk(node)) and \
                    any(isinstance(n, ast.If) and is_choice_test(n.test) for n in ast.walk(node)):
                return True
    return False


def spec_mode(unit):
    """Тема «спецификация и тесты»: есть docstring-спецификации, функции test_... или аннотации типов."""
    if unit.tree is None:
        return False
    for fn in functions_in(unit.tree):
        if fn.name.startswith("test"):
            return True
        doc = ast.get_docstring(fn)
        if doc and re.search(r"(сигнатур|signatur|предуслов|vorbedingung|результат:|ergebnis)", doc.lower()):
            return True
        if fn.returns is not None or any(a.annotation is not None for a in fn.args.args):
            return True
    title = (unit.cell or "").lower()
    return any(w in title for w in ("специф", "тест", "spezif", "test"))


# ============================================================== кавычки в f-строках (3.11)
def fix_fstring_line(line):
    """Та же строка, где кавычки внутри {...} f-строки заменены на другие."""
    out = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch in "fF" and i + 1 < len(line) and line[i + 1] in "\"'" and \
                (i == 0 or not (line[i - 1].isalnum() or line[i - 1] == "_")):
            quote = line[i + 1]
            other = "'" if quote == '"' else '"'
            out.append(line[i:i + 2])
            j, depth = i + 2, 0
            while j < len(line):
                c = line[j]
                if depth == 0 and c == quote:
                    break
                if c == "{":
                    depth += 1
                elif c == "}" and depth > 0:
                    depth -= 1
                elif c == quote and depth > 0:
                    c = other
                out.append(c)
                j += 1
            if j < len(line):
                out.append(line[j])
            i = j + 1
        elif ch in "\"'":
            j = line.find(ch, i + 1)
            j = len(line) - 1 if j < 0 else j
            out.append(line[i:j + 1])
            i = j + 1
        elif ch == "#":
            out.append(line[i:])
            break
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def fstring_quote_lines(source):
    """Строки, где внутри {...} f-строки стоят те же кавычки, что снаружи (в 3.11 - ошибка)."""
    return [n for n, line in enumerate(source.split("\n"), 1) if fix_fstring_line(line) != line]


# ============================================================== SyntaxError: что сломано и как исправить
DEF_LINE = re.compile(r"^(\s*)def\s+(\w+)\s*\(")
LOOP_LINE = re.compile(r"^(\s*)(for|while)\b")


def enclosing_def(lines, index):
    """Индекс строки def, внутри которой стоит строка index (по отступам), или None."""
    own = indent_of(lines[index])
    for k in range(index - 1, -1, -1):
        m = DEF_LINE.match(lines[k])
        if m and len(m.group(1)) < own:
            return k
    return None


def body_of(lines, def_index):
    """Индексы строк тела функции (без пустых строк в конце)."""
    base = indent_of(lines[def_index])
    body = []
    k = def_index + 1
    while k < len(lines) and (lines[k].strip() == "" or indent_of(lines[k]) > base):
        if CELL_MARK.match(lines[k]):
            break
        body.append(k)
        k += 1
    while body and lines[body[-1]].strip() == "":
        body.pop()
    return body


IN_QUOTES = r"(\"[^\"]*\"|'[^']*')"


def outside_quotes(code, change):
    """Правка строки кода мимо текста в кавычках."""
    return "".join(x if k % 2 else change(x) for k, x in enumerate(re.split(IN_QUOTES, code)))


def shortened(code_lines, keep=7):
    if len(code_lines) <= 2 * keep + 1:
        return code_lines
    pad = " " * indent_of(code_lines[keep])
    return code_lines[:keep] + [pad + "..."] + code_lines[-keep:]


def close_brackets(code):
    """Код строки с дописанными закрывающими скобками для незакрытых ( [ {."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack = []
    quote = None
    for ch in code:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in pairs:
            stack.append(pairs[ch])
        elif ch in ")]}" and stack and stack[-1] == ch:
            stack.pop()
    closing = "".join(reversed(stack))
    if code.rstrip().endswith(":"):
        return code.rstrip()[:-1] + closing + ":"
    return code + closing


def tabs_to_blame(source, exc):
    """Отступы не сходятся из-за знаков Tab (код скопирован из листа): с пробелами вместо них этой ошибки на строке уже нет."""
    if not re.search(r"(?m)^ *\t", source):
        return False
    try:
        ast.parse(source.replace("\t", "    "))
    except SyntaxError as again:
        return (again.lineno, again.msg) != (exc.lineno, exc.msg)
    except ValueError:
        return False
    return True


def row_ranges(rows):
    """[250, 251, 252, 264] -> «250-252, 264»."""
    out = []
    for n in rows:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"{a}-{b}" if b > a else str(a) for a, b in out)


def syntax_finding(file, source, exc):
    lines = source.split("\n")
    n = exc.lineno or 1
    n = min(max(n, 1), len(lines))
    line = lines[n - 1]
    code, comment = code_and_comment(line)
    msg = exc.msg or ""
    low = msg.lower()
    kind = type(exc).__name__
    cell = cell_of(file, n)
    if cell:
        stop = (f"Из-за этого Python не может прочитать ячейку {quoted(cell)}: она не запустится, а F5 всего файла "
                "остановится прямо на ней.")
    elif file != PROGRAM_NAME[0]:
        stop = ("Из-за этого Python не может прочитать модуль, а значит не запускается и вся программа "
                "(ошибка в модуле роняет import).")
    else:
        stop = "Из-за этого Python не может прочитать файл, и программа не запускается вообще."
    title, fix, before, after = f"{kind}: {msg}", [], None, None

    def replace_line(new_code):
        nonlocal before, after
        before, after = line.strip(), with_comment(new_code, comment).strip()

    if "not properly in loop" in low or "outside loop" in low:
        word = "continue" if "continue" in low else "break"
        title = f"{word} стоит не внутри цикла"
        k = enclosing_def(lines, n - 1)
        asks = k is not None and any("input(" in lines[j] for j in body_of(lines, k))
        if k is not None and asks:
            body = body_of(lines, k)
            name = DEF_LINE.match(lines[k]).group(2)
            inner = " " * (indent_of(lines[k]) + 4)
            new = [lines[k], inner + "while True:"] + ["    " + lines[j] if lines[j].strip() else "" for j in body]
            fix.append(f"continue работает только внутри цикла. Оберни тело функции {name} (строка {k + 1}) в "
                       "while True: - эту строку вставь первой, а остальные сдвинь на 4 пробела вправо (выдели их и "
                       "нажми Tab). Должно получиться так:")
            fix += ["    " + x for x in shortened(new)]
            if name.startswith("read"):
                fix.append("Или возьми готовую функцию ввода из модуля шаблона (read_int, read_text, read_list) - "
                           "она делает то же самое.")
        else:
            loop = None
            for j in range(n - 2, -1, -1):
                m = LOOP_LINE.match(lines[j])
                if m and len(m.group(1)) < indent_of(line):
                    loop = j
                    break
                if DEF_LINE.match(lines[j]):
                    break
            if loop is not None:
                fix.append(f"{word} работает только внутри for или while. Цикл есть в строке {loop + 1}, но строки "
                           f"вокруг строки {n} стоят левее его тела. Сдвинь их на 4 пробела вправо, внутрь цикла.")
            else:
                fix.append(f"{word} работает только внутри for или while. Поставь цикл while True: над этими строками "
                           f"и сдвинь их вправо - или просто убери {word}.")
    elif "outside function" in low:
        title = "return стоит вне функции"
        k = None
        for j in range(n - 2, -1, -1):
            if DEF_LINE.match(lines[j]):
                k = j
                break
        if k is not None:
            name = DEF_LINE.match(lines[k]).group(2)
            fix.append(f"Строка {n} выпала из функции {name} (строка {k + 1}): сдвинь её на 4 пробела вправо, как "
                       "остальные строки функции. Проверь и строки над ней - они тоже могли выпасть.")
            before, after = line.rstrip(), " " * (indent_of(lines[k]) + 4) + line.strip()
        else:
            fix.append("return пишут только внутри def. Убери его или перенеси строку в функцию.")
    elif "expected ':'" in low:
        title = "в конце строки нет двоеточия"
        fix.append("После if, elif, else, for, while, def, class, try, except, with в конце строки нужно двоеточие.")
        replace_line(code + ":")
    elif "instead of '='" in low or "maybe you meant '=='" in low:
        title = "в условии одно = вместо =="
        fix.append("Сравнение пишется двумя знаками ==, а одно = - это «положить значение в переменную».")
        replace_line(re.sub(r"(?<![=!<>])=(?!=)", "==", code, count=1))
    elif "unterminated string literal" in low:
        title = "кавычка открыта и не закрыта"
        q = '"' if line.count('"') % 2 else "'"
        body = code.rstrip()
        fixed = body[:-1] + q + ")" if body.endswith(")") else body + q
        fix.append(f"Текст в кавычках должен закрываться той же кавычкой {q}. Допиши её в конце текста.")
        replace_line(fixed)
    elif "unterminated triple-quoted" in low:
        title = 'не закрыты тройные кавычки """'
        fix.append('Где-то выше открыты """ (или \'\'\') и не закрыты. Закрой их теми же тремя кавычками. В '
                   "docstring спецификации закрывающие \"\"\" стоят отдельной строкой в конце.")
    elif "was never closed" in low:
        bracket = re.search(r"'(.)'", msg)
        b = bracket.group(1) if bracket else "("
        title = f"скобка {b} не закрыта"
        fix.append(f"Каждая открытая скобка {b} должна закрыться. Допиши закрывающую в конце выражения.")
        replace_line(close_brackets(code))
    elif "unmatched" in low and "f-string" not in low:
        b = re.search(r"'(.)'", msg)
        title = f"лишняя закрывающая скобка {b.group(1) if b else ')'}"
        fix.append("Закрывающих скобок больше, чем открывающих: убери лишнюю или допиши открывающую там, где она "
                   "нужна. Посчитай скобки в этой строке и в строке над ней.")
    elif "does not match opening parenthesis" in low:
        m = re.findall(r"'(.)'", msg)
        title = "закрыта не та скобка"
        if len(m) == 2:
            fix.append(f"Открыта {m[1]}, а закрыта {m[0]}: закрывай той же скобкой, какой открыл.")
    elif "f-string" in low:
        fixed = fix_fstring_line(line)
        if fixed != line:
            title = "в f-строке внутри {...} те же кавычки, что снаружи"
            fix.append("В Python 3.11 (как в вузе) это ошибка. Внутри {...} пиши другие кавычки (одинарные).")
            before, after = line.strip(), fixed.strip()
        elif "empty expression" in low or "valid expression required" in low:
            title = "в f-строке пустые {}"
            fix.append("Внутри {} пусто - Python не знает, что туда подставить. Впиши в скобки то, что должно стоять "
                       "в ответе на этом месте: имя переменной или выражение.")
        elif "single '}'" in low:
            title = "в f-строке одиночная }"
            fix.append("У каждой } должна быть своя {. Если нужна сама скобка в тексте - пиши }}.")
        else:
            title = "ошибка внутри f-строки"
            fix.append("Проверь {...} в этой строке: каждая { закрыта }, внутри - имя переменной или выражение.")
    elif "invalid character" in low or "invalid non-printable" in low:
        title = "в коде символ, которого Python не знает (скопирован из Word, PDF или чата)"
        fixed = "".join(UNICODE_FIX.get(ch, ch) for ch in line)
        if fixed != line:
            fix.append("Замени «ёлочки» и “лапки” на обычные кавычки \", длинное тире на -, невидимые пробелы - на "
                       "обычные.")
            before, after = line.strip(), fixed.strip()
        else:
            fix.append("Перепечатай эту строку руками: в ней невидимый или чужой символ.")
    elif "leading zeros" in low:
        coded = [x for part in re.split(IN_QUOTES, code)[::2] for x in re.findall(r"(?<![\w.])0\d{3,}(?![\w.])", part)]
        if coded:                       # [10115, 04109] - индекс, номер телефона
            title = f"{coded[0]} без кавычек"
            fix.append(f"Число не может начинаться с нуля. {coded[0]} - это код (индекс, номер), то есть текст из цифр: "
                       "возьми его в кавычки.")
            replace_line(outside_quotes(code, lambda s: re.sub(rf"(?<![\w.])\d{{{len(coded[0])}}}(?![\w.])", r'"\g<0>"', s)))
        else:
            title = "число с нулём впереди"
            fix.append("Целые числа пишут без нуля впереди: 7, а не 07 (если нужен текст \"07\" - бери кавычки).")
            replace_line(outside_quotes(code, lambda s: re.sub(r"(?<![\w.])0+(\d)", r"\1", s)))
    elif "invalid decimal literal" in low:
        title = "число и буквы слиплись"
        fix.append("Имя не может начинаться с цифры (1place), а между числом и именем нужен оператор: 2 * x, не 2x.")
    elif "cannot assign to" in low:
        title = "слева от = стоит не имя переменной"
        fix.append("Слева от = пишут имя, куда положить значение: x = f(...). Если хотел сравнить - пиши ==.")
    elif "positional argument follows keyword argument" in low:
        title = "в вызове значение без имени стоит после имя=значение"
        fix.append("Сначала значения без имени, потом с именем: f(a, b, minimum=1), а не f(a, minimum=1, b).")
    elif "non-default argument" in low or "parameter without a default" in low:
        title = "в def параметр без значения по умолчанию стоит после параметра со значением"
        fix.append("Параметры со значением по умолчанию (minimum=1) ставь в конец: def f(prompt, minimum=1).")
    elif "expected 'except' or 'finally'" in low:
        title = "у try нет except"
        fix += ["После блока try нужен except на том же отступе, что try:", "    try:", "        ...",
                "    except ValueError:", "        print(\"...\")"]
    elif kind in ("TabError", "IndentationError") and tabs_to_blame(source, exc):
        rows = [i for i, x in enumerate(lines, 1) if re.match(r" *\t", x)]
        title = "в отступах смешаны Tab и пробелы"
        fix += [f"{plural(len(rows), 'Строка', 'Строки', 'Строки')} {row_ranges(rows)} {'сдвинута' if len(rows) == 1 else 'сдвинуты'} знаком Tab "
                "(так бывает, когда код скопирован из листа), остальные - пробелами. На вид одинаково, а для Python это разные отступы.",
                "Поправь весь файл сразу: в Spyder меню Edit -> Convert tabs to spaces (последний пункт), потом Ctrl+S. На Mac меню Edit - в "
                "самой верхней строке экрана, а вместо Ctrl - Cmd."]
    elif kind == "TabError" or "inconsistent use of tabs" in low:
        title = "в отступах смешаны Tab и пробелы"
        fix.append("Сотри отступ в этой строке и поставь его пробелами (4 на уровень). Или во всём файле сразу: в Spyder меню "
                   "Edit -> Convert tabs to spaces (последний пункт).")
        before, after = line.rstrip(), line.replace("\t", "    ").rstrip()
    elif kind == "IndentationError" or "indent" in low:
        if "expected an indented block" in low:
            m = re.search(r"line (\d+)", msg)
            head = int(m.group(1)) if m else n - 1
            head_text = lines[head - 1] if 0 < head <= len(lines) else ""
            nxt = line.strip()
            # Следующая строка левее заголовка (или это def/class/elif/else того же уровня) - она не тело блока,
            # а блок просто не дописан. Сдвигать её вправо нельзя: def main() внутри if - бессмыслица.
            unfinished = head_text and (not nxt or n <= head or indent_of(line) < indent_of(head_text) or (
                indent_of(line) == indent_of(head_text) and
                re.match(r"(def|class|elif|else|except|finally)\b|@", nxt)))
            if unfinished:
                title = f"после строки {head} с двоеточием пусто - блок не дописан"
                fix.append(f"Под строкой {head} нужна хотя бы одна строка с отступом. Допиши, что должно "
                           "выполняться в этом блоке. Не успеваешь - поставь pass: тогда файл запускается, а "
                           "остальные задачи проверяются:")
                fix += ["    " + head_text.strip(), "    " + "    " + "pass"]
                n, line = head, head_text           # показываем строку с двоеточием, а не следующую
                code, comment = code_and_comment(line)
                cell = cell_of(file, n) or cell
            else:
                title = f"после строки {head} с двоеточием нет строки с отступом"
                fix.append(f"Строки, которые относятся к строке {head}, сдвигают на 4 пробела вправо. Если блок пока "
                           "пустой - напиши в нём pass (или допиши код).")
                if head_text:
                    want = indent_of(head_text) + 4
                    fix += ["    " + head_text.strip(), "    " + "    " + nxt]
                    before, after = line.rstrip(), " " * want + nxt
        elif "unexpected indent" in low:
            title = "строка сдвинута вправо больше, чем нужно"
            prev = next((lines[j] for j in range(n - 2, -1, -1) if lines[j].strip()), "")
            want = indent_of(prev)
            fix.append(f"Выровняй строку {n} по строке над ней ({want} {plural(want, 'пробел', 'пробела', 'пробелов')}).")
            before, after = line.rstrip(), " " * want + line.strip()
        else:
            title = "отступ этой строки не совпадает ни с одним уровнем выше"
            levels = sorted({indent_of(lines[j]) for j in range(n - 1) if lines[j].strip()})
            own = indent_of(line)
            best = min(levels, key=lambda x: (abs(x - own), -x)) if levels else 0
            word = line.strip().split(" ")[0].rstrip(":")
            heads = {"else": ("if", "elif", "for", "while", "try", "except"), "elif": ("if", "elif"),
                     "except": ("try", "except"), "finally": ("try", "except", "else")}
            if word in heads:
                for j in range(n - 2, -1, -1):
                    first = lines[j].strip().split(" ")[0].rstrip(":")
                    if lines[j].strip() and first in heads[word] and indent_of(lines[j]) <= own + 3:
                        best = indent_of(lines[j])
                        break
            fix.append(f"Сейчас отступ {own} {plural(own, 'пробел', 'пробела', 'пробелов')}. Выровняй строку по строке "
                       f"с if/for/def того же уровня - {best} {plural(best, 'пробел', 'пробела', 'пробелов')} "
                       "(отступы кратны 4).")
            before, after = line.rstrip(), " " * best + line.strip()
    else:
        stripped = code.strip()
        if stripped.startswith("else if"):
            title = "else if пишется одним словом: elif"
            fix.append("Замени else if на elif.")
            replace_line(code.replace("else if", "elif", 1))
        elif re.match(r"print\s+[^(\s]", stripped):
            title = "print без скобок"
            fix.append("В Python 3 print пишут со скобками.")
            before, after = stripped, "print(" + stripped[5:].strip() + ")"
        elif re.match(r"def\s+[A-ZА-Я]\w*\s*:", stripped) and any(re.match(r"\s+def\s", x) for x in lines[n:n + 4]):
            title = "класс начинается со слова class, а не def"
            fix.append("def пишут у функций и методов, а это описание класса - методы стоят внутри него.")
            before, after = stripped, re.sub(r"^def\b", "class", stripped)
        elif re.match(r"def\s+\w+\s*:", stripped):
            title = "у def нет скобок"
            fix.append("После имени функции нужны скобки с параметрами (или пустые).")
            before, after = stripped, re.sub(r"def\s+(\w+)\s*:", r"def \1():", stripped)
        elif exc.offset and exc.lineno == n and 1 < exc.offset <= len(code) and \
                re.search(r"[\w\"')\]}]\s*$", code[:exc.offset - 1]) and re.match(r"[\w\"'(\[{]", code[exc.offset - 1:]):
            title = "похоже, пропущена запятая (или знак между двумя значениями)"
            fix.append("Два значения стоят рядом без запятой. Поставь запятую там, куда показывает ^.")
            fixed = code[:exc.offset - 1].rstrip() + ", " + code[exc.offset - 1:]
            replace_line(fixed)
        elif "forgot a comma" in low:
            title = "похоже, пропущена запятая"
            fix.append("Между элементами списка, словаря и значениями в вызове нужна запятая. Смотри, куда показывает ^.")
        elif stripped.startswith(("elif", "else")):
            title = f"{stripped.split()[0].rstrip(':')} без if перед ним"
            fix.append("elif и else стоят сразу после блока своего if и на том же отступе, что if. Проверь отступ "
                       "этой строки и строку над ней.")
        else:
            title = "Python не понял эту строку (invalid syntax)"
            fix.append("Смотри на место, куда показывает ^, и на строку выше: чаще всего там не закрыта скобка "
                       "или кавычка, не хватает двоеточия, запятой или оператора.")
    f = add(1, "✗", file, n, title, fix, stop, kind="syntax", key=f"syntax:{file}:{cell or ''}",
            before=before, after=after)
    if exc.offset and exc.lineno == n:
        start = exc.offset - 1
        end = (exc.end_offset - 1) if getattr(exc, "end_offset", None) and exc.end_lineno == n \
            and exc.end_offset > exc.offset else start + 1
        if 0 <= start <= len(line):
            f["span"] = (start, min(max(end, start + 1), max(len(line), start + 1)))


# ============================================================== проверки: модули и import
LIBRARIES = {"requests", "numpy", "pandas", "matplotlib", "scipy"}


def check_imports(ctx):
    folder = ctx["folder"]
    py_files = [f[:-3] for f in os.listdir(folder) if f.endswith(".py") and f not in SELF_NAMES]
    prog = ctx["prog"]
    for line, name, node in ctx["missing"]:
        lib = name.split(".")[0]
        if lib in LIBRARIES:
            add(1, "✗", prog.file, line, f"библиотека {lib} не установлена на этом компьютере",
                [f"{lib} - не твой файл, а библиотека: её ставят один раз. В Anaconda (Spyder) она уже есть. Иначе "
                 f"набери в консоли Spyder: pip install {lib} (нужен интернет), потом перезапусти консоль и снова F5 "
                 "здесь."], "Без неё программа сразу падает (ModuleNotFoundError).", kind="module", key=f"module:{lib}",
                node=node)
            continue
        near = close_name(name, py_files, 0.6)
        twin = theme_twin(name, sorted(py_files))
        fix, before, after = [], None, None
        if twin:
            a, b = twin.split("_"), name.split("_")
            k = [i for i in range(len(a)) if a[i] != b[i]][0]
            old, new = a[k], b[k]
            fix += [f"Рядом лежит {twin}.py - это твой модуль со старым именем (замену Ctrl+R ты сделал только в "
                    f"программе). Открой {twin}.py, сохрани его как {name}.py (File -> Save as...) и сделай в нём ту же "
                    f"замену: Ctrl+R {old.rstrip('s')} -> {new.rstrip('s')}, «заменить все». Сохрани и снова F5 здесь."]
        elif near:
            fix.append(f"Рядом лежит {near}.py - похоже, это он. Сделай имена одинаковыми: переименуй файл в {name}.py "
                       f"или поправь import.")
            before = source_line(prog.file, line).strip()
            after = before.replace(name, near)
        else:
            fix.append(f"Положи файл {name}.py в ту же папку, что и этот файл. Имя файла = имя после import, плюс .py. "
                       "В Spyder запускай F5 (Run file), а не «Run cell».")
        add(1, "✗", prog.file, line, f"модуль {name} не найден", fix,
            "Python ищет свой модуль в той же папке. Без него ничего не запустится (ModuleNotFoundError).",
            kind="module", key=f"module:{name}", node=node, before=before, after=after)
    for name, unit in ctx["mods"].items():
        if unit.compiled and f"модуль {unit.file} лежит рядом и читается" not in PASSED:
            PASSED.append(f"модуль {unit.file} лежит рядом и читается")


# ============================================================== проверки: устройство программы для КР
MUTATORS = {"append", "extend", "insert", "remove", "pop", "clear", "update", "setdefault", "add", "discard",
            "sort", "reverse"}


def is_literal(node):
    """Число, текст, True/None или список/кортеж/словарь/множество из них."""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return all(is_literal(e) for e in node.elts)
    if isinstance(node, ast.Dict):
        return all(k is not None and is_literal(k) and is_literal(v) for k, v in zip(node.keys, node.values))
    if isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant):
        return True
    return False


def is_constant(node, tree):
    """КОНСТАНТА вверху файла (так пишет и лектор): имя ЗАГЛАВНЫМИ, значение - готовые данные, нигде не меняется."""
    if not (isinstance(node, ast.Assign) and is_literal(node.value)):
        return False
    names = [t.id for t in node.targets if isinstance(t, ast.Name)]
    if len(names) != len(node.targets) or not all(n.isupper() for n in names):
        return False
    for sub in ast.walk(tree):
        if isinstance(sub, ast.Subscript) and isinstance(sub.ctx, (ast.Store, ast.Del)) \
                and isinstance(sub.value, ast.Name) and sub.value.id in names:
            return False
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and sub.func.attr in MUTATORS \
                and isinstance(sub.func.value, ast.Name) and sub.func.value.id in names:
            return False
        if isinstance(sub, ast.Global) and set(sub.names) & set(names):
            return False
    return True


def check_structure(ctx):
    """Программа для КР: данные в main, вне функций только import, def и вызов main()."""
    prog = ctx["prog"]
    main_called = False
    top_calls = []
    tests_called = []
    for node in prog.tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if is_constant(node, prog.tree):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and \
                call_name(node.value) in prog.funcs and call_name(node.value) != "main":
            if call_name(node.value).startswith(("test", "run_all")):
                tests_called.append(node)
            else:
                top_calls.append(node)
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and call_name(node.value) == "main":
            main_called = True
            continue
        if isinstance(node, ast.If) and "__name__" in ast.dump(node.test):
            main_called = main_called or "main" in ast.dump(node)
            continue
        text = source_line(prog.file, node.lineno).strip()
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names = ", ".join(t.id for t in targets if isinstance(t, ast.Name)) or "?"
            add(4, "✗", prog.file, node.lineno, f"глобальная переменная {names}: строка стоит вне функций",
                [f"Вне функций можно только import, def и последний вызов main(). Перенеси строку внутрь main "
                 f"и передавай {names} в функции параметром:", "    def main():", "        " + text],
                "Лектор снимает баллы за глобальные переменные.", kind="global-var", key=f"global:{names}", node=node)
        else:
            add(4, "✗", prog.file, node.lineno, "код вне функций",
                ["Перенеси эту строку в функцию (обычно в main). Вне функций остаются только import, def и main()."],
                kind="outside", node=node)
    if "main" in prog.funcs and not main_called:
        add(1, "✗", prog.file, prog.funcs["main"].lineno, "main() нигде не вызывается: при F5 ничего не происходит",
            ["Добавь в самый конец файла строку без отступа:", "    main()"], kind="nomain")
    if top_calls:
        add(7, "!", prog.file, top_calls[0].lineno, "функции вызываются в конце файла, вне main",
            ["Так пишет и лектор - программа работает. По правилам PL надёжнее собрать эти вызовы в main и вызвать "
             "её последней строкой:", "    def main():"] +
            [f"        {source_line(prog.file, n.lineno).strip()}" for n in top_calls] + ["", "    main()"],
            kind="topcalls")
    elif "main" not in prog.funcs:
        add(7, "!", prog.file, 0, "нет функции main",
            ["Лектор ждёт main(): она загружает данные, ведёт меню и в конце файла вызывается строкой main()."],
            kind="nomainfn")
    for node in ast.walk(prog.tree):
        if isinstance(node, ast.Global):
            names = ", ".join(node.names)
            add(4, "✗", prog.file, node.lineno, f"global {names}",
                [f"Убери global. Данные создаёт main и передаёт в функцию параметром: def f({names}, ...) и вызов "
                 f"f({names}, ...). Функция меняет словарь прямо в нём - global для этого не нужен."],
                kind="global", node=node)
        if isinstance(node, ast.Call) and call_name(node) == "main":
            fn = function_of(node, prog.parent)
            if fn is not None:
                add(2, "✗", prog.file, node.lineno, f"main() вызывается внутри функции {fn}",
                    ["Убери этот вызов. Когда функция пункта меню заканчивается, программа сама возвращается в меню "
                     "(цикл while True в main). Вызов main() запускает всё заново: данные загружаются ещё раз, а "
                     "после многих повторов программа падает (RecursionError)."], kind="recursion", node=node)


def guess_type(name):
    low = name.lower()
    if low in ("filename", "file_name", "path", "prompt", "question", "text", "title", "name", "word", "color",
               "topic", "stop", "subject", "program", "kind", "message", "choice", "guide", "room", "flat", "answer",
               "line", "first", "last", "day", "author", "movie", "letter", "char", "s", "gender", "code", "label"):
        return "str"
    if low in ("number", "count", "people", "places", "seats", "n", "i", "index", "year", "minimum", "maximum",
               "start", "tries", "persons", "booked", "free", "nr", "num", "month", "day_number", "copies", "given",
               "k", "size", "amount", "x", "y", "z", "a", "b", "c", "numerator", "denominator", "percent", "age"):
        return "int"
    if low in ("price", "grade", "rent", "saldo", "value", "betrag", "note", "points", "length", "width", "height",
               "radius", "sum", "total", "average", "km", "hours", "per_hour", "bonus", "discount"):
        return "float"
    if low in ("colors", "guess", "secret", "stops", "topics", "subjects", "entries", "items", "names", "lines",
               "numbers", "prices", "scores", "grades_list", "values", "words", "points_list", "sides", "days"):
        return "list"
    if low.endswith(("s", "_data")) or low in ("data", "event", "tour", "student", "tenant", "record", "course",
                                               "book", "show", "entry", "grades"):
        return "dict"
    return "?"


def guess_return(fn):
    kinds = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Return) and node.value is not None:
            v = node.value
            if isinstance(v, ast.Constant):
                if isinstance(v.value, bool):
                    kinds.append("bool")
                elif v.value is None:
                    continue
                else:
                    kinds.append(type(v.value).__name__)
            elif isinstance(v, (ast.Dict, ast.DictComp)):
                kinds.append("dict")
            elif isinstance(v, (ast.List, ast.ListComp)):
                kinds.append("list")
            elif isinstance(v, ast.Tuple):
                kinds.append("tuple")
            elif isinstance(v, ast.JoinedStr):
                kinds.append("str")
            elif isinstance(v, (ast.Compare, ast.BoolOp)):
                kinds.append("bool")
            elif isinstance(v, ast.Name):
                kinds.append(guess_type(v.id))
            else:
                kinds.append("?")
    if not any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(fn)):
        return "None"
    for k in kinds:
        if k != "?":
            return k
    return "?"


def check_signatures(unit):
    """Программа для КР без docstring-спецификаций: над функцией - строка сигнатуры, функция не длиннее экрана."""
    lines = SOURCES[unit.file]
    for name, fn in unit.funcs.items():
        above = []
        k = fn.lineno - 2
        while k >= 0 and lines[k].strip() == "":
            k -= 1
        while k >= 0 and lines[k].strip().startswith("#"):
            above.append(lines[k])
            k -= 1
        doc = ast.get_docstring(fn) or ""
        if not any("->" in a for a in above) and "->" not in doc and fn.returns is None:
            sig = " ".join(guess_type(p) for p in params_of(fn))
            ret = guess_return(fn)
            line = f"# {name}: {sig} -> {ret}".replace(":  ->", ": ->")
            add(7, "!", unit.file, fn.lineno, f"над функцией {name} нет сигнатуры",
                ["Напиши над def две строки: сигнатуру (типы параметров -> тип результата) и что функция делает. "
                 "Типы я угадал по именам - проверь (? - не понял):", "    " + line,
                 "    # (одной строкой: что делает функция)", "    " + source_line(unit.file, fn.lineno).strip()],
                kind="signature", key=f"signature:{name}")
        length = fn.end_lineno - fn.lineno + 1
        if length > 30:
            loops = [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.While)) and n is not fn]
            biggest = max(loops, key=lambda n: n.end_lineno - n.lineno, default=None)
            fix = [f"Лектор просит функции не длиннее экрана (около 30 строк), а тут {length}."]
            if biggest is not None and biggest.end_lineno - biggest.lineno >= 5:
                fix.append(f"Вынеси цикл в строках {biggest.lineno}-{biggest.end_lineno} в свою функцию (со "
                           "спецификацией) и вызови её здесь.")
            else:
                fix.append("Вынеси часть строк в отдельную функцию и вызови её здесь.")
            add(7, "!", unit.file, fn.lineno, f"функция {name} длиннее 30 строк ({length})", fix, kind="long",
                key=f"long:{name}")


def check_unused(ctx):
    prog = ctx["prog"]
    called = set()
    for unit in [prog] + list(ctx["mods"].values()):
        if unit.tree is None:
            continue
        for node in ast.walk(unit.tree):
            if isinstance(node, ast.Call):
                called.add(call_name(node).split(".")[-1])
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                called.add(node.id)
            elif isinstance(node, ast.Attribute):
                called.add(node.attr)
    for name, fn in prog.funcs.items():
        if name == "main" or name in called or name.startswith("test") or name.startswith("check"):
            continue
        if name.startswith("save"):
            add(2, "✗", prog.file, fn.lineno, f"функция {name} нигде не вызывается - данные не сохраняются",
                [f"Вызывай {name}(...) в каждом пункте меню, который меняет данные, сразу после изменения."],
                kind="unused", key=f"unused:{name}")
        elif name.startswith("load"):
            add(2, "✗", prog.file, fn.lineno, f"функция {name} нигде не вызывается - данные не загружаются",
                [f"В начале main загрузи данные: data = {name}(filename) и передавай data в пункты меню."],
                kind="unused", key=f"unused:{name}")
        else:
            add(7, "!", prog.file, fn.lineno, f"функция {name} нигде не вызывается",
                [f"Если она нужна - вызови её там, где нужна (например, в elif меню или в тесте). Если нет - удали всю "
                 "функцию вместе с комментарием над ней."], kind="unused", key=f"unused:{name}")


# ============================================================== проверки: имена
def global_names(unit, ctx):
    names = set(dir(builtins)) | {"__file__", "__name__"} | unit.top
    if unit is ctx["prog"]:
        for mod in ctx["star"]:
            if ctx["mods"][mod].tree is not None:
                names |= {n for n in ctx["mods"][mod].top if not n.startswith("_")}
        names |= ctx["std_star"]
    else:
        for node in unit.tree.body:
            if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names) and node.module:
                try:
                    names |= {n for n in dir(importlib.import_module(node.module)) if not n.startswith("_")}
                except Exception:
                    pass
    return names


OTHER_CELLS = {}                # ячейка -> {имя: заголовок ячейки, где оно задано}


def check_names(unit, ctx):
    """Имена, которых нет: в функции (в том числе переменная из другой функции или ячейки), вызов ненаписанной
    функции, модуль.функция, которой нет в своём модуле."""
    globs = global_names(unit, ctx)
    funcs_here = functions_in(unit.tree)
    local = {fn: assigned_names(fn) | set(params_of(fn)) for fn in funcs_here}
    declared_global = {fn: {g for n in ast.walk(fn) if isinstance(n, ast.Global) for g in n.names} for fn in funcs_here}
    called = {id(c.func) for c in ast.walk(unit.tree) if isinstance(c, ast.Call)}
    own_names = set(unit.funcs) | set(own_functions(ctx)) if unit is ctx["prog"] else set(unit.funcs)
    class_attrs = {}
    for cls in [n for n in ast.walk(unit.tree) if isinstance(n, ast.ClassDef)]:
        attrs = set()
        for sub in ast.walk(cls):
            if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id == "self" \
                    and isinstance(sub.ctx, ast.Store):
                attrs.add(sub.attr)
        class_attrs[cls] = attrs
    elsewhere = OTHER_CELLS.get(id(unit), {})
    seen = set()
    ordered = sorted(ast.walk(unit.tree), key=lambda n: (getattr(n, "lineno", 0), getattr(n, "col_offset", 0)))
    for node in ordered:
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and unit is ctx["prog"]:
            mod = ctx["alias"].get(node.value.id)
            if mod and ctx["mods"][mod].tree is not None and node.attr not in ctx["mods"][mod].top:
                module_attr_finding(unit, node, mod, ctx)
            continue
        if not (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)):
            continue
        fn = inside(node, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef))
        known = set(globs)
        f = fn
        while f is not None:
            known |= local.get(f, set()) | declared_global.get(f, set())
            f = inside(f, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef))
        if node.id in known or (unit.file, node.lineno, node.id) in CLASS_SPOTS:
            continue
        key = (fn.name if fn else "", node.id)
        if key in seen:
            continue
        seen.add(key)
        cls = inside(node, unit.parent, (ast.ClassDef,))
        if cls is not None and node.id in class_attrs.get(cls, set()):
            add(2, "✗", unit.file, node.lineno, f"в методе {fn.name if fn else ''} написано {node.id}, а это атрибут "
                f"объекта: self.{node.id}", ["Атрибуты объекта читают через self."], "Иначе NameError.",
                kind="self", key=f"self:{node.id}", node=node, before=source_line(unit.file, node.lineno).strip(),
                after=re.sub(r"(?<![\w.])" + re.escape(node.id) + r"\b", "self." + node.id,
                             source_line(unit.file, node.lineno).strip(), count=1))
            continue
        if node.id in elsewhere:
            where_cell = elsewhere[node.id]
            imported = any(re.match(rf"\s*import\s+(?:[\w.]+\s*,\s*)*{re.escape(node.id)}\b", line)
                           for line in SOURCES.get(unit.file, []))
            if imported:
                add(2, "✗", unit.file, node.lineno, f"в этой ячейке нет import {node.id} (он есть только в ячейке "
                    f"{quoted(where_cell)})", [f"Допиши первой строкой этой ячейки: import {node.id}"],
                    "Каждая ячейка запускается отдельно (Ctrl+Enter): без своего import будет NameError.",
                    kind="cellname", key=f"cellname:{node.id}", node=node)
                continue
            add(2, "✗", unit.file, node.lineno, f"{node.id} задан в другой ячейке ({quoted(where_cell)}), а эта ячейка "
                "должна работать сама по себе",
                [f"Каждая ячейка запускается отдельно (Ctrl+Enter). Скопируй сюда то, что задаёт {node.id} (def или "
                 "строку с =), или задай значение заново в этой ячейке."],
                "Если запустить только эту ячейку, будет NameError.", kind="cellname", key=f"cellname:{node.id}",
                node=node)
            continue
        if id(node) in called:
            missing_function_finding(unit, node, ctx, own_names)
            continue
        if node.id in STDLIB_NAMES:
            add(2, "✗", unit.file, node.lineno, f"нет import {node.id}",
                [f"Добавь в самый верх (файла или ячейки) строку:", f"    import {node.id}"],
                f"Без неё будет NameError: name '{node.id}' is not defined.", kind="import",
                key=f"import:{unit.file}:{node.id}", node=node)
            continue
        others = [g.name for g in funcs_here if g is not fn and node.id in local[g]]
        where_fn = f" в функции {fn.name}" if fn else ""
        line_text = source_line(unit.file, node.lineno)
        if fn is not None:
            params = params_of(fn)
            loose, rows = unpack_rows(unit.file, fn, node.id, known)
            if rows:                            # лаба 12: формула a2*b3 - a3*b2 прямо из спецификации
                seen |= {(fn.name, x) for x in loose}
                pad = " " * fn.body[0].col_offset
                add(2, "✗", unit.file, node.lineno, f"{', '.join(loose[:3]) + ' ...' if len(loose) > 3 else word_list(loose)} в {fn.name} нет: "
                    f"{word_list(params)} ещё не разобраны на числа",
                    [f"В формуле {node.id} - одно число, а в функцию пришли {word_list(params)} целиком. Разложи их на числа в "
                     f"начале функции (под docstring и проверками):"] + [f"    {pad}{x}" for x in rows],
                    "Программа упадёт с NameError, когда дойдёт сюда.", kind="name", key=f"name:{key}", node=node)
                continue
            fix, before, after = name_fix(unit, ctx, fn, node, others)
            add(2, "✗", unit.file, node.lineno, f"переменной {node.id} нет{where_fn}", fix,
                "Функция видит только свои параметры и то, что создала сама. Программа упадёт с NameError, когда "
                "дойдёт сюда.", kind="name", key=f"name:{key}", node=node, before=before, after=after)
            continue
        near = close_name(node.id, unit.top | set(own_names))
        fix = [f"Опечатка? Есть похожее имя {near} - пиши так же."] if near else \
            [f"Перед этой строкой задай {node.id} (например, {node.id} = ...)."]
        add(2, "✗", unit.file, node.lineno, f"имя {node.id} нигде не задано", fix,
            "Программа упадёт с NameError, когда дойдёт сюда.", kind="name", key=f"name:{key}", node=node,
            before=line_text.strip() if near else None,
            after=replace_name(line_text, node.id, near).strip() if near else None)


def unpack_rows(file, fn, name, known):
    """a2 при параметре a - второе число из a; x1, y1, x2, y2 при параметрах p и q - числа первой и второй точки:
    (все такие имена, строки распаковки) или ([], [])."""
    params, doc = params_of(fn), ast.get_docstring(fn) or ""
    loose = sorted({n.id for n in own_statements(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and
                    n.id not in known and re.fullmatch(r"[a-z][1-9]", n.id)})
    kinds = {sig_kind(t) for t in declared_types(file, fn)[0] if t}
    if name not in loose or kinds and not kinds & {"tuple", "list"}:
        return [], []                           # параметры - числа: a2 тогда не «второе число из a»
    letters = {x[0] for x in loose}
    if letters <= set(params):                  # a1, a2, a3 -> (a1, a2, a3) = a
        size = max(int(x[1]) for x in loose)
        size = max([size] + [int(d) for x in letters for d in re.findall(rf"\b{x}([1-9])\b", doc)])
        return (loose, [f"({', '.join(f'{x}{k}' for k in range(1, size + 1))}) = {x}" for x in sorted(letters, key=params.index)]) \
            if size > 1 else ([], [])
    digits = sorted({x[1] for x in loose})
    if len(letters) > 1 and not letters & set(params) and digits == [str(k) for k in range(1, len(digits) + 1)] and \
            len(digits) <= len(params) and len(loose) == len(letters) * len(digits):
        return loose, [f"({', '.join(x + d for x in sorted(letters))}) = {p}" for d, p in zip(digits, params)]
    return [], []


COUNT_NAMES = {"count", "counter", "cnt", "changed", "quantity", "anzahl", "zaehler"}


def name_fix(unit, ctx, fn, node, others):
    """Как исправить имя, которого нет в функции: (шаги, было, стало). Лучше без «Стало», чем с неверным."""
    params = params_of(fn)
    name = node.id
    line_text = source_line(unit.file, node.lineno)
    came = f"В функцию {fn.name} пришли: {', '.join(params) or 'ничего'}."
    parent = unit.parent.get(node)
    # 1) X[name] = ... - номер новой записи
    if isinstance(parent, ast.Subscript) and parent.slice is node and isinstance(parent.value, ast.Name):
        store = inside(node, unit.parent, (ast.Assign,))
        if store is not None and any(t is parent or parent in list(ast.walk(t)) for t in store.targets):
            data = parent.value.id
            pad = " " * stmt_of(unit, node).col_offset
            has_next = "next_number" in set(own_functions(ctx)) or \
                any(m.tree is not None and "next_number" in m.funcs for m in ctx["mods"].values())
            prefix = next((a + "." for a, mod in ctx["alias"].items() if ctx["mods"][mod].tree is not None and
                           "next_number" in ctx["mods"][mod].funcs), "") if "next_number" not in own_functions(ctx) else ""
            if has_next:
                return ([f"{name} нигде не создан. Это номер новой записи - перед этой строкой напиши:",
                         f"    {pad}{name} = {prefix}next_number({data})"], None, None)
            return ([f"{name} нигде не создан. Это номер новой записи - посчитай его перед этой строкой:",
                     f"    {pad}if len({data}) == 0:", f"    {pad}    {name} = 1", f"    {pad}else:",
                     f"    {pad}    {name} = max({data}) + 1"], None, None)
    # 2) параметр в def назван не так, как его зовут внутри: def enroll(programs, ...), а внутри genders
    in_check = isinstance(parent, ast.Compare) and node in parent.comparators and \
        any(isinstance(op, (ast.In, ast.NotIn)) for op in parent.ops)
    used = names_loaded(parent) if in_check else set()
    containers = [p for p in params if p not in used and (guess_type(p) in ("dict", "list") or p.endswith("s"))]
    source = value_origin(unit, fn, parent.left, containers) if in_check else None
    unused = [p for p in params if p not in names_loaded(fn) and p not in ("self", "cls")]
    if len(unused) == 1 and container_use(unit, fn, name) and source in (None, unused[0]):
        rivals = [u for u in undefined_in(unit, fn) if u != name and container_use(unit, fn, u)]
        arg = next((a for a in fn.args.args if a.arg == unused[0]), None)
        if not rivals and arg is not None:
            def_line = source_line(unit.file, arg.lineno)
            col = char_col(def_line, arg.col_offset)
            new_line = def_line[:col] + name + def_line[col + len(unused[0]):]
            return ([f"В строке {arg.lineno} параметр назван {unused[0]}, а внутри функции ты пишешь {name} "
                     f"({unused[0]} внутри не используется ни разу - похоже, это одно и то же). Поменяй одно слово "
                     f"в строке {arg.lineno}:"], def_line.strip(), new_line.strip())
    # 3) x in name - то, среди чего проверяют, пришло другим параметром
    if in_check:
        if source:
            return ([f"Значения, среди которых проверяешь, пришли в функцию параметром {source} - проверяй по нему:"],
                    line_text.strip(), replace_name(line_text, name, source).strip())
        if containers:
            return ([f"Проверяешь, есть ли значение среди допустимых. Наборы пришли в функцию параметрами: "
                     f"{' или '.join(containers)} - возьми тот, где лежат допустимые значения."], None, None)
    # 4) item, а пришёл список items: один элемент из набора - нужен цикл (СР2-2: if item in prices без for).
    #    Если строка уже внутри цикла по items - второй for не нужен (СР2-3: for number in rooms + room["places"])
    plural = next((p for p in (name + "s", name + "es") if p in params), None)
    if plural and not any(isinstance(n, (ast.For, ast.comprehension)) and isinstance(n.target, ast.Name) and
                          n.target.id == name for n in ast.walk(fn)):
        loop = enclosing_loop(unit, node, plural)
        if loop is not None:
            return loop_element_fix(unit, fn, loop, plural, name, node)
        stmt = stmt_of(unit, node)
        pad = " " * stmt.col_offset
        head = source_line(unit.file, stmt.lineno).strip()
        return ([came + f" {name} - это один элемент из {plural}. Элементы перебирают циклом: поставь над этой "
                        f"строкой for и сдвинь её (и всё, что под ней) на 4 пробела вправо:",
                 f"    {pad}for {name} in {plural}:", f"    {pad}    {head}"], None, None)
    near = close_name(name, assigned_names(fn) | set(params), 0.6)
    # 5) numner["days"] в цикле for number in courses: number - номер (ключ), запись - courses[number] (СР2-2)
    if near and isinstance(parent, ast.Subscript) and parent.value is node and isinstance(parent.slice, ast.Constant) \
            and isinstance(parent.slice.value, str):
        loop = key_loop_node(unit, fn, near)
        if loop is not None:
            records = loop_source(loop.iter)
            rec = record_var(loop, records, near)
            record = rec or f"{records}[{near}]"
            why = (f"запись этого номера уже лежит в {rec} - поле бери у неё:" if rec else
                   f"запись этого номера - {record}, и поле берут у неё:")
            return ([came + f" Похоже, нужно {near}. Но {near} - это номер (ключ словаря {records}), а не сама запись: "
                            + why], line_text.strip(), replace_name(line_text, name, record).strip())
    if near and near not in names_loaded(stmt_of(unit, node)):
        return [came + f" Похоже, нужно {near}."], line_text.strip(), replace_name(line_text, name, near).strip()
    inner = passed_as(unit, fn, name)
    if inner:                                   # СР2-6: discount(summe), а в def discount(total) - внутри это total
        rows = sorted({n.lineno for n in ast.walk(fn) if isinstance(n, ast.Name) and n.id == name})
        given, call = inner
        return ([f"{name} - это имя там, где {fn.name} вызывают (строка {call.lineno}: {segment(unit, call)}). Внутри "
                 f"{fn.name} то же значение называется {given} - так написано в def. Замени {name} на {given}" +
                 (f" (строки {', '.join(map(str, rows))}):" if len(rows) > 1 else ":")],
                line_text.strip(), re.sub(r"(?<![\w.'\"])" + re.escape(name) + r"\b", given, line_text).strip())
    caller = caller_names(unit, fn, name)
    if caller:
        return ([came + f" {name} есть там, откуда её вызывают ({caller}). Передай его параметром: допиши {name} в "
                        f"def {fn.name}(...) и в вызов."], None, None)
    # 6) name - это то, что ВОЗВРАЩАЕТ другая функция (СР2-5: tip(total) в bill, а total живёт в order_sum):
    #    ответ функции кладут в переменную. Тест РНО2 «___ = total_price(...)», PL3 enroll - та же ошибка.
    maker = None
    for fname, (g, _file) in own_functions(ctx).items():
        if g is fn or not any(isinstance(r, ast.Return) and isinstance(r.value, ast.Name) and r.value.id == name
                              for r in own_statements(g)):
            continue
        maker = g
        break
    if maker is not None:
        stmt = stmt_of(unit, node)
        pad = " " * stmt.col_offset
        calls = sorted((c for c in ast.walk(fn) if isinstance(c, ast.Call) and call_name(c) == maker.name),
                       key=lambda c: (c.lineno, c.col_offset))
        head = f"{name} - это ответ функции {maker.name}: она его возвращает, но в {fn.name} переменной {name} нет. " \
               f"Ответ функции кладут в переменную и дальше берут оттуда"
        if calls and calls[0].lineno == stmt.lineno:            # order_sum(prices) стоит в той же строке
            call_text = segment(unit, calls[0]) or unparse(calls[0])
            rest = line_text.strip().replace(call_text, name, 1)
            return ([head + " - вместо этой строки две:", f"    {pad}{name} = {call_text}", f"    {pad}{rest}"],
                    None, None)
        if calls:                                               # вызов есть выше, но ответ не сохранён
            call_text = segment(unit, calls[0]) or unparse(calls[0])
            return ([head + f". В строке {calls[0].lineno} ответ {maker.name} теряется - сохрани его там:",
                     f"    {name} = {call_text}"], None, None)
        mp = params_of(maker)
        args = ", ".join(mp) if mp and all(a in params for a in mp) else "..."
        return ([head + " - перед этой строкой вызови её:", f"    {pad}{name} = {maker.name}({args})"], None, None)
    if others:
        return ([f"У каждой функции свои переменные: {name} есть только в функции {others[0]}. Посчитай {name} здесь "
                 f"заново или передай параметром. " + came], None, None)
    if name in COUNT_NAMES and any(isinstance(n, (ast.For, ast.While)) for n in own_statements(fn)):
        return [f"{name} - счётчик, а его ещё нет. До цикла напиши {name} = 0, а внутри цикла прибавляй: {name} += 1 (под if, "
                "который отбирает нужное)."], None, None
    return [came + f" Возьми нужное значение оттуда, задай {name} перед этой строкой или передай параметром."], None, None


def loop_source(it):
    """Чем перебирают в for: courses, sorted(courses), list(courses), courses.keys() -> имя courses (или None)."""
    if isinstance(it, ast.Call) and call_name(it) in ("sorted", "list") and it.args:
        it = it.args[0]
    if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == "keys" and not it.args:
        it = it.func.value
    return it.id if isinstance(it, ast.Name) else None


def record_dict(unit, scope, name, var=None):
    """name - словарь «номер -> запись»: в файле есть такой словарь с ключами-числами (сам или передан в функцию
    под этим именем), его записи заполняют name[...] = {...}, или в коде уже пишут name[var] / name["var"]."""
    keyed = int_keyed(unit)
    if name in keyed:
        return True
    for n in ast.walk(unit.tree):           # список записей: for course in courses даёт сами записи - это верно
        if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.ListComp)) and \
                any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            return False
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("append", "insert") and \
                isinstance(n.func.value, ast.Name) and n.func.value.id == name:
            return False
    fn = scope if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
    if fn is not None and name in params_of(fn):
        index = params_of(fn).index(name)
        for c in ast.walk(unit.tree):
            if isinstance(c, ast.Call) and call_name(c) == fn.name and index < len(c.args) and \
                    isinstance(c.args[index], ast.Name) and c.args[index].id in keyed:
                return True
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) and any(
                isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == name and
                not (isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str)) for t in n.targets):
            return True
        if var and isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == name and (
                (isinstance(n.slice, ast.Name) and n.slice.id == var) or
                (isinstance(n.slice, ast.Constant) and n.slice.value == var)):
            return True
    return False


def record_var(loop, source, var):
    """В цикле for var in source уже есть room = source[var] - имя записи (room): поля советуем брать у неё."""
    for n in ast.walk(loop):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and \
                isinstance(n.value, ast.Subscript) and isinstance(n.value.value, ast.Name) and \
                n.value.value.id == source and isinstance(n.value.slice, ast.Name) and n.value.slice.id == var:
            return n.targets[0].id
    return None


def key_loop_node(unit, scope, var):
    """Цикл for var in D (D - словарь «номер -> запись») внутри scope, иначе None."""
    for n in ast.walk(scope):
        if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == var:
            source = loop_source(n.iter)
            if source and record_dict(unit, scope, source, var):
                return n
    return None


def key_loop_dict(unit, scope, var):
    """for var in D: ... и D - словарь «номер -> запись»: вернуть имя D (var тогда - номер, а не запись)."""
    for n in ast.walk(scope):
        if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == var:
            source = loop_source(n.iter)
            if source and record_dict(unit, scope, source, var):
                return source
    return None


def container_use(unit, fn, name):
    """name - набор данных: x in name, for x in name, name[...], name.метод(...), len(name)."""
    for n in ast.walk(fn):
        if not (isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load)):
            continue
        p = unit.parent.get(n)
        if isinstance(p, ast.Compare) and n in p.comparators and any(isinstance(op, (ast.In, ast.NotIn)) for op in p.ops):
            return True
        if isinstance(p, (ast.For, ast.comprehension)) and p.iter is n:
            return True
        if isinstance(p, (ast.Subscript, ast.Attribute)) and p.value is n:
            return True
        if isinstance(p, ast.Call) and n in p.args and call_name(p) in ("len", "sorted", "sum", "max", "min", "list",
                                                                         "set", "dict"):
            return True
    return False


def undefined_in(unit, fn):
    """Имена, которые функция читает, но которых нет ни в ней, ни в файле, ни во встроенных."""
    known = set(params_of(fn)) | assigned_names(fn) | unit.top | set(dir(builtins)) | \
        {a.asname or a.name.split(".")[0] for n in ast.walk(unit.tree) if isinstance(n, (ast.Import, ast.ImportFrom))
         for a in n.names}
    return {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} - known


def value_origin(unit, fn, value_node, containers):
    """Откуда в вызывающей функции взялось значение параметра: find_name(programs, ...) или x in programs ->
    programs, если этот набор передан в fn под таким же параметром."""
    if not isinstance(value_node, ast.Name) or value_node.id not in params_of(fn):
        return None
    index = params_of(fn).index(value_node.id)
    for other in functions_in(unit.tree):
        for call in [c for c in ast.walk(other) if isinstance(c, ast.Call) and call_name(c) == fn.name]:
            if index < len(call.args) and isinstance(call.args[index], ast.Constant):
                const = call.args[index].value
                for k, a in enumerate(call.args):
                    if not (isinstance(a, ast.Name) and k < len(params_of(fn)) and params_of(fn)[k] in containers):
                        continue
                    for n in ast.walk(other):
                        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == a.id for t in n.targets):
                            try:
                                v = ast.literal_eval(n.value)
                            except Exception:
                                continue
                            if isinstance(v, (set, list, tuple, dict)) and const in v:
                                return params_of(fn)[k]
                continue
            if index >= len(call.args) or not isinstance(call.args[index], ast.Name):
                continue
            arg = call.args[index].id
            for n in ast.walk(other):
                hits = []
                if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == arg for t in n.targets) and \
                        isinstance(n.value, ast.Call):
                    hits = [a.id for a in n.value.args if isinstance(a, ast.Name)]
                if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == arg:
                    hits = [c.id for c in n.comparators if isinstance(c, ast.Name)]
                for h in hits:
                    for k, a in enumerate(call.args):
                        if isinstance(a, ast.Name) and a.id == h and k < len(params_of(fn)) and \
                                params_of(fn)[k] in containers:
                            return params_of(fn)[k]
    return None


def replace_name(text, old, new):
    return re.sub(r"(?<![\w.'\"])" + re.escape(old) + r"\b", new, text, count=1)


def passed_as(unit, fn, name):
    """Как внутри fn называется то, что ей передают под именем name: discount(summe) при def discount(total) - total.
    (имя параметра, вызов) или None, если name в fn не передают или передают в разные параметры."""
    names = [a.arg for a in fn.args.args]
    hits, first = set(), None
    for call in ast.walk(unit.tree):
        if not (isinstance(call, ast.Call) and call_name(call) == fn.name):
            continue
        for k, a in enumerate(call.args):
            if isinstance(a, ast.Name) and a.id == name and k < len(names):
                hits.add(names[k])
                first = first or call
    return (hits.pop(), first) if len(hits) == 1 else None


def caller_names(unit, fn, name):
    """Есть ли name в функции, которая вызывает fn (и где) - тогда его можно передать параметром."""
    for other in functions_in(unit.tree):
        if other is fn:
            continue
        calls = [c for c in ast.walk(other) if isinstance(c, ast.Call) and call_name(c) == fn.name]
        if calls and name in assigned_names(other) | set(params_of(other)):
            return f"функция {other.name}, строка {calls[0].lineno}"
    return ""


def missing_function_finding(unit, node, ctx, own_names):
    name = node.id
    twin = theme_twin(name, own_names)
    near = close_name(name, own_names)
    tmpl = theme_twin(name, list(TEMPLATE_FUNCS)) or (name if name in TEMPLATE_FUNCS else None)
    fix, before, after = [], None, None
    helper = tmpl == name and not name.startswith("menu_") and name != "main"
    label, model = menu_label(unit, node) if unit.tree is not None else (None, None)
    hidden = f" Пока этот пункт («{label}») не выбирают, программа кажется рабочей." if label else ""
    menu = unit.tree is not None and looks_like_program(unit)
    where = "над функциями пунктов меню" if menu else "выше, над функцией, которая её вызывает"
    call = inside(node, unit.parent, (ast.Call,))
    if helper and name == "next_number":
        arg = segment(unit, call.args[0]) if call is not None and call.args and \
            isinstance(call.args[0], ast.Name) else "records"
        fix += [f"Вызов не удаляй - верни функцию: напиши её {where}. Новый номер - самый большой "
                f"+ 1, у первой записи - 1:", f"    def next_number({arg}):", f"        if len({arg}) == 0:",
                "            return 1", f"        return max({arg}) + 1"]
    elif name.lower() in ("ggt", "gcd", "euklid", "euclid", "nod") and call is not None and len(call.args) == 2:
        fix += [f"Функции {name} в файле нет. Напиши её {where} - наибольший общий делитель по алгоритму Евклида:",
                f"    def {name}(a, b):", "        while b != 0:", "            a, b = b, a % b", "        return a"]
    elif name == "check_equal":
        fix += ["check_equal пишут в каждой ячейке с тестами: ячейка работает сама по себе. Скопируй её из прошлой лабы и вставь над "
                "тест-функцией. Выглядит она так:", "    def check_equal(actual, expected, name):", "        if actual == expected:",
                "            print(\"Тест пройден:\", name)", "        else:",
                "            print(f\"ОШИБКА в {name}: ожидалось {expected}, получено {actual}\")"]
    elif helper and not menu:
        fix.append(f"Функции {name} в файле нет. Напиши её {where} (def {name}(...):) - или убери вызов, если "
                   "она не нужна.")
    elif helper:
        fix.append(f"Вызов не удаляй - верни функцию {name}: напиши её снова над функциями пунктов меню (она есть в "
                   f"шаблоне {TEMPLATE_FUNCS[tmpl]}, если он у тебя есть). Если делал замену Ctrl+R (event -> ...), "
                   "сделай её и в этой функции.")
    elif twin:
        fix.append(f"Функция с тем же смыслом есть, но называется {twin} (имя с другим словом темы). Сделай имена "
                   f"одинаковыми: Ctrl+R {twin} -> {name} (или вызывай {twin}).")
    elif near:
        fix.append(f"Опечатка? Есть функция {near} - пиши имя так же.")
        line = source_line(unit.file, node.lineno)
        before, after = line.strip(), replace_name(line, name, near).strip()
    elif tmpl == name:
        fix.append(f"Функции {name} нет, а её вызов остался. Похоже, ты удалил её вместе с ненужным пунктом. Удали и "
                   "этот вызов - а если это пункт меню, то и его elif в main и текст пункта в меню.")
        fix.append(f"Если функция нужна - верни её из шаблона ({TEMPLATE_FUNCS[tmpl]}), целиком, со спецификацией.")
    elif tmpl:
        theme_t = [p for p in tmpl.split("_") if p in THEME_WORDS]
        theme_m = [p for p in name.split("_") if p not in tmpl.split("_")]
        rename = f" и переименуй {theme_t[0]} -> {theme_m[0]}" if theme_t and theme_m else ""
        fix.append(f"Это функция из шаблона: {tmpl} в файле {TEMPLATE_FUNCS[tmpl]}. Ты перенёс её вызов, а саму "
                   f"функцию - нет. Скопируй функцию целиком{rename}.")
        call = unit.parent.get(node)
        if name.endswith("_ok") and isinstance(call, ast.Call) and call.args:
            arg = segment(unit, call.args[0])
            fix.append(f"Или проще - убери эту проверку: вместо if not {name}({arg}): напиши")
            fix.append(f"    if type({arg}) != dict:")
    else:
        if label:
            fix.append(f"Это пункт меню «{label}», а функции для него ещё нет. Если не успеваешь - напиши вместо "
                       "вызова print(\"In Arbeit\"), программа будет работать.")
            if model:
                fix.append(f"Образец такого пункта - {model} в шаблоне мероприятий (мероприятия/"
                           "veranstaltungsverwaltung.py).")
        else:
            fix.append(f"Если эта функция нужна - напиши её (def {name}(...):) выше этой строки. Если нет - удали "
                       f"строку {node.lineno} с вызовом.")
    add(2, "✗", unit.file, node.lineno, f"вызов {name}(...), а такой функции нет", fix,
        "Python заметит это, только когда дойдёт до этой строки, - и упадёт с NameError." + hidden,
        kind="call", key=f"call:{unit.file}:{name}", node=node, before=before, after=after)
    if twin:
        FOUND[-1]["twin"] = (name, twin, ctx_file_of(ctx, twin))


def module_attr_finding(unit, node, mod, ctx):
    m = ctx["mods"][mod]
    names = sorted(n for n in m.funcs)
    twin = theme_twin(node.attr, names)
    near = close_name(node.attr, names)
    line = source_line(unit.file, node.lineno)
    before = after = None
    if twin:
        fix = [f"В модуле {m.file} эта функция называется {twin} (имя из шаблона). Сделай одинаково - в модуле "
               f"переименуй def {twin} в def {node.attr} (Ctrl+R в модуле: {twin} -> {node.attr}).",
               f"Или в программе вызывай {node.value.id}.{twin}."]
    elif near:
        fix = [f"Опечатка? В модуле есть {near}."]
        before, after = line.strip(), line.replace(f"{node.value.id}.{node.attr}", f"{node.value.id}.{near}", 1).strip()
    else:
        fix = [f"Допиши функцию {node.attr} в {m.file} или убери вызов. В модуле есть: {', '.join(names) or 'ничего'}."]
    add(2, "✗", unit.file, node.lineno, f"{node.value.id}.{node.attr} - в модуле {m.file} нет функции {node.attr}", fix,
        "Программа упадёт с AttributeError, когда дойдёт сюда.", kind="attr", key=f"attr:{mod}.{node.attr}", node=node,
        before=before, after=after)
    if twin:
        FOUND[-1]["twin"] = (node.attr, twin, m.file)


def combine_twins():
    """Несколько имён «с другим словом темы» (load_tours ~ load_events, save_tours ~ save_events) -
    значит, Ctrl+R сделан не во всех файлах: одна общая находка вместо нескольких."""
    groups = {}
    for f in FOUND:
        if "twin" in f:
            name, twin, where_file = f["twin"]
            a, b = name.split("_"), twin.split("_")
            diff = [i for i in range(len(a)) if a[i] != b[i]]
            if len(diff) == 1:
                groups.setdefault((b[diff[0]], a[diff[0]], where_file), []).append(f)
    for (old, new, where_file), items in groups.items():
        names = sorted({f["twin"][1] for f in items})
        if len(names) < 2:
            continue
        lines = sorted({x for f in items for x in f["lines"]})
        first = min(items, key=lambda f: f["line"])
        for f in items:
            FOUND.remove(f)
        add(2, "✗", first["file"], first["line"], f"в файле {where_file} остались старые имена с {old}: "
            f"{', '.join(names)}, а зовёшь ты их с {new}",
            [f"Похоже, замену Ctrl+R {old} -> {new} ты сделал не во всех файлах. Открой {where_file}, нажми Ctrl+R, "
             f"слева {old}, справа {new}, «заменить все» (Replace all). Сохрани и снова F5 здесь."],
            "Пока имена не совпадают, программа падает (NameError или AttributeError).", kind="ctrlr",
            key=f"ctrlr:{old}:{new}")
        FOUND[-1]["lines"] = lines


# ============================================================== проверки: вызовы и return
def check_calls(unit, ctx):
    funcs = own_functions(ctx)
    for node in ast.walk(unit.tree):
        if not isinstance(node, ast.Call):
            continue
        fn = resolve_call(node, unit, ctx, funcs)
        if fn is None or any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
            continue
        a = fn.args
        pos = [x.arg for x in a.posonlyargs + a.args]
        required = pos[:len(pos) - len(a.defaults)]
        kws = {k.arg for k in node.keywords}
        missing = [p for p in required[len(node.args):] if p not in kws]
        too_many = len(node.args) > len(pos) and a.vararg is None
        unknown = [k for k in kws if k not in pos + [x.arg for x in a.kwonlyargs]] if a.kwarg is None else []
        if not (missing or too_many or unknown):
            continue
        shown = call_name(node) or fn.name
        given = len(node.args) + len(kws)
        need = f"def {fn.name}({', '.join(params_of(fn))})"
        before = after = None
        if missing:
            label = missing == required[-1:] and fn.name in ASSERT_HELPERS and node.args and isinstance(node.args[0], ast.Call)
            if label:                           # у проверки в тесте забыли название: готовое название - сам вызов
                quote = "'" if '"' in segment(unit, node.args[0]) else '"'
                missing = [quote + segment(unit, node.args[0]) + quote]
            args = [segment(unit, x) for x in node.args] + missing + [f"{k.arg}={segment(unit, k.value)}" for k in node.keywords]
            fix = [f"Передай все значения по порядку, как в {need}."]
            before, after = segment(unit, node), f"{shown}({', '.join(args)})"
            missing = required[-1:] if label else missing
            if label:
                fix = [f"Третьим идёт {missing[0]} - название теста текстом, оно печатается в протоколе. Например, сам вызов:"]
            title = (f"в вызове {shown}(...) не хватает {', '.join(missing)}: передано {given} "
                     f"{plural(given, 'значение', 'значения', 'значений')}, а нужно {len(required)}")
        elif too_many:
            fix = [f"Лишние значения убери: функция принимает только то, что в {need}."]
            model, where_t = template_model(fn.name)
            if not pos and len(node.args) == 1:
                fix = [f"Лучше наоборот: допиши параметр в def: def {fn.name}(prompt): - и внутри спрашивай "
                       "input(prompt)."]
                before = source_line(ctx_file_of(ctx, fn.name), fn.lineno).strip()
                after = before.replace(f"{fn.name}()", f"{fn.name}(prompt)", 1)
            if model and is_empty(fn) and PROFILE[0] is None:
                fix = [f"Функция {fn.name} пустая. Возьми готовую {model} из шаблона ({where_t}): она получает "
                       "вопрос, спрашивает, пока ответ не правильный, и возвращает его."]
                if model == "read_int" and fn.name == "read_int":
                    fix = [f"Функция read_int пустая (строка {fn.lineno}). Замени её целиком на готовую из шаблона "
                           f"({where_t}):"] + ["    " + x for x in READ_INT_CODE]
                    before = after = None
            title = (f"{shown}(...) вызвана со значением в скобках, а def {fn.name}() ничего не принимает"
                     if not pos else f"в вызове {shown}(...) значений {len(node.args)}, а def {fn.name} принимает "
                                     f"только {len(pos)}")
        else:
            fix = [f"Параметра {unknown[0]} в {need} нет: проверь имя."]
            title = f"в вызове {shown}(...) параметр {unknown[0]}=, которого нет в def"
        kind, key = "args", f"args:{fn.name}:{title}"
        if is_empty(fn) and template_model(fn.name)[0]:
            kind, key = "empty", f"empty:{fn.name}"
        add(2, "✗", unit.file, node.lineno, title, fix, "Программа упадёт с TypeError, когда дойдёт сюда.",
            kind=kind, key=key, node=node, before=before, after=after)


OPPOSITE = {ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
            ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def opposite(a, b):
    """Условия a и b - противоположные: total < 100 и total >= 100, x in y и x not in y, ok и not ok."""
    if isinstance(a, ast.UnaryOp) and isinstance(a.op, ast.Not):
        return ast.dump(a.operand) == ast.dump(b)
    if isinstance(b, ast.UnaryOp) and isinstance(b.op, ast.Not):
        return ast.dump(b.operand) == ast.dump(a)
    return isinstance(a, ast.Compare) and isinstance(b, ast.Compare) and len(a.ops) == len(b.ops) == 1 and \
        OPPOSITE.get(type(a.ops[0])) is type(b.ops[0]) and ast.dump(a.left) == ast.dump(b.left) and \
        ast.dump(a.comparators[0]) == ast.dump(b.comparators[0])


def falls_off_end(body):
    """True, если функция может дойти до конца без return."""
    if not body:
        return True
    done = []                                   # условия, после которых уже был return
    for st in body:
        if isinstance(st, (ast.Return, ast.Raise)):
            return False
        if isinstance(st, ast.While) and isinstance(st.test, ast.Constant) and st.test.value is True and \
                not any(isinstance(n, ast.Break) for n in ast.walk(st)):
            return False
        if isinstance(st, ast.If) and st.orelse and not falls_off_end(st.body) and not falls_off_end(st.orelse):
            return False
        cur = st
        while isinstance(cur, ast.If) and not falls_off_end(cur.body):      # if a: return ... / if не a: return ...
            if any(opposite(cur.test, t) for t in done):
                return False
            done.append(cur.test)
            cur = cur.orelse[0] if len(cur.orelse) == 1 else None
        if isinstance(st, ast.Try):
            main_path = st.body + st.orelse
            if (st.finalbody and not falls_off_end(st.finalbody)) or \
                    (not falls_off_end(main_path) and all(not falls_off_end(h.body) for h in st.handlers)):
                return False
        if isinstance(st, ast.With) and not falls_off_end(st.body):
            return False
        if isinstance(st, ast.Match) and all(not falls_off_end(c.body) for c in st.cases) and any(
                isinstance(c.pattern, ast.MatchAs) and c.pattern.pattern is None and c.guard is None for c in st.cases):
            return False
    return True


def return_guess(fn, target=None):
    """Что, скорее всего, нужно вернуть: имя как у переменной при вызове или последнее присвоенное имя."""
    local = assigned_names(fn)
    if target and target in local:
        return target
    last = None
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if last is None or node.lineno > last[0]:
                last = (node.lineno, node.targets[0].id)
    return last[1] if last else "результат"


def check_returns(unit, ctx):
    funcs = own_functions(ctx)
    reported = set()
    for call in sorted((n for n in ast.walk(unit.tree) if isinstance(n, ast.Call)), key=lambda n: n.lineno):
        parent = unit.parent.get(call)
        if parent is None or isinstance(parent, ast.Expr):
            continue                            # результат не нужен: f(...) отдельной строкой
        node, target = stmt_of(unit, call), None
        if isinstance(parent, ast.Assign) and parent.value is call:
            t = parent.targets[0]
            target = t.id if isinstance(t, ast.Name) else (unparse(t) if t is not None else None)
        fn = resolve_call(call, unit, ctx, funcs)
        if fn is None or fn.name in reported:
            continue
        if isinstance(fn.returns, ast.Constant) and fn.returns.value is None:
            continue                            # -> None: функция и не должна ничего возвращать
        if isinstance(parent, ast.Call) and call_name(parent) in ASSERT_HELPERS and \
                len(parent.args) >= 2 and isinstance(parent.args[1], ast.Constant) and parent.args[1].value is None:
            continue                            # тест сам проверяет, что ответ - None
        file = funcs.get(fn.name, (None, unit.file))[1] if unit is ctx["prog"] else unit.file
        for m in ctx["mods"].values():
            if m.tree is not None and m.funcs.get(fn.name) is fn:
                file = m.file
        has_value = any(isinstance(r, ast.Return) and r.value is not None for r in own_statements(fn))
        pad = " " * (fn.body[0].col_offset if fn.body else fn.col_offset + 4)
        guess_name = return_guess(fn, target if isinstance(target, str) and target.isidentifier() else None)
        model, where_t = template_model(fn.name)
        prints = [n for n in own_statements(fn) if isinstance(n, ast.Call) and call_name(n) == "print"]
        if not has_value and is_empty(fn):
            reported.add(fn.name)
            fix = [f"Функция {fn.name} ({file}, строка {fn.lineno}) пустая - в ней ничего не происходит."]
            doc = ast.get_docstring(fn) or ""
            spec = parse_spec(doc) if doc else None
            if spec and spec.get("result"):
                # спецификация уже дана (лаба, файл от лектора на PL4): код пишут по ней, а не берут из шаблона
                what = spec["result"] if len(spec["result"]) <= 150 else spec["result"][:147].rstrip() + "..."
                fix.append(f"Напиши код по её спецификации - она должна вернуть: {what}")
            elif model and PROFILE[0] is None:
                fix.append(f"Возьми готовую {model} из шаблона ({where_t}) - она делает именно это.")
            else:
                fix.append("Допиши её: что она должна сделать, и в конце return с результатом.")
            empty = [n for n, g in unit.funcs.items() if g.lineno < fn.lineno and is_empty(g)] \
                if file == unit.file else []
            if empty:                           # to_pay пустая, но и discount перед ней тоже: начинать с discount
                fix.append(f"Перед ней ещё {'пустые' if len(empty) > 1 else 'пустая'} {', '.join(empty)} - пиши по "
                           f"порядку, начни с {empty[0]}.")
            add(2, "✗", unit.file, node.lineno, f"функция {fn.name} пустая, а её результат используется", fix,
                "Результат будет None, и программа упадёт дальше.", kind="empty", key=f"empty:{fn.name}", node=call)
        elif not has_value:
            reported.add(fn.name)
            if prints:
                p = prints[-1]
                text = source_line(file, p.lineno)
                arg = segment(ctx["mods"].get(file[:-3], unit) if file != unit.file else unit, p.args[0]) \
                    if p.args else guess_name
                fix = [f"Функция {fn.name} печатает ({file}, строка {p.lineno}), но ничего не возвращает - в вызове "
                       "получится None. Функция-ответ не печатает, а возвращает:"]
                add(2, "✗", unit.file, node.lineno, f"{fn.name}(...) печатает вместо return, а результат используется" +
                    (f": в {target} будет None" if target else ""), fix,
                    "print показывает на экране, return отдаёт значение туда, где функцию вызвали.", kind="noreturn",
                    key=f"noreturn:{fn.name}", node=call, before=text.strip(), after=f"return {arg}")
            else:
                last = fn.body[-1] if fn.body else None
                before = after = None
                if isinstance(last, ast.Expr) and not isinstance(last.value, (ast.Call, ast.Constant)):
                    # x + 10 последней строкой: значение посчитано и выброшено - отдать его через return
                    owner = ctx["mods"].get(file[:-3], unit) if file != unit.file else unit
                    before = source_line(file, last.lineno).strip()
                    after = "return " + segment(owner, last.value)
                    fix = [f"Последняя строка функции {fn.name} ({file}, строка {last.lineno}) считает значение и "
                           "выбрасывает его. Отдай его через return:"]
                else:
                    owner = ctx["mods"].get(file[:-3], unit) if file != unit.file else unit
                    ok, spare = answer_guess(owner, fn, guess_name)
                    if spare:                   # to_pay взяла сумму, а discount ещё никто не вызвал
                        fix = [f"{fn.name} ещё не дописана ({file}, после строки {fn.end_lineno}). Функция {spare} "
                               f"уже написана, но её никто не вызывает - похоже, она нужна здесь. Её ответ тоже "
                               "положи в переменную, посчитай с ним и отдай результат через return."]
                    else:
                        fix = [f"Допиши последней строкой функции {fn.name} ({file}, после строки {fn.end_lineno}) "
                               "return с тем, что функция должна отдать" + (":" if ok else ".")]
                        if ok:
                            fix.append(f"    {pad}return {guess_name}")
                if model and not unit.cell:
                    fix.append(f"Образец - {model} в шаблоне ({where_t}).")
                add(2, "✗", unit.file, node.lineno, f"{fn.name}(...) ничего не возвращает (нет return), а результат "
                    f"используется" + (f": в {target} будет None" if target else ""), fix,
                    "Функция без return отдаёт None, и программа упадёт дальше.", kind="noreturn",
                    key=f"noreturn:{fn.name}", node=call, before=before, after=after)
        elif falls_off_end(fn.body) and not any(isinstance(r, ast.Return) and r.value is None
                                                for r in own_statements(fn)):
            reported.add(fn.name)
            loaded = [t.id for n in own_statements(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                      and call_name(n.value) == "pickle.load" for t in n.targets if isinstance(t, ast.Name)]
            if loaded:
                add(2, "✗", file, fn.end_lineno, f"{fn.name}: если файл прочитан нормально, функция дойдёт до конца "
                    "без return и вернёт None",
                    [f"return есть только в except. Когда файл в порядке, прочитанное ({loaded[0]}) никуда не уходит. "
                     "Допиши последней строкой функции:", f"    {pad}return {loaded[0]}"],
                    "Первый запуск (файла ещё нет) пройдёт, а второй упадёт: в переменной окажется None. Так было в МК2.",
                    kind="noreturn", key=f"noreturn:{fn.name}")
            elif isinstance(fn.body[-1], ast.Expr) and isinstance(fn.body[-1].value, ast.Call) and \
                    call_name(fn.body[-1].value) == "print" and len(fn.body[-1].value.args) == 1 and \
                    not fn.body[-1].value.keywords:
                last = fn.body[-1]               # print(data[0]["rate"]) в конце: печатает, а должна отдать
                line = source_line(file, last.lineno)
                shown = segment(unit, last.value.args[0]) or unparse(last.value.args[0])
                said = true_or_false(file, fn)
                if said and not looks_bool(last.value.args[0]):     # РНО2: add_points печатает баллы, а обещала True или False
                    add(2, "✗", file, last.lineno, f"{fn.name} печатает, а должна вернуть True или False",
                        [f"По спецификации: True, если {said[0]}. Печатать здесь ничего не нужно, верни ответ:"],
                        f"print показывает значение на экране, а тот, кто вызвал {fn.name}, получает None.", kind="noreturn",
                        key=f"noreturn:{fn.name}", node=last.value, before=line.strip(), after="return True")
                    continue
                add(2, "✗", file, last.lineno, f"{fn.name} печатает ответ, а не возвращает его",
                    [f"print показывает значение на экране, а тот, кто вызвал {fn.name}, получает None. Отдай "
                     "значение через return:"],
                    "Результат функции используют дальше - там окажется None.", kind="noreturn",
                    key=f"noreturn:{fn.name}", node=last.value, before=line.strip(), after=f"return {shown}")
            else:
                ret = declared_types(file, fn)[1]
                if ret and unfinished(file, fn):
                    continue                    # об этом точнее скажет check_unfinished
                if ret and not none_promised(file, fn):
                    tip = [f"Если ни один return не сработал, функция дойдёт до конца и вернёт None, а по сигнатуре "
                           f"она отдаёт {SIG_WORD[ret]}. Допиши последней строкой return с ответом для этого случая."]
                elif guess_name == "результат":
                    tip = ["Если ни один return не сработал (например, список пустой), функция дойдёт до конца и "
                           "вернёт None молча. Допиши последней строкой, что отдать в этом случае, - хотя бы явно:",
                           f"    {pad}return None"]
                else:
                    tip = ["Если ни один return не сработал, функция дойдёт до конца и вернёт None. Допиши последней "
                           "строкой:", f"    {pad}return {guess_name}"]
                add(2, "!", file, fn.end_lineno, f"в конце функции {fn.name} нет return", tip, kind="noreturn-end",
                    key=f"noreturn:{fn.name}")


# ============================================================== проверки: ввод, файлы, ошибки
def check_inputs(unit, ctx):
    funcs = own_functions(ctx)
    has_read_int = "read_int" in funcs or any(m.tree is not None and "read_int" in m.funcs for m in ctx["mods"].values())
    strict = (looks_like_program(unit) or unit.kind == "module") and not (sheet_task(unit) or {}).get("whole_input")
    prefix = ""
    if unit is ctx["prog"] and "read_int" not in funcs:
        for alias, mod in ctx["alias"].items():
            if ctx["mods"][mod].tree is not None and "read_int" in ctx["mods"][mod].funcs:
                prefix = alias + "."
    scopes = functions_in(unit.tree) + ([unit.tree] if unit.kind != "module" else [])
    for fn in scopes:
        nodes = own_statements(fn) if isinstance(fn, ast.FunctionDef) else \
            [n for n in ast.walk(fn) if inside(n, unit.parent, (ast.FunctionDef,)) is None]
        text_vars = {}
        for node in nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                    and is_input_call(node.value):
                text_vars[node.targets[0].id] = node.lineno
        num_vars = numeric_names(nodes)
        assigned = {}
        for node in nodes:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(
                node, (ast.AugAssign, ast.AnnAssign, ast.For)) else []
            for t in targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        assigned.setdefault(x.id, []).append(node.lineno)
        text_lines = {}
        for node in nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                    and is_input_call(node.value):
                text_lines.setdefault(node.targets[0].id, set()).add(node.lineno)

        def text_at(name, line):
            """Строка input(), откуда пришёл текст в name к этой строке; None - если там уже не текст."""
            before = [x for x in assigned.get(name, []) if x < line]
            if not before:
                return None
            last = max(before)
            return last if last in text_lines.get(name, set()) else None
        text_vars = {name: line for name, line in text_vars.items()}
        text_in_numeric_place(unit, ctx, nodes, text_at, num_vars, prefix if has_read_int else None)
        for node in nodes:
            if strict and isinstance(node, ast.Call) and call_name(node) in ("int", "float") and node.args \
                    and is_input_call(node.args[0]) and inside(node, unit.parent, (ast.Try,)) is None \
                    and isinstance(fn, ast.FunctionDef) and not fn.name.startswith("read"):
                prompt = node.args[0]
                while isinstance(prompt, ast.Call) and isinstance(prompt.func, ast.Attribute):
                    prompt = prompt.func.value
                text = segment(unit, prompt.args[0]) if prompt.args else '"..."'
                stmt = inside(node, unit.parent, (ast.Assign,))
                left = segment(unit, stmt.targets[0]) + " = " if stmt is not None else ""
                before = after = None
                if has_read_int and call_name(node) == "int":
                    where = "из модуля" if "read_int" not in funcs else "из этого файла"
                    fix = [f"Вместо int(input(...)) зови свою функцию read_int ({where}) - она спросит снова при "
                           "ошибке."]
                    before = source_line(unit.file, node.lineno).strip()
                    after = before.replace(segment(unit, node), f"{prefix}read_int({text})", 1)
                else:
                    fix = ["Оберни ввод в цикл с try, чтобы на ошибку спросить снова:", "    while True:",
                           "        try:", f"            {left}{call_name(node)}(input({text}))", "            break",
                           "        except ValueError:", "            print(\"Bitte eine Zahl eingeben\")"]
                add(5, "✗", unit.file, node.lineno, f"{call_name(node)}(input()) без защиты в {fn.name}", fix,
                    "Если ввести слово вместо числа, программа упадёт с ValueError, а несохранённое пропадёт.",
                    kind="intinput", node=node, before=before, after=after)
            if isinstance(node, ast.Compare):
                parts = [node.left] + node.comparators
                for k, op in enumerate(node.ops):
                    a, b = parts[k], parts[k + 1]
                    for text_side, other in ((a, b), (b, a)):
                        if not (isinstance(text_side, ast.Name) and text_at(text_side.id, node.lineno)):
                            continue
                        origin = text_at(text_side.id, node.lineno)
                        if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(other, ast.Constant) \
                                and isinstance(other.value, (int, float)) and not isinstance(other.value, bool):
                            line = source_line(unit.file, node.lineno)
                            add(2, "✗", unit.file, node.lineno, f"{text_side.id} - текст из input(), а сравниваешь с "
                                f"числом {other.value}: это никогда не совпадёт",
                                ["input() всегда даёт текст. Сравнивай с текстом в кавычках."], kind="strint",
                                key=f"strint:{node.lineno}", node=other, before=line.strip(),
                                after=line.strip().replace(segment(unit, other), f'"{other.value}"', 1))
                        elif isinstance(op, (ast.Lt, ast.Gt, ast.LtE, ast.GtE)) and \
                                (looks_numeric(other, num_vars) or isinstance(other, ast.Name)):
                            line = source_line(unit.file, origin)
                            add(2, "✗", unit.file, node.lineno, f"{text_side.id} - текст из input(), а с ним сравнивают "
                                "как с числом", [f"Переведи в число сразу при вводе (строка {origin}):"],
                                "Будет TypeError: текст нельзя сравнить с числом.", kind="strnum",
                                key=f"strnum:{origin}", node=text_side, before=line.strip(),
                                after=text_input_fix(line.strip(), prefix if has_read_int else None))
                        break
            if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
                                                                    ast.Mod)):
                other = {id(node.left): node.right, id(node.right): node.left}
                for side in (node.left, node.right):
                    if not (isinstance(side, ast.Name) and text_at(side.id, node.lineno)):
                        continue
                    o = other[id(side)]
                    numeric = isinstance(o, ast.Constant) and isinstance(o.value, (int, float)) and \
                        not isinstance(o.value, bool)
                    if isinstance(node.op, ast.Add) and not looks_numeric(o, num_vars):
                        continue                # текст + текст - склейка, это можно
                    origin = text_at(side.id, node.lineno)
                    if isinstance(node.op, ast.Mult) and numeric:
                        title = f"{side.id} - текст из input(): {segment(unit, node)} повторит текст, а не умножит"
                        why = f"Например, \"5\" * 3 даёт \"555\", а не 15."
                    else:
                        title = f"{side.id} - текст из input(), а с ним считают как с числом"
                        why = "Будет TypeError: с текстом нельзя считать."
                    line = source_line(unit.file, origin)
                    add(2, "✗", unit.file, node.lineno, title,
                        [f"Переведи в число сразу при вводе (строка {origin}):"], why, kind="strnum",
                        key=f"strnum:{origin}", node=side, before=line.strip(),
                        after=text_input_fix(line.strip(), prefix if has_read_int else None))


NUMERIC_CALLS = {"int", "float", "len", "sum", "round", "abs", "max", "min", "pow"}


def numeric_names(nodes):
    """Имена, где лежит число: x = 0, x = int(...), x = len(...), x = a * 2."""
    out = set()
    for _ in range(2):
        for n in nodes:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and \
                    looks_numeric(n.value, out):
                out.add(n.targets[0].id)
    return out


def looks_numeric(node, num_vars):
    if isinstance(node, ast.Constant):
        return isinstance(node.value, (int, float)) and not isinstance(node.value, bool)
    if isinstance(node, ast.Name):
        return node.id in num_vars
    if isinstance(node, ast.Call):
        return call_name(node) in NUMERIC_CALLS
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return looks_numeric(node.operand, num_vars)
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, (ast.Sub, ast.Div, ast.FloorDiv, ast.Pow)):
            return True
        return looks_numeric(node.left, num_vars) or looks_numeric(node.right, num_vars)
    return False


def int_keyed(unit):
    """Словари, у которых ключи - числа: courses = {101: {...}, 102: {...}}."""
    out = {}
    for n in ast.walk(unit.tree):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) and n.value.keys and \
                all(isinstance(k, ast.Constant) and isinstance(k.value, int) and not isinstance(k.value, bool)
                    for k in n.value.keys):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = [k.value for k in n.value.keys][:2]
    as_int = {t.id for n in ast.walk(unit.tree) if isinstance(n, ast.Assign) and
              ((isinstance(n.value, ast.Call) and (call_name(n.value) == "int" or
                                                    call_name(n.value).split(".")[-1] in ("read_int", "next_number")))
               or (isinstance(n.value, ast.BinOp) and looks_numeric(n.value, set())))
              for t in n.targets if isinstance(t, ast.Name)}
    for n in ast.walk(unit.tree):               # словарь заполняется по ходу: courses[number] = ..., number = int(...)
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name) and \
                n.value.id not in out and ((isinstance(n.slice, ast.Name) and n.slice.id in as_int) or
                                           (isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, int) and
                                            not isinstance(n.slice.value, bool))):
            out[n.value.id] = [n.slice.value if isinstance(n.slice, ast.Constant) else 1]
    return out


def text_in_numeric_place(unit, ctx, nodes, text_at, num_vars, prefix):
    """Текст из input() там, где нужно число: range(x), courses[x] при номерах-числах, f(x), если f считает с x."""
    def is_text(node, line):
        return isinstance(node, ast.Name) and text_at(node.id, line) is not None
    dicts = int_keyed(unit)
    for node in nodes:
        hit = None
        if isinstance(node, ast.Call) and call_name(node) == "range":
            for a in node.args:
                if is_text(a, node.lineno):
                    hit = (a, f"range({a.id}): {a.id} - текст из input(), а range нужно число",
                           "Python упадёт: TypeError: 'str' object cannot be interpreted as an integer.")
        elif isinstance(node, ast.Compare) and is_text(node.left, node.lineno) and \
                any(isinstance(op, (ast.In, ast.NotIn)) for op in node.ops) and \
                isinstance(node.comparators[0], ast.Name) and node.comparators[0].id in dicts:
            d = node.comparators[0].id
            k = dicts[d][0]
            hit = (node.left, f"{node.left.id} - текст из input(), а номера в {d} - числа: \"{k}\" и {k} - разные "
                              "ключи", "Такая проверка никогда не найдёт запись.")
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in dicts and \
                is_text(node.slice, node.lineno):
            d = node.value.id
            k = dicts[d][0]
            hit = (node.slice, f"{node.slice.id} - текст из input(), а номера в {d} - числа: \"{k}\" и {k} - разные "
                               "ключи", "Python упадёт: KeyError.")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in unit.funcs:
            fn = unit.funcs[node.func.id]
            params = params_of(fn)
            for i, a in enumerate(node.args):
                if i < len(params) and is_text(a, node.lineno):
                    use = numeric_use(fn, params[i], unit.funcs)
                    if use is not None:
                        hit = (a, f"{a.id} - текст из input(), а {fn.name} считает с ним как с числом (строка "
                                  f"{use.lineno})", "Python упадёт там, внутри функции: TypeError.")
                        break
                    key_use = next((n for n in ast.walk(fn) if
                                    (isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and
                                     n.left.id == params[i] and isinstance(n.comparators[0], ast.Name) and
                                     n.comparators[0].id in dicts) or
                                    (isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Name) and
                                     n.slice.id == params[i] and isinstance(n.value, ast.Name) and
                                     n.value.id in dicts)), None)
                    if key_use is not None:
                        d = key_use.comparators[0].id if isinstance(key_use, ast.Compare) else key_use.value.id
                        hit = (a, f"{a.id} - текст из input(), а в {fn.name} им ищут запись в {d}, где номера - "
                                  f"числа (строка {key_use.lineno})", "\"1\" и 1 - разные ключи: запись не найдётся.")
                        break
        if hit is None:
            continue
        name_node, title, why = hit
        origin = text_at(name_node.id, node.lineno)
        line = source_line(unit.file, origin)
        add(2, "✗", unit.file, node.lineno, title, [f"Переведи в число сразу при вводе (строка {origin}):"], why,
            kind="strnum", key=f"strnum:{origin}", node=name_node, before=line.strip(),
            after=text_input_fix(line.strip(), prefix))


def numeric_use(fn, param, funcs=None, depth=0):
    """Где в функции параметр участвует в счёте: x * 2, x - 1, x < 5, range(x) - и в функции, куда его передают."""
    for n in ast.walk(fn):
        if funcs and depth < 2 and isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in funcs and \
                funcs[n.func.id] is not fn:
            inner = funcs[n.func.id]
            for i, a in enumerate(n.args):
                if isinstance(a, ast.Name) and a.id == param and i < len(params_of(inner)):
                    found = numeric_use(inner, params_of(inner)[i], funcs, depth + 1)
                    if found is not None:
                        return found
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Add)):
            sides = (n.left, n.right)
            if any(isinstance(x, ast.Name) and x.id == param for x in sides) and \
                    any(isinstance(x, ast.Constant) and isinstance(x.value, (int, float)) and
                        not isinstance(x.value, bool) for x in sides):
                return n
        if isinstance(n, ast.Compare) and any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in n.ops):
            parts = [n.left] + n.comparators
            if any(isinstance(x, ast.Name) and x.id == param for x in parts) and \
                    any(isinstance(x, ast.Constant) and isinstance(x.value, (int, float)) for x in parts):
                return n
        if isinstance(n, ast.Call) and call_name(n) == "range" and \
                any(isinstance(a, ast.Name) and a.id == param for a in n.args):
            return n
        if isinstance(n, ast.AugAssign) and isinstance(n.op, (ast.Add, ast.Sub)) and \
                isinstance(n.value, ast.Name) and n.value.id == param and \
                not (isinstance(n.target, ast.Name) and n.target.id in ("text", "line", "result_text", "s")):
            return n                            # total += x / scores[name] += x
    return None


def text_input_fix(line, prefix=None):
    """x = input("...") -> x = int(input("...")); если есть read_int - x = read_int("...") (prefix - «модуль.»)."""
    comment = ""
    code, _, rest = line.partition("  #")
    if rest:
        comment = "  #" + rest
        line = code.rstrip()
    m = re.match(r"(\w+)\s*=\s*input\((.*)\)\s*(?:\.strip\(\))?\s*$", line)
    if not m:
        return None
    if comment:
        fixed = text_input_fix(line, prefix)
        return fixed + comment if fixed else None
    return f"{m.group(1)} = {prefix}read_int({m.group(2)})" if prefix is not None else \
        f"{m.group(1)} = int(input({m.group(2)}))"


def check_files(unit):
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.ExceptHandler) and node.type is not None:
            kinds = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
            for kind in kinds:
                bad = None
                if isinstance(kind, ast.Name) and not hasattr(builtins, kind.id) and kind.id not in unit.top:
                    bad = kind.id
                elif isinstance(kind, ast.Attribute) and isinstance(kind.value, ast.Name):
                    try:
                        module = importlib.import_module(kind.value.id)
                        if not hasattr(module, kind.attr):
                            bad = f"{kind.value.id}.{kind.attr}"
                    except ImportError:
                        pass
                if bad:
                    line = source_line(unit.file, node.lineno)
                    fixed = line.replace(bad, "Exception", 1).strip()
                    if isinstance(node.type, ast.Tuple):
                        fixed = "except Exception" + (f" as {node.name}" if node.name else "") + ":"
                    add(2, "✗", unit.file, node.lineno, f"except {bad}: такого имени ошибки нет",
                        ["Ошибку «файл испорчен» ловят так (Exception - любая ошибка):"],
                        "Пока ошибки нет, эта строка молчит. Случится ошибка - Python не найдёт это имя и программа "
                        "упадёт ровно тогда, когда должна была спастись.", kind="except",
                        key=f"except:{unit.file}:{node.lineno}", node=kind, before=line.strip(), after=fixed)
    for fn in functions_in(unit.tree):
        calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)]
        names = [call_name(c) for c in calls]
        for c in calls:
            if call_name(c) != "open":
                continue
            mode = "r"
            if len(c.args) > 1 and isinstance(c.args[1], ast.Constant):
                mode = str(c.args[1].value)
            for kw in c.keywords:
                if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                    mode = str(kw.value.value)
            line = source_line(unit.file, c.lineno)
            if "pickle.dump" in names and "w" in mode and "b" not in mode:
                add(2, "✗", unit.file, c.lineno, f"pickle.dump в файл, открытый как \"{mode}\"",
                    ["pickle пишет байты, поэтому файл открывают \"wb\"."], "Иначе TypeError при сохранении.",
                    kind="pickle", node=c, before=line.strip(),
                    after=line.strip().replace(f'"{mode}"', '"wb"').replace(f"'{mode}'", "'wb'"))
            if "pickle.load" in names and "b" not in mode and "w" not in mode:
                fixed = line.strip()
                fixed = fixed.replace(f'"{mode}"', '"rb"') if f'"{mode}"' in fixed else \
                    re.sub(r"open\(([^,)]+)\)", r'open(\1, "rb")', fixed)
                add(2, "✗", unit.file, c.lineno, f"pickle.load из файла, открытого как \"{mode}\"",
                    ["pickle читает байты, поэтому файл открывают \"rb\"."], "Иначе ошибка при загрузке.",
                    kind="pickle", node=c, before=line.strip(), after=fixed)
        for c in calls:
            if call_name(c) == "open" and "json.dump" in names:
                mode = next((str(a.value) for a in c.args[1:2] if isinstance(a, ast.Constant)), "r")
                if "b" in mode:
                    line = source_line(unit.file, c.lineno)
                    add(2, "✗", unit.file, c.lineno, f"json.dump в файл, открытый как \"{mode}\"",
                        ["json пишет текст, а не байты: файл открывают \"w\" (и encoding=\"utf-8\")."],
                        "Иначе TypeError при сохранении.", kind="jsonmode", node=c, before=line.strip(),
                        after=line.strip().replace(f'"{mode}"', '"w", encoding="utf-8"', 1))
            if call_name(c) == "json.load" and inside(c, unit.parent, (ast.Try,)) is None:
                add(5, "!", unit.file, c.lineno, f"загрузка json.load без try в {fn.name}",
                    ["Файла может не быть (первый запуск) или он пустой / испорчен. Оберни загрузку так:"] +
                    load_try_lines(True),
                    "Без try программа падает при старте, если файла нет или он испорчен.", kind="loadtry",
                    key=f"loadtry:{unit.file}:{c.lineno}", node=c)
        for c in calls:
            if call_name(c) == "pickle.load":
                if len(c.args) != 1:
                    add(2, "✗", unit.file, c.lineno, "pickle.load с лишними значениями в скобках",
                        ["pickle.load берёт только файл, а результат кладут в переменную:", "    data = pickle.load(f)"],
                        "Иначе TypeError при загрузке.", kind="pickle", node=c)
                if inside(c, unit.parent, (ast.Try,)) is None:
                    add(5, "!", unit.file, c.lineno, f"загрузка pickle.load без try в {fn.name}",
                        ["Файла может не быть (первый запуск) или он испорчен. Оберни загрузку так:",
                         "    try:", "        with open(filename, \"rb\") as f:", "            data = pickle.load(f)",
                         "    except FileNotFoundError:", "        return {}", "    except Exception:",
                         "        print(\"Datei beschädigt, starte mit leeren Daten\")", "        return {}"],
                        "Без try программа падает при старте, если файла нет или он испорчен.", kind="loadtry",
                        key=f"loadtry:{unit.file}:{c.lineno}", node=c)


# ============================================================== проверки: меню
def menu_ifs(fn):
    """Цепочки меню: if по одной переменной == "строка" (первые if цепочек)."""
    elifs = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.If) and len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            elifs.add(id(node.orelse[0]))
    return [node for node in ast.walk(fn) if isinstance(node, ast.If) and id(node) not in elifs
            and is_choice_test(node.test)]


def has_exit(nodes):
    for n in nodes:
        for sub in ast.walk(n):
            if isinstance(sub, (ast.Break, ast.Return)):
                return True
            if isinstance(sub, ast.Call) and call_name(sub) in ("exit", "quit", "sys.exit"):
                return True
    return False


def check_menu(ctx):
    prog = ctx["prog"]
    ctx["exit_key"] = None
    scopes = list(prog.funcs.values()) + [prog.tree]
    for fn in scopes:
        for loop in [n for n in ast.walk(fn) if isinstance(n, ast.While)]:
            forever = isinstance(loop.test, ast.Constant) and loop.test.value is True
            if forever and not has_exit(loop.body):
                add(2, "✗", prog.file, loop.lineno, "while True без выхода - программа никогда не закончится",
                    ["В пункте выхода напиши break:", '    elif choice == "0":', '        print("Auf Wiedersehen")',
                     "        break"], kind="noexit", node=loop)
        for chain in menu_ifs(fn):
            node, keys = chain, []
            while True:
                keys.append(node.test.comparators[0].value)
                if has_exit(node.body) and isinstance(node.test.comparators[0].value, str) and ctx["exit_key"] is None:
                    ctx["exit_key"] = node.test.comparators[0].value
                if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) and is_choice_test(node.orelse[0].test):
                    node = node.orelse[0]
                    continue
                break
            if len(keys) >= 3 and not node.orelse and inside(chain, prog.parent, (ast.While,)) is not None and \
                    not (sheet_task(prog) or {}).get("classes"):      # лаба 16: лист об этом не просит
                pad = " " * node.col_offset
                add(7, "!", prog.file, node.lineno, "на пункт, которого нет в меню, программа ничего не пишет",
                    ["Допиши в конец цепочки if/elif:", f"    {pad}else:",
                     f'    {pad}    print("Ungültige Auswahl, bitte erneut versuchen")'], kind="noelse")
        if fn is not prog.tree:
            menu_text_vs_branches(prog, fn)
        for parent in ast.walk(fn):
            for body in bodies(parent):
                for a, b in zip(body, body[1:]):
                    if isinstance(a, ast.If) and isinstance(b, ast.If) and is_choice_test(a.test) \
                            and is_choice_test(b.test) and a.test.left.id == b.test.left.id \
                            and not (a.body and isinstance(a.body[-1], (ast.Return, ast.Break, ast.Continue, ast.Raise))):
                        line = source_line(prog.file, b.lineno)
                        add(2, "!", prog.file, b.lineno, f"меню разорвано: два отдельных if по {a.test.left.id} подряд",
                            ["В меню нужна одна цепочка if/elif/else, иначе else сработает лишний раз. Замени if на elif."],
                            kind="chain", key=f"chain:{b.lineno}", before=line.strip(),
                            after=line.strip().replace("if ", "elif ", 1))


def in_test_keys(test):
    """Ключи из условия вида  auswahl in ("1", "2", "3"); иначе пустой список."""
    if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and len(test.ops) == 1 \
            and isinstance(test.ops[0], ast.In) and isinstance(test.comparators[0], (ast.Tuple, ast.List, ast.Set)):
        return [e.value for e in test.comparators[0].elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return []


def menu_text_vs_branches(prog, fn):
    """Пункты в тексте меню и ветки if/elif: пункт без ветки, ветка без пункта, повтор ветки."""
    labels = {}
    found = []
    for c in ast.walk(fn):
        if isinstance(c, ast.Constant) and isinstance(c.value, str) and not c.value.lower().endswith(DATA_ENDINGS + (".py",)):
            items = re.findall(r"(?:^|\|)\s*(\d{1,2}|[A-Za-zА-Яа-я])\s*[-–:)]\s*\w", c.value)
            if items:
                found.append((items, c.lineno, len(items) >= 2 or "|" in c.value))
    if any(menu for _, _, menu in found):
        for items, line, menu in found:
            for k in items:
                labels.setdefault(k, line)
    branches = {}
    for chain in menu_ifs(fn):
        if inside(chain, prog.parent, (ast.While,)) is None:
            continue
        node = chain
        while True:
            k = node.test.comparators[0].value
            if isinstance(k, str):
                if k in branches:
                    add(2, "!", prog.file, node.lineno, f"ветка choice == \"{k}\" повторяется - вторая не выполнится никогда",
                        ["У каждого пункта меню свой номер: поправь номер в этой ветке (и в тексте меню)."],
                        kind="dupkey", key=f"dupkey:{k}")
                branches.setdefault(k, node.lineno)
            nxt = node.orelse[0] if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) else None
            while nxt is not None and in_test_keys(nxt.test):
                for kk in in_test_keys(nxt.test):
                    branches.setdefault(kk, nxt.lineno)
                nxt = nxt.orelse[0] if len(nxt.orelse) == 1 and isinstance(nxt.orelse[0], ast.If) else None
            if nxt is not None and is_choice_test(nxt.test):
                node = nxt
                continue
            break
    if not labels or not branches:
        return
    for k, line in labels.items():
        if k not in branches:
            add(2, "!", prog.file, line, f"пункт {k} есть в тексте меню, а ветки elif choice == \"{k}\" нет",
                [f"Если пункт не нужен - убери «{k} - ...» из текста меню. Если нужен - допиши ветку в цепочку if/elif:",
                 f'    elif choice == "{k}":', "        ...(функция пункта)..."], kind="menutext", key=f"menutext:{k}",
                span=text_span(prog.file, line, k))
    for k, line in branches.items():
        if k not in labels:
            add(7, "!", prog.file, line, f"ветка choice == \"{k}\" есть, а в тексте меню пункта {k} нет",
                [f"Допиши пункт в текст меню, иначе никто не узнает, что надо нажать {k}."], kind="menulabel",
                key=f"menulabel:{k}")


def check_calls_style(unit, ctx):
    """Функция без скобок, текст + число, pickle.dump(f, data), pickle.load(имя файла)."""
    funcs = set(own_functions(ctx)) | set(unit.funcs)
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Name) and node.value.id in funcs:
            add(2, "✗", unit.file, node.lineno, f"{node.value.id} без скобок - функция не вызывается",
                ["Вызов пишется со скобками и значениями, как в def."],
                "Сейчас эта строка ничего не делает.", kind="noparen", node=node,
                before=node.value.id, after=node.value.id + "(...)")
    for fn in functions_in(unit.tree) + [unit.tree]:
        numberish = set()
        handles = set()
        nodes = own_statements(fn) if isinstance(fn, ast.FunctionDef) else \
            [n for n in ast.walk(fn) if inside(n, unit.parent, (ast.FunctionDef,)) is None]
        for node in nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                v = node.value
                if (isinstance(v, ast.Call) and call_name(v).split(".")[-1] in
                        ("int", "float", "len", "read_int", "read_float", "round", "sum", "max", "min", "free_places")) \
                        or (isinstance(v, ast.Constant) and isinstance(v.value, (int, float)) and not isinstance(v.value, bool)) \
                        or (isinstance(v, ast.BinOp) and isinstance(v.op, (ast.Sub, ast.Mult, ast.Div, ast.FloorDiv))):
                    numberish.add(node.targets[0].id)
            if isinstance(node, ast.With):
                for item in node.items:
                    if isinstance(item.context_expr, ast.Call) and call_name(item.context_expr) == "open" \
                            and isinstance(item.optional_vars, ast.Name):
                        handles.add(item.optional_vars.id)
        for node in nodes:
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                sides = [node.left, node.right]
                text = [x for x in sides if isinstance(x, ast.Constant) and isinstance(x.value, str)]
                nums = [x for x in sides if isinstance(x, ast.Name) and x.id in numberish]
                if text and nums:
                    t, n = text[0].value, nums[0].id
                    shown = f'f"{t}{{{n}}}"' if sides[0] is text[0] else f'f"{{{n}}}{t}"'
                    if '"' in t or "{" in t:
                        shown = f"f\"...{{{n}}}...\""
                    add(2, "✗", unit.file, node.lineno, f"текст + число ({n}) - так нельзя",
                        ["Склеивать текст и число через + нельзя (TypeError). Пиши f-строку."],
                        "Программа упадёт, когда дойдёт сюда.", kind="strplus", key=f"strplus:{node.lineno}",
                        node=node, before=segment(unit, node), after=shown)
            lib = call_name(node).split(".")[0] if isinstance(node, ast.Call) else ""
            if isinstance(node, ast.Call) and call_name(node) in ("pickle.dump", "json.dump") and \
                    len(node.args) == 2 and isinstance(node.args[0], ast.Name) and node.args[0].id in handles:
                add(2, "✗", unit.file, node.lineno, f"{lib}.dump: файл и данные перепутаны местами",
                    [f"{lib}.dump(что, куда): сначала данные, потом файл."], "Иначе ошибка при сохранении.",
                    kind="dumporder", node=node, before=segment(unit, node),
                    after=f"{lib}.dump({segment(unit, node.args[1])}, {node.args[0].id})")
            if isinstance(node, ast.Call) and call_name(node) in ("pickle.load", "json.load") and \
                    len(node.args) == 1 and handles and isinstance(node.args[0], ast.Name) and \
                    node.args[0].id not in handles:
                h = sorted(handles)[0]
                add(2, "✗", unit.file, node.lineno, f"{lib}.load({node.args[0].id}): нужен открытый файл, а не имя",
                    [f"Передай файл из with open(...) as {h}."],
                    "Иначе загрузка всегда падает (а с try - молча начинает с пустыми данными).", kind="loadarg",
                    node=node, before=segment(unit, node), after=f"{lib}.load({h})")


def check_data_names(ctx):
    names = {}
    for unit in [ctx["prog"]] + list(ctx["mods"].values()):
        if unit.tree is None:
            continue
        for node in ast.walk(unit.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.lower().endswith(DATA_ENDINGS):
                names.setdefault(node.value, (unit.file, node.lineno))
    if len(names) >= 2:
        shown = ", ".join(sorted(names))
        file, line = names[sorted(names)[1]]
        add(2, "!", file, line, f"разные имена файла данных: {shown}",
            ["Сохранять и загружать нужно один и тот же файл. Задай имя один раз в main (filename = \"...\") и "
             "передавай filename и в load, и в save."], "Иначе после перезапуска данные не найдутся.", kind="datanames")


# ============================================================== проверки: ключи записей
def check_keys(ctx):
    units = [u for u in [ctx["prog"]] + list(ctx["mods"].values()) if u.tree is not None]
    record_keys, created, records = set(), set(), set()
    from_site = set()               # data = answer.json() / json.load(f): поля задаёт сайт или файл, а не программа
    for u in units:
        for node in ast.walk(u.tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and \
                    call_name(node.value).split(".")[-1] in ("json", "load", "loads") and \
                    (call_name(node.value).endswith(".json") or call_name(node.value).startswith("json.")):
                from_site |= {t.id for t in node.targets if isinstance(t, ast.Name)}
    for u in units:
        for node in ast.walk(u.tree):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                created |= set(keys)
                if len(keys) >= 2 and not isinstance(u.parent.get(node), ast.keyword):   # params={...} - не запись
                    record_keys |= set(keys)
            elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store):
                if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                    created.add(node.slice.value)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr in ("get", "setdefault", "pop") and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                created.add(node.args[0].value)
            elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
                created |= {e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
            elif isinstance(node, ast.Compare):
                for side in [node.left] + node.comparators:
                    if isinstance(side, ast.Constant) and isinstance(side.value, str):
                        created.add(side.value)
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
                for t in node.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and \
                            not (isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str)):
                        records.add(t.value.id)
    if not record_keys:
        return
    for u in units:
        for node in ast.walk(u.tree):
            if not (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and
                    isinstance(node.value, (ast.Name, ast.Subscript)) and isinstance(node.slice, ast.Constant) and
                    isinstance(node.slice.value, str)):
                continue
            base, key = (node.value.id if isinstance(node.value, ast.Name) else segment(u, node.value)), node.slice.value
            root = node.value
            while isinstance(root, ast.Subscript):
                root = root.value
            if isinstance(root, ast.Name) and root.id in from_site:
                continue                        # data[0]["rate"] - поле из ответа сайта
            loop = enclosing_key_loop(u, node, key, base) if isinstance(node.value, ast.Name) else None
            if loop is not None:
                quoted_var_finding(u, node, base, key, record_var(loop, base, key))
                continue
            fn = inside(node, u.parent, (ast.FunctionDef,))   # СР2-5: def give(books, number): books['number']
            if fn is not None and isinstance(node.value, ast.Name) and key != base and \
                    {key, base} <= set(params_of(fn)):
                rec = next((n.targets[0].id for n in own_statements(fn) if isinstance(n, ast.Assign) and
                            len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and
                            isinstance(n.value, ast.Subscript) and isinstance(n.value.value, ast.Name) and
                            n.value.value.id == base and isinstance(n.value.slice, ast.Name) and
                            n.value.slice.id == key and n.lineno < node.lineno), None)
                quoted_var_finding(u, node, base, key, rec, param=fn.name)
                continue
            items_loop = None                  # for number, item in wallet.items(): запись уже лежит в item
            cur = u.parent.get(node)
            while cur is not None and items_loop is None:
                if isinstance(cur, ast.For) and isinstance(cur.target, ast.Tuple) and len(cur.target.elts) == 2 and \
                        isinstance(cur.target.elts[1], ast.Name) and isinstance(cur.iter, ast.Call) and \
                        isinstance(cur.iter.func, ast.Attribute) and cur.iter.func.attr == "items" and \
                        isinstance(cur.iter.func.value, ast.Name) and cur.iter.func.value.id == base:
                    items_loop = cur
                cur = u.parent.get(cur)
            if isinstance(node.value, ast.Name) and base in records and key in record_keys and items_loop is not None:
                rec = items_loop.target.elts[1].id
                line = source_line(u.file, node.lineno)
                fixed = re.sub(r"(?<![\w.\]])" + re.escape(base) + r"(?=\[[\"'])", rec, line)
                add(2, "✗", u.file, node.lineno, f"{base}[\"{key}\"]: поле берут у всего словаря {base}, а не у записи",
                    [f"{base} - словарь всех записей: его ключи - номера. Поле \"{key}\" есть у каждой записи, а "
                     f"запись этого круга цикла уже лежит в {rec} - поле бери у неё:"],
                    "Программа упадёт с KeyError: такого ключа среди номеров нет.", kind="recdict",
                    key=f"recdict:{base}:{key}", node=node, before=line.strip(), after=fixed.strip())
            elif isinstance(node.value, ast.Name) and base in records and key in record_keys:
                one = base[:-1] if base.endswith("s") else "record"
                add(2, "✗", u.file, node.lineno, f"{base}[\"{key}\"]: {base} - словарь ВСЕХ записей (ключи - номера), "
                    f"а \"{key}\" - поле ОДНОЙ записи",
                    [f"Сначала возьми запись этого номера, потом её поле:", f"    {one} = {base}[number]",
                     f"    ... {one}[\"{key}\"] ...",
                     f"В цикле: for number in {base}: {one} = {base}[number] - и дальше всё из {one}."],
                    "Программа упадёт с KeyError: такого ключа среди номеров нет.", kind="recdict",
                    key=f"recdict:{base}:{key}", node=node)
            elif key not in created:
                near = close_name(key, created | record_keys, 0.6) or next(
                    (k for k in created | record_keys if k.lower() == key.lower()), None)
                fields = ", ".join(sorted(record_keys))
                line = source_line(u.file, node.lineno)
                if near:
                    fix = [f"Ключ пишут буква в букву, как при создании записи. Поля записей: {fields}."]
                    add(2, "✗" if near.lower() == key.lower() else "!", u.file, node.lineno,
                        f"поля \"{key}\" нет - есть \"{near}\"", fix, f"Python упадёт: KeyError: '{key}'.", kind="key",
                        key=f"key:{base}:{key}", node=node.slice, before=line.strip(),
                        after=line.strip().replace(f'"{key}"', f'"{near}"').replace(f"'{key}'", f"'{near}'"))
                else:
                    add(2, "!", u.file, node.lineno, f"поле \"{key}\" нигде не создаётся",
                        [f"Найди, как это поле названо там, где запись создаётся, и пиши так же. Поля записей: {fields}."],
                        "Если такого поля в записи нет, будет KeyError.", kind="key", key=f"key:{base}:{key}",
                        node=node.slice)


def enclosing_key_loop(unit, node, var, base):
    """Цикл for var in base (sorted(base), base.keys()), внутри которого стоит node; иначе None."""
    cur = unit.parent.get(node)
    while cur is not None:
        if isinstance(cur, ast.For) and isinstance(cur.target, ast.Name) and cur.target.id == var and \
                loop_source(cur.iter) == base:
            return cur
        cur = unit.parent.get(cur)
    return None


def quoted_var_finding(unit, node, base, var, rec=None, param=None):
    """courses["number"] в цикле for number in courses: в кавычках слово, а нужна переменная (СР2-2). Если запись уже
    взята (room = rooms[number]) - поле советуем брать у неё: room["places"]."""
    title, fix, why, before, after = quoted_var_parts(unit, node.lineno, base, var, rec, param)
    add(2, "✗", unit.file, node.lineno, title, fix, why, kind="keyvar", key=f"keyvar:{base}:{var}:{node.lineno}",
        node=node.slice, before=before, after=after)


def quoted_var_parts(unit, line_no, base, var, rec=None, param=None):
    """(заголовок, шаги, почему, было, стало) для base["var"], где var - переменная с номером."""
    line = source_line(unit.file, line_no)
    q = r"""(["'])""" + re.escape(var) + r"\1"
    record = rec or f"{base}[{var}]"
    fixed = re.sub(re.escape(base) + r"\[" + q + r"\](?=\[)", record, line)                # дальше поле записи
    fixed = re.sub(r"\{" + re.escape(base) + r"\[" + q + r"\]\}", "{" + var + "}", fixed)  # в f-строке - сам номер
    fixed = re.sub(re.escape(base) + r"\[" + q + r"\]", record, fixed)
    where = (f"Запись этого номера уже лежит в {rec} - поле бери у неё: {rec}[\"поле\"], а сам номер - просто {var}."
             if rec else f"Запись этого номера - {base}[{var}], её поле - {base}[{var}][\"поле\"], а сам номер - просто "
             f"{var}.")
    return (f"{base}[\"{var}\"]: в кавычках слово \"{var}\", а не переменная {var}",
            [(f"Номер пришёл в функцию {param} параметром {var} - пиши его без кавычек. " if param else
              f"В цикле for {var} in {base} номер лежит в переменной {var} - пиши её без кавычек. ") + where],
            f"С кавычками Python ищет в {base} ключ - слово \"{var}\", такого нет: KeyError.", line.strip(),
            fixed.strip())


def check_key_as_record(unit):
    """for number in courses: ... number["days"] - number это номер (ключ), а поле есть только у записи
    courses[number]. Ловится и без опечатки (после подсказки к numner["days"] из СР2-2)."""
    for loop in ast.walk(unit.tree):
        if not isinstance(loop, ast.For):
            continue
        given = None                # for number, student in students.items(): запись уже в student
        if isinstance(loop.target, ast.Name):
            var, source = loop.target.id, loop_source(loop.iter)
        elif isinstance(loop.target, ast.Tuple) and len(loop.target.elts) == 2 and \
                all(isinstance(e, ast.Name) for e in loop.target.elts) and isinstance(loop.iter, ast.Call) and \
                isinstance(loop.iter.func, ast.Attribute) and loop.iter.func.attr == "items" and \
                isinstance(loop.iter.func.value, ast.Name) and not loop.iter.args:
            var, given, source = loop.target.elts[0].id, loop.target.elts[1].id, loop.iter.func.value.id
        else:
            continue
        scope = inside(loop, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef)) or unit.tree
        if not source or not record_dict(unit, scope, source, var):
            continue
        for n in ast.walk(loop):
            if not (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == var and
                    isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)):
                continue
            line = source_line(unit.file, n.lineno)
            rec = given or record_var(loop, source, var)
            fixed = re.sub(r"(?<![\w.\]])" + re.escape(var) + r"(?=\[[\"'])", rec or f"{source}[{var}]", line)
            where = (f"Запись этого номера уже лежит в {rec} - поле бери у неё:" if rec else
                     f"Запись этого номера - {source}[{var}], поле берут у неё:")
            head = f"for {var}, {given} in {source}.items()" if given else f"for {var} in {source}"
            add(2, "✗", unit.file, n.lineno, f"{var}[\"{n.slice.value}\"]: {var} - это номер записи, а не сама запись",
                [f"В цикле {head} в переменной {var} - номер (ключ словаря {source}), например "
                 f"{int_keyed(unit).get(source, [101])[0]}. У номера нет полей. " + where],
                "Python упадёт: TypeError ... is not subscriptable.", kind="keyrec", key=f"keyrec:{var}:{n.lineno}",
                node=n.value, before=line.strip(), after=fixed.strip())


def json_int_keys(ctx):
    """В программе (с её модулями) записи хранятся под ключами-числами: {1001: ...}, d[number] = ... при
    number = int(...) / read_int(...) / next_number(...). Пример ключа или None."""
    units = [u for u in [ctx["prog"]] + list(ctx["mods"].values()) if u.tree is not None]
    placeholder = None
    for u in units:
        keyed = int_keyed(u)
        for keys in keyed.values():
            if keys and keys[0] != 1:
                return keys[0]
            placeholder = 1001
    numbers = {}                    # функции, которые дают номер: return 1001 / return max(d) + 1 (naechste_nummer)
    for u in units:
        for fn in functions_in(u.tree):
            for r in own_statements(fn):
                if isinstance(r, ast.Return) and r.value is not None:
                    v = r.value
                    if isinstance(v, ast.Constant) and isinstance(v.value, int) and not isinstance(v.value, bool):
                        numbers.setdefault(fn.name, v.value)
                    elif isinstance(v, ast.BinOp) and isinstance(v.op, ast.Add) and \
                            isinstance(v.right, ast.Constant) and isinstance(v.right.value, int):
                        numbers.setdefault(fn.name, 1001)
    for u in units:
        made = {t.id: numbers[call_name(n.value).split(".")[-1]] for n in ast.walk(u.tree)
                if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and
                call_name(n.value).split(".")[-1] in numbers for t in n.targets if isinstance(t, ast.Name)}
        for n in ast.walk(u.tree):
            if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Name) and \
                    n.slice.id in made:
                return made[n.slice.id]
    return placeholder


def keys_converted(scope):
    """После загрузки ключам вернули int: {int(k): v for ...}, new[int(k)] = v, json.load(..., object_hook=...)."""
    for n in ast.walk(scope):
        if isinstance(n, ast.DictComp) and isinstance(n.key, ast.Call) and call_name(n.key) == "int":
            return True
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Call) and \
                call_name(n.slice) == "int":
            return True
        if isinstance(n, ast.Call) and call_name(n) in ("json.load", "json.loads") and \
                any(k.arg in ("object_hook", "object_pairs_hook") for k in n.keywords):
            return True
    return False


def check_json_keys(unit, ctx):
    """json.load: ключи словаря в JSON - всегда строки. Записи с номерами 1001, 1002 после перезапуска лежат под
    "1001", "1002", и students[1001] их не находит (лекция 19.12: Persistenz mit JSON в Studierendenverwaltung)."""
    sample = json_int_keys(ctx)
    if sample is None:
        return
    for load in [c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and call_name(c) in ("json.load",
                                                                                               "json.loads")]:
        scope = inside(load, unit.parent, (ast.FunctionDef,)) or unit.tree
        if keys_converted(scope):
            continue
        stmt = stmt_of(unit, load)
        line = source_line(unit.file, stmt.lineno)
        pad = " " * stmt.col_offset
        target = stmt.targets[0].id if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name) else None
        fix = [f"JSON хранит ключи словаря только строками: после сохранения {sample} станет \"{sample}\", и после "
               f"перезапуска поиск по номеру {sample} запись не найдёт. Сразу после загрузки верни ключам int:"]
        if target:
            fix += [f"    {line.strip()}", f"    {target} = {{int(k): v for k, v in {target}.items()}}"]
        else:
            fix += [f"    data = {segment(unit, load)}", "    return {int(k): v for k, v in data.items()}"]
        add(3, "✗", unit.file, load.lineno, f"после {call_name(load)} ключи-номера станут строками ({sample} → "
            f"\"{sample}\")", fix, "pickle хранит ключи как есть, а JSON - только строками. Ловушка проверки «код от "
                                    "ИИ» с лекции 19.12.", kind="jsonkeys", key=f"jsonkeys:{unit.file}:{load.lineno}",
            node=load)


def assigned_from(unit, name, kinds, calls=()):
    """name где-то в файле получает значение такого вида: name = {...} (kinds=(ast.Dict, ...)) или name = dict(...)."""
    for n in ast.walk(unit.tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets) and (
                isinstance(n.value, kinds) or (isinstance(n.value, ast.Call) and call_name(n.value) in calls)):
            return True
    return False


def list_valued(unit, name):
    """name - список: name = [...] или name.append(...) где-то в файле."""
    return assigned_from(unit, name, (ast.List, ast.ListComp), ("list",)) or any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("append", "insert") and
        isinstance(n.func.value, ast.Name) and n.func.value.id == name for n in ast.walk(unit.tree))


def is_dict_name(unit, scope, name):
    """name в scope - словарь: сам получает {...} / dict(...), или это параметр, а в вызовах на его место передают
    словарь, или record_dict видит в нём «номер -> запись». Если где-то это же имя - список, то не словарь."""
    if list_valued(unit, name):
        return False
    if assigned_from(unit, name, (ast.Dict, ast.DictComp), ("dict",)) or record_dict(unit, scope, name):
        return True
    fn = scope if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
    if fn is not None and name in params_of(fn):
        index = params_of(fn).index(name)
        for c in ast.walk(unit.tree):
            if isinstance(c, ast.Call) and call_name(c) == fn.name and index < len(c.args):
                a = c.args[index]
                if isinstance(a, (ast.Dict, ast.DictComp)) or (
                        isinstance(a, ast.Name) and not list_valued(unit, a.id) and
                        assigned_from(unit, a.id, (ast.Dict, ast.DictComp), ("dict",))):
                    return True
    return False


def key_word(unit, scope, name):
    """Как назвать ключ словаря name: «номер», если ключи - числа (101, 102), иначе «ключ»."""
    return "номер" if name in int_keyed(unit) or record_dict(unit, scope, name) else "ключ"


def enclosing_loop(unit, node, base):
    """Цикл for ... in base (sorted(base), base.keys()), внутри которого стоит node; иначе None."""
    cur = unit.parent.get(node)
    while cur is not None:
        if isinstance(cur, ast.For) and loop_source(cur.iter) == base:
            return cur
        cur = unit.parent.get(cur)
    return None


def items_header(unit, loop, base, key, rec):
    """Строка for key in base: -> for key, rec in base.items(): (было, стало) или None, если не вышло."""
    head = source_line(unit.file, loop.lineno)
    fixed = re.sub(r"\bfor\s+" + re.escape(key) + r"\s+in\s+" + re.escape(base) + r"\s*:",
                   lambda m: f"for {key}, {rec} in {base}.items():", head, count=1)
    return (head.strip(), fixed.strip()) if fixed != head else None


def loop_element_fix(unit, fn, loop, plural, name, node):
    """name не задан, а строка уже внутри цикла по plural: второй for не нужен. Словарь - номер и запись вместе даёт
    plural.items() (поменять строку for); список - элемент уже лежит в переменной цикла."""
    if not isinstance(loop.target, ast.Name):
        return [f"Ты уже в цикле по {plural} (строка {loop.lineno}), но {name} в нём не задан. Возьми значение из "
                f"переменных этого цикла."], None, None
    key = loop.target.id
    if is_dict_name(unit, fn, plural):
        word = key_word(unit, fn, plural)
        pair = items_header(unit, loop, plural, key, name)
        lines = [f"Ты уже в цикле по {plural} (строка {loop.lineno}). В {key} - {word}, а запись {name} цикл сам не "
                 f"даёт. {word.capitalize()} и запись вместе даёт {plural}.items()" +
                 (f" - поменяй строку {loop.lineno}:" if pair else ".")]
        return (lines,) + (pair or (None, None))
    if list_valued(unit, plural):
        text = source_line(unit.file, node.lineno)
        return ([f"Ты уже в цикле по {plural} (строка {loop.lineno}): каждый элемент лежит в {key}. Бери его:"],
                text.strip(), replace_name(text, name, key).strip())
    return [f"Ты уже в цикле по {plural} (строка {loop.lineno}): в нём есть только {key}, а {name} он сам не даёт."], \
        None, None


def check_dict_unpack(unit):
    """for number, room in rooms: - цикл по словарю даёт только ключ (номер): на два имени его не разложить
    (СР2-3: TypeError: cannot unpack non-iterable int object). Номер и запись вместе даёт rooms.items()."""
    for loop in ast.walk(unit.tree):
        if not (isinstance(loop, ast.For) and isinstance(loop.target, ast.Tuple) and len(loop.target.elts) == 2 and
                all(isinstance(e, ast.Name) for e in loop.target.elts) and isinstance(loop.iter, ast.Name)):
            continue
        base = loop.iter.id
        scope = inside(loop, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef)) or unit.tree
        if not is_dict_name(unit, scope, base):
            continue
        key, rec = (e.id for e in loop.target.elts)
        line = source_line(unit.file, loop.lineno)
        fixed = re.sub(r"(\bin\s+)" + re.escape(base) + r"(\s*):", lambda m: f"{m.group(1)}{base}.items(){m.group(2)}:",
                       line, count=1)
        if fixed == line:
            continue
        word = key_word(unit, scope, base)
        keys = int_keyed(unit).get(base)
        shown = f" ({', '.join(map(str, keys))}, ...)" if keys else ""
        why = ("Python упадёт: TypeError: cannot unpack non-iterable int object." if word == "номер" else
               "Ключ один - на два имени его не разложить: Python упадёт (или разрежет сам ключ по буквам).")
        add(2, "✗", unit.file, loop.lineno, f"for {key}, {rec} in {base}: цикл по словарю даёт только {word}",
            [f"Цикл по словарю {base} даёт по одному {'номеру' if word == 'номер' else 'ключу'}{shown}, запись он сам "
             f"не даёт. {word.capitalize()} и запись вместе даёт {base}.items():"],
            why, kind="dictunpack", key=f"dictunpack:{loop.lineno}", node=loop.iter, before=line.strip(),
            after=fixed.strip())


# ============================================================== проверки: разное
def record_fields(ctx):
    """Поля записи - ключи первого словаря, который кладут в X[номер] = {...}."""
    for unit in [ctx["prog"]] + list(ctx["mods"].values()):
        if unit.tree is None:
            continue
        for node in ast.walk(unit.tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict) and \
                    any(isinstance(t, ast.Subscript) for t in node.targets):
                keys = [k.value for k in node.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                if len(keys) >= 2:
                    return keys
    return []


def text_field(unit):
    """Поле с названием в записях словаря «номер -> запись» этого файла: "title", "name" - первое, где лежит текст."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Dict) and node.values and all(isinstance(v, ast.Dict) for v in node.values)):
            continue
        for k, v in zip(node.values[0].keys, node.values[0].values):
            if isinstance(k, ast.Constant) and isinstance(v, ast.Constant) and isinstance(v.value, str):
                return k.value
    return None


def check_misc(unit, ctx):
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "split" \
                and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == ", ":
            line = source_line(unit.file, node.lineno).strip()
            obj = node.func.value
            scope = inside(node, unit.parent, (ast.FunctionDef,)) or unit.tree
            typed = is_input_call(obj) or (isinstance(obj, ast.Name) and any(
                isinstance(n, ast.Assign) and is_input_call(n.value) and
                any(isinstance(t, ast.Name) and t.id == obj.id for t in n.targets) for n in ast.walk(scope)))
            stripped = any(isinstance(n, ast.Attribute) and n.attr == "strip" for n in ast.walk(scope))
            add(3, "✗" if typed else "!", unit.file, node.lineno,
                'split(", ") делит только там, где после запятой есть пробел',
                ["Дели по одной запятой. Пробелы вокруг каждого куска убирает strip()" +
                 ("." if stripped else ": допиши в цикл part = part.strip().")],
                "Это текст, который вводит человек: напишет «a,b» без пробела - получится один кусок «a,b»." if typed
                else "Тогда «a,b» без пробела не разделится.",
                kind="split", node=node.args[0], before=line,
                after=line.replace('split(", ")', 'split(",")').replace("split(', ')", "split(',')"))
    for fn in functions_in(unit.tree):
        for parent in [fn] + own_statements(fn):
            for body in bodies(parent):
                for i, st in enumerate(body):
                    if isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str) \
                            and not (parent is fn and i == 0):
                        add(3, "!", unit.file, st.lineno, "строка в кавычках сама по себе ничего не делает",
                            ["Если это пункт, который ещё не готов, напиши вместо неё: print(\"In Arbeit\")",
                             "Если хотел вызвать функцию - убери кавычки (и напиши эту функцию). Если это пояснение - "
                             "сделай его комментарием с #."], kind="strstmt", node=st)
        for loop in [n for n in own_statements(fn) if isinstance(n, ast.For)]:
            if not loop.body or not all(isinstance(s, ast.Assign) for s in loop.body) or \
                    any(is_input_call(n) for s in loop.body for n in ast.walk(s.value)):
                continue
            made = set()
            for s in loop.body:
                made |= {t.id for t in s.targets if isinstance(t, ast.Name)}
            used = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                    and (n.lineno > loop.end_lineno or n.lineno < loop.lineno)}
            used_in = {n.id for s in loop.body for n in ast.walk(s.value) if isinstance(n, ast.Name)}
            if made and not (made & used) and not (made & used_in):
                over = next((x for x in index_loops(fn) if x[0] is loop), None)
                side = parse_spec(ast.get_docstring(fn) or "").get("side") or ""
                lost = lost_element(unit, fn) if over and side and not NO_EFFECT.match(side) else None
                if lost:                        # лаба 12: uppercase меняет сам список, а word посчитан и пропал
                    add(2, "✗", unit.file, lost["line"], lost["title"], lost["fix"],
                        f"По спецификации {fn.name} меняет сам список.", kind="notstored", key=f"notstored:{fn.name}",
                        node=lost["node"], before=lost["before"], after=lost["after"])
                    continue
                if over and answers(unit.file, fn):
                    names = word_list(sorted(made))
                    add(3, "✗", unit.file, loop.lineno, f"цикл ничего не делает: {names} нигде не используется",
                        [f"На каждом круге в {names} кладётся новое значение, и оно тут же пропадает. Допиши, что с ним "
                         "сделать по заданию: прибавить к сумме, сравнить, положить в новый список или записать обратно."],
                        kind="emptyloop", node=loop)
                    continue
                var = unparse(loop.target)
                rec = sorted(made)[0]
                pad = " " * (loop.body[0].col_offset)
                fields = record_fields(ctx)
                shown = ", ".join("{" + rec + "['" + k + "']}" for k in fields[:3]) if fields else "{" + rec + "}"
                ready = f"{{{var}}}: {shown}"
                pair = [t.id for t in loop.target.elts if isinstance(t, ast.Name)] \
                    if isinstance(loop.target, ast.Tuple) else []
                if len(pair) == 2:              # for number, show in shows.items(): free = ... - печатают запись
                    field = text_field(unit)
                    ready = f"{{{pair[0]}}}" + (f" {{{pair[1]}['{field}']}}" if field else "") + f": {{{rec}}}"
                add(3, "✗", unit.file, loop.lineno, "цикл ничего не делает: внутри только присваивание",
                    [f"Наверное, тут нужно напечатать каждую запись. Допиши в цикл (текст строки - как в задании):",
                     f"    {pad}print(f\"{ready}\")"], kind="emptyloop", node=loop)
    if sys.version_info >= (3, 12) and unit.compiled:
        for n in fstring_quote_lines(unit.source):
            line = source_line(unit.file, n)
            add(1, "✗", unit.file, n, "в f-строке внутри {...} те же кавычки, что снаружи",
                ["У тебя Python 3.12, и он это прощает. А в вузе Python 3.11 - там это SyntaxError, файл не запустится. "
                 "Внутри {...} пиши одинарные кавычки."], kind="fquote", key=f"fquote:{n}", before=line.strip(),
                after=fix_fstring_line(line).strip())


def check_save_load(ctx):
    prog = ctx["prog"]
    funcs = own_functions(ctx)
    saves = [n for n in funcs if n.startswith("save")]
    loads = [n for n in funcs if n.startswith("load")]
    calls = {}
    for node in ast.walk(prog.tree):
        if isinstance(node, ast.Call):
            calls.setdefault(call_name(node).split(".")[-1], []).append(node)
    for alias, mod in ctx["alias"].items():
        if ctx["mods"][mod].tree is not None:
            saves += [n for n in ctx["mods"][mod].funcs if n.startswith("save")]
            loads += [n for n in ctx["mods"][mod].funcs if n.startswith("load")]
    save_calls = [c for n in saves for c in calls.get(n, [])]
    load_calls = [c for n in loads for c in calls.get(n, [])]
    any_save = any(n.startswith("save") for n in calls)
    any_load = any(n.startswith("load") for n in calls)
    if saves and not save_calls and not any_save and saves[0] not in prog.funcs:
        add(2, "✗", prog.file, 0, f"{saves[0]} нигде не вызывается - данные не сохраняются",
            [f"Вызывай {saves[0]}(...) в каждом пункте меню, который меняет данные, сразу после изменения "
             "(как в шаблоне: новая запись, запись участника, удаление)."], kind="nosave")
    if loads and not load_calls and not any_load and loads[0] not in prog.funcs:
        add(2, "✗", prog.file, 0, f"{loads[0]} нигде не вызывается - при старте данные не загружаются",
            [f"Первой строкой main после имени файла: data = {loads[0]}(filename)"], kind="noload")
    if save_calls and "main" in prog.funcs:
        main_fn = prog.funcs["main"]
        outside_main = [c for c in save_calls if function_of(c, prog.parent) != "main"]
        if not outside_main:
            loop = next((n for n in ast.walk(main_fn) if isinstance(n, ast.While)), None)
            only_exit = loop is not None and all(
                c.lineno > loop.end_lineno or any(has_exit(i.body) and i.lineno <= c.lineno <= i.end_lineno
                                                  for i in ast.walk(loop) if isinstance(i, ast.If)
                                                  and is_choice_test(i.test) and has_exit(i.body))
                for c in save_calls)
            if only_exit:
                add(2, "!", prog.file, save_calls[0].lineno, "данные сохраняются только при выходе",
                    ["Если программу закроют крестиком или она упадёт, всё пропадёт. Вызывай сохранение сразу после "
                     "каждого изменения - в конце пунктов, которые меняют данные."], kind="saveexit")


def check_justification(ctx):
    lines = SOURCES[ctx["prog"].file]
    comments = " ".join(l.lower() for l in lines if l.strip().startswith("#"))
    if not any(w in comments for w in ("begründ", "datenstruktur", "обоснован")):
        add(7, "!", ctx["prog"].file, 0, "нет обоснования c)",
            ["Допиши в конец программы комментарий: почему каждая структура данных из твоего кода (словарь, "
             "список, ...) подходит для своего случая. Готовый блок «c) Begründung der Datenstrukturen» есть в "
             "конце шаблонов набора - оставь в нём только то, что есть в твоём коде."], kind="justify")


# ============================================================== новые проверки: его настоящие ошибки
def scope_nodes(unit, fn):
    """Узлы области: тело функции или код вне функций."""
    if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return own_statements(fn)
    return [n for n in ast.walk(unit.tree) if inside(n, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef))
            is None and n is not unit.tree]


def scopes_of(unit):
    return functions_in(unit.tree) + [unit.tree]


def names_loaded(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def stmt_lists(root):
    """Все списки операторов внутри root (без вложенных def)."""
    out = []
    stack = [root]
    while stack:
        cur = stack.pop()
        for body in bodies(cur):
            out.append(body)
            for st in body:
                if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    stack.append(st)
    return out


def shadow_loop(fn, loop):
    """def give(books, number): for number, book in books.items() - цикл по другому параметру затирает параметр
    number. (параметр, по чему цикл, имя записи или None) или None."""
    params = params_of(fn)
    target = loop.target
    names = [target.id] if isinstance(target, ast.Name) else \
        [e.id for e in target.elts if isinstance(e, ast.Name)] if isinstance(target, ast.Tuple) else []
    if not names or names[0] not in params:
        return None
    it, rec = loop.iter, None
    if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == "items" and not it.args \
            and isinstance(it.func.value, ast.Name) and isinstance(target, ast.Tuple) and len(names) == 2:
        src, rec = it.func.value.id, names[1]
    else:
        src = loop_source(it)
    if src is None or src not in params or src == names[0]:
        return None
    return names[0], src, rec


def check_loop_shadows_param(unit):
    """СР2-5: в give(books, number) одна книга искалась циклом for number, book in books.items() - цикл затирает
    пришедший номер. Одну запись по номеру берут без цикла: проверка номера и запись по номеру."""
    for fn in functions_in(unit.tree):
        for loop in [n for n in own_statements(fn) if isinstance(n, ast.For)]:
            hit = shadow_loop(fn, loop)
            if hit is None:
                continue
            key, data, rec = hit
            pad = " " * loop.col_offset
            check = next((n for n in ast.walk(loop) if isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and
                          isinstance(n.test.left, ast.Name) and n.test.left.id == key and len(n.test.ops) == 1 and
                          isinstance(n.test.ops[0], ast.NotIn) and isinstance(n.test.comparators[0], ast.Name) and
                          n.test.comparators[0].id == data), None)
            ret = source_line(unit.file, check.body[0].lineno).strip() if check is not None and check.body and \
                isinstance(check.body[0], ast.Return) else "return ..."
            code = [f"    {pad}if {key} not in {data}:", f"    {pad}    {ret}"]
            if rec:
                code.append(f"    {pad}{rec} = {data}[{key}]")
            nxt = None                      # if ...: return / elif ... - между ними запись не вставить: elif -> if
            if check is not None and rec and len(check.orelse) == 1 and isinstance(check.orelse[0], ast.If):
                text = source_line(unit.file, check.orelse[0].lineno).strip()
                if text.startswith("elif ") and isinstance(check.body[-1], ast.Return):
                    nxt = "if " + text[5:]
                    code.append(f"    {pad}{nxt}")
            head = (f"В {fn.name} пришёл один номер - {key}. А for кладёт в {key} по очереди все номера из {data}, и "
                    f"пришедший номер теряется. Одну запись по номеру берут без цикла: убери строку for, всё, что "
                    f"было под ней, сдвинь влево (выдели и Shift+Tab), ")
            if check is not None and rec and nxt:
                head += (f"а после проверки номера (она у тебя уже есть) допиши запись по номеру. elif под ней тогда "
                         f"начни с if - запись встаёт между ними:")
            elif check is not None and rec:
                head += f"а после проверки номера (она у тебя уже есть) допиши запись по номеру:"
            elif rec:
                head += f"а в начале функции - проверка номера и запись по номеру:"
            else:
                head += f"а в начале функции - проверка номера; запись этого номера - {data}[{key}]:"
            add(2, "✗", unit.file, loop.lineno, f"цикл for затирает параметр {key}: одну запись ищешь циклом по "
                                                 f"всему {data}", [head] + code,
                f"Сейчас {key} - уже не номер, который пришёл в функцию, а номера из {data} по очереди: функция "
                f"отвечает про первую запись словаря.", kind="shadow", key=f"shadow:{fn.name}", node=loop)


def check_return_in_loop(unit):
    """СР2: return внутри for после накопления - функция заканчивается на первом круге."""
    for fn in functions_in(unit.tree):
        for loop in [n for n in own_statements(fn) if isinstance(n, ast.For)]:
            if shadow_loop(fn, loop) is not None:   # цикл тут вообще не нужен - об этом check_loop_shadows_param
                continue
            last = loop.body[-1] if loop.body else None
            if not isinstance(last, ast.Return) or last.value is None:
                continue
            accum = any(isinstance(n, ast.AugAssign) or (isinstance(n, ast.Call) and
                                                         call_name(n).split(".")[-1] in ("append", "add", "extend"))
                        for st in loop.body[:-1] for n in ast.walk(st))
            ret_names = names_loaded(last.value)
            built = {t.id for s in loop.body for t in ast.walk(s) if isinstance(t, ast.Name)
                     and isinstance(t.ctx, ast.Store)} | \
                {t.value.id for s in loop.body for t in ast.walk(s) if isinstance(t, ast.Subscript)
                 and isinstance(t.ctx, ast.Store) and isinstance(t.value, ast.Name)} | \
                {n.func.value.id for s in loop.body for n in ast.walk(s) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)}
            early = any(isinstance(n, ast.Return) for st in loop.body[:-1] for n in ast.walk(st))
            if not (accum or ret_names & built or early):
                continue
            line = source_line(unit.file, last.lineno)
            head = source_line(unit.file, loop.lineno).rstrip()
            pad = " " * loop.col_offset
            add(3, "✗", unit.file, last.lineno, f"return стоит внутри цикла: функция {fn.name} закончится на первом круге",
                ["return сразу заканчивает функцию. Ответ готов только после цикла - сдвинь эту строку влево, на "
                 "один уровень с for (выдели её и нажми Shift+Tab). Должно быть так:",
                 "    " + head, "    " + pad + "    ...", "    " + pad + line.strip()],
                "Сейчас функция отдаёт то, что успела собрать (или проверить) за один круг." if not early else
                "Сейчас проверяется только первая запись: на первом же круге функция отвечает и заканчивается.",
                kind="retloop", key=f"retloop:{fn.name}", node=last)


def check_empty_loop_list(unit):
    """СР2: цикл по только что созданному пустому списку; запись x[i] = ... в пустой список."""
    for fn in scopes_of(unit):
        for body in stmt_lists(fn):
            for i, st in enumerate(body):
                if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name)
                        and isinstance(st.value, (ast.List, ast.Dict, ast.Constant)) and not
                        (isinstance(st.value, ast.Constant) and st.value.value != "")
                        and not getattr(st.value, "elts", None) and not getattr(st.value, "keys", None)):
                    continue
                name = st.targets[0].id
                for later in body[i + 1:]:
                    changed = False
                    for sub in ast.walk(later):
                        if isinstance(sub, ast.For) and isinstance(sub.iter, ast.Name) and sub.iter.id == name \
                                and not changed and not filled_elsewhere(unit, fn, name, st, sub):
                            params = params_of(fn) if isinstance(fn, ast.FunctionDef) else []
                            used_idx = {n.value.id for n in ast.walk(sub) if isinstance(n, ast.Subscript)
                                        and isinstance(n.value, ast.Name) and n.value.id != name}
                            guess = next((p for p in params if p in used_idx), None) or \
                                next((p for p in params if guess_type(p) == "list" and p != name), None)
                            line = source_line(unit.file, sub.lineno)
                            fix = [f"{name} только что создан пустым (строка {st.lineno}) - в нём нет ни одного "
                                   "элемента."]
                            before = after = None
                            key = f"emptyiter:{sub.lineno}"
                            rewrite = rewrite_index_loop(unit, fn, sub, name, guess) if guess else None
                            if rewrite:
                                last = max(getattr(n, "end_lineno", sub.lineno) for n in [sub] + sub.body)
                                fix.append(f"Идти нужно по {guess}, а в {name} добавлять через append; return - после "
                                           f"цикла. Замени строки {sub.lineno}-{last} на:")
                                fix += ["    " + x for x in rewrite]
                                key = f"emptyiter-full:{fn.lineno}:{fn.end_lineno}"
                            elif guess and not index_use(sub):
                                fix.append(f"Идти нужно по {guess} - по данным, которые пришли в функцию. А в {name} - "
                                           f"добавлять через {name}.append(...).")
                                before = line.strip()
                                after = f"for {unparse(sub.target)} in {guess}:"
                            elif guess:
                                fix.append(f"Идти нужно по {guess}, а в {name} добавлять через {name}.append(...).")
                            add(3, "✗", unit.file, sub.lineno, f"цикл идёт по пустому списку {name}: тело не выполнится "
                                "ни разу", fix, kind="emptyiter", key=key, node=sub.iter, before=before, after=after)
                            changed = True
                        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and \
                                isinstance(sub.func.value, ast.Name) and sub.func.value.id == name and \
                                sub.func.attr in MUTATORS:
                            changed = True
                        if isinstance(sub, ast.Name) and sub.id == name and isinstance(sub.ctx, ast.Store) and sub is not st:
                            changed = True
                        if isinstance(sub, ast.AugAssign) and isinstance(sub.target, ast.Name) and sub.target.id == name:
                            changed = True
                        if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name) and sub.value.id == name \
                                and isinstance(sub.ctx, ast.Store) and isinstance(st.value, ast.List) and not changed:
                            line = source_line(unit.file, sub.lineno)
                            value = None
                            parent = unit.parent.get(sub)
                            if isinstance(parent, ast.Assign):
                                value = segment(unit, parent.value)
                            add(2, "✗", unit.file, sub.lineno, f"{name}[...] = ... в пустой список - такого места ещё нет",
                                ["В пустой список новые элементы добавляют через append."],
                                "Будет IndexError: list assignment index out of range.", kind="emptyset",
                                key=f"emptyset:{name}", node=sub, before=line.strip() if value else None,
                                after=f"{name}.append({value})" if value else None)
                            changed = True
                    if changed:
                        break


def filled_elsewhere(unit, scope, name, made, loop):
    """Список/словарь могут заполнить до цикла или в другой ветке того же цикла меню (пункт 1 добавляет, пункт 3
    показывает), а также функцией, которой его передали."""
    lines = []
    for n in ast.walk(scope):
        if n is made:
            continue
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and \
                n.func.value.id == name and n.func.attr in MUTATORS:
            lines.append(n.lineno)
        elif isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == name and \
                isinstance(n.ctx, ast.Store):
            lines.append(n.lineno)
        elif isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id == name:
            lines.append(n.lineno)
        elif isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Store):
            lines.append(n.lineno)
        elif isinstance(n, ast.Call) and any(isinstance(a, ast.Name) and a.id == name for a in n.args) and \
                call_name(n) not in ("len", "print", "sorted", "sum", "max", "min", "list", "str", "enumerate"):
            lines.append(n.lineno)
    if any(made.lineno < x < loop.lineno for x in lines):
        return True
    outer = inside(loop, unit.parent, (ast.While, ast.For))
    while outer is not None:
        if any(outer.lineno <= x <= outer.end_lineno for x in lines):
            return True
        outer = inside(outer, unit.parent, (ast.While, ast.For))
    return False


def index_use(loop):
    """Переменная цикла стоит в теле индексом: x[i]."""
    var = loop.target.id if isinstance(loop.target, ast.Name) else None
    return var is not None and any(isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Name) and n.slice.id == var
                                   for st in loop.body for n in ast.walk(st))


def rewrite_index_loop(unit, fn, loop, empty, src):
    """for i in draft: draft[i] = scores[i] + bonus ... -> for score in scores: value = score + bonus ...
    draft.append(value); return - после цикла. Строки нового цикла или None, если тело устроено иначе."""
    var = loop.target.id if isinstance(loop.target, ast.Name) else None
    if var is None or not loop.body or loop.orelse:
        return None
    for st in loop.body:
        for n in ast.walk(st):
            if isinstance(n, ast.Name) and n.id == var:
                p = unit.parent.get(n)
                if not (isinstance(p, ast.Subscript) and p.slice is n and isinstance(p.value, ast.Name) and
                        p.value.id in (empty, src)):
                    return None
    first = loop.body[0]
    if not (isinstance(first, ast.Assign) and len(first.targets) == 1 and isinstance(first.targets[0], ast.Subscript)
            and isinstance(first.targets[0].value, ast.Name) and first.targets[0].value.id == empty):
        return None
    taken = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)} | set(params_of(fn))
    item = src[:-1] if src.endswith("s") and len(src) > 2 and src[:-1] not in taken else "item"
    value = next(v for v in ("value", "new_value", "result_value") if v not in taken)

    class Swap(ast.NodeTransformer):
        def visit_Subscript(self, node):
            self.generic_visit(node)
            if isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Name) and node.slice.id == var:
                if node.value.id == src:
                    return ast.copy_location(ast.Name(id=item, ctx=ast.Load()), node)
                if node.value.id == empty:
                    return ast.copy_location(ast.Name(id=value, ctx=node.ctx), node)
            return node
    body = [Swap().visit(copy.deepcopy(st)) for st in loop.body]
    returns = [st for st in body if isinstance(st, ast.Return)]
    body = [st for st in body if not isinstance(st, ast.Return)]
    body.append(ast.Expr(ast.Call(func=ast.Attribute(value=ast.Name(id=empty, ctx=ast.Load()), attr="append",
                                                     ctx=ast.Load()), args=[ast.Name(id=value, ctx=ast.Load())],
                                  keywords=[])))
    new_loop = ast.For(target=ast.Name(id=item, ctx=ast.Store()), iter=ast.Name(id=src, ctx=ast.Load()), body=body,
                       orelse=[], type_comment=None)
    module = ast.Module(body=[new_loop] + returns[:1], type_ignores=[])
    ast.fix_missing_locations(module)
    pad = " " * loop.col_offset
    return [pad + x for x in ast.unparse(module).split("\n")]


def may_be_none(value, fn):
    """Значение, которое может оказаться None: поле словаря или списка (data["age"] - null из JSON), d.get(...),
    .json(), .pop(...) - или переменная, куда такое положили."""
    if isinstance(value, ast.Subscript):
        return True
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and \
            value.func.attr in ("get", "json", "pop", "setdefault"):
        return True
    if isinstance(value, ast.Name):
        return any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == value.id for t in n.targets)
                   and (isinstance(n.value, ast.Subscript) or (isinstance(n.value, ast.Call) and
                        isinstance(n.value.func, ast.Attribute) and n.value.func.attr in ("get", "json", "pop")))
                   for n in own_statements(fn))
    return False


def none_through(funcs, fn, seen=()):
    """Функция отдаёт ответ другой своей функции, а та умеет вернуть None: return dot_product(cross_product(a, b), c)."""
    if fn.name in seen:
        return False
    nodes = own_statements(fn)
    for r in nodes:
        v = r.value if isinstance(r, ast.Return) else None
        values = [v] if v is not None else []
        if isinstance(v, ast.Name):
            values = [a.value for a in nodes if isinstance(a, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == v.id for t in a.targets)]
        for x in values:
            inner = funcs.get(call_name(x)) if isinstance(x, ast.Call) else None
            if inner is not None and inner is not fn and (returns_none_somewhere(inner) or any(
                    isinstance(q, ast.Return) and q.value is not None and may_be_none(q.value, inner) for q in own_statements(inner))
                    or none_through(funcs, inner, seen + (fn.name,))):
                return True
    return False


def returns_none_somewhere(fn):
    for n in own_statements(fn):
        if isinstance(n, ast.Return) and (n.value is None or (isinstance(n.value, ast.Constant) and n.value.value is None)):
            return True
    has_value = any(isinstance(n, ast.Return) and n.value is not None for n in own_statements(fn))
    return has_value and falls_off_end(fn.body)


def fn_file(unit, ctx, fn):
    """В каком файле написана функция: в этом или в своём модуле."""
    return next((m.file for m in ctx["mods"].values() if m.tree is not None and m.funcs.get(fn.name) is fn), unit.file)


def check_none_contract(unit, ctx):
    """Лаба 6 «Сводка»: программа проверяет is None, а функция None не возвращает никогда."""
    funcs = own_functions(ctx)
    scopes = scopes_of(unit)
    for scope in scopes:
        nodes = scope_nodes(unit, scope)
        results = {}
        for n in nodes:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                    and isinstance(n.value, ast.Call):
                fn = resolve_call(n.value, unit, ctx, funcs)
                if fn is not None:
                    results[n.targets[0].id] = (fn, n)
        for n in nodes:
            if not isinstance(n, ast.Compare) or len(n.ops) != 1:
                continue
            if not (isinstance(n.ops[0], (ast.Is, ast.IsNot, ast.Eq, ast.NotEq)) and isinstance(n.comparators[0], ast.Constant)
                    and n.comparators[0].value is None):
                continue
            left = n.left
            fn = None
            if isinstance(left, ast.Name) and left.id in results:
                fn = results[left.id][0]
            elif isinstance(left, ast.Call):
                fn = resolve_call(left, unit, ctx, funcs)
            if fn is None or returns_none_somewhere(fn) or is_empty(fn) or none_through(unit.funcs, fn):
                continue
            if any(isinstance(r, ast.Return) and r.value is not None and may_be_none(r.value, fn)
                   for r in own_statements(fn)):
                continue                        # return data["age"]: из JSON может прийти null - это и есть None
            if not any(isinstance(r, ast.Return) and r.value is not None for r in own_statements(fn)):
                continue
            pad = " " * (fn.body[0].col_offset if fn.body else 4)
            kinds = dict(zip([a.arg for a in fn.args.args], declared_types(fn_file(unit, ctx, fn), fn)[0]))
            lst = next((p for p in params_of(fn) if (kinds.get(p) in ("list", "dict") if kinds.get(p) else
                                                     guess_type(p) in ("list", "dict") or p.endswith("s"))), None)
            least = none_limit(fn_file(unit, ctx, fn), fn) if lst else None
            if lst:
                fix = [f"Сразу под строкой def {fn.name}(...) (строка {fn.lineno}; если есть спецификация - под ней) "
                       "вставь особый случай:", f"    {pad}if len({lst}) " + (f"< {least}:" if least and least > 1 else "== 0:"),
                       f"    {pad}    return None"]
            else:
                fix = [f"Допиши в начало {fn.name} (строка {fn.lineno}) особый случай: if <неправильные данные>: "
                       "return None."]
            add(3, "✗", unit.file, n.lineno, f"здесь ждут от {fn.name} ответ None, а {fn.name} никогда не возвращает "
                "None", fix, f"Когда в {lst} меньше {least} элементов, {fn.name} считает как обычно - и эта проверка не "
                             "срабатывает." if least and least > 1 else
                             f"Для пустого списка {fn.name} упадёт раньше, чем дойдёт до return - и до этой проверки "
                             "дело не дойдёт." if lst else "До этой проверки дело не дойдёт.",
                kind="nonecontract", key=f"nonecontract:{fn.name}", node=n)


def check_dead_code(unit):
    """Строки после return / break / continue в том же блоке не выполнятся никогда."""
    for scope in scopes_of(unit):
        for body in stmt_lists(scope):
            for i, st in enumerate(body[:-1]):
                if isinstance(st, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    nxt = body[i + 1]
                    word = {ast.Return: "return", ast.Raise: "raise", ast.Break: "break", ast.Continue: "continue"}[type(st)]
                    if isinstance(st, (ast.Break, ast.Continue)) and shifted_jump(unit, body, i, word):
                        break
                    add(3, "!", unit.file, nxt.lineno, f"эта строка никогда не выполнится: прямо над ней {word}",
                        [{"return": "return сразу заканчивает функцию", "raise": "raise сразу заканчивает функцию",
                          "break": "break сразу выходит из цикла",
                          "continue": "continue сразу переходит к следующему кругу цикла"}[word] +
                         f" - строки под ним не выполняются. Если строка нужна - поставь её выше {word}. Если нет - "
                         "удали её."], kind="dead", key=f"dead:{nxt.lineno}", node=nxt)
                    break


def shifted_jump(unit, body, i, word):
    """continue или break выпал из if над ним - или строки под ним по ошибке остались внутри того же if. True - сказано."""
    st, nxt, prev = body[i], body[i + 1], body[i - 1] if i else None
    line = source_line(unit.file, st.lineno).rstrip()
    if isinstance(prev, ast.If) and not prev.orelse and falls_off_end(prev.body) and not isinstance(prev.body[-1], (ast.Break, ast.Continue)):
        add(2, "✗", unit.file, st.lineno, f"{word} срабатывает всегда: он стоит не под if",
            [f"Строки ниже не выполнятся ни разу. {word} нужен только в случае из строки {prev.lineno}, поэтому сдвинь его вправо, под этот "
             "if (клавиша Tab):"], kind="dead", key=f"dead:{nxt.lineno}", node=st, before=line, after="    " + line)
        return True
    up = unit.parent.get(st)
    if isinstance(up, ast.If) and st in up.body and not up.orelse:
        outer = next((b for b in stmt_lists(unit.tree) if up in b), [])
        after = outer[outer.index(up) + 1:] if up in outer else []
        made = {n.id for x in body[i + 1:] for n in ast.walk(x) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        if any(names_loaded(x) & made for x in after):
            a, b = nxt.lineno, body[-1].end_lineno
            row = source_line(unit.file, a).rstrip()
            add(2, "✗", unit.file, a, f"эта строка никогда не выполнится: прямо над ней {word}",
                [f"{word} сразу бросает этот круг цикла. Строка нужна в обычном случае, поэтому она стоит не под if, а на одном уровне с ним. "
                 f"{'Выдели строки ' + str(a) + '-' + str(b) + ' и нажми' if b > a else 'Нажми'} Shift+Tab:"], kind="dead", key=f"dead:{a}", node=nxt,
                before=row, after=row[4:])
            CLASS_SPOTS.update((unit.file, n.lineno, n.id) for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and n.id in made)
            return True
    return False


def check_unbound_self_ref(unit):
    """МК2: show = show[number] - справа имя, которое создаётся в этой же строке и раньше нигде не задано."""
    for fn in functions_in(unit.tree):
        params = set(params_of(fn))
        glob = {g for n in ast.walk(fn) if isinstance(n, ast.Global) for g in n.names}
        stores = {}
        for n in own_statements(fn):
            if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
                stores.setdefault(n.id, []).append(n.lineno)
            elif isinstance(n, ast.ExceptHandler) and n.name:
                stores.setdefault(n.name, []).append(n.lineno)
        for st in sorted([n for n in own_statements(fn) if isinstance(n, ast.Assign)], key=lambda n: n.lineno):
            if len(st.targets) != 1 or not isinstance(st.targets[0], ast.Name):
                continue
            name = st.targets[0].id
            if name in params or name in glob or any(line < st.lineno for line in stores.get(name, [])):
                continue
            loop = inside(st, unit.parent, (ast.For, ast.While))
            if loop is not None and any(loop.lineno <= line <= loop.end_lineno and line != st.lineno
                                        for line in stores.get(name, [])):
                continue
            uses = [n for n in ast.walk(st.value) if isinstance(n, ast.Name) and n.id == name]
            if not uses or name in unit.funcs and any(isinstance(unit.parent.get(n), ast.Call) and
                                                      unit.parent[n].func is n for n in uses):
                continue
            if (unit.file, st.lineno, name) in CLASS_SPOTS:
                continue                        # age = age + 1 в методе: про self. уже сказано
            plural_name = next((p for p in params_of(fn) if p.startswith(name) and p != name), None)
            line = source_line(unit.file, st.lineno)
            fix = []
            before = after = None
            if plural_name:
                fix.append(f"Справа нужен словарь всех записей - он пришёл параметром {plural_name} ({plural_name} - "
                           f"все записи, {name} - одна):")
                left, right = line.strip().split("=", 1)
                before = line.strip()
                after = left + "= " + replace_name(right.strip(), name, plural_name)
            else:
                fix.append(f"Справа должно стоять то, откуда берётся значение (параметр функции или другая переменная). "
                           f"В функцию {fn.name} пришли: {', '.join(params_of(fn)) or 'ничего'}.")
            add(2, "✗", unit.file, st.lineno, f"справа стоит {name}, а {name} создаётся только в этой строке", fix,
                "Python упадёт: UnboundLocalError.", kind="unbound", key=f"unbound:{name}",
                node=uses[0], before=before, after=after)


def one_compare(unit, node):
    """Что, скорее всего, имелось в виду вместо двух сравнений подряд: текст одного сравнения или None."""
    parts = [node.left] + node.comparators
    first, last_op, last = node.left, node.ops[-1], node.comparators[-1]
    piece = f"{segment(unit, first)} {OPS.get(type(node.ops[0]), '?')} {segment(unit, parts[1])}"
    if isinstance(node.ops[0], (ast.In, ast.NotIn)) and isinstance(first, ast.Name):
        loops = [n for n in ast.walk(unit.tree) if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and
                 n.target.id == first.id and segment(unit, n.iter) == segment(unit, parts[1])]
        around = [n for n in loops if any(node is x for st in n.body for x in ast.walk(st))]
        if around:                                  # for i in weather: if i in weather == "+" -> i == "+"
            return f"{segment(unit, first)} {OPS.get(type(last_op))} {segment(unit, last)}"
        if loops:                                   # цикла вокруг нет: такого имени здесь ещё нет -> attempt > 6
            return f"{segment(unit, parts[1])} {OPS.get(type(last_op))} {segment(unit, last)}"
    if isinstance(node.ops[0], (ast.In, ast.NotIn)) and segment(unit, parts[1]) == segment(unit, last):
        return piece
    return piece if len(node.ops) == 2 else None


def check_chained_compare(unit):
    """СР1 и PL3: два сравнения подряд (in, not in, ==) - Python склеивает их через and. Все такие места одной строки -
    одна находка и одно «Стало»."""
    lines = {}
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Compare) and len(node.ops) >= 2):
            continue
        if all(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
            continue
        if all(isinstance(op, ast.Eq) for op in node.ops):
            continue
        lines.setdefault(node.lineno, []).append(node)
    for line_no, nodes in sorted(lines.items()):
        nodes.sort(key=lambda n: n.col_offset)
        node = nodes[0]
        parts = [node.left] + node.comparators
        expanded = " and ".join(f"{segment(unit, parts[k])} {OPS.get(type(op), '?')} {segment(unit, parts[k + 1])}"
                                for k, op in enumerate(node.ops))
        line = fixed = source_line(unit.file, line_no)
        for n in reversed(nodes):
            guess = one_compare(unit, n) if n.end_lineno == n.lineno else None
            fixed = fixed[:char_col(line, n.col_offset)] + guess + fixed[char_col(line, n.end_col_offset):] \
                if fixed is not None and guess else None
        ops = " ... ".join(OPS.get(type(op), "?") for op in node.ops)
        fix = ["Оставь одно сравнение - то, что имел в виду:"] if fixed else \
            [f"Python читает это как два условия через and: {expanded}. Оставь одно сравнение. Если нужны оба - "
             "напиши каждое полностью и соедини через and или or."]
        add(3, "✗", unit.file, line_no, f"два сравнения подряд ({ops}) - Python понимает это не так, как кажется",
            fix,
            "Так было в СР1 (i in weather == \"+\") и на PL3 (not in ... not in): условие почти всегда неверно или "
            "падает с TypeError.", kind="chain", key=f"chaincmp:{line_no}", node=node,
            before=line.strip() if fixed else None, after=fixed.strip() if fixed else None)


OPS = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in",
       ast.NotIn: "not in", ast.Is: "is", ast.IsNot: "is not"}


def bound_of(cmp):
    """x > A, A < x и т. п. -> (выражение x, «>»/«<», A, строго ли) или None."""
    if not (isinstance(cmp, ast.Compare) and len(cmp.ops) == 1):
        return None
    left, op, right = cmp.left, cmp.ops[0], cmp.comparators[0]
    def num(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub) and isinstance(n.operand, ast.Constant):
            return -n.operand.value
        return None
    if num(right) is not None and num(left) is None:
        kind = {ast.Gt: (">", True), ast.GtE: (">", False), ast.Lt: ("<", True), ast.LtE: ("<", False)}.get(type(op))
        return (unparse(left), kind[0], num(right), kind[1]) if kind else None
    if num(left) is not None and num(right) is None:
        kind = {ast.Gt: ("<", True), ast.GtE: ("<", False), ast.Lt: (">", True), ast.LtE: (">", False)}.get(type(op))
        return (unparse(right), kind[0], num(left), kind[1]) if kind else None
    return None


def check_ranges(unit):
    """Лаба 7: x > 5.0 and x < 1.0 - не бывает никогда; x >= 1 or x <= 5 - верно всегда; x == "1" or "2"."""
    for node in ast.walk(unit.tree):
        if not isinstance(node, ast.BoolOp):
            continue
        line = source_line(unit.file, node.lineno)
        if isinstance(node.op, ast.Or):
            consts = [v for v in node.values if isinstance(v, ast.Constant) and not isinstance(v.value, bool)
                      and v.value is not None]
            cmps = [v for v in node.values if isinstance(v, ast.Compare) and len(v.ops) == 1
                    and isinstance(v.ops[0], ast.Eq)]
            if consts and cmps:
                left = segment(unit, cmps[0].left)
                values = [segment(unit, c.comparators[0]) for c in cmps] + [segment(unit, c) for c in consts]
                add(3, "✗", unit.file, node.lineno, f"«{segment(unit, consts[0])}» после or стоит без сравнения - условие "
                    "верно всегда", [f"Каждое сравнение пишут целиком. Проще всего так: {left} in ({', '.join(values)})"],
                    "Непустой текст или число сам по себе считается «верно».", kind="orconst",
                    key=f"orconst:{node.lineno}", node=consts[0], before=line.strip(),
                    after=line.strip().replace(segment(unit, node), f"{left} in ({', '.join(values)})", 1))
                continue
        bounds = [bound_of(v) for v in node.values]
        if len(bounds) != 2 or None in bounds or bounds[0][0] != bounds[1][0]:
            continue
        (x, d1, a, s1), (_, d2, b, s2) = bounds
        if d1 == d2:
            continue
        low, high = (a, b) if d1 == ">" else (b, a)
        if isinstance(node.op, ast.And) and low >= high:
            fixed = segment(unit, node).replace(" and ", " or ", 1)
            add(3, "✗", unit.file, node.lineno, f"{x} не бывает одновременно больше {low} и меньше {high} - условие "
                "не верно никогда", ["С and должны быть верны обе части. «Вне диапазона» - это or."],
                "Так было в лабе 7: записывалась любая оценка, даже 6.0.", kind="andrange", key=f"andrange:{node.lineno}",
                node=node, before=line.strip(), after=line.strip().replace(segment(unit, node), fixed, 1))
        elif isinstance(node.op, ast.Or) and low <= high:
            add(3, "✗", unit.file, node.lineno, f"любое {x} больше {low} или меньше {high} - условие верно всегда",
                [f"С or хватает одной верной части. «Внутри диапазона» пишут цепочкой: {low} <= {x} <= {high}; "
                 f"«вне диапазона» - {x} < {low} or {x} > {high}."], kind="orrange", key=f"orrange:{node.lineno}",
                node=node)


def merge_type_checks(unit, node):
    """type(f) not in (int) or type(f) not in (float) -> type(f) not in (int, float): (было, стало) или None."""
    parent = unit.parent.get(node)
    if not isinstance(parent, ast.BoolOp):
        return None
    lefts, ops, names = set(), set(), []
    for v in parent.values:
        if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], (ast.In, ast.NotIn)) and
                isinstance(v.comparators[0], (ast.Name, ast.Tuple))):
            return None
        lefts.add(segment(unit, v.left))
        ops.add(type(v.ops[0]))
        c = v.comparators[0]
        names += [c.id] if isinstance(c, ast.Name) else [segment(unit, e) for e in c.elts]
    if len(lefts) != 1 or len(ops) != 1:
        return None
    op = "not in" if ops == {ast.NotIn} else "in"
    return segment(unit, parent), f"{lefts.pop()} {op} ({', '.join(dict.fromkeys(names))})"


def check_tuple_parens(unit):
    """Лаба 6: type(f) not in (int) - в скобках одно имя, это не кортеж."""
    for node in ast.walk(unit.tree):
        if not isinstance(node, ast.Compare):
            continue
        for op, right in zip(node.ops, node.comparators):
            if isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, ast.Name):
                line = source_line(unit.file, node.lineno)
                m = re.search(r"in\s*\(\s*" + re.escape(right.id) + r"\s*\)", line)
                if not m:
                    continue
                fix = [f"Скобки вокруг одного имени ничего не меняют: ({right.id}) - это просто {right.id}, а не "
                       f"кортеж. Кортеж из одного - с запятой: ({right.id},)."]
                after = line.strip().replace(m.group(0).strip(), f"in ({right.id},)", 1)
                merged = merge_type_checks(unit, node)
                if merged:
                    fix = [f"Скобки вокруг одного имени ничего не меняют: ({right.id}) - это просто {right.id}, а не "
                           "кортеж. Все типы - в одну проверку:"]
                    after = line.strip().replace(merged[0], merged[1], 1)
                add(2, "✗", unit.file, node.lineno, f"({right.id}) - это не кортеж, а просто {right.id}", fix,
                    "Python упадёт: TypeError: argument of type 'type' is not iterable.", kind="tupleparen",
                    key=f"tupleparen:{node.lineno}", span=(m.start() + 2, m.end()), before=line.strip(), after=after)


MIXED_WORD = re.compile(r"[A-Za-zА-Яа-яЁё]+")


def check_latin(unit):
    """Лабы 7-8: «Aнна» с латинской A - на экране не отличить, а для Python это другая строка."""
    lines = SOURCES.get(unit.file, [])
    done = set()
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        for word in MIXED_WORD.findall(node.value):
            cyr = sum(1 for ch in word if "А" <= ch <= "я" or ch in "Ёё")
            lat = sum(1 for ch in word if ch.isascii())
            if not (cyr and lat):
                continue
            for n in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                text = lines[n - 1] if 0 < n <= len(lines) else ""
                pos = text.find(word)
                if pos < 0 or (n, word) in done:
                    continue
                done.add((n, word))
                if cyr >= lat:
                    fixed_word = "".join(LATIN_TO_CYR.get(ch, ch) for ch in word)
                    letters = ", ".join(sorted({ch for ch in word if ch.isascii()}))
                    what = f"латинская {letters}" if len({ch for ch in word if ch.isascii()}) == 1 else f"латинские {letters}"
                else:
                    fixed_word = "".join(CYR_TO_LAT.get(ch, ch) for ch in word)
                    letters = ", ".join(sorted({ch for ch in word if not ch.isascii()}))
                    what = f"русская {letters}"
                bad = [i for i, ch in enumerate(word) if (ch.isascii() if cyr >= lat else not ch.isascii())]
                add(7, "!", unit.file, n, f"в слове «{word}» {what} - на экране не отличить, а для Python это другие "
                    "буквы", ["Перепечатай эту букву на нужной раскладке."],
                    "\"Aнна\" == \"Анна\" даёт False: проверка вывода и поиск по имени не сработают.", kind="latin",
                    key=f"latin:{n}:{word}", span=(pos + bad[0], pos + bad[-1] + 1), before=text.strip(),
                    after=text.strip().replace(word, fixed_word, 1))
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Name) and not node.id.isascii():
            add(2, "!", unit.file, node.lineno, f"в имени {node.id} не только английские буквы",
                ["Имена переменных и функций пиши английскими буквами: русская «с» и английская «c» выглядят "
                 "одинаково, а для Python это разные имена (NameError)."], kind="nonascii",
                key=f"nonascii:{node.id}", node=node)


def check_stale(unit):
    """МК2-2: free посчитан до записи группы, а напечатан после - число старое."""
    for scope in scopes_of(unit):
        for body in stmt_lists(scope):
            for i, st in enumerate(body):
                if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name)):
                    continue
                var = st.targets[0].id
                reads = {(segment(unit, s.value), s.slice.value) for s in ast.walk(st.value)
                         if isinstance(s, ast.Subscript) and isinstance(s.slice, ast.Constant)}
                if not reads:
                    continue
                for later in body[i + 1:]:
                    hit = stale_use(unit, later, var, reads, st)
                    if hit is not None:
                        mut, use = hit
                        pad = " " * mut.col_offset
                        line = source_line(unit.file, use.lineno)
                        add(3, "✗", unit.file, use.lineno, f"{var} посчитан до изменения записи (строка {mut.lineno}) и "
                            "здесь уже устарел", [f"В переменной лежит число, а не формула: само оно не пересчитывается. "
                                                  f"После строки {mut.lineno} посчитай заново:",
                                                  f"    {pad}{source_line(unit.file, mut.lineno).strip()}",
                                                  f"    {pad}{var} = {segment(unit, st.value)}"],
                            "Так было в МК2-2: «Группа записана, свободных мест: 5», а осталось 2.", kind="stale",
                            key=f"stale:{var}:{use.lineno}", node=use)
                        break
                    if any(isinstance(n, ast.Name) and n.id == var and isinstance(n.ctx, ast.Store) for n in ast.walk(later)):
                        break


def stale_use(unit, stmt, var, reads, origin):
    """В stmt (или вложенных блоках) сначала меняется прочитанное поле, потом используется var -> (изменение, use)."""
    for body in [[stmt]] + stmt_lists(stmt):
        mut = None
        for st in body:
            if mut is None:
                targets = st.targets if isinstance(st, ast.Assign) else [st.target] if isinstance(st, ast.AugAssign) else []
                for t in targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and \
                            (segment(unit, t.value), t.slice.value) in reads:
                        mut = st
                continue
            if any(isinstance(n, ast.Name) and n.id == var and isinstance(n.ctx, ast.Store) for n in ast.walk(st)):
                break
            for n in ast.walk(st):
                if isinstance(n, ast.Name) and n.id == var and isinstance(n.ctx, ast.Load):
                    return mut, n
    return None


def check_counters(unit):
    """МК1: found = 0, после цикла if found == 0, а found += 1 нет нигде."""
    for scope in scopes_of(unit):
        nodes = scope_nodes(unit, scope)
        zeros = {}
        for n in nodes:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and \
                    isinstance(n.value, ast.Constant) and n.value.value == 0 and not isinstance(n.value.value, bool):
                zeros.setdefault(n.targets[0].id, []).append(n)
        for name, inits in zeros.items():
            if len(inits) != 1:
                continue
            changes = [n for n in nodes if (isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)
                                            and n.target.id == name) or
                       (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)
                        and n is not inits[0]) or
                       (isinstance(n, (ast.For, ast.comprehension)) and any(isinstance(t, ast.Name) and t.id == name
                                                                             for t in ast.walk(n.target)))]
            if changes:
                continue
            checks = [n for n in nodes if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and
                      n.left.id == name and n.lineno > inits[0].lineno]
            loops = [n for n in nodes if isinstance(n, ast.For) and n.lineno > inits[0].lineno and
                     (not checks or n.lineno < checks[0].lineno)]
            if not checks or not loops:
                continue
            loop = loops[0]
            prints = [n for n in ast.walk(loop) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                      and call_name(n.value) == "print"]
            where_add = prints[0] if prints else loop.body[-1]
            pad = " " * where_add.col_offset
            add(3, "✗", unit.file, checks[0].lineno, f"{name} всегда 0: в цикле (строка {loop.lineno}) нет {name} += 1",
                [f"Счётчик растёт рядом с тем, что он считает. После строки {where_add.lineno} допиши:",
                 f"    {pad}{source_line(unit.file, where_add.lineno).strip()}", f"    {pad}{name} += 1"],
                f"Сейчас проверка {name} == 0 верна всегда - и «ничего не найдено» печатается даже после найденного.",
                kind="counter", key=f"counter:{name}:{checks[0].lineno}", node=checks[0].left)


def chain_branches(node):
    """Ветки цепочки if/elif по одной переменной: [(ключ, тело, узел if)]."""
    out = []
    cur = node
    while isinstance(cur, ast.If) and is_choice_test(cur.test):
        out.append((cur.test.comparators[0].value, cur.body, cur))
        if len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
            cur = cur.orelse[0]
        else:
            if cur.orelse:
                out.append(("else", cur.orelse, cur))
            break
    return out


def check_branch_vars(unit):
    """МК1, главная ошибка: в пункте 4 берётся переменная, которая создаётся только в пункте 2."""
    for scope in scopes_of(unit):
        chains = menu_ifs(scope) if isinstance(scope, ast.FunctionDef) else \
            [c for c in menu_ifs(unit.tree) if inside(c, unit.parent, (ast.FunctionDef,)) is None]
        outside_assigned = None
        for chain in chains:
            branches = chain_branches(chain)
            if len(branches) < 2:
                continue
            if outside_assigned is None:
                in_chain = set()
                for _, body, _ in branches:
                    for st in body:
                        in_chain |= {id(n) for n in ast.walk(st)}
                outside_assigned = set()
                for n in scope_nodes(unit, scope):
                    if id(n) in in_chain:
                        continue
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                        outside_assigned.add(n.id)
                    if isinstance(n, ast.arg):
                        outside_assigned.add(n.arg)
                if isinstance(scope, ast.FunctionDef):
                    outside_assigned |= set(params_of(scope))
            made = {}
            for key, body, _ in branches:
                names = set()
                for st in body:
                    names |= assigned_names(ast.Module(body=[st], type_ignores=[]))
                made[key] = names
            for key, body, head in branches:
                own = made[key]
                for st in body:
                    for n in ast.walk(st):
                        if not (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)):
                            continue
                        if n.id in own or n.id in outside_assigned or hasattr(builtins, n.id):
                            continue
                        donors = [k for k, names in made.items() if k != key and n.id in names]
                        if not donors:
                            continue
                        donor = donors[0]
                        donor_body = next(b for k, b, _ in branches if k == donor)
                        origin = next((x for st2 in donor_body for x in ast.walk(st2) if isinstance(x, ast.Assign) and
                                       any(isinstance(t, ast.Name) and t.id == n.id for t in x.targets)), None)
                        fix = [f"Посчитай {n.id} здесь, из текущей записи."]
                        loop = inside(n, unit.parent, (ast.For,))
                        if origin is not None and loop is not None:
                            expr = segment(unit, origin.value)
                            adapted = adapt_to_loop(unit, expr, loop)
                            pad = " " * stmt_of(unit, n).col_offset
                            fix = [f"Посчитай {n.id} прямо здесь, из записи этого круга цикла. Над строкой "
                                   f"{stmt_of(unit, n).lineno} вставь:", f"    {pad}{n.id} = {adapted}"]
                        add(3, "✗", unit.file, n.lineno, f"{n.id} создаётся только в пункте «{donor}» (строка "
                            f"{origin.lineno if origin is not None else '?'}), а здесь пункт «{key}»", fix,
                            f"Это твоя главная ошибка (МК1: free_place). Если выбрать «{key}» первым - NameError, а иначе "
                            "число будет от другой записи.", kind="branchvar", key=f"branchvar:{n.id}:{key}", node=n)
                        own = own | {n.id}


def stmt_of(unit, node):
    cur = node
    while cur in unit.parent and not isinstance(cur, ast.stmt):
        cur = unit.parent[cur]
    return cur


def adapt_to_loop(unit, expr, loop):
    """courses[number]["amount"] в цикле for number, course in courses.items() -> course["amount"]."""
    target = loop.target
    it = loop.iter
    if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == "items" and \
            isinstance(target, ast.Tuple) and len(target.elts) == 2 and all(isinstance(e, ast.Name) for e in target.elts):
        base = segment(unit, it.func.value)
        key, value = target.elts[0].id, target.elts[1].id
        return re.sub(re.escape(base) + r"\[\s*\w+\s*\]", value, expr)
    if isinstance(target, ast.Name):
        base = segment(unit, it)
        return re.sub(re.escape(base) + r"\[\s*\w+\s*\]", f"{base}[{target.id}]", expr)
    return expr


def check_call_before_def(unit):
    """Ячейка: функция вызывается выше, чем написана, - при запуске NameError."""
    defs = {}
    for st in unit.tree.body:
        if isinstance(st, ast.FunctionDef):
            defs.setdefault(st.name, st.lineno)
    for st in unit.tree.body:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
            continue
        for n in ast.walk(st):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in defs and \
                    defs[n.func.id] > st.lineno:
                add(2, "✗", unit.file, n.lineno, f"{n.func.id}(...) вызывается выше, чем написана (def в строке "
                    f"{defs[n.func.id]})", ["Python выполняет файл сверху вниз: сначала def, потом вызов. Перенеси эту "
                                            "строку ниже функции (обычно в самый низ)."],
                    "Иначе NameError: функции ещё нет.", kind="beforedef", key=f"beforedef:{n.func.id}", node=n.func)
                return


def check_lost_result(unit, ctx):
    """Результат функции-ответа никуда не попадает: discounted(prices, 25) отдельной строкой."""
    funcs = own_functions(ctx)
    for st in ast.walk(unit.tree):
        if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)):
            continue
        fn = resolve_call(st.value, unit, ctx, funcs)
        if fn is None or fn.name.startswith(("test", "run", "main", "menu", "show", "print", "save")):
            continue
        returns_value = any(isinstance(r, ast.Return) and r.value is not None and not
                            (isinstance(r.value, ast.Constant) and isinstance(r.value.value, bool))
                            for r in own_statements(fn))
        if inside(st, unit.parent, (ast.FunctionDef,)) is not None and \
                inside(st, unit.parent, (ast.FunctionDef,)).name.startswith("test"):
            continue
        effects = side_effects(fn, own_functions(ctx))
        host = inside(st, unit.parent, (ast.FunctionDef,))
        wanted = None                   # тест РНО2: ___ = total_price(...) - ответ не положили, а дальше нужен total
        if returns_value and host is not None:
            assigned = {n.id for n in ast.walk(host) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | \
                set(params_of(host))
            later = [n.id for n in ast.walk(host) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and
                     n.lineno > st.lineno and n.id not in assigned and n.id not in funcs and
                     n.id not in dir(builtins)]
            back = [r.value.id for r in own_statements(fn) if isinstance(r, ast.Return) and isinstance(r.value, ast.Name)]
            wanted = next((x for x in back if x in later), None) or (later[0] if len(set(later)) == 1 else None)
        if wanted:
            call_text = segment(unit, st.value)
            add(2, "✗", unit.file, st.lineno, f"ответ {fn.name}(...) никуда не положен, а дальше нужен {wanted}",
                [f"{fn.name} возвращает ответ, но эта строка его выбрасывает - и {wanted} в {host.name} так и не "
                 "появляется. Ответ функции кладут в переменную:"],
                f"Python упадёт: NameError: name '{wanted}' is not defined.", kind="lost", key=f"lost:{st.lineno}",
                node=st.value, before=call_text, after=f"{wanted} = {call_text}")
            FOUND[:] = [f for f in FOUND if not (f.get("kind") in ("name", "scope", "undef") or
                                                 f.get("key", "").startswith("name:")) or
                        f"{wanted}" not in f["title"] or not (host.lineno <= (f["line"] or 0) <= host.end_lineno)]
        elif returns_value and not effects:
            show = host is None and not unit.cell is None
            add(3, "!", unit.file, st.lineno, f"результат {fn.name}(...) никуда не попадает",
                [f"{fn.name} ничего не печатает - она только возвращает ответ. Чтобы его увидеть, напечатай:" if show else
                 f"{fn.name} ничего не меняет и не печатает - она только возвращает ответ. Сохрани его в переменную "
                 "или напечатай."], kind="lost", key=f"lost:{st.lineno}", node=st.value,
                before=segment(unit, st.value), after=f"print({segment(unit, st.value)})" if show else
                f"result = {segment(unit, st.value)}")


def side_effects(fn, funcs=None, seen=None):
    """Что функция делает кроме return: печатает, спрашивает, меняет параметры, пишет файлы (и через свои
    функции, которые она вызывает)."""
    out = []
    seen = set() if seen is None else seen
    seen.add(fn.name)
    params = set(params_of(fn))
    for n in own_statements(fn):
        if isinstance(n, ast.Call):
            name = call_name(n)
            if name == "print":
                out.append("печатает")
            elif name == "input":
                out.append("спрашивает input")
            elif name == "open":                # чтение файла ("r", по умолчанию) - не побочный эффект
                mode = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else next(
                    (k.value.value for k in n.keywords if k.arg == "mode" and isinstance(k.value, ast.Constant)), "r")
                if any(ch in str(mode) for ch in "wax+"):
                    out.append("пишет файл")
            elif name.startswith(("pickle.dump", "json.dump")):
                out.append("пишет файл")
            elif isinstance(n.func, ast.Attribute) and n.func.attr in MUTATORS and isinstance(n.func.value, ast.Name) \
                    and n.func.value.id in params:
                out.append(f"меняет {n.func.value.id}")
            elif name.startswith("random."):
                out.append("случайность")
            elif funcs and isinstance(n.func, ast.Name) and n.func.id in funcs and n.func.id not in seen:
                inner = side_effects(funcs[n.func.id][0], funcs, seen)
                out += [x for x in inner if not x.startswith("меняет ")]
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.Delete)):
            targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]
            for t in targets:
                base = t
                while isinstance(base, (ast.Subscript, ast.Attribute)):
                    base = base.value
                if isinstance(base, ast.Name) and base.id in params and base is not t:
                    out.append(f"меняет {base.id}")
        if isinstance(n, ast.Global):
            out.append("меняет глобальные")
    seen = []
    for x in out:
        if x not in seen:
            seen.append(x)
    return seen


def check_loopvar_return(unit):
    """Возвращается переменная цикла, а накопитель рядом: после цикла в ней последний элемент."""
    for fn in functions_in(unit.tree):
        loops = [n for n in own_statements(fn) if isinstance(n, ast.For) and isinstance(n.target, ast.Name)]
        for r in [n for n in own_statements(fn) if isinstance(n, ast.Return) and isinstance(n.value, ast.Name)]:
            for loop in loops:
                if r.value.id != loop.target.id or loop.lineno <= r.lineno <= loop.end_lineno or r.lineno < loop.lineno:
                    continue
                accs = [n.target.id for n in ast.walk(loop) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)]
                if not accs:
                    continue
                line = source_line(unit.file, r.lineno)
                add(3, "✗", unit.file, r.lineno, f"return {r.value.id}: это переменная цикла - после цикла в ней последний "
                    "элемент", [f"Ответ копится в {accs[0]} - его и возвращай."], kind="loopvarret",
                    key=f"loopvarret:{fn.name}", node=r.value, before=line.strip(), after=f"return {accs[0]}")


BUILTIN_TRAPS = {"sum", "list", "dict", "max", "min", "len", "str", "int", "input", "print", "type", "set", "round",
                 "sorted", "range", "abs", "float"}


def check_function_overwritten(unit):
    """Лаба 11: middle = middle(text) - после этой строки middle уже не функция, а текст; следующий вызов упадёт. Внутри
    другой функции (total = total(prices)) падает сразу: Python считает total местной переменной."""
    for scope in scopes_of(unit):
        nodes = scope_nodes(unit, scope)
        local = isinstance(scope, ast.FunctionDef)
        taken = assigned_names(scope) | set(unit.top) | (set(params_of(scope)) if local else set())
        done = set()
        for st in sorted((n for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and
                          n.id in unit.funcs), key=lambda n: (n.lineno, n.col_offset)):
            name, fn = st.id, unit.funcs[st.id]
            if name in done or st.lineno < fn.lineno or local and fn is scope:
                continue
            calls = [n for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]
            if local and not calls:
                continue                        # просто местная переменная с таким именем - функцию здесь не зовут
            done.add(name)
            new = next((x for x in ("result", "answer", "value", f"my_{name}") if x not in taken), f"my_{name}")
            line = source_line(unit.file, st.lineno)
            a, b = char_col(line, st.col_offset), char_col(line, st.end_col_offset)
            after_line = line[:a] + new + line[b:]
            used = sorted({n.lineno for n in nodes if isinstance(n, ast.Name) and n.id == name and n.lineno > st.lineno and
                           isinstance(n.ctx, ast.Load) and not (isinstance(unit.parent.get(n), ast.Call) and
                                                                unit.parent[n].func is n)})
            more = f" И дальше пиши {new} вместо {name}: {plural(len(used), 'строка', 'строки', 'строки')} " \
                   f"{', '.join(map(str, used))}." if used else ""
            later = [c.lineno for c in calls if c.lineno > st.lineno]
            ret = declared_types(unit.file, fn)[1]
            up = unit.parent.get(st)
            own = isinstance(up, ast.Assign) and isinstance(up.value, ast.Call) and call_name(up.value) == name
            what = ("её ответ" + (f" ({SIG_WORD[ret]})" if ret else "")) if own else "обычная переменная"
            circle = inside(st, unit.parent, (ast.For, ast.While))
            again = circle is not None and any(circle.lineno <= c.lineno <= circle.end_lineno for c in calls)
            if local:
                why = f"В {scope.name} есть своя переменная {name}, поэтому Python ищет в ней и саму функцию - и падает: " \
                      f"UnboundLocalError."
                EXPLAINED.update((unit.file, c.lineno) for c in calls)
            elif later:
                why = f"После этой строки {name} - уже не функция, а {what}. Вызов в строке {later[0]} упадёт: " \
                      "TypeError: object is not callable."
                EXPLAINED.update((unit.file, n) for n in later)
            elif again:
                why = f"После этой строки {name} - уже не функция, а {what}. На втором круге цикла вызов {name}(...) " \
                      "упадёт: TypeError: object is not callable."
                EXPLAINED.update((unit.file, c.lineno) for c in calls)
            else:
                why = f"После этой строки {name} - уже не функция, а {what}. Вызови {name}(...) ещё раз, хоть в " \
                      "консоли, - будет TypeError: object is not callable."
            add(2 if local or later or again else 3, "✗", unit.file, st.lineno,
                f"переменная {name} называется так же, как функция {name}, и затирает её",
                [f"Назови переменную по-другому, например {new}.{more}"], why, kind="funcvar", key=f"funcvar:{name}",
                node=st, before=line.strip(), after=after_line.strip())


def check_function_printed(unit):
    """print(f"Середина: {middle}") - печатается сама функция (<function middle at 0x...>), а не её ответ. Так выходит,
    если после result = middle(text) забыли поменять имя в print."""
    for scope in scopes_of(unit):
        nodes = scope_nodes(unit, scope)
        own = assigned_names(scope) - set(unit.funcs) if scope is unit.tree else assigned_names(scope) | set(params_of(scope))
        stored = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        for call in [n for n in nodes if isinstance(n, ast.Call) and call_name(n) == "print"]:
            shown = [a for a in call.args if isinstance(a, ast.Name)] + \
                [v.value for a in call.args if isinstance(a, ast.JoinedStr) for v in a.values
                 if isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name)]
            for x in shown:
                name = x.id
                if name not in unit.funcs or name in own or name in stored:
                    continue
                made = [a for a in nodes if isinstance(a, ast.Assign) and a.lineno < call.lineno and
                        isinstance(a.value, ast.Call) and call_name(a.value) == name and len(a.targets) == 1 and
                        isinstance(a.targets[0], ast.Name)]
                line = source_line(unit.file, call.lineno)
                before = after = None
                if made:
                    var = max(made, key=lambda a: a.lineno).targets[0].id
                    fix = [f"Ответ функции лежит в {var} (строка {max(a.lineno for a in made)}) - его и печатай:"]
                    fixed = re.sub(r"\{\s*" + name + r"(?=\s*[}:!=])", "{" + var, line)
                    if fixed == line:
                        fixed = re.sub(r"(?<![\w.'\"])" + name + r"(?=\s*[,)])", var, line)
                    before, after = (line.strip(), fixed.strip()) if fixed != line else (None, None)
                else:
                    args = ", ".join(params_of(unit.funcs[name]))
                    fix = [f"{name} без скобок - это сама функция. Чтобы получить ответ, её вызывают: {name}({args})."]
                add(2, "✗", unit.file, call.lineno, f"печатается сама функция {name}, а не её ответ", fix,
                    f"На экране будет что-то вроде <function {name} at 0x...>.", kind="funcprint",
                    key=f"funcprint:{call.lineno}:{name}", span=text_span(unit.file, call.lineno, name), before=before,
                    after=after)


def check_shadow(unit):
    """sum = 0, а потом sum(...) - TypeError."""
    for scope in scopes_of(unit):
        nodes = scope_nodes(unit, scope)
        stores = {n.id: n for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id in BUILTIN_TRAPS}
        if isinstance(scope, ast.FunctionDef):
            for p in params_of(scope):
                if p in BUILTIN_TRAPS:
                    stores.setdefault(p, scope)
        for name, store in stores.items():
            calls = [n for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]
            if calls:
                add(2, "✗", unit.file, getattr(store, "lineno", calls[0].lineno), f"переменная называется {name} - так же, "
                    f"как встроенная функция {name}(), а она ещё нужна (строка {calls[0].lineno})",
                    [f"Переименуй переменную, например {name}_value или total: после {name} = ... вызов {name}(...) "
                     "ломается."], "Будет TypeError: object is not callable.", kind="shadow", key=f"shadow:{name}",
                    node=store if hasattr(store, "col_offset") and not isinstance(store, ast.FunctionDef) else None)


def check_missing_f(unit):
    """print("Сумма: {total}") без f - фигурные скобки напечатаются как есть."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Call) and call_name(node) in ("print", "input")):
            continue
        for arg in node.args:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and re.search(r"\{[A-Za-z_][\w.\[\]'\"]*\}",
                                                                                          arg.value):
                fn = inside(node, unit.parent, (ast.FunctionDef,))
                names = (assigned_names(fn) | set(params_of(fn))) if fn else unit.top
                inner = re.findall(r"\{([A-Za-z_]\w*)", arg.value)
                if inner and any(i in names for i in inner):
                    line = source_line(unit.file, node.lineno)
                    seg = segment(unit, arg)
                    add(3, "✗", unit.file, node.lineno, "в тексте {...}, но перед кавычкой нет f",
                        ["Без f Python печатает фигурные скобки как есть. Поставь f перед кавычкой."],
                        kind="nof", key=f"nof:{node.lineno}", node=arg, before=line.strip(),
                        after=line.strip().replace(seg, "f" + seg, 1))


def check_missing_f_url(unit):
    """requests.get("https://.../de/{code}") без f - сайт получит сами фигурные скобки (РНО2, задача 7)."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str) and re.match(r"https?://", node.value)) or \
                isinstance(unit.parent.get(node), (ast.JoinedStr, ast.Attribute, ast.Expr)) or \
                node.lineno != node.end_lineno:
            continue
        fn = inside(node, unit.parent, (ast.FunctionDef,))
        names = (assigned_names(fn) | set(params_of(fn))) if fn else unit.top
        inner = [x for x in re.findall(r"\{([A-Za-z_]\w*)\}", node.value) if x in names]
        if inner:
            line = source_line(unit.file, node.lineno)
            k = char_col(line, node.col_offset)
            add(2, "✗", unit.file, node.lineno, f"в адресе {{{inner[0]}}}, но перед кавычкой нет f",
                [f"Без f сайт получает сами фигурные скобки, а не значение {inner[0]}. Поставь f перед кавычкой:"],
                "Такого адреса у сайта нет.", kind="nof", key=f"nof:{node.lineno}", node=node, before=line.strip(),
                after=(line[:k] + "f" + line[k:]).strip())


def check_print_return(unit):
    """return print(...) - функция вернёт None."""
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Call) and call_name(node.value) == "print":
            line = source_line(unit.file, node.lineno)
            inner = segment(unit, node.value.args[0]) if node.value.args else "..."
            add(3, "✗", unit.file, node.lineno, "return print(...) возвращает None",
                ["print только показывает, его результат - None. Функция-ответ возвращает само значение."],
                kind="retprint", node=node.value, before=line.strip(), after=f"return {inner}")


def check_compare_statement(unit):
    """kurt == Person("Курт", 20) отдельной строкой: сравнение вместо присваивания, и дальше имени нет."""
    for st in [n for n in ast.walk(unit.tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Compare)]:
        c = st.value
        if len(c.ops) != 1 or not isinstance(c.ops[0], ast.Eq) or not isinstance(c.left, (ast.Name, ast.Attribute, ast.Subscript)) or \
                (unit.file, st.lineno, "==") in CLASS_SPOTS:
            continue
        line = source_line(unit.file, st.lineno)
        name = segment(unit, c.left)
        add(2, "✗", unit.file, st.lineno, "== сравнивает, а не записывает", [f"Чтобы положить значение в {name}, нужен один знак =:"],
            f"Сейчас строка сравнила и забыла, а {name} не изменилось.", kind="eqstmt", key=f"eqstmt:{st.lineno}", node=st, before=line.strip(),
            after=line.replace("==", "=", 1).strip())
        if isinstance(c.left, ast.Name):        # все «имя нигде не задано» дальше - следствие
            CLASS_SPOTS.update((unit.file, n.lineno, n.id) for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and n.id == c.left.id)


METHOD_WORDS = {"items", "values", "keys", "append", "split", "upper", "lower", "strip", "sort", "copy", "isdigit"}


def check_no_brackets(unit):
    """events.items, text.upper без скобок; command = input; просто print: ничего не вызвано."""
    own = {a for cls in ast.walk(unit.tree) if isinstance(cls, ast.ClassDef) for a in list(attrs_of(cls)) + list(methods_of(cls))}
    for n in ast.walk(unit.tree):
        up = unit.parent.get(n)
        if isinstance(up, ast.Call) and up.func is n:
            continue
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load) and n.attr in METHOD_WORDS - own and \
                not isinstance(up, ast.keyword) and not (isinstance(n.value, ast.Name) and (
                    n.value.id in STDLIB_NAMES or n.value.id in ("str", "list", "dict", "set"))):      # key=str.lower - так и надо
            if any(f["key"].startswith(f"nobrackets:{n.lineno}:") and f["file"] == unit.file for f in FOUND):
                continue                        # passwort.lower == login.lower: обе правки уже в одном «Стало»
            before = after = None
            if n.attr != "append":              # все такие места строки сразу
                line = source_line(unit.file, n.lineno)
                fixed = re.sub(r"\.(%s)\b(?!\s*\()" % "|".join(sorted(METHOD_WORDS - own - {"append"})), r".\1()", line)
                before, after = line.strip(), fixed.strip()
            add(2, "✗", unit.file, n.lineno, f".{n.attr} не вызван: нет скобок",
                [f"Без скобок это сам метод, он ничего не делает и ответа не даёт. Скобки нужны, даже если в них пусто" +
                 (":" if after else ".")], kind="nobrackets", key=f"nobrackets:{n.lineno}:{n.attr}", node=n, before=before, after=after)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id == "input" and "input" not in unit.top and \
                not isinstance(up, (ast.Attribute, ast.keyword)):
            add(2, "✗", unit.file, n.lineno, "input без скобок ничего не спрашивает",
                ["Функцию вызывают скобки, а в них - вопрос: input(\"...\")."], kind="nobrackets", key=f"nobrackets:{n.lineno}:input", node=n)
        elif isinstance(n, ast.Name) and n.id == "print" and isinstance(up, ast.Expr):
            add(2, "✗", unit.file, n.lineno, "print без скобок ничего не печатает", ["Напиши в скобках, что напечатать: print(...)."],
                kind="nobrackets", key=f"nobrackets:{n.lineno}:print", node=n)


def check_number_vs_text(unit):
    """command = int(input(...)), а дальше if command == "1": - число с текстом не равно никогда, ни один пункт меню не сработает."""
    for scope in scopes_of(unit):
        nodes = scope_nodes(unit, scope)
        made = {}
        for n in nodes:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                made.setdefault(n.targets[0].id, []).append(n)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and not isinstance(unit.parent.get(n), ast.Assign):
                made.setdefault(n.id, []).append(None)
        for name, places in made.items():
            if any(p is None or not (isinstance(p.value, ast.Call) and call_name(p.value) == "int" and len(p.value.args) == 1 and
                                     is_input_call(p.value.args[0])) for p in places):
                continue
            tests = [c for c in nodes if isinstance(c, ast.Compare) and len(c.ops) == 1 and isinstance(c.ops[0], (ast.Eq, ast.NotEq)) and
                     isinstance(c.left, ast.Name) and c.left.id == name]
            texts = [c for c in tests if isinstance(c.comparators[0], ast.Constant) and isinstance(c.comparators[0].value, str)]
            if not texts:
                continue
            st, first = places[0], min(texts, key=lambda c: c.lineno)
            line = source_line(unit.file, st.lineno)
            inner = segment(unit, st.value.args[0])
            whole = len(texts) == len(tests)
            text = first.comparators[0].value
            if whole and inner and len(places) == 1:
                add(2, "✗", unit.file, st.lineno, f"{name} - число, а сравнивают его с текстом \"{text}\"",
                    [f"int(...) делает из ввода число, а \"{text}\" в кавычках - текст. Число и текст не равны никогда, поэтому ни одно "
                     f"условие с {name} не сработает. Для выбора команды число не нужно - убери int:"],
                    f"Сравнение - в строке {first.lineno}.", kind="inttext", key=f"inttext:{name}", node=st.value, before=line.strip(),
                    after=line.replace(segment(unit, st.value), inner, 1).strip())
            else:
                row = source_line(unit.file, first.lineno)
                add(2, "✗", unit.file, first.lineno, f"{name} - число, а \"{text}\" в кавычках - текст",
                    ["Число и текст не равны никогда. Сравнивай с числом, без кавычек:"], f"int(...) стоит в строке {st.lineno}.", kind="inttext",
                    key=f"inttext:{name}", node=first, before=row.strip(),
                    after=row.replace(segment(unit, first), segment(unit, first).replace(segment(unit, first.comparators[0]), text), 1).strip())


def check_load_returns(unit):
    """Лаба 9: прочитал из файла, а в конце return начальные данные - после перезапуска всё «пропадает»."""
    for fn in functions_in(unit.tree):
        loads = [n for n in own_statements(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                 and call_name(n.value) in ("pickle.load", "json.load")]
        if not loads or not fn.body or not isinstance(fn.body[-1], ast.Return) or fn.body[-1].value is None:
            continue
        derived = {t.id for n in loads for t in n.targets if isinstance(t, ast.Name)}
        changed = True
        while changed:             # что собрано из прочитанного: присваивание, цикл по нему (for number, record in
            changed = False        # data.items(): students[int(number)] = record), append / update с ним
            for n in own_statements(fn):
                if isinstance(n, (ast.For, ast.comprehension)) and names_loaded(n.iter) & derived:
                    targets = [n.target]
                elif isinstance(n, ast.Assign) and names_loaded(n.value) & derived:
                    targets = n.targets
                elif isinstance(n, ast.AugAssign) and names_loaded(n.value) & derived:
                    targets = [n.target]
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and \
                        isinstance(n.func.value, ast.Name) and any(names_loaded(a) & derived for a in n.args):
                    targets = [n.func.value]
                else:
                    continue
                for t in targets:
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name) and x.id not in derived:
                            derived.add(x.id)
                            changed = True
        last = fn.body[-1]
        if names_loaded(last.value) & derived:
            continue
        line = source_line(unit.file, last.lineno)
        loaded = [t.id for n in loads for t in n.targets if isinstance(t, ast.Name)]
        pad = " " * last.col_offset
        add(3, "✗", unit.file, last.lineno, f"{fn.name} в конце возвращает не то, что прочитано из файла",
            [f"Прочитанное лежит в {', '.join(sorted(derived))}, а return отдаёт {segment(unit, last.value)}. Верни "
             "прочитанное."], "Тогда после перезапуска программа каждый раз начинает с начальных данных - будто файла "
                              "нет. Так было в лабе 9.", kind="loadret", key=f"loadret:{fn.name}", node=last.value,
            before=line.strip(), after=f"return {loaded[0]}" if loaded else None)


def check_text_fields(unit):
    """МК2: seats = input(...) кладут в запись, а потом show["seats"] - show["sold"] - TypeError."""
    text_fields = {}
    for fn in scopes_of(unit):
        nodes = scope_nodes(unit, fn)
        text_vars = {n.targets[0].id: n for n in nodes if isinstance(n, ast.Assign) and len(n.targets) == 1 and
                     isinstance(n.targets[0], ast.Name) and is_input_call(n.value)}
        for d in [n for n in nodes if isinstance(n, ast.Dict)]:
            for k, v in zip(d.keys, d.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str) and isinstance(v, ast.Name) and \
                        v.id in text_vars:
                    text_fields.setdefault(k.value, text_vars[v.id])
    if not text_fields:
        return
    for node in ast.walk(unit.tree):
        sides = []
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Div, ast.FloorDiv, ast.Mod)):
            sides = [node.left, node.right]
        elif isinstance(node, ast.Compare) and any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
            sides = [node.left] + node.comparators
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, (ast.Add, ast.Sub)):
            sides = [node.target]
        for side in sides:
            if isinstance(side, ast.Subscript) and isinstance(side.slice, ast.Constant) and \
                    side.slice.value in text_fields:
                origin = text_fields.pop(side.slice.value)
                name = origin.targets[0].id
                line = source_line(unit.file, origin.lineno)
                prompt = origin.value
                while isinstance(prompt, ast.Call) and isinstance(prompt.func, ast.Attribute):
                    prompt = prompt.func.value
                text = segment(unit, prompt.args[0]) if prompt.args else '"..."'
                m = re.search(r"\b((?:\w+\.)?)read_int\(", unit.source)
                if m or "read_int" in unit.funcs:
                    fix = ["Число переводят сразу, при вводе - через read_int (она переспросит, если ввели не число):"]
                    after = f"{name} = {m.group(1) if m else ''}read_int({text})"
                else:
                    fix = ["Число переводят сразу, при вводе:"]
                    after = f"{name} = int(input({text}))"
                add(2, "✗", unit.file, origin.lineno, f"{name} - текст из input(), а в строке {node.lineno} с полем "
                    f"\"{side.slice.value}\" считают как с числом", fix,
                    "Падает не здесь, а позже - в строке, где считают: TypeError. Такую ошибку трудно найти.",
                    kind="textfield", key=f"textfield:{side.slice.value}", node=origin.value, before=line.strip(),
                    after=after)
                break


def request_names(fn, call):
    """Имена, от которых зависит запрос: в адресе, в params= и в переменных, из которых их собрали."""
    names, seen = names_loaded(call), set()
    while names - seen:
        for x in list(names - seen):
            seen.add(x)
            for a in own_statements(fn):
                if isinstance(a, ast.Assign) and a.lineno <= call.lineno and any(
                        isinstance(t, ast.Name) and t.id == x or isinstance(t, ast.Subscript) and
                        isinstance(t.value, ast.Name) and t.value.id == x for t in a.targets):
                    names |= names_loaded(a.value)
                elif isinstance(a, (ast.AugAssign, ast.AnnAssign)) and a.value is not None and a.lineno <= call.lineno and \
                        isinstance(a.target, ast.Name) and a.target.id == x:
                    names |= names_loaded(a.value)              # address += code
                elif isinstance(a, ast.Call) and isinstance(a.func, ast.Attribute) and a.lineno <= call.lineno and \
                        isinstance(a.func.value, ast.Name) and a.func.value.id == x and x != "requests":
                    names |= names_loaded(a)                    # params.update({"name": name})
    return names


def outer_values(unit, fn, names):
    """Имена запроса, значение которых приходит снаружи и может меняться: переменная цикла программы вместо параметра.
    Готовые константы (ADDRESS = "https://...") и модули сюда не входят."""
    fixed = {t.id for a in unit.tree.body if isinstance(a, ast.Assign) and not names_loaded(a.value) for t in a.targets
             if isinstance(t, ast.Name)}
    modules = {(a.asname or a.name).split(".")[0] for n in ast.walk(unit.tree)
               if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    looped = {n.id for st in ast.walk(unit.tree) if isinstance(st, ast.For) for n in ast.walk(st.target)
              if isinstance(n, ast.Name)}
    return names - set(params_of(fn)) - assigned_names(fn) - modules - (fixed - looped) - set(dir(builtins))


SITE_KEYS = {"agify.io": ["name"], "genderize.io": ["name"], "nationalize.io": ["name"],
             "frankfurter.": ["amount", "from", "to"]}       # как параметры называются у сайта (листы РНО2 и PL3)
PATH_SITES = ("zippopotam.",)                                # значение стоит прямо в адресе


def request_url(unit, fn, call):
    """Адрес запроса и узел этой строки, если её можно править (она в этой же функции). Не нашли - ("", None)."""
    node, mine = call.args[0], True
    if isinstance(node, ast.Name):
        made = [a.value for a in own_statements(fn) if isinstance(a, ast.Assign) and a.lineno <= call.lineno and
                isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id]
        mine = bool(made)
        made = made or [a.value for a in unit.tree.body if isinstance(a, ast.Assign) and
                        isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id]
        node = made[-1] if made else node
    parts = node.values if isinstance(node, ast.JoinedStr) else [node]
    if parts and all(isinstance(v, ast.Constant) and isinstance(v.value, str) for v in parts):
        return "".join(v.value for v in parts), node if mine else None
    return "", None


def request_dict(fn, call):
    """Словарь params запроса: прямо в вызове или в переменной этой же функции. (есть ли params, узел словаря)."""
    node = next((k.value for k in call.keywords if k.arg == "params"), call.args[1] if len(call.args) > 1 else None)
    given = node is not None
    if isinstance(node, ast.Name):
        made = [a.value for a in own_statements(fn) if isinstance(a, ast.Assign) and a.lineno <= call.lineno and
                isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id]
        node = made[-1] if made else None
    return given, node if isinstance(node, ast.Dict) else None


def request_edit(unit, fn, call, idle):
    """Готовая правка запроса, в который не попали параметры idle: (пояснение, узел, было, стало). Имена параметров у
    сайта известны не всегда - тогда только пояснение: неверное «Стало» хуже, чем никакого."""
    url, node = request_url(unit, fn, call)
    one = len(idle) == 1
    both = " и ".join(idle)
    came = f"{both} {'пришло' if one else 'пришли'} в функцию {fn.name}, но в запросе {'его' if one else 'их'} нет. "
    vague = (came + "Посмотри в условии, где у сайта это значение: в params (в кавычках - имя, как у сайта) или прямо в "
             "адресе (f-строка).", call, None, None)
    keys = next((k for site, k in SITE_KEYS.items() if site in url), [])
    names = {x: x if x in keys else keys[0] if len(keys) == 1 and one else None for x in idle}    # amount -> "amount"

    def spliced(n, text):
        """Строка кода, в которой узел n заменён на text: (было, стало)."""
        line = source_line(unit.file, n.lineno)
        return line.strip(), (line[:char_col(line, n.col_offset)] + text + line[char_col(line, n.end_col_offset):]).strip()

    quoted_url = re.fullmatch(r"[fF]?([\"'])(.*)\1", segment(unit, node)) if node is not None else None
    if any(site in url for site in PATH_SITES) and one:
        if quoted_url is None or node.lineno != node.end_lineno or "?" in url:
            return vague
        body = quoted_url.group(2)
        last = body.rsplit("/", 1)[1]
        body = body + ("" if body.endswith("/") else "/") if not last.isdigit() else body[:-len(last)]
        before, after = spliced(node, f"f{quoted_url.group(1)}{body}{{{idle[0]}}}{quoted_url.group(1)}")
        return (came + "У этого сайта значение стоит прямо в адресе: поставь f перед кавычками, а в адрес - "
                f"{{{idle[0]}}}:", node, before, after)
    given, known = request_dict(fn, call)
    if None in names.values():
        return vague
    if "?" in url:
        if quoted_url is None or node.lineno != node.end_lineno or given:
            return vague
        body = quoted_url.group(2)
        for x, key in names.items():
            body, n = re.subn(rf"([?&]{key}=)[^&]*", rf"\g<1>{{{x}}}", body)
            if n != 1:
                return vague
        before, after = spliced(node, f"f{quoted_url.group(1)}{body}{quoted_url.group(1)}")
        return (f"В адресе стоят готовые значения, а {both} из функции {fn.name} там нет. Поставь f перед кавычками, а вместо "
                f"{'значения - имя' if one else 'значений - имена'} в фигурных скобках:", node, before, after)
    if given:
        if known is None or known.lineno != known.end_lineno or None in known.keys:
            return vague
        pairs = [(segment(unit, k), segment(unit, v), k.value if isinstance(k, ast.Constant) else None)
                 for k, v in zip(known.keys, known.values)]
        back = {key: x for x, key in names.items()}
        items = [f"{k}: {back.pop(key) if key in back else v}" for k, v, key in pairs]
        items += [f'"{key}": {x}' for key, x in back.items()]
        before, after = spliced(known, "{" + ", ".join(items) + "}")
        return (f"В params этого запроса нет {both} из функции {fn.name}. Поставь туда "
                f"{'свою переменную' if one else 'свои переменные'}:", known, before, after)
    if call.args[0].lineno != call.args[0].end_lineno:
        return vague
    back = {key: x for x, key in names.items()}
    items = [f'"{key}": {back[key]}' if key in back else '"from": "EUR"' for key in keys if key in back or key == "from"]
    before, after = spliced(call.args[0], segment(unit, call.args[0]) + ", params={" + ", ".join(items) + "}")
    return (came + f"Сайт узнаёт {'о нём' if one else 'о них'} из params: в кавычках - имя, как у сайта в условии, после "
            "двоеточия - твоя переменная:", call, before, after)


def check_request_ignores_params(unit):
    """РНО2, задача 8: convert(amount, to), а requests.get(адрес) их не получает - сайт каждый раз отвечает одно и то же
    (на frankfurter.dev - курсы всех валют для 1 евро). Если параметр нужен потом (взять все курсы и выбрать rates[to]),
    это верный способ - молчим; находка - когда какой-то параметр не используется вообще нигде или у сайта он один
    (имя, индекс): без него ответ не может быть верным."""
    for fn in unit.funcs.values():
        calls = [n for n in own_statements(fn) if isinstance(n, ast.Call) and call_name(n) == "requests.get"]
        names = request_names(fn, calls[0]) if len(calls) == 1 and calls[0].args else set()
        if not names or names & set(params_of(fn)) or outer_values(unit, fn, names):
            continue
        used, url = names_loaded(fn), request_url(unit, fn, calls[0])[0]
        given = [a.arg for a in fn.args.args if a.arg not in ("self", "timeout", "url", "address", "adresse") and
                 not a.arg.startswith("_")]
        idle = [x for x in given if x not in used]
        if len(given) == 1 and any(site in url for site in PATH_SITES + tuple(k for k, v in SITE_KEYS.items() if len(v) == 1)):
            idle = given
        elif idle and "frankfurter." in url:            # amount забыли, а to стоит только в rates[to]: сайту нужны оба
            idle = [x for x in given if x in idle or x == "to"]
        if not idle or any(f"{{{x}}}" in str(n.value) for x in idle for n in ast.walk(fn) if isinstance(n, ast.Constant)):
            continue                    # {code} в адресе есть, а f перед кавычками забыта - об этом своя находка
        text, node, before, after = request_edit(unit, fn, calls[0], idle)
        add(2, "✗", unit.file, node.lineno, f"сайт не получает {' и '.join(idle)}: запрос всегда один и тот же", [text],
            "Поэтому и ответ сайта всегда одинаковый.", kind="reqparams", key=f"reqparams:{fn.name}", node=node,
            before=before, after=after)


def check_unused_params(unit):
    """РНО2 (переделанный шаблон): в функцию пришла оценка, а в запись пишут "in Arbeit" - параметр пропал."""
    for fn in functions_in(unit.tree):
        if fn.name.startswith("test") or fn.name in ("main", "__init__") or is_helper(fn.name):
            continue
        body = [s for s in fn.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
        if not body or all(isinstance(s, ast.Pass) for s in body):
            continue
        if any(isinstance(s, ast.Raise) and "NotImplemented" in unparse(s) for s in body):
            continue
        used = names_loaded(fn)
        known = set(params_of(fn)) | assigned_names(fn) | unit.top | set(dir(builtins)) | \
            {a.asname or a.name.split(".")[0] for n in ast.walk(unit.tree) if isinstance(n, (ast.Import, ast.ImportFrom))
             for a in n.names}
        if used - known:
            continue                    # в функции есть неизвестное имя: его находка подскажет, какой параметр взять
        for arg in fn.args.args:
            name = arg.arg
            if name in ("self", "cls") or name.startswith("_") or name in used or any(
                    f["key"] == f"reqparams:{fn.name}" and f["file"] == unit.file for f in FOUND) or any(
                    isinstance(c, ast.Constant) and f"{{{name}" in str(c.value) for c in ast.walk(fn)):
                continue                # про запрос без параметра или {name} без f уже сказано
            consts = [s for s in own_statements(fn) if isinstance(s, ast.Assign) and len(s.targets) == 1 and
                      isinstance(s.targets[0], ast.Subscript) and isinstance(s.value, ast.Constant) and
                      isinstance(s.value.value, str)]
            before = after = None
            fix = [f"Значение {name} пришло в функцию {fn.name} и нигде не используется. Используй его там, где оно "
                   f"нужно по заданию, или убери {name} из def и из вызова."]
            scalar = not name.endswith("s") and guess_type(name) not in ("dict", "list", "set")
            if len(consts) == 1 and scalar:
                st = consts[0]
                line = source_line(unit.file, st.lineno).strip()
                before = line
                after = line.replace(segment(unit, st.value), name, 1)
                fix = [f"Значение {name} пришло и пропало, а в запись пишется постоянный текст "
                       f"{segment(unit, st.value)}. Похоже, записать нужно {name}:"]
            add(3, "!", unit.file, arg.lineno, f"параметр {name} в функции {fn.name} не используется", fix,
                "Так бывает, когда кусок шаблона переделали под другой смысл, а новое значение подключить забыли.",
                kind="unusedparam", key=f"unusedparam:{fn.name}:{name}", node=arg, before=before, after=after)


def check_guard_and(unit):
    """«Если поля нет И поле не того типа»: при первой части вторая падает. Здесь нужно or (стресс-тест, РНО2)."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And) and len(node.values) >= 2):
            continue
        first, rest = node.values[0], node.values[1:]
        used = None
        if isinstance(first, ast.Compare) and len(first.ops) == 1 and isinstance(first.ops[0], ast.NotIn):
            key, data = segment(unit, first.left), segment(unit, first.comparators[0])
            used = next((n for r in rest for n in ast.walk(r) if isinstance(n, ast.Subscript) and
                         segment(unit, n.value) == data and segment(unit, n.slice) == key), None)
            why = f"если {key} нет в {data}, то {segment(unit, used) if used else ''} упадёт с KeyError"
        elif isinstance(first, ast.Compare) and len(first.ops) == 1 and \
                isinstance(first.ops[0], (ast.Is, ast.Eq)) and isinstance(first.comparators[0], ast.Constant) and \
                first.comparators[0].value in (None, ""):
            x = segment(unit, first.left)
            used = next((n for r in rest for n in ast.walk(r) if
                         (isinstance(n, ast.Subscript) and (segment(unit, n.slice) == x or segment(unit, n.value) == x))
                         or (isinstance(n, ast.Attribute) and segment(unit, n.value) == x)), None)
            empty = "None" if first.comparators[0].value is None else "пусто"
            why = f"если {x} = {empty}, то {segment(unit, used) if used else ''} упадёт"
        if used is None:
            continue
        text = segment(unit, node)
        line = source_line(unit.file, node.lineno)
        after = line.strip().replace(text, text.replace(" and ", " or ", 1), 1) if len(node.values) == 2 else None
        add(2, "✗", unit.file, node.lineno, f"в условии and: {why}",
            ["С and вторая часть проверяется, только когда первая верна - как раз тогда, когда она и падает. "
             "С or вторая часть проверяется, только если первая неверна:"],
            "Так пишут проверку «плохая запись»: нет поля ИЛИ поле не того типа.", kind="guardand",
            key=f"guardand:{node.lineno}", node=used, before=line.strip() if after else None, after=after)


def check_eq_contradiction(unit):
    """language == "английский" and language == "english" - одно значение не равно двум разным: условие всегда False."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And)):
            continue
        seen = {}
        for v in node.values:
            if isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq) and \
                    isinstance(v.comparators[0], ast.Constant):
                x = segment(unit, v.left)
                if x in seen and seen[x] != v.comparators[0].value:
                    a, b = seen[x], v.comparators[0].value
                    line = source_line(unit.file, node.lineno)
                    text = segment(unit, node)
                    pair = f"{segment(unit, v.left)} == {a!r} and {segment(unit, v.left)} == {b!r}"
                    add(3, "✗", unit.file, node.lineno, f"{x} не может быть одновременно {a!r} и {b!r} - условие никогда "
                        "не верно", ["Если подходит любое из значений - соединяй через or:"],
                        "Так ветка никогда не выполнится.", kind="eqand", key=f"eqand:{node.lineno}", node=v,
                        before=line.strip(), after=line.strip().replace(text, text.replace(" and ", " or ")) if
                        all(isinstance(w, ast.Compare) for w in node.values) else None)
                    break
                seen.setdefault(x, v.comparators[0].value)


def check_aug_without_init(unit):
    """count += 1, а count = 0 перед циклом нет: UnboundLocalError (стресс-тест, лаба 10)."""
    for fn in functions_in(unit.tree):
        glob = {g for n in ast.walk(fn) if isinstance(n, (ast.Global, ast.Nonlocal)) for g in n.names}
        params = set(params_of(fn))
        stores = {}
        for n in own_statements(fn):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and not isinstance(unit.parent.get(n),
                                                                                           ast.AugAssign):
                stores.setdefault(n.id, []).append(n.lineno)
            elif isinstance(n, (ast.For, ast.comprehension)):
                for t in ast.walk(n.target):
                    if isinstance(t, ast.Name):
                        stores.setdefault(t.id, []).append(n.lineno if hasattr(n, "lineno") else 0)
        reported = set()
        for n in sorted((x for x in own_statements(fn) if isinstance(x, ast.AugAssign) and isinstance(x.target, ast.Name)),
                        key=lambda x: x.lineno):
            name = n.target.id
            if name in params or name in glob or name in reported or any(l < n.lineno for l in stores.get(name, [])):
                continue
            reported.add(name)
            loop = None
            cur = inside(n, unit.parent, (ast.For, ast.While))
            while cur is not None and inside(cur, unit.parent, (ast.FunctionDef,)) is fn:
                loop = cur
                cur = inside(cur, unit.parent, (ast.For, ast.While))
            if param_instead(unit, fn, n, name):
                continue
            start = "\"\"" if isinstance(n.value, ast.Constant) and isinstance(n.value.value, str) else \
                "[]" if isinstance(n.value, (ast.List, ast.ListComp)) else "0"
            where = loop if loop is not None else n
            pad = " " * where.col_offset
            add(2, "✗", unit.file, n.lineno, f"{name} {OPS_AUG.get(type(n.op), '+=')} ..., а {name} до этого нигде не задан",
                [f"Начальное значение задают один раз{' перед циклом (строка ' + str(loop.lineno) + ')' if loop else ''}:",
                 f"    {pad}{name} = {start}"], "Python упадёт: UnboundLocalError.", kind="noinit",
                key=f"noinit:{fn.name}:{name}", node=n.target)


OPS_AUG = {ast.Add: "+=", ast.Sub: "-=", ast.Mult: "*=", ast.Div: "/=", ast.FloorDiv: "//="}


def param_instead(unit, fn, aug, name):
    """def quersumme(zahl): ... while n > 0: ... n //= 10 - n не задан, а параметр zahl не используется: это одно и то же
    число, просто названо по-разному (его конспект 17.12). Тогда не «n = 0 перед циклом» (функция вернёт 0), а «пиши
    zahl». Только если число здесь «расходуют» (//=, -=, /=, %=, или n в условии while), а не копят, как счётчик."""
    loaded = names_loaded(fn)
    unused = [p for p in params_of(fn) if p not in loaded and p not in ("self", "cls")]
    if len(unused) != 1:
        return False
    param = unused[0]
    if param.endswith("s") or guess_type(param) in ("dict", "list", "set", "str"):
        return False
    spent = type(aug.op) in (ast.FloorDiv, ast.Div, ast.Mod, ast.Sub) or any(
        isinstance(w, ast.While) and name in names_loaded(w.test) for w in ast.walk(fn))
    if not spent:
        return False
    rows = sorted({x.lineno for x in ast.walk(fn) if isinstance(x, ast.Name) and x.id == name})
    doc = ast.get_docstring(fn) or ""
    arg = next(a for a in fn.args.args if a.arg == param)
    if re.search(r"\b" + re.escape(param) + r"\b", doc) or len(rows) == 1:
        # имя параметра уже в спецификации - меняем имя внутри функции
        new_rows = [re.sub(r"(?<![\w.'\"])" + re.escape(name) + r"\b", param, source_line(unit.file, r)) for r in rows]
        fix = [f"Число пришло в функцию параметром {param} (строка {arg.lineno}), а внутри ты пишешь {name} - его в "
               f"функции нет. Это одно и то же число: пиши {param} вместо {name} "
               f"({plural(len(rows), 'строка', 'строки', 'строк')} {', '.join(map(str, rows))}):"]
        fix += ["    " + r.rstrip() for r in new_rows]
        before = after = None
    else:
        def_line = source_line(unit.file, arg.lineno)
        col = char_col(def_line, arg.col_offset)
        fix = [f"Число пришло в функцию параметром {param}, а внутри ты везде пишешь {name}. Это одно и то же число - "
               f"назови параметр так же, как внутри (одно слово в строке {arg.lineno}):"]
        before, after = def_line.strip(), (def_line[:col] + name + def_line[col + len(param):]).strip()
    add(2, "✗", unit.file, aug.lineno, f"{name} в функции {fn.name} нигде не задан, а параметр {param} не используется",
        fix, "Сейчас функция упадёт: UnboundLocalError. А «начальное значение» тут не поможет: вместо пришедшего числа "
        "функция считала бы с нуля.", kind="paramname", key=f"paramname:{fn.name}:{name}", node=aug.target,
        before=before, after=after)
    FOUND[:] = [f for f in FOUND if f.get("key") != f"unusedparam:{fn.name}:{param}"]
    return True


def check_global_from_own_result(unit):
    """def primes_up_to(n): primes.append(...) ... ; primes = primes_up_to(30) - список внутри не создан."""
    top_from = {}
    for st in unit.tree.body:
        if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Name):
            for t in st.targets:
                if isinstance(t, ast.Name):
                    top_from.setdefault(t.id, set()).add(st.value.func.id)
    for fn in functions_in(unit.tree):
        local = assigned_names(fn) | set(params_of(fn))
        for n in own_statements(fn):
            target = None
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and \
                    n.func.attr in ("append", "add", "extend", "insert", "update"):
                target = n.func.value
            elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name):
                target = n.value
            if target is None or target.id in local or fn.name not in top_from.get(target.id, set()):
                continue
            start = "set()" if getattr(n.func, "attr", "") == "add" else "{}" if isinstance(n, ast.Subscript) or \
                getattr(n.func, "attr", "") == "update" else "[]"
            pad = " " * (fn.body[0].col_offset if fn.body else 4)
            add(2, "✗", unit.file, n.lineno, f"{target.id} внутри {fn.name} не создан",
                [f"Снаружи {target.id} появится только ПОСЛЕ того, как {fn.name} закончится ({target.id} = "
                 f"{fn.name}(...)). Первой строкой функции {fn.name} (после спецификации) создай его:",
                 f"    {pad}{target.id} = {start}"], "Python упадёт: NameError.", kind="noinit",
                key=f"noinit:{fn.name}:{target.id}", node=target)
            break


def check_compare_before_init(unit):
    """for ...: if x > best: best = x - а best = ... перед циклом нет: UnboundLocalError на первом круге."""
    for fn in functions_in(unit.tree):
        params = set(params_of(fn))
        glob = {g for n in ast.walk(fn) if isinstance(n, (ast.Global, ast.Nonlocal)) for g in n.names}
        stores = {}
        for n in own_statements(fn):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                stores.setdefault(n.id, []).append(n.lineno)
            elif isinstance(n, (ast.For, ast.comprehension)):
                for t in ast.walk(n.target):
                    if isinstance(t, ast.Name):
                        stores.setdefault(t.id, []).append(getattr(n, "lineno", 0))
        for st in own_statements(fn):
            if not (isinstance(st, ast.If) and isinstance(st.test, ast.Compare)):
                continue
            loop = inside(st, unit.parent, (ast.For, ast.While))
            if loop is None or inside(loop, unit.parent, (ast.FunctionDef,)) is not fn:
                continue
            names = [x.id for x in [st.test.left] + st.test.comparators if isinstance(x, ast.Name)]
            body_stores = {t.id for b in st.body for t in ast.walk(b) if isinstance(t, ast.Name) and
                           isinstance(t.ctx, ast.Store)}
            for name in names:
                if name in body_stores and name not in params and name not in glob and \
                        not any(line < st.lineno for line in stores.get(name, [])):
                    pad = " " * loop.col_offset
                    add(2, "✗", unit.file, st.lineno, f"{name} сравнивают до того, как ему что-то присвоили",
                        [f"Начальное значение задают перед циклом (строка {loop.lineno}). Для поиска максимума - "
                         "первый элемент или 0, для минимума - первый элемент:", f"    {pad}{name} = ..."],
                        "Python упадёт на первом же круге: UnboundLocalError.", kind="noinit",
                        key=f"noinit:{fn.name}:{name}", node=st.test)
                    break


def check_and_or_mix(unit):
    """a == b and b == c or a == c - and выполняется раньше or; без скобок легко ошибиться (лаба 2)."""
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and \
                any(isinstance(v, ast.BoolOp) and isinstance(v.op, ast.And) for v in node.values):
            text = segment(unit, node)
            inner = [segment(unit, v) for v in node.values if isinstance(v, ast.BoolOp)]
            if all("(" + x + ")" in text for x in inner):
                continue
            add(7, "!", unit.file, node.lineno, "and и or в одном условии без скобок",
                ["Python сначала выполняет and, потом or. Поставь скобки вокруг того, что проверяется вместе, - "
                 "тогда видно, что ты имел в виду:", f"    ({inner[0]}) or ..."],
                kind="andor", key=f"andor:{node.lineno}", node=node)


# ============================================================== словарь записей (РНО2, занятие 3; 20.12.2026)
NUMBER_PARAMS = ("number", "num", "nr", "nummer", "matrikel", "matrikelnummer", "key", "id", "code", "idx")


def str_field(sub):
    """students["points"] -> "points" (поле-строка в квадратных скобках), иначе None."""
    return sub.slice.value if isinstance(sub, ast.Subscript) and isinstance(sub.slice, ast.Constant) and \
        isinstance(sub.slice.value, str) else None


def number_param(fn, records):
    """Параметр функции, в котором номер записи: тот, что уже стоит в records[...], или с «номерным» именем."""
    params = params_of(fn)
    for n in ast.walk(fn):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == records and \
                isinstance(n.slice, ast.Name) and n.slice.id in params and n.slice.id != records:
            return n.slice.id
    return next((p for p in params if p.lower() in NUMBER_PARAMS or p.lower().endswith("number")), None)


def spec_missing_value(fn):
    """Что функция по спецификации возвращает, если номера нет: «None, если ...» / «False, если ...» -> текст."""
    doc = ast.get_docstring(fn) or ""
    m = re.search(r"\b(None|False|True|-1|0|\"\"|'')\s*,?\s*если[^.;]{0,80}?(нет|не найден|отсутств)", doc, re.S)
    return m.group(1) if m else None


def check_lost_update(unit):
    """РНО2 задача 10: points = students[number]["points"]; points += extra - меняется только переменная points,
    а запись в словаре остаётся прежней (значение посчитано и выброшено)."""
    for fn in functions_in(unit.tree):
        for body in stmt_lists(fn):
            for i, st in enumerate(body):
                if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name)
                        and isinstance(st.value, ast.Subscript) and str_field(st.value)
                        and isinstance(st.value.value, (ast.Subscript, ast.Name))):
                    continue
                name, src = st.targets[0].id, segment(unit, st.value) or unparse(st.value)
                aug = next((n for later in body[i + 1:] for n in ast.walk(later) if isinstance(n, ast.AugAssign)
                            and isinstance(n.target, ast.Name) and n.target.id == name), None)
                if aug is None:
                    continue
                used = any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load) and
                           n.lineno > aug.lineno for n in ast.walk(fn))
                step_one = isinstance(aug.value, ast.Constant) and aug.value.value in (1, -1) and \
                    isinstance(aug.op, (ast.Add, ast.Sub))
                stored = any(isinstance(n, (ast.Assign, ast.AugAssign)) and any(
                    isinstance(t, ast.Subscript) and str_field(t) == str_field(st.value) for t in
                    (n.targets if isinstance(n, ast.Assign) else [n.target])) for n in ast.walk(fn))
                if used and not (step_one and not stored):
                    continue                    # копию посчитали и используют - это может быть нарочно
                if isinstance(st.value.value, ast.Name) and not step_one:
                    continue
                op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}.get(type(aug.op), "+")
                value = segment(unit, aug.value) or unparse(aug.value)
                line = source_line(unit.file, aug.lineno)
                pad = line[:len(line) - len(line.lstrip())]
                add(3, "✗", unit.file, aug.lineno,
                    f"{name} {op}= ... меняет только переменную {name}: запись в словаре остаётся прежней",
                    [f"В {name} лежит копия числа из записи. После {name} {op}= {value} меняется только {name}, а "
                     f"{src} - нет: запись осталась прежней. Меняй прямо в записи " +
                     (f"(строку {name} = {src} тогда можно убрать, а дальше вместо {name} пиши {src}):" if used else
                      f"(а строку {name} = {src} тогда можно убрать):")],
                    "Проверочный код покажет прежнее число: изменение потерялось.", kind="lostupdate",
                    key=f"lostupdate:{fn.name}:{name}", node=aug.target, before=line.strip(),
                    after=f"{src} {op}= {value}")


def check_len_numbering(unit):
    """PL3 и РНО2 задача 11: номер новой записи по количеству - len(students) + 1001. После отчисления номера идут
    с пропуском: такой номер уже занят, и запись затирается."""
    keyed = int_keyed(unit)
    for scope in scopes_of(unit):
        for st in own_statements(scope) if isinstance(scope, ast.FunctionDef) else \
                [n for top in scope.body if not isinstance(top, ast.FunctionDef) for n in ast.walk(top)]:
            if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name)
                    and isinstance(st.value, ast.BinOp) and isinstance(st.value.op, ast.Add)):
                continue
            parts = [st.value.left, st.value.right]
            ln = next((p for p in parts if isinstance(p, ast.Call) and call_name(p) == "len" and p.args and
                       isinstance(p.args[0], ast.Name)), None)
            start = next((p.value for p in parts if isinstance(p, ast.Constant) and isinstance(p.value, int)), None)
            if ln is None or start is None:
                continue
            records, name = ln.args[0].id, st.targets[0].id
            stored = any(isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name)
                         and n.value.id == records and isinstance(n.slice, ast.Name) and n.slice.id == name
                         for n in ast.walk(scope))
            if not stored:
                continue
            keys = sorted(k for n in ast.walk(unit.tree) if isinstance(n, ast.Dict) for k in
                          [x.value for x in n.keys if isinstance(x, ast.Constant) and isinstance(x.value, int)
                           and not isinstance(x.value, bool)])
            gaps = any(b - a > 1 for a, b in zip(keys, keys[1:]))
            deletes = any((isinstance(n, ast.Delete)) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                          and n.func.attr == "pop") for n in ast.walk(unit.tree))
            line = source_line(unit.file, st.lineno)
            pad = line[:len(line) - len(line.lstrip())]
            example = ""
            dict_keys = sorted(k for n in ast.walk(unit.tree) if isinstance(n, ast.Assign) and
                               isinstance(n.value, ast.Dict) and any(isinstance(t, ast.Name) and t.id == records
                                                                     for t in n.targets)
                               for k in [x.value for x in n.value.keys if isinstance(x, ast.Constant)])
            if dict_keys and all(isinstance(k, int) for k in dict_keys):
                guess = len(dict_keys) + start
                if guess in dict_keys:
                    example = (f" Сейчас в {records} номера {', '.join(map(str, dict_keys))}: len({records}) + {start} = "
                               f"{guess}, а {guess} уже занят - запись под ним затрётся.")
            add(3, "✗" if (gaps or deletes) else "!", unit.file, st.lineno,
                f"номер новой записи посчитан по количеству: len({records}) + {start}",
                [f"Номер по количеству ломается, когда номера идут с пропуском (кого-то удалили или отчислили).{example} "
                 f"Новый номер - самый большой + 1, а если {records} пустой - первый номер:",
                 f"    {pad}if len({records}) == 0:", f"    {pad}    {name} = {start}", f"    {pad}else:",
                 f"    {pad}    {name} = max({records}) + 1"],
                "max(словарь) - самый большой ключ, то есть самый большой номер.", kind="lennumber",
                key=f"lennumber:{records}:{st.lineno}", node=st.value)


def check_len_number_function(unit):
    """next_number: return len(wallet) + 1 - тот же номер по количеству, только в своей функции (МК2-5)."""
    for fn in functions_in(unit.tree):
        params = params_of(fn)
        for r in own_statements(fn):
            if not (isinstance(r, ast.Return) and isinstance(r.value, ast.BinOp) and isinstance(r.value.op, ast.Add)):
                continue
            parts = [r.value.left, r.value.right]
            ln = next((p for p in parts if isinstance(p, ast.Call) and call_name(p) == "len" and p.args and
                       isinstance(p.args[0], ast.Name) and p.args[0].id in params), None)
            start = next((p.value for p in parts if isinstance(p, ast.Constant) and isinstance(p.value, int)), None)
            if ln is None or start is None:
                continue
            index = params.index(ln.args[0].id)
            used = False                         # number = next_number(wallet); wallet[number] = ...
            for a in ast.walk(unit.tree):
                if isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name) and \
                        isinstance(a.value, ast.Call) and call_name(a.value) == fn.name and index < len(a.value.args) and \
                        isinstance(a.value.args[index], ast.Name):
                    records, name = a.value.args[index].id, a.targets[0].id
                    scope = inside(a, unit.parent, (ast.FunctionDef,)) or unit.tree
                    used = used or any(isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and
                                       isinstance(n.value, ast.Name) and n.value.id == records and
                                       isinstance(n.slice, ast.Name) and n.slice.id == name for n in ast.walk(scope))
            if not used:
                continue
            deletes = any(isinstance(n, ast.Delete) or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                          and n.func.attr == "pop") for n in ast.walk(unit.tree))
            d = ln.args[0].id
            pad = " " * r.col_offset
            add(3, "✗" if deletes else "!", unit.file, r.lineno,
                f"{fn.name} считает номер по количеству: len({d}) + {start}",
                [f"После удаления номера идут с пропуском, и len({d}) + {start} даёт номер, который уже занят: "
                 f"запись под ним затрётся. Новый номер - самый большой + 1, а для пустого {d} - {start}:",
                 f"    {pad}if len({d}) == 0:", f"    {pad}    return {start}", f"    {pad}return max({d}) + 1"],
                "max(словарь) - самый большой ключ, то есть самый большой номер.", kind="lennumber",
                key=f"lennumber:{fn.name}", node=r.value)


def record_crash_fix(unit, line_no, etype, emsg):
    """Ячейка упала на словаре записей: точная подсказка вместо общей. (заголовок, шаги, было, стало) или None."""
    node = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.stmt) and getattr(n, "lineno", 0) == line_no
                 and not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.With, ast.Try))), None)
    if node is None:
        return None
    # у if / while / for упала только строка заголовка: смотрим её выражение, а не тело
    stmt = node.test if isinstance(node, (ast.If, ast.While)) else node.iter if isinstance(node, ast.For) else node
    line = source_line(unit.file, line_no)
    fn = inside(node, unit.parent, (ast.FunctionDef,))
    if etype == "KeyError" and re.fullmatch(r"'[^']*'", emsg.strip()):          # students["points"]
        field = emsg.strip()[1:-1]
        subs = [n for n in ast.walk(stmt) if isinstance(n, ast.Subscript) and str_field(n) == field and
                isinstance(n.value, ast.Name)]
        if not subs:
            return None
        records = subs[0].value.id
        if fn is not None and field != records and {field, records} <= set(params_of(fn)):
            # СР2-5: give(books, number) ... books['number'] - не поле, а номер в кавычках
            rec = next((n.targets[0].id for n in own_statements(fn) if isinstance(n, ast.Assign) and
                        len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and
                        isinstance(n.value, ast.Subscript) and isinstance(n.value.value, ast.Name) and
                        n.value.value.id == records and isinstance(n.value.slice, ast.Name) and
                        n.value.slice.id == field and n.lineno < line_no), None)
            title, fix, _why, before, after = quoted_var_parts(unit, line_no, records, field, rec, fn.name)
            return title, fix, before, after
        scope = fn or unit.tree
        if not record_dict(unit, scope, records):
            return None
        loop = node if isinstance(node, ast.For) and stmt is not node.iter else inside(node, unit.parent, (ast.For,))
        repl = None
        if loop is not None and isinstance(loop.target, ast.Tuple) and len(loop.target.elts) == 2 and \
                isinstance(loop.iter, ast.Call) and isinstance(loop.iter.func, ast.Attribute) and \
                loop.iter.func.attr == "items" and isinstance(loop.iter.func.value, ast.Name) and \
                loop.iter.func.value.id == records and isinstance(loop.target.elts[1], ast.Name):
            repl = loop.target.elts[1].id
            where = f"Запись этого круга цикла уже лежит в {repl} - поле бери у неё:"
        elif loop is not None and isinstance(loop.target, ast.Name) and loop_source(loop.iter) == records:
            repl = f"{records}[{loop.target.id}]"
            where = f"Запись этого круга - {repl}: сначала она, потом поле:"
        elif fn is not None and number_param(fn, records):
            repl = f"{records}[{number_param(fn, records)}]"
            where = "Сначала запись по номеру, потом поле:"
        else:
            where = f"Сначала запись по номеру - {records}[номер] - потом поле: {records}[номер][\"{field}\"]."
        keys = int_keyed(unit).get(records)
        shown = f" ({', '.join(map(str, keys))}, ...)" if keys and keys[0] != 1 else ""
        fix = [f"{records} - словарь всех записей: его ключи - номера{shown}. Поля \"{field}\" у него нет - оно есть "
               f"у каждой записи. " + where]
        before = after = None
        if repl:
            before = line.strip()
            after = re.sub(r"(?<![\w.\]])" + re.escape(records) + r"(?=\[[\"'])", repl, line).strip()
        return (f"{records}[\"{field}\"]: поле берут у всего словаря {records}, а не у записи", fix, before, after)
    if etype == "KeyError" and re.fullmatch(r"-?\d+", emsg.strip()):
        number = emsg.strip()
        if fn is not None:                                  # students[number] в функции без проверки номера
            for n in ast.walk(stmt):
                if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and isinstance(n.slice, ast.Name) \
                        and n.slice.id in params_of(fn) and n.value.id in params_of(fn):
                    records, key = n.value.id, n.slice.id
                    checked = any(isinstance(c, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn))
                                                                     for o in c.ops) and
                                  any(isinstance(x, ast.Name) and x.id == key for x in [c.left]) and
                                  c.lineno < line_no for c in ast.walk(fn))
                    if checked:
                        return None
                    value = spec_missing_value(fn)
                    pad = line[:len(line) - len(line.lstrip())]
                    first = fn.body[1] if len(fn.body) > 1 and isinstance(fn.body[0], ast.Expr) and \
                        isinstance(fn.body[0].value, ast.Constant) else fn.body[0]
                    fpad = " " * first.col_offset
                    return (f"номера {number} в {records} нет, а функция {fn.name} берёт запись, не проверив номер",
                            [f"Записи с номером {number} в {records} нет - и {records}[{key}] падает. Сначала проверь "
                             "номер, а что вернуть, если его нет, сказано в спецификации" +
                             (f" ({value}). В начале функции:" if value else ". В начале функции:"),
                             f"    {fpad}if {key} not in {records}:", f"    {fpad}    return {value or '...'}"],
                            None, None)
            return None
        subs = [n for n in ast.walk(stmt) if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and
                isinstance(n.slice, ast.Constant) and str(n.slice.value) == number]
        if not subs:
            return None
        records = subs[0].value.id
        maker = next((a.value for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < line_no and
                      isinstance(a.value, ast.Call) and call_name(a.value) in unit.funcs and
                      any(isinstance(t, ast.Name) and t.id == records for t in a.targets)), None)
        str_keys = any(isinstance(n, ast.Dict) and n.keys and all(isinstance(k, ast.Constant) and isinstance(k.value, str)
                                                                    and k.value.isdigit() for k in n.keys)
                       for n in ast.walk(unit.tree))
        converts = maker is not None and any(isinstance(c, ast.Call) and call_name(c) == "int"
                                             for c in ast.walk(unit.funcs[call_name(maker)]))
        if str_keys and maker is not None and not converts:
            return (f"нет ключа-числа {number}: номера в {records} так и остались строками",
                    [f"В {records} номер лежит строкой \"{number}\", а ищут число {number}. Функция "
                     f"{call_name(maker)} должна класть запись под номером-числом: int(номер) - в квадратных скобках "
                     "нового словаря."], None, None)
        return (f"в {records} нет номера {number}",
                [f"Записи с номером {number} в словаре {records} нет. Какие номера в нём есть, покажет "
                 f"print(list({records})) - поставь его перед этой строкой и посмотри."], None, None)
    return None


TOTAL_WORDS = re.compile(r"^\s*(всего|итого|итог|в сумме|gesamt|summe|insgesamt|total)\b", re.I)


def check_reset_in_loop(unit):
    """Лаба 12, периметр: total = 0 стоит внутри цикла - на каждом круге стирает всё, что накопилось."""
    for fn in unit.funcs.values():
        for loop in own_statements(fn):
            if not isinstance(loop, (ast.For, ast.While)):
                continue
            for k, st in enumerate(loop.body):
                name = st.targets[0].id if isinstance(st, ast.Assign) and len(st.targets) == 1 and \
                    isinstance(st.targets[0], ast.Name) and isinstance(st.value, ast.Constant) and st.value.value == 0 and \
                    not isinstance(st.value.value, bool) else None
                grows = name and any(isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and n.target.id == name
                                     for x in loop.body[k + 1:] for n in ast.walk(x))
                inner = {id(n) for n in ast.walk(loop)}
                after = name and any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load) and
                                     id(n) not in inner and n.lineno > loop.end_lineno for n in own_statements(fn))
                shown = name and any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load)
                                     for x in loop.body[k + 1:] for n in ast.walk(x))
                if not grows or not after or shown or any(isinstance(n, (ast.For, ast.While)) for x in loop.body[k + 1:]
                                                          for n in ast.walk(x)):
                    continue                    # сумма каждой строки таблицы: обнулять её на каждом круге верно
                pad = " " * loop.col_offset
                add(3, "✗", unit.file, st.lineno, f"{name} = 0 стоит внутри цикла и стирает сумму на каждом круге",
                    ["Обнуляют один раз, до цикла. Перенеси эту строку над циклом, без отступа цикла:",
                     f"    {pad}{name} = 0", "    " + source_line(unit.file, loop.lineno).rstrip()], kind="resetloop",
                    key=f"resetloop:{st.lineno}", node=st)


def check_total_in_loop(unit):
    """СР2-3, МК2-5: строка «Всего: ...» с накопленной суммой печатается внутри цикла - после каждой записи, а
    итог нужен один раз, после цикла."""
    for loop in [n for n in ast.walk(unit.tree) if isinstance(n, ast.For)]:
        if (isinstance(loop.iter, ast.Call) and call_name(loop.iter) == "range") or \
                any(is_input_call(n) for n in ast.walk(loop)):
            continue                    # круг = отдельный ввод (счёт за свет, лаба 15): итог после каждого - нарочно
        accum = {n.target.id for n in ast.walk(loop) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
        if not accum:
            continue
        for st in loop.body:                           # print прямо в теле цикла, не внутри if
            if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and call_name(st.value) == "print"
                    and st.value.args):
                continue
            first = st.value.args[0]
            text = "".join(v.value for v in first.values if isinstance(v, ast.Constant) and isinstance(v.value, str)) \
                if isinstance(first, ast.JoinedStr) else first.value if isinstance(first, ast.Constant) and \
                isinstance(first.value, str) else ""
            used = {n.id for a in st.value.args for n in ast.walk(a) if isinstance(n, ast.Name)} & accum
            if not used or not TOTAL_WORDS.match(text):
                continue
            line = source_line(unit.file, st.lineno)
            pad = " " * loop.col_offset
            word = TOTAL_WORDS.match(text).group(1)
            add(3, "✗", unit.file, st.lineno, f"строка «{word} ...» печатается внутри цикла - после каждой записи",
                ["Итог готов только после цикла: сдвинь эту строку влево, на один уровень с for (выдели её "
                           "и нажми Shift+Tab). Должно быть так:",
                           "    " + source_line(unit.file, loop.lineno).rstrip(), f"    {pad}    ...",
                           "    " + pad + line.strip()],
                "Сейчас «итог» печатается столько раз, сколько записей, и в первых строках он ещё не полный.",
                kind="totalloop", key=f"totalloop:{st.lineno}", node=st)


# ============================================================== «данные не того типа»: что именно и готовая строка
CONTAINER_WORD = {"list": ("список", "списка"), "tuple": ("кортеж", "кортежа"), "dict": ("словарь", "словаря"),
                  "set": ("множество", "множества")}
NUMBER_TYPES = ("int", "float", "bool")
OP_OF = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**"}
CMP_OF = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}


def number_as_list_fix(file, line_no, is_len, got):
    """len(total) или for p in total, а total - число (СР2-6 после правки вызова: в discount пришла сумма; РНО1:
    for year in years без range): (заголовок, шаги, было, стало, узел) или None. got - тип из ошибки: int, float."""
    try:
        tree = ast.parse("\n".join(SOURCES.get(file, [])))
    except SyntaxError:
        return None
    node = holder = None
    for n in ast.walk(tree):
        if getattr(n, "lineno", None) != line_no:
            continue
        if isinstance(n, ast.Call) and n.args and call_name(n) in (("len",) if is_len else ("sum", "sorted", "list",
                                                                                            "max", "min", "tuple")):
            node, holder = n.args[0], n
        elif not is_len and isinstance(n, ast.For):
            node, holder = n.iter, n
    if node is None or not isinstance(node, ast.Name):
        return None
    fn = next((f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.lineno <= line_no <= f.end_lineno),
              None)
    names = [a.arg for a in fn.args.args] if fn is not None else []
    decl = declared_types(file, fn)[0][names.index(node.id)] if node.id in names else None
    loop = isinstance(holder, ast.For)
    title = f"{node.id} - одно число, а не список: " + ("у числа нет длины" if is_len else "for по нему не пройдёт"
                                                       if loop else f"{call_name(holder)}() с ним не работает")
    if node.id in names and sig_kind(decl or "") != "number":       # параметр - список, а передали число: чинить вызов
        k = names.index(node.id)
        for g in [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f is not fn]:
            own = [a.arg for a in g.args.args]
            for st in ast.walk(g):
                if isinstance(st, ast.Call) and call_name(st) == fn.name and k < len(st.args) and \
                        isinstance(st.args[k], ast.Name) and st.args[k].id in own and \
                        sig_kind(declared_types(file, g)[0][own.index(st.args[k].id)] or "") == "number":
                    arg = st.args[k].id
                    return (f"в {fn.name} по сигнатуре нужен список, а пришло число",
                            [f"Эта строка верна. Ошибка в строке {st.lineno}, где {fn.name} вызывают из {g.name}: "
                             f"{arg} - уже готовое число. Этот вызов там не нужен - считай прямо с {arg}."],
                            None, None, holder)
        if decl:
            return (f"в {fn.name} вместо списка пришло число",
                    [f"Эта строка верна: {fn.name} ждёт список {node.id}. Найди, где её вызывают, и передай список, а "
                     "не число."], None, None, holder)
    if loop and got == "int":                   # for year in years: повторить years раз - это range
        line = source_line(file, line_no)
        s, e = char_col(line, node.col_offset), char_col(line, node.end_col_offset)
        return title, [f"for перебирает список, словарь или текст. Чтобы цикл прошёл {node.id} раз, нужен range (а от "
                       f"1 до {node.id} считает range(1, {node.id} + 1)):"], \
            line.strip(), (line[:s] + f"range({node.id})" + line[e:]).strip(), node
    if decl:
        test = next((s for s in ast.walk(fn) if isinstance(s, ast.If) and s.lineno == line_no), None)
        if is_len and test is not None and not test.orelse and not falls_off_end(test.body):
            return title, [f"По сигнатуре в {fn.name} приходит одно число. Проверка «список пустой» ему не нужна: "
                           f"убери строки {test.lineno}-{test.end_lineno}."], None, None, holder
        return title, [f"По сигнатуре в {fn.name} приходит одно число - {node.id}. " +
                       ("len() считает элементы списка или буквы текста. " if is_len else "") +
                       f"Считай прямо с {node.id}."], None, None, holder
    return title, [("len() считает элементы списка или буквы текста" if is_len else "for перебирает список, словарь "
                    "или текст" if loop else f"{call_name(holder)}() работает со списком") + f", а в {node.id} одно "
                   "число. Проверь: наверное, здесь нужна другая переменная."], None, None, holder


def type_mix_fix(file, line_no, emsg):
    """TypeError «данные не того типа» в строке line_no: что именно не так и готовая строка. (заголовок, шаги, было,
    стало, узел для галочки) или None. Лаба 12: middle = new_numbers // 2 - делят сам список, а нужна его длина len(new_numbers)."""
    n = re.match(r"object of type '(\w+)' has no len\(\)|'(\w+)' object is not iterable", emsg)
    if n:
        got = n.group(1) or n.group(2)
        return number_as_list_fix(file, line_no, bool(n.group(1)), got) if got in NUMBER_TYPES else None
    m = re.match(r"unsupported operand type\(s\) for ([^\s:]+?)=?: '(\w+)' and '(\w+)'", emsg)
    c = re.match(r"'([<>]=?)' not supported between instances of '(\w+)' and '(\w+)'", emsg)
    s = re.match(r'can only concatenate str \(not "(\w+)"\) to str', emsg)
    if m:
        op, left_t, right_t = m.groups()
    elif c:
        op, left_t, right_t = c.groups()
    elif s:
        op, left_t, right_t = "+", "str", s.group(1)
    else:
        return None
    if "NoneType" in (left_t, right_t):
        return None                             # None - своя подсказка: функция ничего не вернула
    try:
        tree = ast.parse("\n".join(SOURCES.get(file, [])))
    except SyntaxError:
        return None
    line = source_line(file, line_no)
    pairs = []                                  # (левая часть, правая часть) этого действия в этой строке
    for n in ast.walk(tree):
        if getattr(n, "lineno", None) != line_no or getattr(n, "end_lineno", None) != line_no:
            continue
        if isinstance(n, ast.BinOp) and OP_OF.get(type(n.op)) == op:
            pairs.append((n.left, n.right))
        elif isinstance(n, ast.AugAssign) and OP_OF.get(type(n.op)) == op:
            pairs.append((n.target, n.value))
        elif isinstance(n, ast.Compare) and len(n.ops) == 1 and CMP_OF.get(type(n.ops[0])) == op:
            pairs.append((n.left, n.comparators[0]))

    def text(node, src=None):
        src = line if src is None else src
        a, b = char_col(src, node.col_offset), char_col(src, node.end_col_offset)
        return src[a:b], a, b

    def put(node, new, src=None):
        src = line if src is None else src
        _, a, b = text(node, src)
        return (src[:a] + new + src[b:]).strip()

    def same_len(node, seg):                    # len(numbers) или count = len(numbers)
        if isinstance(node, ast.Call) and call_name(node) == "len" and node.args and \
                text(node.args[0])[0] == seg:
            return True
        if isinstance(node, ast.Name):
            for a in ast.walk(tree):
                if isinstance(a, ast.Assign) and a.lineno < line_no and len(a.targets) == 1 and \
                        isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id and \
                        isinstance(a.value, ast.Call) and call_name(a.value) == "len" and a.value.args and \
                        isinstance(a.value.args[0], ast.Name) and a.value.args[0].id == seg:
                    return True
        return False

    cont = left_t if left_t in CONTAINER_WORD else right_t if right_t in CONTAINER_WORD else None
    other = right_t if cont == left_t else left_t
    if cont and other in NUMBER_TYPES and op in ("/", "//", "%", "-", "<", "<=", ">", ">="):
        word, word_gen = CONTAINER_WORD[cont]
        for l, r in pairs:
            node, num = (l, r) if cont == left_t else (r, l)
            if isinstance(node, ast.Constant):
                continue
            seg = text(node)[0]
            fn = next((f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and
                       f.lineno <= line_no <= f.end_lineno), None)
            names = [a.arg for a in fn.args.args] if fn is not None else []
            if isinstance(node, ast.Name) and node.id in names and \
                    sig_kind(declared_types(file, fn)[0][names.index(node.id)] or "") == "number":
                # СР2-6: discount(prices) при discount: float -> float - чинить надо вызов, а не эту строку
                return (f"{seg} по сигнатуре - число, а в {fn.name} пришёл {word}",
                        [f"Эта строка верна: {fn.name} по сигнатуре получает число. Ошибка там, где {fn.name} "
                         f"вызывают: туда передают {word}. Найди вызов {fn.name}(...) и передай число."],
                        None, None, node)
            if op == "/" and same_len(num, seg):        # numbers / len(numbers): среднее - это сумма на длину
                return (f"{seg} - {word}: делить можно число, а не {word}",
                        [f"Среднее - это сумма чисел, делённая на их количество. Сумму {word_gen} даёт sum({seg}):"],
                        line.strip(), put(node, f"sum({seg})"), node)
            if op in ("/", "//", "%"):
                title = f"{seg} - {word}: делить можно число, а не {word}"
            elif op == "-":
                title = f"{seg} - {word}: вычитать можно из числа, а не из {word_gen}"
            else:
                title = f"{seg} - {word}, а сравнивают его с числом"
            return (title, [f"{seg} - это {word} целиком, а не число. Сколько в нём элементов, даёт len({seg}) - "
                            f"дальше считай с ним:"], line.strip(), put(node, f"len({seg})"), node)
        return None
    if "str" not in (left_t, right_t) or not ({left_t, right_t} & set(NUMBER_TYPES)):
        return None
    num_t = right_t if left_t == "str" else left_t
    conv = "float" if num_t == "float" else "int"
    for l, r in pairs:
        node, num = (l, r) if left_t == "str" else (r, l)
        seg = text(node)[0]
        asked = node if isinstance(node, ast.Call) and call_name(node) == "input" else None
        if asked is not None:                   # int(input(...)) прямо здесь
            return (f"{seg} - текст, а не число",
                    ["input() всегда отдаёт текст, даже если ввели цифры: \"5\" - это текст, а не число 5. "
                     f"Переведи в число (дробное - float(...)):"], line.strip(), put(node, f"{conv}({seg})"), node)
        if isinstance(node, ast.Name):
            given = None                        # последнее name = input(...) выше этой строки
            for a in ast.walk(tree):
                if isinstance(a, ast.Assign) and a.lineno < line_no and len(a.targets) == 1 and \
                        isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id and \
                        isinstance(a.value, ast.Call) and call_name(a.value) == "input" and \
                        a.value.lineno == a.value.end_lineno and (given is None or a.lineno > given.lineno):
                    given = a
            if given is not None:
                src = source_line(file, given.lineno)
                call = text(given.value, src)[0]
                return (f"{node.id} - текст из input(), а не число",
                        ["input() всегда отдаёт текст, даже если ввели цифры: \"5\" - это текст, а не число 5. "
                         f"Переведи в число сразу при вводе - в строке {given.lineno} (дробное - float(...)):"],
                        src.strip(), put(given.value, f"{conv}({call})", src), node)
        if op == "+" and isinstance(node, (ast.Constant, ast.JoinedStr)) and not isinstance(num, ast.Constant):
            num_seg = text(num)[0]              # "Итог: " + total - текст и число склеивают плюсом
            return (f"+ склеивает только текст с текстом, а {num_seg} - число",
                    [f"Переведи число в текст: str({num_seg}) (или напиши всю строку как f-строку):"],
                    line.strip(), put(num, f"str({num_seg})"), num)
        if op in ("/", "//", "%", "-", "<", "<=", ">", ">=") and not isinstance(node, ast.Constant):
            return (f"{seg} - текст (строка), а не число",
                    [f"Если в {seg} число, записанное текстом, переведи его: {conv}({seg}). Если нужна длина "
                     f"текста - len({seg})."], None, None, node)
    return None


# ============================================================== в функцию передают не то, что обещает её сигнатура
SIG_TYPES = ("int", "float", "bool", "str", "list", "dict", "tuple", "set")
SIG_SHORT = {"f": "float", "i": "int", "s": "str", "b": "bool"}     # короткие типы с листов вуза: heron: f f -> f
SIG_NUMBERS = ("int", "float", "bool")
SIG_CONTAINERS = ("list", "dict", "tuple", "set")
SIG_WORD = {"int": "целое число", "float": "число", "bool": "да/нет", "str": "текст", "list": "список",
            "dict": "словарь", "tuple": "кортеж", "set": "множество", "number": "число"}
SIG_WITH = {"number": "как с числом", "list": "как со списком", "dict": "как со словарём", "tuple": "как с кортежем",
            "set": "как с множеством"}


def declared_types(file, fn):
    """Типы из сигнатуры: ([тип каждого параметра или None], тип результата или None). Аннотации, строка
    «Сигнатура:» в docstring или комментарий над def (# discount: float -> float, как в заготовках СР)."""
    args = fn.args.args
    types = [a.annotation.id if isinstance(a.annotation, ast.Name) and a.annotation.id in SIG_TYPES else None
             for a in args]
    ret = fn.returns.id if isinstance(fn.returns, ast.Name) and fn.returns.id in SIG_TYPES else None
    found = None
    doc = ast.get_docstring(fn) or ""
    m = re.search(r"(?:Сигнатура|Signatur)\s*:\s*" + re.escape(fn.name) + r"\s*:\s*([^\n]*?)->\s*(\w+)", doc)
    if m:
        found = m
    else:
        lines = SOURCES.get(file, [])
        k = fn.lineno - 2
        while 0 <= k < len(lines) and lines[k].strip().startswith("#"):
            m = re.match(r"#\s*" + re.escape(fn.name) + r"\s*:\s*(.*?)->\s*(\w+)", lines[k].strip())
            if m:
                found = m
                break
            k -= 1
    if found:
        words = [w for w in re.split(r"[\s,]+", found.group(1).strip()) if w]
        if len(words) == len(args) and all(w in SIG_TYPES for w in words):
            types = [t or w for t, w in zip(types, words)]
        word = SIG_SHORT.get(found.group(2), found.group(2))
        if ret is None and word in SIG_TYPES:
            ret = word
    return types, ret


def sig_kind(t):
    return "number" if t in SIG_NUMBERS else t


NONE_PROMISE = re.compile(                      # «None, если ...», «или None», «; None», «-> int | None»; но не «(строка, None)»
    r"(?:или|либо|иначе|верн[её]т|возвращает|отда[её]т|да[её]т|\bor|\||/)\s*None\b|"
    r"\bNone\b,?\s*(?:если|когда|при|для|иначе|if|when|for)\b|\bNone\b\s*[-—–:=]|[;.]\s*None\b|->[^\n]*\bNone\b|"
    r"^\s*None\b", re.M | re.I)


def none_promised(file, fn):
    """Обещает ли спецификация None: аннотация str | None, «None, если ...» в docstring или в комментарии над def."""
    ret = fn.returns
    if ret is not None and not isinstance(ret, ast.Name) and "None" in unparse(ret):
        return True
    text = ast.get_docstring(fn) or ""
    lines = SOURCES.get(file, [])
    k = fn.lineno - 2
    while 0 <= k < len(lines) and lines[k].strip().startswith("#"):
        text += "\n" + lines[k]
        k -= 1
    return bool(NONE_PROMISE.search(text))


def none_expected(unit, fn):
    """Программа сама проверяет ответ этой функции на None (result = find(...); if result is None:) - значит, None от
    неё ждут, даже если в сигнатуре его не написали."""
    names = {t.id for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and isinstance(a.value, ast.Call) and
             call_name(a.value) == fn.name for t in a.targets if isinstance(t, ast.Name)}
    for n in ast.walk(unit.tree):
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.comparators[0], ast.Constant) and \
                n.comparators[0].value is None:
            left = n.left
            if isinstance(left, ast.Name) and left.id in names or \
                    isinstance(left, ast.Call) and call_name(left) == fn.name:
                return True
    return False


def explicit_none(fn):
    """В функции есть явный return None (или пустой return) - особый случай в ней уже записан."""
    return any(isinstance(n, ast.Return) and (n.value is None or (isinstance(n.value, ast.Constant) and
                                                                  n.value.value is None)) for n in own_statements(fn))


def answers(file, fn):
    """Функция-ответ: по сигнатуре отдаёт значение или в ней есть return с настоящим значением."""
    return declared_types(file, fn)[1] is not None or any(
        isinstance(n, ast.Return) and n.value is not None and not (
            isinstance(n.value, ast.Constant) and n.value.value is None) for n in own_statements(fn))


def unfinished(file, fn):
    """Функция-ответ, у которой return есть не для всех случаев: sell с одним if и return "Нет такого сеанса", а
    дальше пусто; median с одним «if len(numbers) == 0: return None». Если None обещан, а явного return None нет,
    то None в конце задуман; return внутри цикла (поиск) - тоже не наверняка."""
    if not any(isinstance(n, ast.Return) for n in own_statements(fn)) or not falls_off_end(fn.body) or \
            returns_in_loop(fn):
        return False
    if explicit_none(fn):                       # None для особого случая записан явно - в конце должен быть ответ
        return declared_types(file, fn)[1] is not None
    return answers(file, fn) and not none_promised(file, fn)


def gives_text(file, fn):
    """Функция отвечает текстом: по сигнатуре -> str или в return стоит строка."""
    return declared_types(file, fn)[1] == "str" or any(
        isinstance(n, ast.Return) and (isinstance(n.value, ast.JoinedStr) or (
            isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))) for n in own_statements(fn))


def returns_in_loop(fn):
    return any(isinstance(n, (ast.For, ast.While)) and any(isinstance(x, ast.Return) for x in ast.walk(n))
               for n in own_statements(fn))


def return_ifs(fn):
    """Проверки if (и elif) прямо в теле функции, у которых внутри return."""
    out = []
    for st in fn.body:
        while isinstance(st, ast.If) and not falls_off_end(st.body):
            out.append(st)
            st = st.orelse[0] if len(st.orelse) == 1 else None
    return out


def when_no_return(unit, fn):
    """Когда функция доходит до конца без return: «если total < 100 неверно», «если ни один if не сработал»."""
    ifs = return_ifs(fn)
    if len(ifs) == 1:
        text = segment(unit, ifs[0].test)
        if len(text) <= 40:
            return f"если {text} неверно"
    return "если ни один if не сработал" if ifs else "если всё прошло без ошибок"


TEXT_METHODS = ("upper", "lower", "strip", "title", "capitalize", "replace", "join", "input")


def answer_guess(unit, fn, name):
    """Годится ли name в «return name» и какую свою функцию ещё никто не вызвал. show = shows[number] - это запись, а
    не ответ; total = basket_sum(prices) в to_pay - ещё не ответ, пока discount написана, но не вызвана."""
    made = sorted((a for a in own_statements(fn) if isinstance(a, ast.Assign) and
                   any(isinstance(t, ast.Name) and t.id == name for t in a.targets)), key=lambda a: a.lineno)
    if not made:
        return name != "результат", None
    inner = {id(x) for n in own_statements(fn) if isinstance(n, (ast.For, ast.While)) for x in ast.walk(n)}
    value = made[-1].value
    ret = declared_types(unit.file, fn)[1]
    if ret and (id(made[0]) in inner or (                       # word = text[i].upper() в цикле - ещё не ответ
            isinstance(value, ast.Call) and call_name(value).split(".")[-1] in TEXT_METHODS and ret != "str")):
        return False, None
    if isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name) and value.value.id in params_of(fn) and \
            ret not in (None, "dict"):
        return False, None
    if isinstance(value, ast.Call) and call_name(value) in unit.funcs:
        called = {call_name(c) for c in ast.walk(unit.tree) if isinstance(c, ast.Call)}
        spare = next((n for n, f in unit.funcs.items() if f.lineno < fn.lineno and n not in called and
                      not is_empty(f) and declared_types(unit.file, f)[1]), None)
        if spare:
            return False, spare
    return True, None


def grown_answer(unit, fn):
    """Переменная, которую собирает последний цикл функции (total += ..., students[...] = ..., names.append(...)), если
    цикл - последнее, что в ней есть: остался только return. Имя или None."""
    loop = fn.body[-1]
    if not isinstance(loop, ast.For):
        return None
    start = [t.id for st in fn.body[:-1] if isinstance(st, ast.Assign) for t in st.targets if isinstance(t, ast.Name)]
    grown = set()
    for n in ast.walk(loop):
        if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name):
            grown.add(n.target.id)
        elif isinstance(n, ast.Assign):
            grown |= {t.value.id for t in n.targets if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name)}
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and \
                n.func.attr in ("append", "add"):
            grown.add(n.func.value.id)
    names = [x for x in dict.fromkeys(start) if x in grown]
    return names[0] if len(names) == 1 else None


def ruled_out(fn):
    """Единственный if проверяет то, что уже обещает предусловие (x > 0): других случаев по спецификации нет."""
    pre = parse_spec(ast.get_docstring(fn) or "").get("pre") or ""
    return any(re.search(rf"\b{re.escape(x)}\b", pre) for st in return_ifs(fn) for x in names_loaded(st.test))


ANSWER_NAMES = {"result", "res", "answer", "ans", "erg", "ergebnis", "output"}


def final_value(st, ret):
    """Последняя строка функции собирает готовый ответ: result = ... или кортеж (a, b, c), который обещает сигнатура.
    half = len(numbers) // 2 - ещё нет: функцию дописывают, и «return half» здесь был бы неверным советом."""
    v = st.value
    if not any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) for n in ast.walk(v)):
        return False                            # result = 0, result = [] - только начало
    return st.targets[0].id in ANSWER_NAMES or ret == "tuple" and isinstance(v, ast.Tuple) or \
        ret == "list" and isinstance(v, (ast.List, ast.ListComp))


def check_unfinished(unit):
    """Сигнатура обещает ответ (# tax: float -> float), а return в функции ещё нет или он есть не для всех случаев.
    24.12.2026: раньше check.py молчал, пока функцию никто не вызвал."""
    for fn in unit.funcs.values():
        ret = declared_types(unit.file, fn)[1]
        if ret is None or is_empty(fn) or not falls_off_end(fn.body) or \
                any(f["key"] == f"noreturn:{fn.name}" and f["file"] == unit.file for f in FOUND):
            continue
        nodes = own_statements(fn)
        pad = " " * fn.body[0].col_offset
        result = parse_spec(ast.get_docstring(fn) or "").get("result") or ""
        what = f" По спецификации это: {clip(result, 140)}" if result else ""
        if any(isinstance(n, ast.Return) for n in nodes):
            if not unfinished(unit.file, fn):
                continue
            when = when_no_return(unit, fn)
            ready = grown_answer(unit, fn)
            tail = fn.body[-1]
            made = tail.targets[0].id if isinstance(tail, ast.Assign) and len(tail.targets) == 1 and \
                isinstance(tail.targets[0], ast.Name) and final_value(tail, ret) else None
            if made and not ready:              # result = (a2*b3 - ..., ...) последней строкой - осталось отдать
                add(2, "✗", unit.file, fn.end_lineno, f"{fn.name} считает {made}, но не возвращает",
                    [f"Ответ готов, а из функции он не выходит: без return она отдаёт None. Допиши последней строкой:",
                     f"    {pad}return {made}"], kind="unfinished", key=f"unfinished:{fn.name}")
            elif ready:                         # students = {} ... в цикле students[...] = ... - осталось отдать
                add(2, "✗", unit.file, fn.end_lineno, f"{fn.name} не дописана: в конце нет return",
                    [f"По сигнатуре {fn.name} отдаёт {SIG_WORD[ret]}, а цикл его уже собрал. Допиши последней строкой, "
                     "на одном уровне с for:", f"    {pad}return {ready}"], kind="unfinished",
                    key=f"unfinished:{fn.name}")
            elif none_expected(unit, fn) and not explicit_none(fn):
                add(2, "!", unit.file, fn.end_lineno, f"в конце функции {fn.name} нет return",
                    [f"Если до return дело не дошло, {fn.name} вернёт None молча. Программа этот None проверяет - значит, "
                     "он задуман. Напиши его явно, последней строкой:", f"    {pad}return None",
                     "И в сигнатуре: ... или None."], kind="noreturn-end", key=f"noreturn:{fn.name}")
            elif len(return_ifs(fn)) > 1 or ruled_out(fn):      # может, других случаев и нет - совет, а не ошибка
                add(2, "!", unit.file, fn.end_lineno, f"в конце функции {fn.name} нет return",
                    [f"Если ни один if не сработает, {fn.name} вернёт None, а по сигнатуре она отдаёт {SIG_WORD[ret]}. "
                     "Остался ещё случай - допиши для него return последней строкой. Случаев больше нет - последний if "
                     f"не нужен, оставь просто return.{what}"], kind="noreturn-end", key=f"noreturn:{fn.name}")
            else:
                add(2, "✗", unit.file, fn.end_lineno, f"{fn.name} не дописана: {when}, в ней нет return",
                    [f"По сигнатуре {fn.name} отдаёт {SIG_WORD[ret]}. А сейчас, {when}, она доходит до конца и отдаёт "
                     f"None. Допиши этот случай ниже, без отступа if: что функция делает и return с ответом.{what}"],
                    kind="unfinished", key=f"unfinished:{fn.name}")
            continue
        prints = sorted((n for n in nodes if isinstance(n, ast.Call) and call_name(n) == "print"),
                        key=lambda n: n.lineno)
        if prints:
            p = prints[-1]
            arg = p.args[0] if len(p.args) == 1 and not p.keywords else None
            ready = arg is not None and (ret == "str" or not isinstance(arg, (ast.JoinedStr, ast.Constant)))
            line = source_line(unit.file, p.lineno)
            add(2, "✗", unit.file, p.lineno, f"{fn.name} печатает ответ, а по сигнатуре должна его вернуть",
                [f"По сигнатуре {fn.name} отдаёт {SIG_WORD[ret]}. print только показывает на экране, а тот, кто вызвал "
                 "функцию, получает None." + (" Отдай ответ через return:" if ready else " Отдай ответ через return.")],
                kind="noreturn", key=f"noreturn:{fn.name}", node=p, before=line.strip() if ready else None,
                after=f"return {segment(unit, arg)}" if ready else None)
            continue
        guess = return_guess(fn)
        ok, spare = answer_guess(unit, fn, guess)
        if spare:
            fix = [f"Функция {spare} уже написана, но её никто не вызывает - похоже, она нужна здесь. Её ответ тоже "
                   "положи в переменную, посчитай с ним и отдай результат через return."]
        elif ok:
            fix = [f"По сигнатуре {fn.name} отдаёт {SIG_WORD[ret]}. Допиши последней строкой:", f"    {pad}return {guess}"]
        else:
            fix = [f"По сигнатуре {fn.name} отдаёт {SIG_WORD[ret]}.{what} Посчитай это в функции и допиши последней "
                   "строкой return с ответом."]
        add(2, "✗", unit.file, fn.end_lineno, f"{fn.name} пока ничего не возвращает: в ней нет return", fix,
            "Функция без return отдаёт None.", kind="noreturn", key=f"noreturn:{fn.name}")


def value_type(unit, scope, node, line_no, depth=0):
    """Какого типа значение в вызове, если это видно из кода: литерал, sorted/split, ответ своей функции по её
    сигнатуре, параметр по сигнатуре или последнее присваивание выше. Иначе None."""
    if depth > 3:
        return None
    if isinstance(node, (ast.List, ast.ListComp)):
        return "list"
    if isinstance(node, (ast.Dict, ast.DictComp)):
        return "dict"
    if isinstance(node, (ast.Set, ast.SetComp)):
        return "set"
    if isinstance(node, ast.Tuple):
        return "tuple"
    if isinstance(node, ast.Constant):
        return {bool: "bool", int: "int", float: "float", str: "str"}.get(type(node.value))
    if isinstance(node, ast.Call):
        name = call_name(node)
        if name in ("list", "sorted") or name.endswith(".split"):
            return "list"
        if name == "dict":
            return "dict"
        if name in ("len", "sum", "int", "float", "round", "abs"):
            return "float"
        if name in unit.funcs:
            return declared_types(unit.file, unit.funcs[name])[1]
        return None
    if isinstance(node, ast.Name):
        if isinstance(scope, ast.FunctionDef):
            names = [a.arg for a in scope.args.args]
            if node.id in names:
                decl = declared_types(unit.file, scope)[0][names.index(node.id)]
                how = used_as(scope, node.id)
                if decl and how and how != ("container" if decl in SIG_CONTAINERS else "number") and \
                        sent_kind(unit, scope, node.id, depth) != sig_kind(decl):
                    return None             # функция сама обращается с ним не по сигнатуре - об этом совет выше
                return decl
        last = None
        for a in own_statements(scope):
            if isinstance(a, ast.Assign) and a.lineno < line_no and len(a.targets) == 1 and \
                    isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id and \
                    (last is None or a.lineno > last.lineno):
                last = a
        return value_type(unit, scope, last.value, last.lineno, depth + 1) if last is not None else None
    return None


def sent_kind(unit, fn, name, depth):
    """Что в этом файле на самом деле передают в параметр name при вызовах fn: number, list, ... Разное или не
    видно - None. (СР2-6: discount(summe) - число, хотя внутри с ним ещё обращаются как со списком.)"""
    k = [a.arg for a in fn.args.args].index(name)
    kinds = set()
    for scope in functions_in(unit.tree) + [unit.tree]:
        for call in own_statements(scope):
            if isinstance(call, ast.Call) and call_name(call) == fn.name and k < len(call.args):
                t = value_type(unit, scope, call.args[k], call.lineno, depth + 1)
                kinds.add(sig_kind(t) if t else None)
    return kinds.pop() if len(kinds) == 1 else None


def used_as(fn, name):
    """Как функция обращается с параметром name: «container» (len, for, [], append) или «number» (счёт, сравнение)."""
    for n in own_statements(fn):
        if isinstance(n, ast.Call) and call_name(n) in ("len", "sum", "sorted", "max", "min") and n.args and \
                isinstance(n.args[0], ast.Name) and n.args[0].id == name:
            return "container"
        if isinstance(n, ast.For) and isinstance(n.iter, ast.Name) and n.iter.id == name:
            return "container"
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == name:
            return "container"
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and \
                any(isinstance(a, ast.Name) and a.id == name for a in n.args) and n.func.id not in dir(builtins):
            return "container"              # basket_sum(total): отдаёт его функции, которая ждёт список
    for n in own_statements(fn):
        if isinstance(n, (ast.BinOp, ast.Compare)) and any(isinstance(x, ast.Name) and x.id == name
                                                           for x in ast.iter_child_nodes(n)):
            return "number"
    return None


def unsplit_input(unit, scope, target, param, arg, call):
    """Лаба 12: text = input("Слова через пробел: "), uppercase(text) - функция ждёт список, а получает одну строку: нет
    split(). Находка сделана - True."""
    source, a = arg, None
    if isinstance(arg, ast.Name):
        made = [a for a in own_statements(scope) if isinstance(a, ast.Assign) and a.lineno <= call.lineno and any(
            isinstance(t, ast.Name) and t.id == arg.id for t in a.targets)]
        a = max(made, key=lambda a: a.lineno, default=None)
        source = a.value if a is not None else None
    raw = source.func.value if isinstance(source, ast.Call) and isinstance(source.func, ast.Attribute) and \
        source.func.attr == "strip" else source
    if not (isinstance(raw, ast.Call) and call_name(raw) == "input") or source.lineno != source.end_lineno:
        return False
    row = a.lineno if a is not None else call.lineno
    line = source_line(unit.file, row)
    asked = " ".join(c.value for c in ast.walk(raw) if isinstance(c, ast.Constant) and isinstance(c.value, str)).lower()
    cut = '","' if "запят" in asked else '";"' if "точк" in asked and "запят" in asked else ""
    k = char_col(line, source.end_col_offset)
    numbers = " Числа после этого ещё переведи: float(...) для каждого куска." if "числ" in asked or param.startswith("num") else ""
    seg = segment(unit, arg) if isinstance(arg, ast.Name) else "ответ input()"
    add(2, "✗", unit.file, row, f"{target.name} ждёт список, а {seg} - одна строка", [
        f"input() всегда даёт одну строку. На список слов её режет split().{numbers}" if not cut else
        f"input() всегда даёт одну строку. На куски её режет split({cut}).{numbers}"],
        "Внутри функции такой «список» - это отдельные буквы.", kind="unsplit", key=f"unsplit:{target.name}:{call.lineno}",
        node=source, before=line.strip(), after=(line[:k] + f".split({cut})" + line[k:]).strip())
    return True


def check_signature_args(unit):
    """СР2-6: d = discount(prices), а по сигнатуре discount: float -> float в неё приходит сумма (число), а не список.
    Функция написана по сигнатуре - ✗ на вызове с готовой строкой; переписана под список - совет: работает, но не по
    спецификации (на КР за это снимают)."""
    for scope in functions_in(unit.tree) + [unit.tree]:
        for call in own_statements(scope):
            if not isinstance(call, ast.Call) or call_name(call) not in unit.funcs:
                continue
            target = unit.funcs[call_name(call)]
            types, _ = declared_types(unit.file, target)
            params = [a.arg for a in target.args.args]
            for i, arg in enumerate(call.args[:len(types)]):
                decl = types[i]
                if decl and sig_kind(decl) == "list" and unsplit_input(unit, scope, target, params[i], arg, call):
                    continue
                act = value_type(unit, scope, arg, call.lineno) if decl else None
                if not act:
                    continue
                dk, ak = sig_kind(decl), sig_kind(act)
                if dk == ak or "str" in (dk, ak) or {dk, ak} == {"list", "tuple"}:
                    continue
                if not (dk in SIG_CONTAINERS or ak in SIG_CONTAINERS):
                    continue
                line = source_line(unit.file, call.lineno)
                a0, a1 = char_col(line, arg.col_offset), char_col(line, arg.end_col_offset)
                seg = line[a0:a1] if arg.lineno == arg.end_lineno == call.lineno else unparse(arg)
                sig_text = f"{target.name}: {' '.join(t or '?' for t in types)} -> " \
                           f"{declared_types(unit.file, target)[1] or '?'}"
                better = None               # summe = basket_sum(prices) - то, что обещает сигнатура
                for a in own_statements(scope):
                    if isinstance(a, ast.Assign) and a.lineno < call.lineno and len(a.targets) == 1 and \
                            isinstance(a.targets[0], ast.Name) and a.targets[0].id != seg and \
                            sig_kind(value_type(unit, scope, a.value, a.lineno) or "") == dk:
                        uses = isinstance(a.value, ast.Call) and any(unparse(x) == seg for x in a.value.args)
                        if better is None or uses or a.lineno > better[0].lineno and not better[1]:
                            better = (a, uses)
                name = better[0].targets[0].id if better else None
                how = used_as(target, params[i])
                if how == ("container" if ak in SIG_CONTAINERS else "number"):
                    add(5, "!", unit.file, call.lineno,
                        f"{target.name} написана не по своей сигнатуре: в неё приходит {SIG_WORD[ak]}, а не "
                        f"{SIG_WORD[dk]}",
                        [f"По сигнатуре ({sig_text}) в {target.name} приходит {SIG_WORD[dk]}. А ты передаёшь {seg} - "
                         f"{SIG_WORD[ak]}, и внутри {target.name} работаешь с {params[i]} {SIG_WITH[ak]}. Работает, но "
                         f"не по спецификации - на КР за это снимают баллы. Как по сигнатуре: передай "
                         + (f"{name} ({SIG_WORD[dk]})" if name else SIG_WORD[dk]) +
                         f", а внутри {target.name} считай с {params[i]} {SIG_WITH[dk]}."],
                        kind="sigarg", key=f"sigarg:{target.name}:{call.lineno}", node=arg)
                else:
                    fix = [f"Сигнатура {sig_text} обещает: в {target.name} приходит {SIG_WORD[dk]}, а не "
                           f"{SIG_WORD[ak]}." + (f" Передай {name}:" if name else
                                                 f" Передай {SIG_WORD[dk]} - его считают до вызова.")]
                    if not name and ak == "number" and isinstance(scope, ast.FunctionDef) and \
                            isinstance(arg, ast.Name) and arg.id in params_of(scope):
                        up = unit.parent.get(call)      # summe = basket_sum(total) в discount: total - уже сумма
                        var = up.targets[0].id if isinstance(up, ast.Assign) and len(up.targets) == 1 and \
                            isinstance(up.targets[0], ast.Name) else None
                        fix = [f"{target.name} ждёт {SIG_WORD[dk]}, а {seg} - уже готовое число: таким оно пришло в "
                               f"{scope.name}. Этот вызов здесь не нужен" +
                               (f": убери строку {call.lineno}, а дальше в {scope.name} пиши {seg} вместо {var}."
                                if var and var != seg else f" - считай прямо с {seg}.")]
                    add(3, "✗", unit.file, call.lineno,
                        f"{target.name}({seg}): по сигнатуре {target.name} получает {SIG_WORD[dk]}, а {seg} - "
                        f"{SIG_WORD[ak]}", fix, kind="sigarg", key=f"sigarg:{target.name}:{call.lineno}", node=arg,
                        before=line.strip() if name else None,
                        after=(line[:a0] + name + line[a1:]).strip() if name else None)


# ============================================================== модуль 3: спецификации и устройство тестов
FIELD = {
    "sig": re.compile(r"^\s*(сигнатура|signatur|signature)\s*:\s*(.*)$", re.I),
    "param": re.compile(r"^\s*(параметр|parameter|param)\s+([A-Za-z_]\w*)", re.I),
    "result": re.compile(r"^\s*(результат|ergebnis|rückgabe\w*|rueckgabe\w*|return|returns|nachbedingung)\s*:\s*(.*)$",
                         re.I),
    "pre": re.compile(r"^\s*(предусловие|vorbedingung|precondition)\s*:\s*(.*)$", re.I),
    "side": re.compile(r"^\s*(побочн\w*\s+эффект\w*|seiteneffekt\w*|nebeneffekt\w*|nebenwirkung\w*)\s*:\s*(.*)$", re.I),
}
HELPER_PREFIXES = ("test", "check_", "run_all", "assert", "annahme")
EQUAL_HELPERS = ("check_equal", "annahme_gleich")      # (то, что вернула функция, ожидаемое, сообщение)
CLOSE_HELPERS = ("check_close",)
ASSERT_HELPERS = EQUAL_HELPERS + CLOSE_HELPERS


NO_EFFECT = re.compile(r"^\s*(нет\w*|keine?|none|-)\s*\.?\s*$", re.I)


def is_helper(name):
    return name == "main" or name.startswith(HELPER_PREFIXES) or name in ("check",)


# numpydoc - так docstring пишет лектор (19.12, слайд «Docstrings») и так его вставляет Spyder: """ + Enter под def
SECTION = re.compile(r"^\s*(parameters?|params?|arguments?|args|returns?|rückgabe\w*|rueckgabe\w*|yields?|raises?|"
                     r"notes?|examples?|see also|vorbedingung\w*|preconditions?|nachbedingung\w*|seiteneffekt\w*|"
                     r"side effects?)\s*:?\s*$", re.I)
DASHES = re.compile(r"^\s*-{3,}\s*$")
SECTION_KIND = (("param", ("param", "argument", "args")), ("result", ("return", "rückgabe", "rueckgabe", "yield",
                                                                       "nachbedingung")),
                ("pre", ("vorbedingung", "precondition")), ("side", ("seiteneffekt", "side effect")))
SPYDER_PLACEHOLDERS = re.compile(r"\bDESCRIPTION\b|:\s*TYPE\s*$|^\s*TYPE\s*$")


def section_kind(word):
    word = word.lower()
    return next((kind for kind, stems in SECTION_KIND if word.startswith(stems)), "other")


def parse_spec(doc):
    """Поля docstring-спецификации: описание, сигнатура, параметры, результат (с продолжением строк) и т. д.
    Понимает и подписи строками («Vorbedingung: ...», «Результат: ...»), и разделы numpydoc, как у лектора и в
    заготовке Spyder: «Parameters» / «----------» / «x : int», «Returns» / «-------» / «int»."""
    spec = {"desc": "", "sig": None, "params": [], "result": None, "pre": None, "side": None, "style": "lines"}
    current = None
    section, base = None, None
    lines = doc.split("\n")
    skip = False
    for k, raw in enumerate(lines):
        if skip:
            skip = False
            continue
        line = raw.rstrip()
        if not line.strip():
            current = None
            continue
        head = SECTION.match(line)
        if head and k + 1 < len(lines) and DASHES.match(lines[k + 1]):
            section, base, skip, current = section_kind(head.group(1)), None, True, None
            spec["style"] = "numpy"
            if section in ("result", "pre", "side") and spec[section] is None:
                spec[section] = ""
            continue
        matched = False
        for key, rx in FIELD.items():
            m = rx.match(line)
            if m:
                matched = True
                if key == "param":
                    spec["params"].append(m.group(2))
                    current = None
                else:
                    spec[key] = m.group(2).strip()
                    current = key
                section = None
                break
        if matched:
            continue
        if section == "param":
            indent = len(raw) - len(raw.lstrip())
            if base is None:
                base = indent
            m = re.match(r"^\s*([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*(?::\s*(.*))?$", line)
            if indent <= base and m:
                names = [p.strip() for p in m.group(1).split(",")]
                spec["params"] += names
                for p in names:
                    spec.setdefault("ptypes", {})[p] = (m.group(2) or "").strip()
            continue
        if section in ("result", "pre", "side"):
            spec[section] = (spec[section] + " " + line.strip()).strip()
            continue
        if section == "other":
            continue
        if current and raw.startswith((" ", "\t")) and spec.get(current) is not None:
            spec[current] += " " + line.strip()
        elif not spec["desc"] and current is None:
            spec["desc"] = line.strip()
    return spec


def fully_annotated(fn):
    """Сигнатура прямо в def: у каждого параметра тип и есть -> (как def ggt(a:int, b:int) -> int: у лектора)."""
    return fn.returns is not None and all(a.annotation is not None for a in fn.args.args if a.arg != "self")


def spec_style(unit):
    """Как оформлены спецификации в этом файле: "numpy" (Parameters / Returns, как вставляет Spyder), "de" (подписи
    лектора: Signatur, Parameter, Rückgabewert, Vorbedingung, Seiteneffekte) или "ru" (наши лекции 11-15)."""
    styles = []
    for fn in functions_in(unit.tree):
        doc = ast.get_docstring(fn) or ""
        if not doc:
            continue
        if parse_spec(doc)["style"] == "numpy":
            styles.append("numpy")
        elif re.search(r"(?im)^\s*(signatur|rückgabe\w*|rueckgabe\w*|vorbedingung|seiteneffekt\w*|parameter\s+\w)",
                       doc):
            styles.append("de")
        elif re.search(r"(?im)^\s*(сигнатура|результат|предусловие|побочн)", doc):
            styles.append("ru")
    return max(("de", "numpy", "ru"), key=lambda s: styles.count(s)) if styles else "ru"


LABELS = {   # подписи пунктов спецификации в стиле файла: (как назвать в тексте, строка-заготовка)
    "ru": {"sig": "Сигнатура", "param": "Параметр", "result": "Результат", "pre": "Предусловие",
           "side": "Побочные эффекты", "none": "нет"},
    "de": {"sig": "Signatur", "param": "Parameter", "result": "Rückgabewert", "pre": "Vorbedingung",
           "side": "Seiteneffekte", "none": "Keine"},
    "numpy": {"sig": "Signatur", "param": "Parameters", "result": "Returns", "pre": "Vorbedingung",
              "side": "Seiteneffekte", "none": "Keine"},
}


def call_assigned_before(unit, node, name):
    """Вызов, результат которого положили в name последним перед строкой node (в той же функции): erg = ggt(13,35)."""
    fn = inside(node, unit.parent, (ast.FunctionDef,))
    best = None
    for st in ast.walk(fn) if fn is not None else []:
        if isinstance(st, ast.Assign) and getattr(st, "lineno", 0) < node.lineno and isinstance(st.value, ast.Call) and \
                any(isinstance(t, ast.Name) and t.id == name for t in st.targets):
            if best is None or st.lineno > best.lineno:
                best = st
    return best.value if best is not None else None


def effects_text(effects, style):
    """Побочные эффекты словами того же языка, что подписи спецификации: в немецкой - по-немецки."""
    if style == "ru":
        return ", ".join(effects)
    words = {"печатает": "Ausgabe auf der Konsole", "спрашивает input": "Eingabe von der Konsole",
             "пишет файл": "schreibt eine Datei", "случайность": "Zufallszahlen"}
    return ", ".join(words.get(e, re.sub(r"^меняет (\w+)", r"ändert \1", e)) for e in effects)


def assertion_call(unit, node):
    """Проверка теста check_equal / annahme_gleich: что проверяют - вызов функции. У лектора сначала
    erg = ggt(13,35), потом annahme_gleich(erg, 1, ...) - тогда берём вызов из присваивания перед проверкой."""
    if not node.args:
        return None
    first = node.args[0]
    if isinstance(first, ast.Call):
        return first
    if isinstance(first, ast.Name):
        return call_assigned_before(unit, node, first.id)
    return None


def helper_style(unit):
    """Чем проверяет тесты этот файл: "annahme" (annahme_gleich, как у лектора 19.12) или "check" (check_equal)."""
    for n in ast.walk(unit.tree):
        if (isinstance(n, ast.FunctionDef) and n.name.startswith("annahme")) or \
                (isinstance(n, ast.Call) and call_name(n).startswith("annahme")):
            return "annahme"
    return "check"


def test_check_line(unit, call, expected, label, args_text=None):
    """Строка-проверка для подсказки в стиле файла: check_equal(f(5), 7, "граница") или, как у лектора,
    annahme_gleich(f(5), 7, " TF: 5 -> 7")."""
    if helper_style(unit) == "annahme":
        shown = args_text if args_text is not None else re.sub(r"^\w+\((.*)\)$", r"\1", call)
        return f"annahme_gleich({call}, {expected}, \" TF: {shown} -> {expected}\")"
    return f"check_equal({call}, {expected}, \"{label}\")"


def split_types(text):
    """«int, (f,f,f) str» -> ['int', '(f,f,f)', 'str'] (запятые и пробелы вне скобок)."""
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if depth == 0 and ch in ", ":
            if cur.strip():
                out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def annotation_text(node):
    return unparse(node) if node is not None else None


def guess_param_type(fn, name):
    for a in fn.args.args:
        if a.arg == name and a.annotation is not None:
            return annotation_text(a.annotation)
    defaults = dict(zip([a.arg for a in fn.args.args][-len(fn.args.defaults):], fn.args.defaults)) \
        if fn.args.defaults else {}
    if name in defaults and isinstance(defaults[name], ast.Constant) and defaults[name].value is not None:
        return type(defaults[name].value).__name__
    t = guess_type(name)
    return t if t != "?" else "?"


def guess_result_type(fn):
    if fn.returns is not None:
        return annotation_text(fn.returns)
    t = guess_return(fn)
    return t


TYPE_WORDS = {bool: "bool", int: "int", float: "float", str: "str", list: "list", dict: "dict", tuple: "tuple",
              set: "set"}


def literal_types(unit, fn):
    """Типы по вызовам с готовыми значениями: discount(100, True) -> ["int", "bool"]; ответ - по check_equal."""
    params = [p for p in params_of(fn) if p != "self"]
    seen = [set() for _ in params]
    result = set()
    for node in ast.walk(unit.tree) if unit is not None else []:
        if isinstance(node, ast.Call) and call_name(node) == fn.name:
            for i, a in enumerate(node.args[:len(params)]):
                try:
                    v = ast.literal_eval(a)
                except Exception:
                    continue
                if type(v) in TYPE_WORDS:
                    seen[i].add(TYPE_WORDS[type(v)])
        if isinstance(node, ast.Call) and call_name(node) in ASSERT_HELPERS and len(node.args) >= 2:
            tested = assertion_call(unit, node)
            if tested is None or call_name(tested) != fn.name:
                continue
            try:
                v = ast.literal_eval(node.args[1])
            except Exception:
                continue
            if type(v) in TYPE_WORDS:
                result.add(TYPE_WORDS[type(v)])

    def one(types):
        if types == {"int", "float"}:
            return "float"
        return next(iter(types)) if len(types) == 1 else None
    return [one(t) for t in seen], one(result)


def spec_template(fn, pad, unit=None):
    """Готовая спецификация для вставки под def - в том же стиле, что остальные спецификации файла (наши русские
    подписи, подписи лектора или разделы numpydoc, как вставляет Spyder)."""
    params = [p for p in params_of(fn) if p != "self"]
    by_call, by_test = literal_types(unit, fn)
    kinds = [by_call[i] or guess_param_type(fn, p) for i, p in enumerate(params)]
    types = ", ".join(kinds)
    ret = guess_result_type(fn)
    if by_test and ret in ("?", "...", "", None):
        ret = by_test
    effects = side_effects(fn)
    style = spec_style(unit) if unit is not None else "ru"
    L = LABELS[style]
    result = "..."
    if returns_none_somewhere(fn):
        result = "...; None, если ..."
    side = effects_text(effects, style) if effects else L["none"]
    if style == "numpy":
        lines = [f'{pad}"""', f"{pad}(что делает функция - одной строкой)", ""]
        if params:
            lines += [f"{pad}Parameters", f"{pad}----------"]
            for p, t in zip(params, kinds):
                lines += [f"{pad}{p} : {t if t != '?' else '...'}", f"{pad}    ..."]
            lines.append("")
        lines += [f"{pad}Returns", f"{pad}-------", f"{pad}{ret if ret not in ('?', None, '') else '...'}",
                  f"{pad}    {result}", "", f"{pad}Vorbedingung: ...", f"{pad}Seiteneffekte: {side}", f'{pad}"""']
        return lines
    lines = [f'{pad}"""', f"{pad}(что делает функция - одной строкой)", "",
             f"{pad}{L['sig']}: {fn.name}: {types} -> {ret}".replace(":  ->", ": ->")]
    for p in params:
        lines.append(f"{pad}{L['param']} {p}: ...")
    lines += [f"{pad}{L['result']}: {result}", f"{pad}{L['pre']}: ...", f"{pad}{L['side']}: {side}", f'{pad}"""']
    return lines


SPEC_LABELS = {"sig": ["Сигнатура", "Signatur"], "result": ["Результат", "Rückgabewert", "Ergebnis"],
               "pre": ["Предусловие", "Vorbedingung"], "side": ["Побочные эффекты", "Seiteneffekte"]}


def label_typos(unit, doc_node, spec):
    """Пункт есть, но назван с опечаткой: «Vorbereitung:» вместо «Vorbedingung:» (его конспект 17.12). Тогда не
    «допиши пункт» (он уже есть), а «поправь слово». Найденный пункт засчитывается в spec."""
    labels = {label.lower(): (field, label) for field, names in SPEC_LABELS.items() for label in names}
    out = []
    for ln in range(doc_node.lineno, (getattr(doc_node, "end_lineno", None) or doc_node.lineno) + 1):
        text = source_line(unit.file, ln)
        body = text.strip().lstrip("\"'").strip()
        m = re.match(r"([^\W\d_][\w ]*?)\s*:", body)
        if not m or any(rx.match(body) for rx in FIELD.values()):
            continue
        best = difflib.get_close_matches(m.group(1).lower(), list(labels), n=1, cutoff=0.75)
        if not best:
            continue
        field, right = labels[best[0]]
        if spec.get(field) is not None:
            continue
        spec[field] = body.split(":", 1)[1].strip()
        if "".join(LATIN_TO_CYR.get(ch, ch) for ch in m.group(1)).lower() == right.lower():
            continue                            # «Сигнатурa» с латинской a: об этой букве скажет check_latin
        out.append((field, m.group(1), right, ln, text))
    return out


PARAM_WORD = r"(параметры?|parameters?|param)"


def param_label_typos(unit, doc_node, spec, params):
    """Параметр описан, но строка начата не так: «Параметр: text: ...», «Параметр - text ...», «text: ...» (его лаба 11, 25.12).
    Тогда не «допиши пункт», а поправь начало. Найденные засчитываются в spec. [(имя, строка, новая строка, что не так)]"""
    out, inside_label = [], 10 ** 6             # отступ последнего пункта: строки правее - его продолжение
    for ln in range(doc_node.lineno, (getattr(doc_node, "end_lineno", None) or doc_node.lineno) + 1):
        text = source_line(unit.file, ln)
        body = text.strip().lstrip("\"'").strip()
        indent = len(text) - len(text.lstrip())
        if any(rx.match(text) for rx in FIELD.values()):
            inside_label = indent
            continue
        m = re.match(PARAM_WORD + r"\s*(?:№?\s*\d+)?\s*([:\-–—])\s*([A-Za-z_]\w*)\s*(.*)$", body, re.I)
        bare = None if m or indent > inside_label else re.match(r"([A-Za-z_]\w*)\s*[:\-–—]\s*(\S.*)$", body)
        name, rest = (m.group(3), m.group(4)) if m else (bare.group(1), ": " + bare.group(2)) if bare else (None, "")
        if name not in params or name in spec["params"] or any(re.search(rf"(?<!\w){p}\s*[:\-–—]", rest) for p in params if p != name):
            continue
        rest = re.sub(r"^\s*[:\-–—]\s*", "", rest).rstrip()
        word = "Parameter" if m and m.group(1).lower().startswith("parameter") else "Параметр"
        spec["params"].append(name)
        out.append((name, ln, f"{word} {name}: {rest}", "" if m is None else m.group(2)))
    return out


def check_specs(unit):
    """У каждой функции - спецификация в docstring (как на лекциях 11-15 и на PL4) и она совпадает с кодом."""
    for fn in [n for n in unit.tree.body if isinstance(n, ast.FunctionDef)]:
        if is_helper(fn.name):
            continue
        pad = " " * (fn.body[0].col_offset if fn.body else fn.col_offset + 4)
        doc = ast.get_docstring(fn)
        params = [p for p in params_of(fn) if p != "self"]
        if not doc:
            add(6, "!", unit.file, fn.lineno, f"у функции {fn.name} нет спецификации",
                [f"Сразу под строкой def {fn.name}(...) вставь спецификацию и допиши вместо ... (типы я угадал по "
                 "именам и вызовам - проверь):"] + ["    " + x for x in spec_template(fn, "", unit)],
                "На PL4 спецификация каждой функции - часть задания.", kind="nospec", key=f"nospec:{fn.name}",
                span=text_span(unit.file, fn.lineno, fn.name))
            continue
        spec = parse_spec(doc)
        doc_node = fn.body[0]
        for field, word, right, ln, text in label_typos(unit, doc_node, spec):
            add(6, "!", unit.file, ln, f"в спецификации {fn.name} «{word}:» - похоже, опечатка: пункт называется "
                f"«{right}:»", ["Поправь слово в этой строке - тогда пункт засчитается:"],
                "Пункты спецификации называют одинаково во всех функциях - так их и читает преподаватель.",
                kind="speclabel", key=f"speclabel:{fn.name}:{field}", before=text.strip(),
                after=text.strip().replace(word, right, 1))
        style = "numpy" if spec["style"] == "numpy" else spec_style(unit)
        L = LABELS[style]
        shifted = param_label_typos(unit, doc_node, spec, params) if style != "numpy" else []
        if shifted:
            signs = {x[3] for x in shifted}
            word = shifted[0][2].split(" ")[0]
            title = f"в спецификации {fn.name} лишнее двоеточие после слова «{word}»" if signs == {":"} else \
                f"в спецификации {fn.name} перед именем параметра нет слова «{word}»" if signs == {""} else \
                f"в спецификации {fn.name} параметры записаны не по шаблону"
            many = len(shifted) > 1
            add(6, "!", unit.file, shifted[0][1], title,
                [f"По шаблону после слова «{word}» сразу имя, а двоеточие - после имени:"] + (["    " + x[2] for x in shifted] if many else []),
                "Пункты спецификации пишут одинаково во всех функциях - так их и читает преподаватель.", kind="speclabel",
                key=f"speclabel:{fn.name}:param", before=None if many else source_line(unit.file, shifted[0][1]).strip(),
                after=None if many else shifted[0][2])
            FOUND[-1]["lines"] = [x[1] for x in shifted]
        holders = [ln for ln in range(doc_node.lineno, (getattr(doc_node, "end_lineno", None) or doc_node.lineno) + 1)
                   if SPYDER_PLACEHOLDERS.search(source_line(unit.file, ln))]
        if holders:
            words = sorted({w for ln in holders for w in ("DESCRIPTION", "TYPE") if w in source_line(unit.file, ln)})
            add(6, "!", unit.file, holders[0], f"в спецификации {fn.name} остались заготовки Spyder: "
                f"{' и '.join(words)} ({plural(len(holders), 'строка', 'строки', 'строк')} "
                f"{', '.join(map(str, holders[:4]))})",
                ["Spyder вставил шаблон, а текст не дописан. Вместо DESCRIPTION напиши словами, что это за значение; "
                 "вместо TYPE - тип (int, float, str, list, dict ...)."],
                "Незаполненный шаблон - не спецификация: преподаватель засчитывает только описанное.", kind="specholder",
                key=f"specholder:{fn.name}", span=text_span(unit.file, holders[0], words[0]))
        missing = []        # (что не хватает, [строки-заготовки])
        if not spec["desc"]:
            missing.append(("описания", ["(что делает функция - одной строкой)"]))
        if spec["sig"] is None and not fully_annotated(fn) and style != "numpy":
            types = ", ".join(guess_param_type(fn, p) for p in params)
            missing.append((f"строки «{L['sig']}»", [f"{L['sig']}: {fn.name}: {types} -> {guess_result_type(fn)}"]))
        lost = [p for p in params if p not in spec["params"]]
        if lost and style == "numpy":
            lines = [] if spec["params"] else ["Parameters", "----------"]
            for p in lost:
                t = guess_param_type(fn, p)
                lines += [f"{p} : {t if t != '?' else '...'}", "    ..."]
            missing.append((f"{', '.join(lost)} в разделе Parameters" if spec["params"] else "раздела Parameters",
                            lines))
        else:
            for p in lost:
                missing.append((f"«{L['param']} {p}»", [f"{L['param']} {p}: ..."]))
        if spec["result"] is None:
            if style == "numpy":
                ret = guess_result_type(fn)
                missing.append(("раздела Returns", ["Returns", "-------", ret if ret not in ("?", None, "") else "...",
                                                    "    ..."]))
            else:
                missing.append((f"строки «{L['result']}»", [f"{L['result']}: ..." + "".join(
                    f"; {c}, если ..." for c in error_codes(fn))]))
        if spec["pre"] is None:
            missing.append((f"строки «{L['pre']}»", [f"{L['pre']}: ... (или «{L['none'].lower()}»)"]))
        if spec["side"] is None:
            effects = side_effects(fn)
            missing.append((f"строки «{L['side']}»", [f"{L['side']}: {effects_text(effects, style) if effects else L['none']}"]))
        if missing:
            names = ", ".join(m[0] for m in missing)
            add(6, "!", unit.file, doc_node.lineno, f"в спецификации {fn.name} нет {names}",
                ["Допиши в docstring (перед закрывающими \"\"\"):"] + ["    " + x for m in missing for x in m[1]],
                f"Полная спецификация: описание, {'сигнатура (типы в def), ' if style == 'numpy' else 'сигнатура, '}"
                "каждый параметр, результат, предусловие, побочные эффекты.",
                kind="specfields", key=f"specfields:{fn.name}")
        for p, t in spec.get("ptypes", {}).items():
            arg = next((a for a in fn.args.args if a.arg == p and a.annotation is not None), None)
            have = annotation_text(arg.annotation) if arg is not None else None
            if have and t and t.upper() != "TYPE" and t.replace(" ", "") != have.replace(" ", ""):
                add(7, "!", unit.file, doc_node.lineno, f"в def {fn.name} у {p} тип {have}, а в docstring - {t}",
                    ["Спецификация должна точно описывать код: напиши один и тот же тип в обоих местах."],
                    "Это «Konsistenz von Spezifikation und Implementierung» с лекции 19.12.", kind="spectype",
                    key=f"spectype:{fn.name}:{p}")
        extra = [p for p in spec["params"] if p not in params]
        if extra:
            add(6, "!", unit.file, doc_node.lineno, f"в спецификации {fn.name} описан параметр {extra[0]}, а в def его нет",
                [f"Параметры в def: {', '.join(params) or 'нет'}. Имя в спецификации должно совпадать с def."],
                kind="specparam", key=f"specparam:{fn.name}")
        if spec["sig"]:
            check_signature_line(unit, fn, spec, params, doc_node)
        has_value = any(isinstance(r, ast.Return) and r.value is not None and not
                        (isinstance(r.value, ast.Constant) and r.value.value is None) for r in own_statements(fn))
        result = (spec["result"] or "").lower()
        if returns_none_somewhere(fn) and has_value and spec["result"] is not None and "none" not in result and \
                not true_or_false(unit.file, fn):       # для True/False скажет check_none_for_false
            where_none = next((r.lineno for r in own_statements(fn) if isinstance(r, ast.Return) and
                               (r.value is None or (isinstance(r.value, ast.Constant) and r.value.value is None))),
                              fn.end_lineno)
            add(6, "!", unit.file, doc_node.lineno, f"{fn.name} иногда возвращает None (строка {where_none}), а в "
                f"«{L['result']}» об этом ни слова", 
                [f"Допиши в «{L['result']}», когда будет None:", f"    None, если {none_when(fn)}"] if none_when(fn) else
                [f"Допиши в «{L['result']}», когда будет None, например: «...; None, если список пустой»."],
                "На PL4 это проверяют: спецификация должна описывать и неправильные данные.", kind="specnone",
                key=f"specnone:{fn.name}")
        stale_precondition(unit, fn, spec, L["pre"], doc_node)
        unsaid = codes_unsaid(fn, spec["result"]) if spec["result"] is not None else []
        if unsaid:
            add(6, "!", unit.file, doc_node.lineno, f"{fn.name} возвращает {word_list(unsaid)}, а в «{L['result']}» об этом ни "
                "слова", [f"Это не обычный ответ, а знак, что вход неправильный. Допиши в «{L['result']}», когда какой бывает: "
                          "«...; " + "; ".join(f"{c}, если ..." for c in unsaid) + "»."],
                "Иначе по спецификации не понять, что значит такой ответ.", kind="speccodes", key=f"speccodes:{fn.name}")
        effects = side_effects(fn)
        side = (spec["side"] or "").lower()
        if spec["side"] is not None and effects and re.match(r"^\s*(нет|keine?|none|-)\s*\.?\s*$", side):
            add(6, "!", unit.file, doc_node.lineno, f"в спецификации {fn.name} «{L['side']}: {spec['side'].strip()}», а "
                f"функция {', '.join(effects)}", [f"Напиши в «{L['side']}», что функция делает кроме return: "
                                                  f"{effects_text(effects, style)}."], kind="specside",
                key=f"specside:{fn.name}")
        if fn.returns is None and not any(a.annotation is not None for a in fn.args.args if a.arg != "self"):
            line = source_line(unit.file, fn.lineno)
            types = split_types(spec["sig"].split("->")[0].split(":", 1)[-1]) if spec["sig"] and ":" in spec["sig"] \
                else []
            ret = spec["sig"].split("->")[1].strip() if spec["sig"] and "->" in spec["sig"] else guess_result_type(fn)
            pieces = []
            for k, p in enumerate(params):
                t = types[k] if k < len(types) and re.fullmatch(r"[A-Za-z_]\w*", types[k] or "") else \
                    guess_param_type(fn, p)
                t = {"f": "float", "i": "int", "s": "str", "b": "bool"}.get(t, t)
                pieces.append(f"{p}: {t}" if t != "?" else p)
            ret = {"f": "float", "i": "int", "s": "str", "b": "bool"}.get(ret, ret)
            new = f"def {fn.name}({', '.join(pieces)})" + (f" -> {ret}" if re.fullmatch(r"[A-Za-z_]\w*", ret or "")
                                                           else "") + ":"
            add(7, "!", unit.file, fn.lineno, f"у {fn.name} нет аннотаций типов",
                ["Как на лекции 11: типы - прямо в заголовке."], kind="annot", key=f"annot:{fn.name}",
                before=line.strip(), after=new)


def check_signature_line(unit, fn, spec, params, doc_node):
    sig = spec["sig"]
    m = re.match(r"\s*([A-Za-z_]\w*)\s*:\s*(.*)$", sig)
    if not m:
        return
    name, rest = m.group(1), m.group(2)
    line_no = doc_node.lineno
    for k, raw in enumerate(ast.get_source_segment(unit.source, doc_node).split("\n") if
                            ast.get_source_segment(unit.source, doc_node) else []):
        if FIELD["sig"].match(raw.strip().strip('"').strip("'")) or "игнатур" in raw or "ignatur" in raw:
            line_no = doc_node.lineno + k
            break
    if name != fn.name:
        add(6, "!", unit.file, line_no, f"в сигнатуре имя {name}, а функция называется {fn.name}",
            ["Имя в строке «Сигнатура» - как в def."], kind="signame", key=f"signame:{fn.name}",
            span=text_span(unit.file, line_no, name), before=source_line(unit.file, line_no).strip(),
            after=source_line(unit.file, line_no).strip().replace(name + ":", fn.name + ":", 1))
    if "->" not in rest:
        add(6, "!", unit.file, line_no, f"в сигнатуре {fn.name} нет «->» и типа результата",
            [f"Сигнатура: имя: типы параметров -> тип результата. Например: {fn.name}: "
             f"{', '.join(guess_param_type(fn, p) for p in params)} -> {guess_result_type(fn)}"],
            kind="sigarrow", key=f"sigarrow:{fn.name}")
        return
    left, right = rest.split("->", 1)
    types = split_types(left)
    commas = "," in re.sub(r"\([^)]*\)", "", left)
    if commas:
        types = [x.strip() for x in re.split(r",(?![^(]*\))", left) if x.strip()]
    wrong = len(types) != len(params) if commas else len(types) < len(params)
    if wrong and not (len(params) == 0 and left.strip() in ("", "-", "нет")):
        add(6, "!", unit.file, line_no, f"в сигнатуре {fn.name} {len(types)} "
            f"{plural(len(types), 'тип', 'типа', 'типов')} параметров, а параметров в def {len(params)}",
            [f"По одному типу на каждый параметр, по порядку: {', '.join(params) or 'параметров нет'}."],
            kind="sigcount", key=f"sigcount:{fn.name}")
    ret = right.strip().lower()
    has_value = any(isinstance(r, ast.Return) and r.value is not None and not
                    (isinstance(r.value, ast.Constant) and r.value.value is None) for r in own_statements(fn))
    if ret in ("none", "nichts", "ничего") and has_value:
        add(6, "!", unit.file, line_no, f"в сигнатуре {fn.name} результат None, а функция возвращает значение",
            ["Справа от -> - тип того, что стоит в return."], kind="sigret", key=f"sigret:{fn.name}")
    elif ret not in ("none", "nichts", "ничего", "") and not has_value and not is_empty(fn):
        add(6, "!", unit.file, line_no, f"в сигнатуре {fn.name} результат {right.strip()}, а функция ничего не "
            "возвращает", ["Либо функция должна заканчиваться return с результатом, либо справа от -> пиши None."],
            kind="sigret", key=f"sigret:{fn.name}")


CHECK_NAMES = ("check_equal", "check_close", "check", "assert_equal", "check_true", "check_false", "check_none",
               "annahme_gleich")


def test_functions(unit):
    return [n for n in unit.tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")
            and not [a for a in n.args.args]]


def check_test_structure(unit):
    """Тесты: на каждую функцию, каждый вызывается, каждый что-то проверяет; функция тестируема."""
    tests = test_functions(unit)
    funcs = [n for n in unit.tree.body if isinstance(n, ast.FunctionDef) and not is_helper(n.name)]
    helper = "annahme_gleich" if helper_style(unit) == "annahme" else "check_equal"
    if not tests:
        if funcs and spec_mode(unit) and any(w in (unit.cell or "").lower() for w in ("тест", "test")):
            add(6, "!", unit.file, funcs[0].lineno, "тестов нет", [f"Напиши функцию test_<имя> с проверками "
                                                                   f"{helper}(...) и вызови её."], kind="notests")
        return
    tested = set()
    for t in tests:
        for c in ast.walk(t):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name):
                tested.add(c.func.id)
    for fn in funcs:
        if fn.name not in tested:
            name = fn.name
            pad = ""
            params = [p for p in params_of(fn) if p != "self"]
            args = ", ".join("..." for _ in params)
            if helper == "annahme_gleich":      # как писал лектор 19.12: Testfall, erg = ..., annahme_gleich
                body = []
                for k, label in enumerate(("обычный случай", "граница", "неправильные данные"), 1):
                    body += [f"        #Testfall {k} - {label}", f"        erg = {name}({args})",
                             f"        annahme_gleich(erg, ..., \" TF{k}: ... -> ...\")"]
            else:
                body = [f"        check_equal({name}({args}), ..., \"{label}\")"
                        for label in ("обычный случай", "граница", "неправильные данные")]
            add(6, "!", unit.file, fn.lineno, f"для функции {name} нет теста",
                ["Допиши тест-функцию и вызови её (или добавь в run_all_tests):", f"    def test_{name}():"] + body,
                "На PL4 тесты на каждую функцию - часть задания.", kind="untested", key=f"untested:{name}",
                span=text_span(unit.file, fn.lineno, name))
    runner = unit.funcs.get("run_all_tests")
    runner_calls = {call_name(c) for c in ast.walk(runner) if isinstance(c, ast.Call)} if runner else set()
    top_calls = {call_name(st.value) for st in unit.tree.body if isinstance(st, ast.Expr) and
                 isinstance(st.value, ast.Call)}
    for t in tests:
        if t.name not in runner_calls and t.name not in top_calls:
            where_add = "в run_all_tests()" if runner else "в конец ячейки"
            add(6, "!", unit.file, t.lineno, f"тест {t.name} нигде не вызывается - он не запустится",
                [f"Допиши вызов {where_add}:", f"    {'    ' if runner else ''}{t.name}()"], kind="testnotcalled",
                key=f"testnotcalled:{t.name}", span=text_span(unit.file, t.lineno, t.name))
        has_check = any(isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and call_name(n).startswith(
            ("check", "assert", "annahme"))) for n in ast.walk(t))
        if not has_check:
            add(6, "!", unit.file, t.lineno, f"тест {t.name} ничего не проверяет",
                [f"Тест сравнивает то, что вернула функция, с тем, что должно быть, - через {helper}(...) или "
                 "assert. Просто вызвать функцию или напечатать результат - не тест."], kind="emptytest",
                key=f"emptytest:{t.name}", span=text_span(unit.file, t.lineno, t.name))
        for c in [n for n in ast.walk(t) if isinstance(n, ast.Call) and call_name(n) in ASSERT_HELPERS]:
            if len(c.args) >= 2 and is_literal(c.args[0]) and \
                    (isinstance(c.args[1], ast.Call) or (isinstance(c.args[1], ast.Name) and
                                                         call_assigned_before(unit, c, c.args[1].id) is not None)):
                line = source_line(unit.file, c.lineno)
                a, b = segment(unit, c.args[0]), segment(unit, c.args[1])
                first = "ist" if call_name(c) == "annahme_gleich" else "то, что вернула функция"
                then = "soll" if call_name(c) == "annahme_gleich" else "ожидаемое"
                add(7, "!", unit.file, c.lineno, f"в {call_name(c)} перепутан порядок: сначала {first}, потом {then}",
                    ["Иначе сообщение об ошибке перепутает «ожидалось» и «получено»."],
                    kind="argorder", key=f"argorder:{c.lineno}", node=c.args[0], before=line.strip(),
                    after=line.strip().replace(f"{a}, {b}", f"{b}, {a}", 1))
    if runner and "run_all_tests" not in top_calls:
        add(6, "!", unit.file, runner.lineno, "run_all_tests() нигде не вызывается - тесты не запустятся",
            ["Допиши в самый низ (ячейки или файла), перед main():", "    run_all_tests()"], kind="runnernotcalled")
    for fn in funcs:
        if fn.name not in tested:
            continue
        calls = {call_name(c) for c in own_statements(fn) if isinstance(c, ast.Call)}
        if "input" in calls:
            add(6, "✗", unit.file, fn.lineno, f"{fn.name} спрашивает input() - такую функцию тест не проверит",
                ["Тест не умеет вводить с клавиатуры: он остановится и будет ждать. Пусть функция получает значение "
                 "параметром, а input() останется в main."], "Это «тестопригодность» из лекций 13 и 15.",
                kind="testinput", key=f"testinput:{fn.name}", span=text_span(unit.file, fn.lineno, fn.name))
        elif any(c.startswith("random.") for c in calls):
            add(6, "!", unit.file, fn.lineno, f"{fn.name} берёт случайные числа внутри - тест не повторится",
                ["Пусть случайное значение приходит параметром (его выбирает main), тогда тест передаст своё "
                 "число."], "Тест должен давать один и тот же результат при каждом запуске.", kind="testrandom",
                key=f"testrandom:{fn.name}", span=text_span(unit.file, fn.lineno, fn.name))
# ============================================================== классы (модуль 4): self, конструктор, методы, объекты
CLASS_SPOTS = set()             # (файл, строка, имя): об этом уже сказано точнее - общие проверки имён молчат
CODE_NAME = r"(?<![\w.'\"]){}(?!\w)"


def class_add(unit, line, title, fix, why="", key="", names=(), level=2, **extra):
    """Находка про класс. names - имена в этой строке, о которых общим проверкам говорить уже не нужно."""
    CLASS_SPOTS.update((unit.file, line, n) for n in names)
    return add(level, "✗", unit.file, line, title, fix, why, kind="class", key=f"class:{unit.cell}:{key}", **extra)


def class_trouble(unit):
    """В этой ячейке уже найдена ошибка в классе или в работе с ним: падение и вывод - её следствие."""
    if unit.tree is None or not unit.tree.body:
        return False
    first, last = unit.tree.body[0].lineno, max(n.end_lineno for n in unit.tree.body)
    return any(f["kind"] == "class" and f["sign"] == "✗" and f["file"] == unit.file and first <= f["line"] <= last for f in FOUND)


def methods_of(cls):
    return {m.name: m for m in cls.body if isinstance(m, ast.FunctionDef)}


def special(m):
    """@property, @staticmethod, @classmethod: такие методы вызывают иначе - без скобок или у самого класса."""
    return {unparse(d).split(".")[-1] for d in m.decorator_list}


def me_of(method):
    """Как в методе называется сам объект (обычно self); None - параметра для него нет."""
    ps = params_of(method)
    return ps[0] if ps else None


def is_self(node, method=None):
    return isinstance(node, ast.Name) and node.id in ("self", me_of(method) if method is not None else "self")


def attrs_of(cls):
    """Атрибуты: имя -> узел первой записи (self.имя = ... в любом методе или имя = ... в самом классе)."""
    out = {}
    for m in methods_of(cls).values():
        for n in ast.walk(m):
            if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and is_self(n.value, m):
                out.setdefault(n.attr, n)
    for st in cls.body:
        for t in st.targets if isinstance(st, ast.Assign) else [st.target] if isinstance(st, ast.AnnAssign) else []:
            if isinstance(t, ast.Name):
                out.setdefault(t.id, t)
    return out


def sheet_task(unit):
    """Задача листа, которой соответствует ячейка (лист узнаёт check_file до всех проверок), или None."""
    return task_for(unit, PROFILE[0]) if PROFILE[0] and unit.cell else None


def sheet_classes(unit):
    """Классы, которых от этой ячейки ждёт лист: имя -> {init, attrs, methods, str, sample, about} (или {})."""
    return (sheet_task(unit) or {}).get("classes") or {}


def code_spans(line):
    """Куски строки, где стоит код: вне кавычек и внутри {...} у f-строк."""
    spans, i, start = [], 0, 0
    while i < len(line):
        ch = line[i]
        if ch == "#":
            break
        if ch not in "\"'":
            i += 1
            continue
        quote = line[i:i + 3] if line[i:i + 3] in ('"""', "'''") else ch
        head = re.search(r"[A-Za-z]*$", line[start:i]).group(0).lower()
        spans.append((start, i))
        i += len(quote)
        while i < len(line) and not line.startswith(quote, i):
            if line[i] == "\\":
                i += 2
            elif "f" in head and line[i] == "{" and line[i:i + 2] != "{{":
                end = line.find("}", i)
                end = len(line) if end < 0 else end
                spans.append((i + 1, end))
                i = end + 1
            else:
                i += 2 if line[i:i + 2] in ("{{", "}}") else 1
        i = min(len(line), i + len(quote))
        start = i
    spans.append((start, i))
    return [(a, b) for a, b in spans if a < b]


def swap_names(line, change):
    """Заменить в коде строки имена: change - имя -> новое. Текст в кавычках и имя=значение в вызове не трогает."""
    out, last = "", 0
    for a, b in code_spans(line):
        piece = line[a:b]
        for old, new in change.items():
            def put(m, text=piece):
                rest, before = text[m.end():], line[:a] + text[:m.start()]
                named = re.match(r"\s*=(?!=)", rest) and before.count("(") > before.count(")")
                return m.group(0) if named else new
            piece = re.sub(CODE_NAME.format(re.escape(old)), put, piece)
        out += line[last:a] + piece
        last = b
    return out + line[last:]


def swap_node(unit, node, new):
    """(было, стало) строки, где узел заменён на new. В f-строке Python 3.11 место узла неточное - тогда ищем по тексту."""
    line = source_line(unit.file, node.lineno)
    a, b = char_col(line, node.col_offset), char_col(line, node.end_col_offset)
    text = ast.unparse(node)

    def plain(s):
        return re.sub(r"\s", "", s).replace("'", '"')
    if isinstance(node, ast.Tuple) and not line[a:b].startswith("("):
        text = text[1:-1]                       # return x, y - кортеж без скобок
    if node.lineno != node.end_lineno or plain(line[a:b]) != plain(text):
        if line.count(text) != 1:
            return None, None
        a = line.index(text)
        b = a + len(text)
    return line.strip(), (line[:a] + new + line[b:]).strip()


def rows_text(rows):
    """5 -> «строку 5», [5, 8] -> «строки 5 и 8»."""
    rows = sorted(set(rows))
    head = plural(len(rows), "строку", "строки", "строки") if len(rows) == 1 else "строки"
    return f"{head} {', '.join(map(str, rows[:-1]))}{' и ' if len(rows) > 1 else ''}{rows[-1]}"


def also_rows(rows):
    return f" Так же исправь {rows_text(rows)}." if rows else ""


def tail(rows):
    """Конец фразы перед «Было / Стало»: двоеточие или точка и другие строки с той же ошибкой."""
    return "." + also_rows(rows) if rows else ":"


def names_text(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " и " + names[-1]


# -------------------------------------------------------------- сам класс
def check_class_code(unit):
    """Ошибки внутри класса: заголовок, имя конструктора, self, атрибуты без self., __str__ с print, программа с отступом."""
    for cls in [n for n in ast.walk(unit.tree) if isinstance(n, ast.ClassDef)]:
        methods, attrs = methods_of(cls), attrs_of(cls)
        sheet = sheet_classes(unit).get(cls.name) or {}
        class_header(unit, cls)
        fallen_out(unit, cls, methods)
        magic_names(unit, cls, methods)
        program_in_class(unit, cls, methods)
        nested_methods(unit, cls, methods)
        methods_without_self(unit, cls, methods)
        init = methods.get("__init__") or next((m for n, m in methods.items() if magic_twin(n) == "__init__"), None)
        known = set(attrs) | set(sheet.get("attrs") or {})
        if init is not None:
            lost_in_init(unit, cls, init, attrs, known)
        for m in methods.values():
            bare_attributes(unit, cls, m, methods, known, init)
            own_method_calls(unit, cls, m, methods, attrs)
            sum_not_stored(unit, m, sheet)
            after_return(unit, m)
        same_name(unit, cls, methods, attrs)
        text_method(unit, methods)


def class_header(unit, cls):
    """class Person(name, age): - данные в заголовке класса."""
    bad = [b.id for b in cls.bases if isinstance(b, ast.Name) and b.id not in unit.top and not hasattr(builtins, b.id)]
    if bad and not any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in unit.tree.body):
        line = source_line(unit.file, cls.lineno)
        class_add(unit, cls.lineno, f"в скобках после {cls.name} стоят данные, а им место в конструкторе",
                  ["В заголовке класса пишут только имя. Данные нового объекта получает __init__:"],
                  f"Иначе Python упадёт: NameError: name '{bad[0]}' is not defined.", key=f"header:{cls.name}", names=bad,
                  span=text_span(unit.file, cls.lineno, cls.name), before=line.strip(),
                  after=re.sub(r"\(.*\)", "", line.strip(), count=1))


def fallen_out(unit, cls, methods):
    """Отступ потерян: строка с self выпала из метода в класс или целый метод - из класса наружу."""
    for st in cls.body:
        if isinstance(st, (ast.Assign, ast.AugAssign, ast.Expr, ast.If, ast.For, ast.While, ast.Return)) and "self" in {
                n.id for n in ast.walk(st) if isinstance(n, ast.Name)}:
            above = [m for m in methods.values() if m.lineno < st.lineno]
            m = max(above, key=lambda x: x.lineno) if above else None
            line = source_line(unit.file, st.lineno).rstrip()
            CLASS_SPOTS.update((unit.file, n.lineno, n.id) for n in ast.walk(st) if isinstance(n, ast.Name))
            class_add(unit, st.lineno, f"строка выпала из метода{' ' + m.name if m else ''}: не хватает отступа",
                      ["Всё, что делает метод, стоит правее его def. Поставь курсор в строку и нажми Tab:"],
                      "Сейчас Python считает её частью класса, а не метода: NameError: name 'self' is not defined.", key=f"fallen:{st.lineno}",
                      node=st, before=line, after="    " + line)
            return
    for fn in unit.tree.body:
        if isinstance(fn, ast.FunctionDef) and params_of(fn)[:1] == ["self"] and fn.lineno > cls.lineno and fn.name not in methods and \
                cls is max((c for c in unit.classes.values() if c.lineno < fn.lineno), key=lambda c: c.lineno, default=None):
            line = source_line(unit.file, fn.lineno).rstrip()
            class_add(unit, fn.lineno, f"метод {fn.name} стоит вне класса {cls.name}: не хватает отступа",
                      [f"У def нет отступа, поэтому для класса такого метода нет. Выдели строки {fn.lineno}-{fn.end_lineno} и один раз нажми Tab:"],
                      key=f"outside:{fn.name}", node=fn, before=line, after="    " + line)
            return


def magic_twin(name):
    """_init_, __int__, init -> __init__; _str_, __str -> __str__. Остальные имена - None."""
    if name in ("__init__", "__str__", "__repr__"):
        return None
    bare = name.strip("_").lower()
    marked = name.startswith("_") or name.endswith("_")
    if bare in ("init", "inti", "innit", "intit", "initt", "iinit", "nit", "ini") and (marked or bare == "init") or \
            name in ("__int__", "_int_", "__int", "int__"):
        return "__init__"
    if bare in ("str", "string", "srt", "strr") and (marked or bare == "str"):
        return "__str__"
    if bare in ("repr", "rerp", "rep") and marked:
        return "__repr__"
    return None


def magic_names(unit, cls, methods):
    for name, m in methods.items():
        right = magic_twin(name)
        if right is None or right in methods:
            continue
        line = source_line(unit.file, m.lineno)
        what = {"__init__": "конструктор называется", "__str__": "метод для print называется"}.get(right, "метод называется")
        class_add(unit, m.lineno, f"{what} {name}, а нужно {right}",
                  [f"По два подчёркивания с каждой стороны: {right}." if name.strip("_") == right.strip("_") else
                   f"Имя пишут буква в букву: {right}, по два подчёркивания с каждой стороны."],
                  "Иначе Python его не вызовет.", key=f"magic:{right}:{cls.name}", names=("self",), node=m, before=line.strip(),
                  after=line.strip().replace(name, right, 1))


def methods_without_self(unit, cls, methods):
    lost = []
    for m in methods.values():
        decos = {unparse(d) for d in m.decorator_list}
        ps = params_of(m)
        if decos & {"staticmethod", "classmethod"} or ps[:1] == ["self"]:
            continue
        uses = {n.id for n in ast.walk(m) if isinstance(n, ast.Name)}
        if ps and "self" not in uses and any(isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and
                                             n.value.id == ps[0] for n in ast.walk(m)):
            line = source_line(unit.file, m.lineno)
            add(7, "!", unit.file, m.lineno, f"первый параметр метода {m.name} называется {ps[0]}, а не self",
                ["Работать будет, но все пишут self: так сразу видно, что это сам объект."], kind="classname",
                key=f"me:{cls.name}:{m.name}", node=m, before=line.strip(), after=swap_names(line, {ps[0]: "self"}).strip())
            continue
        lost.append(m)
        CLASS_SPOTS.update((unit.file, n, "self") for n in range(m.lineno, m.end_lineno + 1))
    if not lost:
        return
    m, ps = lost[0], params_of(lost[0])
    line = source_line(unit.file, m.lineno).strip()
    class_add(unit, m.lineno, f"в заголовке метода {m.name} нет self",
              ["Python сам передаёт методу объект, у которого его вызвали. Место для него - первый параметр self" +
               tail([x.lineno for x in lost[1:]])],
              "Без self вызов метода упадёт: TypeError.", key=f"noself:{cls.name}", names=("self",), node=m, before=line,
              after=line.replace(f"{m.name}(", f"{m.name}(self, " if ps else f"{m.name}(self", 1))


def nested_methods(unit, cls, methods):
    """Методы сдвинуты внутрь __init__: для класса их нет."""
    for m in list(methods.values()):
        inner = [n for n in m.body if isinstance(n, ast.FunctionDef) and (params_of(n)[:1] == ["self"] or m.name == "__init__")]
        if not inner:
            continue
        first, last = inner[0], inner[-1]
        pad = " " * cls.col_offset
        fix = [f"Методы одного класса стоят на одном уровне. Выдели строки {first.lineno}-{last.end_lineno} и один раз нажми "
               "Shift+Tab. Должно быть так:", f"    {pad}class {cls.name}:", f"    {pad}    def {m.name}(...):",
               f"    {pad}        ...", "", f"    {pad}    def {first.name}(...):", f"    {pad}        ..."]
        class_add(unit, first.lineno, f"метод {first.name} стоит внутри {m.name}", [x for x in fix if x],
                  f"Для класса такого метода нет: AttributeError при вызове .{first.name}().", key=f"nested:{cls.name}", node=first)
        return


def program_in_class(unit, cls, methods):
    """Строки программы сдвинуты вправо и попали в класс или в последний метод."""
    def data(st):
        return isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Pass, ast.AnnAssign)) or \
            isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) or isinstance(st, ast.Assign) and \
            safe_value(st.value) and cls.name not in names_loaded(st)
    rows, place = [st for st in cls.body if not data(st)], f"внутри класса {cls.name}"
    if not rows and methods and not any(not isinstance(st, (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom, ast.Expr))
                                        for st in unit.tree.body):
        m = max(methods.values(), key=lambda x: x.lineno)
        k = next((i for i, st in enumerate(m.body) if isinstance(st, ast.Assign) and any(
            isinstance(c, ast.Call) and call_name(c) == cls.name for c in ast.walk(st.value))), None)
        made = {t.id for t in m.body[k].targets if isinstance(t, ast.Name)} if k is not None else set()
        if made and any(isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in made
                        for st in m.body[k:] for n in ast.walk(st)):
            rows, place = m.body[k:], f"внутри метода {m.name}"
    if not rows:
        return
    a, b = rows[0].lineno, rows[-1].end_lineno
    line = source_line(unit.file, a)
    presses = max(1, (indent_of(line) - cls.col_offset) // 4)
    how = "один раз нажми Shift+Tab" if presses == 1 else f"нажми Shift+Tab {presses} раза"
    class_add(unit, a, f"программа стоит {place}",
              [f"Программу пишут под классом, без отступа. Выдели {rows_text([a, b]).replace(' и ', '-')} и {how}:"],
              "Сейчас Python считает эти строки частью класса.", key=f"inside:{cls.name}",
              before=line.rstrip(), after=line.strip())
    CLASS_SPOTS.update((unit.file, n.lineno, n.id) for st in rows for n in ast.walk(st) if isinstance(n, ast.Name))


def lost_in_init(unit, cls, init, attrs, known):
    """name = name, booked = 0, name = self.name, self.name == name в конструкторе: в объект ничего не записано."""
    ps = set(params_of(init)[1:])
    stored = {n.attr for n in ast.walk(init) if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and is_self(n.value, init)}
    wanted = known | {n.attr for n in ast.walk(cls) if isinstance(n, ast.Attribute) and is_self(n.value)}
    plain, turned = [], []
    for st in own_statements(init):
        if isinstance(st, ast.Expr) and isinstance(st.value, ast.Compare) and len(st.value.ops) == 1 and \
                isinstance(st.value.ops[0], ast.Eq) and isinstance(st.value.left, ast.Attribute) and is_self(st.value.left.value, init):
            line = source_line(unit.file, st.lineno).strip()
            class_add(unit, st.lineno, "== сравнивает, а не записывает", ["Чтобы записать значение в объект, нужен один знак =:"],
                      f"Атрибут {st.value.left.attr} так и не появится.", key=f"init==:{st.lineno}", node=st, before=line, names=("==",),
                      after=line.replace("==", "=", 1))
            continue
        if not (isinstance(st, ast.Assign) and len(st.targets) == 1):
            continue
        t, v = st.targets[0], st.value
        from_self = isinstance(v, ast.Attribute) and is_self(v.value, init)
        if isinstance(t, ast.Attribute) and is_self(t.value, init) and from_self and v.attr == t.attr and t.attr in ps:
            turned.append((st, t.attr))
        elif isinstance(t, ast.Name):
            read_later = any(isinstance(n, ast.Name) and n.id == t.id and isinstance(n.ctx, ast.Load) and n.lineno > st.lineno
                             for n in own_statements(init))
            if from_self and v.attr == t.id and t.id in ps:
                turned.append((st, t.id))
            elif isinstance(v, ast.Name) and v.id == t.id and t.id in ps:
                plain.append((st, t.id))
            elif t.id in wanted and t.id not in stored and not read_later:
                plain.append((st, t.id))
    turned.sort(key=lambda x: x[0].lineno)
    plain.sort(key=lambda x: x[0].lineno)
    if turned:
        st, name = turned[0]
        line = source_line(unit.file, st.lineno)
        same = isinstance(st.targets[0], ast.Attribute)
        class_add(unit, st.lineno, f"справа стоит self.{name}, а в объекте его ещё нет" if same else
                  "стороны перепутаны: слева должен стоять атрибут",
                  ["Слева пишут, куда записать, - атрибут объекта. Справа - параметр, который пришёл в скобках" +
                   tail([x.lineno for x, _ in turned[1:]])],
                  f"Иначе AttributeError: у нового объекта ещё нет {name}.", key=f"turned:{cls.name}", node=st, before=line.strip(),
                  after=re.sub(r"\S.*?=\s*self\.\w+", f"self.{name} = {name}", line, count=1).strip())
    if plain:
        st, name = plain[0]
        line = source_line(unit.file, st.lineno)
        title = f"{segment(unit, st)} ничего не запоминает" if isinstance(st.value, ast.Name) and st.value.id == name else \
            f"{name} не попадёт в объект: слева не хватает self"
        class_add(unit, st.lineno, title,
                  [f"Просто {name} - обычная переменная: конструктор закончится, и она исчезнет. Чтобы значение осталось в "
                   "объекте, слева нужны self и точка" + tail([x.lineno for x, _ in plain[1:]])],
                  f"Иначе потом будет AttributeError: у объекта нет {name}.", key=f"plain:{cls.name}", node=st, before=line.strip(),
                  after=(line[:char_col(line, st.targets[0].col_offset)] + "self." +
                         line[char_col(line, st.targets[0].col_offset):]).strip())


def bare_attributes(unit, cls, m, methods, known, init):
    """print(name), age = age + 1, age = self.age + 1 в методе: атрибут написан без self."""
    ps = set(params_of(m))
    stores = {}
    for n in own_statements(m):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            stores.setdefault(n.id, []).append(n.lineno)
    rows, kind = {}, {}
    for st in own_statements(m):
        target = st.targets[0] if isinstance(st, ast.Assign) and len(st.targets) == 1 else st.target if isinstance(st, ast.AugAssign) \
            else None
        if not isinstance(target, ast.Name) or target.id not in known or target.id in ps or m is init:
            continue
        name, first = target.id, min(stores[target.id])
        reads = isinstance(st, ast.AugAssign) or name in names_loaded(st.value)
        later = any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Load) and n.lineno > st.lineno
                    for n in own_statements(m))
        if reads and st.lineno == first or not reads and not later:
            rows.setdefault(st.lineno, set()).add(name)
            kind[st.lineno] = "unbound" if reads else "lost"
    for n in ast.walk(m):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in known and n.id not in ps and n.id not in stores and \
                n.id not in methods and n.id not in unit.top:
            rows.setdefault(n.lineno, set()).add(n.id)
    if not rows:
        return
    todo = sorted(rows)
    row = todo[0]
    line = source_line(unit.file, row)
    order = sorted(rows[row], key=lambda x: line.find(x))
    fixed = swap_names(line, {x: f"self.{x}" for x in order})
    why = {"unbound": "Иначе Python упадёт: UnboundLocalError.",
           "lost": "Иначе изменится обычная переменная, а сам объект останется прежним."}.get(
        kind.get(row), f"Иначе NameError: переменной {order[0]} в этом методе нет.")
    if m is init and order[0] not in ps:
        return                                  # self.booked = booked без параметра - это скажет проверка имён
    for r in todo:
        CLASS_SPOTS.update((unit.file, r, x) for x in rows[r])
    many = len(order) > 1
    class_add(unit, row, f"в методе {m.name} написано {names_text(order)}, а нужно {names_text('self.' + x for x in order)}",
              [f"{names_text(order)} - {'атрибуты' if many else 'атрибут'} объекта, а к своим данным метод обращается через self и "
               "точку" + tail(todo[1:])], why, key=f"bare:{cls.name}:{m.name}", names=order,
              span=text_span(unit.file, row, order[0]), before=line.strip(), after=fixed.strip())


def own_method_calls(unit, cls, m, methods, attrs):
    """free_places() без self., self.free_places без скобок, self.free_places(self)."""
    for n in ast.walk(m):
        up = unit.parent.get(n)
        called = isinstance(up, ast.Call) and up.func is n
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in methods and called and n.id not in unit.funcs and \
                n.id not in unit.top and n.id not in params_of(m):
            before, after = swap_node(unit, n, f"self.{n.id}")
            class_add(unit, n.lineno, f"{n.id} - метод этого же объекта, а перед ним нет self",
                      ["Свой метод внутри класса вызывают через self и точку:"], f"Иначе NameError: name '{n.id}' is not defined.",
                      key=f"ownself:{cls.name}:{n.id}", names=(n.id,), node=n, before=before, after=after)
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load) and is_self(n.value, m) and n.attr in methods and \
                not called and n.attr not in attrs and not special(methods[n.attr]):
            args = ", ".join(params_of(methods[n.attr])[1:])
            before, after = swap_node(unit, n, f"self.{n.attr}({args})")
            class_add(unit, n.lineno, f"метод {n.attr} не вызван: нет скобок",
                      [f"self.{n.attr} без скобок - это сам метод, а не его ответ. Вызывают метод со скобками:"], key=f"nocall:{n.lineno}",
                      node=n, before=before, after=after)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and is_self(n.func.value, m) and n.args and \
                is_self(n.args[0], m):
            drop_self(unit, n)


def drop_self(unit, call):
    """kurt.birthday(self), Person(self, "Курт", 20): объект передаётся сам."""
    rest = ", ".join(segment(unit, a) for a in call.args[1:])
    before, after = swap_node(unit, call, f"{segment(unit, call.func)}({rest})")
    class_add(unit, call.lineno, "self в вызове лишний",
              ["self пишут только в заголовке метода. При вызове Python подставляет объект сам:"],
              "Иначе NameError: name 'self' is not defined." if inside(call, unit.parent, (ast.FunctionDef,)) is None else
              "Иначе методу придёт на одно значение больше: TypeError.", key=f"selfarg:{call.lineno}", names=("self",), node=call.args[0],
              before=before, after=after)


def sum_not_stored(unit, m, sheet):
    """self.age + 1 отдельной строкой: посчитано и забыто. Если метод должен отвечать - забыто слово return."""
    info = (sheet.get("methods") or {}).get(m.name) or {}
    wants, changes = m.name in ("__str__", "__repr__") or info.get("returns"), info.get("changes") or []
    for st in own_statements(m):
        v = st.value if isinstance(st, ast.Expr) else None
        text = isinstance(v, ast.Constant) and isinstance(v.value, str)
        grows = isinstance(v, ast.BinOp) and isinstance(v.left, ast.Attribute) and v.left.attr in changes
        if wants and not grows and v is not None and not isinstance(v, (ast.Call, ast.Compare)) and not (text and st is m.body[0]) and \
                not (isinstance(v, ast.Constant) and v.value is Ellipsis):
            line = source_line(unit.file, st.lineno)
            class_add(unit, st.lineno, "значение есть, а слова return перед ним нет",
                      ["Без return метод посчитал и сразу забыл: тот, кто его вызвал, получит None. Поставь return:"],
                      key=f"noword:{m.name}", node=st, before=line.strip(), after=f"return {line.strip()}")
            continue
        if isinstance(v, ast.BinOp) and isinstance(v.left, ast.Attribute) and is_self(v.left.value, m):
            line, name = source_line(unit.file, st.lineno), segment(unit, v.left)
            class_add(unit, st.lineno, f"{segment(unit, v)} посчитано, но не записано",
                      ["Python посчитал и сразу забыл. Чтобы объект изменился, результат записывают обратно в атрибут:"],
                      key=f"sum:{st.lineno}", node=st, before=line.strip(), after=f"{name} = {line.strip()}")


def after_return(unit, m):
    """return True, а под ним self.booked = ... - до изменения дело не доходит."""
    for body in stmt_lists(m):
        for i, st in enumerate(body[:-1]):
            late = [x for x in body[i + 1:] if any(isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and is_self(n.value, m)
                                                   for n in ast.walk(x))]
            if isinstance(st, ast.Return) and late:
                rows = [source_line(unit.file, n).rstrip() for x in late for n in range(x.lineno, x.end_lineno + 1)]
                class_add(unit, late[0].lineno, f"строка {late[0].lineno} стоит после return и не выполняется",
                          ["return сразу заканчивает метод. Сначала изменение, потом ответ - поменяй строки местами:"] +
                          ["    " + x for x in rows + [source_line(unit.file, st.lineno).rstrip()]], key=f"late:{st.lineno}", node=late[0])
                return


def same_name(unit, cls, methods, attrs):
    """self.free_places = ... и метод free_places: атрибут закрывает метод."""
    for name in methods:
        node = attrs.get(name)
        if node is not None and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == name
                                    for c in ast.walk(unit.tree)):
            class_add(unit, node.lineno, f"{name} - и метод, и атрибут: имя одно на двоих",
                      [f"Строка self.{name} = ... закрывает метод, и вызвать {name}() уже нельзя. Метод сам считает ответ, поэтому "
                       "атрибут с таким именем не нужен: убери его или переименуй."], "Иначе TypeError: ... object is not callable.",
                      key=f"same:{cls.name}:{name}", node=node)


def joined(unit, args):
    """Аргументы print через запятую -> одна f-строка с пробелами между ними (или None, если кавычки мешают)."""
    parts = []
    for a in args:
        src = segment(unit, a)
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            parts.append(a.value.replace("{", "{{").replace("}", "}}"))
        elif isinstance(a, ast.JoinedStr) and src[:2] in ('f"', "f'"):
            parts.append(src[2:-1])
        else:
            parts.append("{" + src + "}")
    text = " ".join(parts)
    text = re.sub(r" (?=[.,:;!?])", "", text) if any(p[:1] in ".,:;!?" for p in parts) else text
    return None if '"' in text or "\\" in text else f'f"{text}"'


def text_method(unit, methods):
    """__str__: печатает вместо return, возвращает кортеж или ничего."""
    m = methods.get("__str__") or next((x for n, x in methods.items() if magic_twin(n) == "__str__"), None)
    if m is None or is_empty(m):
        return
    returns = [n for n in own_statements(m) if isinstance(n, ast.Return) and n.value is not None]
    prints = [n for n in own_statements(m) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and call_name(n.value) == "print"]
    both = next((r for r in returns if isinstance(r.value, ast.Call) and call_name(r.value) == "print" and r.value.args), None)
    if both is not None:
        args = both.value.args
        new = segment(unit, args[0]) if len(args) == 1 else joined(unit, args)
        before, after = swap_node(unit, both.value, new) if new else (None, None)
        class_add(unit, both.lineno, "return print(...) возвращает None, а __str__ должен вернуть строку",
                  ["print печатает и ничего не отдаёт. Верни сам текст, напечатает его print(объект):"],
                  "Иначе TypeError: __str__ returned non-string.", key="strprint", node=both.value, before=before, after=after)
        return
    told = "print(объект) сам вызывает __str__ и печатает то, что он вернул. Поэтому внутри нужен return:"
    if not returns and prints:
        st = max(prints, key=lambda n: n.lineno)
        args = st.value.args
        new = segment(unit, args[0]) if len(args) == 1 and isinstance(args[0], (ast.JoinedStr, ast.Constant)) else joined(unit, args)
        before, after = swap_node(unit, st.value, f"return {new}") if new else (None, None)
        class_add(unit, st.lineno, "__str__ печатает строку, а должен её вернуть", [told], "Иначе TypeError: __str__ returned non-string.",
                  key="strprint", node=st, before=before, after=after)
    elif not returns:
        last = next((n.targets[0].id for n in reversed(m.body) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)), None)
        class_add(unit, m.lineno, "в __str__ нет return", [told, f"    {' ' * 8}return {last or 'f' + chr(34) + '...' + chr(34)}"],
                  "Иначе TypeError: __str__ returned non-string.", key="strnone", node=m)
    else:
        many = next((r for r in returns if isinstance(r.value, ast.Tuple)), None)
        new = joined(unit, many.value.elts) if many is not None else None
        if many is not None:
            before, after = swap_node(unit, many.value, new) if new else (None, None)
            class_add(unit, many.lineno, "__str__ возвращает несколько значений через запятую, а нужна одна строка",
                      ["Собери их в одну f-строку:"], "Иначе TypeError: __str__ returned non-string (type tuple).", key="strtuple",
                      node=many, before=before, after=after)


# -------------------------------------------------------------- программа под классом
def object_vars(unit):
    """Что лежит в переменных программы: имя -> [(строка, вид, класс, узел)] по порядку. Вид: obj - объект, dict и list -
    словарь и список объектов, loop - объект из цикла (узел - сам цикл), rows - словарь словарей, other - что-то ещё."""
    kinds = {}

    def made(v):
        return v.func.id if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id in unit.classes else None

    def last(name):
        return kinds[name][-1] if name in kinds else None

    def box(v):                                 # events -> ("dict", "Event")
        k = last(v.id) if isinstance(v, ast.Name) else None
        return k if k and k[1] in ("dict", "list") else None

    def what(v):
        c = made(v)
        if c:
            return "obj", c
        items = v.values if isinstance(v, ast.Dict) else v.elts if isinstance(v, (ast.List, ast.Tuple)) else []
        classes = {made(x) for x in items}
        if len(classes) == 1 and None not in classes:
            return "dict" if isinstance(v, ast.Dict) else "list", classes.pop()
        if isinstance(v, ast.Dict) and any(isinstance(x, ast.Dict) for x in items):
            return "rows", None
        if isinstance(v, (ast.Dict, ast.List)) and not items:
            return "empty", None
        k = box(v.value) if isinstance(v, ast.Subscript) else box(v.func.value) if isinstance(v, ast.Call) and \
            isinstance(v.func, ast.Attribute) and v.func.attr == "get" else None
        return ("obj", k[2]) if k else ("other", None)

    def put(name, line, kind, cls, node):
        kinds.setdefault(name, []).append((line, kind, cls, node))

    nodes = [n for n in ast.walk(unit.tree) if isinstance(n, (ast.Assign, ast.For, ast.Call)) and
             inside(n, unit.parent, (ast.ClassDef,)) is None]
    for n in sorted(nodes, key=lambda n: (n.lineno, n.col_offset)):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    put(t.id, n.lineno, *what(n.value), n)
                elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and made(n.value):
                    put(t.value.id, n.lineno, "dict", made(n.value), n)
        elif isinstance(n, ast.For):
            it = n.iter
            way = it.func.attr if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) else ""
            k = box(it.func.value) if way in ("items", "values", "keys") else box(it)
            names = [x.id for x in ast.walk(n.target) if isinstance(x, ast.Name)]
            pair = isinstance(n.target, ast.Tuple) and len(names) == 2
            for i, name in enumerate(names):
                whole = k and (way == "items" and pair and i == 1 or way == "values" and not pair or
                               not way and k[1] == "list" and not pair)
                put(name, n.lineno, "loop" if whole else "other", k[2] if whole else None, n)
        elif isinstance(n.func, ast.Attribute) and n.func.attr == "append" and isinstance(n.func.value, ast.Name) and n.args and \
                made(n.args[0]):
            put(n.func.value.id, n.lineno, "list", made(n.args[0]), n)
    return kinds


def kind_at(kinds, name, node):
    """Что лежит в переменной на этой строке: последняя запись над ней (или в цикле - та же)."""
    past = [k for k in kinds.get(name, []) if k[0] < node.lineno]
    return past[-1] if past else None


def holder(unit, kinds, node):
    """Класс объекта, который стоит перед точкой: bello, events[number]; (класс, откуда) или None."""
    if isinstance(node, ast.Name):
        k = kind_at(kinds, node.id, node)
        return (k[2], k) if k and k[1] in ("obj", "loop") else None
    base = node.value if isinstance(node, ast.Subscript) else node.func.value if isinstance(node, ast.Call) and \
        isinstance(node.func, ast.Attribute) and node.func.attr == "get" else None
    if isinstance(base, ast.Name):
        k = kind_at(kinds, base.id, node)
        return (k[2], k) if k and k[1] in ("dict", "list") else None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in unit.classes:
        return node.func.id, None
    return None


def key_name(unit, box, near):
    """Как в программе называется номер записи: переменная из input, с которой ищут в этом словаре."""
    asked = []
    for n in ast.walk(unit.tree):
        if isinstance(n, ast.Compare) and isinstance(n.ops[0], (ast.In, ast.NotIn)) and isinstance(n.left, ast.Name) and \
                isinstance(n.comparators[0], ast.Name) and n.comparators[0].id == box:
            asked.append(n.left.id)
        elif isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == box and isinstance(n.slice, ast.Name):
            asked.append(n.slice.id)
    typed = [a.targets[0].id for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and isinstance(a.targets[0], ast.Name) and
             a.lineno < near.lineno and any(is_input_call(c) for c in ast.walk(a.value))]
    return next((a for a in asked if a in typed), None) or (asked[0] if asked else None) or \
        next((t for t in typed if re.search(r"num|nr|key|id|code|card|event|index", t)), None)


def call_shape(cls_or_method, name):
    return f"{name}({', '.join(params_of(cls_or_method)[1:])})"


def check_class_use(unit):
    """Ошибки в программе под классом: Person без скобок и данных, метод без скобок, вызов у словаря или у переменной из старого
    цикла, объект как словарь, двойной вызов, забытый ответ, print целого словаря."""
    if not unit.classes:
        return
    kinds = object_vars(unit)
    nodes = [n for n in ast.walk(unit.tree) if inside(n, unit.parent, (ast.ClassDef,)) is None and hasattr(n, "lineno") and
             not isinstance(n, ast.ClassDef)]
    nodes.sort(key=lambda n: (n.lineno, n.col_offset))
    for n in nodes:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Name) and n.value.id in unit.classes:
            class_without_call(unit, n)
        elif isinstance(n, ast.Name) and n.id in unit.classes and isinstance(unit.parent.get(n), (ast.Dict, ast.List)):
            class_in_box(unit, n)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in unit.classes:
            constructor_call(unit, n)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id not in unit.funcs and n.func.id not in unit.top and \
                n.func.id.lower() in {c.lower() for c in unit.classes}:
            name = next(c for c in unit.classes if c.lower() == n.func.id.lower())
            before, after = swap_node(unit, n.func, name)
            class_add(unit, n.lineno, f"класс называется {name}, а здесь написано {n.func.id}",
                      ["Большие и маленькие буквы Python различает. Пиши имя так же, как в строке с class:"],
                      f"Иначе NameError: name '{n.func.id}' is not defined.", key=f"case:{n.func.id}", names=(n.func.id,), node=n.func,
                      before=before, after=after)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            method_as_function(unit, n, kinds)
        elif isinstance(n, (ast.If, ast.While)) and isinstance(n.test, ast.Subscript) and holder(unit, kinds, n.test) and \
                not {"__bool__", "__len__"} & set(methods_of(unit.classes[holder(unit, kinds, n.test)[0]])):
            object_in_if(unit, n)
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
            object_attribute(unit, n, kinds)
        elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str):
            object_as_dict(unit, n, kinds)
        elif isinstance(n, ast.For) and isinstance(n.target, ast.Tuple) and len(n.target.elts) == 2 and isinstance(n.iter, ast.Call) and \
                isinstance(n.iter.func, ast.Attribute) and n.iter.func.attr in ("values", "keys") and \
                isinstance(n.iter.func.value, ast.Name) and (kind_at(kinds, n.iter.func.value.id, n) or ("", ""))[1] == "dict":
            box, way = n.iter.func.value.id, n.iter.func.attr
            before, after = swap_node(unit, n.iter, f"{box}.items()")
            class_add(unit, n.lineno, f"{box}.{way}() даёт только {'объекты' if way == 'values' else 'номера'}, а в for два имени",
                      ["Номер и объект вместе даёт .items():"], "Иначе TypeError: cannot unpack non-iterable object.", key=f"values:{n.lineno}",
                      node=n.iter, before=before, after=after)
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Subscript)) and holder(unit, kinds, n.func):
            cls = unit.classes[holder(unit, kinds, n.func)[0]]
            names = [f"{x}()" for x in methods_of(cls) if not x.startswith("__")]
            if "__call__" not in methods_of(cls):
                class_add(unit, n.lineno, f"после {segment(unit, n.func)} сразу скобки, а имени метода нет",
                          [f"Команда объекту: объект, точка, метод, скобки. У {cls.name} есть {names_text(names) if names else 'пока только данные'}."],
                          f"Иначе TypeError: '{cls.name}' object is not callable.", key=f"nomethod:{n.lineno}", node=n.func)
    text_keys(unit, kinds)
    object_lost(unit, kinds)
    answer_as_text(unit, kinds)
    double_calls(unit, kinds)
    forgotten_answer(unit, kinds)
    printed_objects(unit, kinds)
    method_answers(unit, kinds)


def object_in_if(unit, node):
    """if events[number]: - сам объект в условии верен всегда, а спросить хотели ответ метода."""
    text = segment(unit, node.test)
    body = next((b for b in stmt_lists(unit.tree) if node in b), [])
    k = body.index(node) if node in body else 0
    prev = body[k - 1] if k else None
    var = prev.targets[0].id if isinstance(prev, ast.Assign) and isinstance(prev.targets[0], ast.Name) and isinstance(prev.value, ast.Call) \
        and isinstance(prev.value.func, ast.Attribute) and segment(unit, prev.value.func.value) == text else None
    before, after = swap_node(unit, node.test, var) if var else (None, None)
    class_add(unit, node.lineno, f"в условии стоит сам объект {text}: такой if верен всегда",
              [f"Объект есть - значит «да», что бы ни ответил метод. Ответ метода лежит в {var}, его и проверяй:" if var else
               "Объект есть - значит «да». Спроси в if ответ метода или сравни его данные."], key=f"objif:{node.lineno}", node=node.test,
              before=before, after=after)


def class_without_call(unit, st):
    cls = unit.classes[st.value.id]
    init = methods_of(cls).get("__init__")
    shape = call_shape(init, cls.name) if init is not None else f"{cls.name}()"
    sample = (sheet_classes(unit).get(cls.name) or {}).get("sample")
    class_add(unit, st.lineno, f"{cls.name} без скобок: объект не создан",
              [f"Без скобок {segment(unit, st.targets[0])} - второе имя самого класса. Объект создают скобки, а в них данные: {shape}." +
               (f" Например, {sample}." if sample else "")], key=f"nocreate:{st.lineno}", node=st.value)


def class_in_box(unit, n):
    """events = {1: Event, ...}: в словаре лежит сам класс, а не мероприятие."""
    init = methods_of(unit.classes[n.id]).get("__init__")
    sample = (sheet_classes(unit).get(n.id) or {}).get("sample")
    class_add(unit, n.lineno, f"{n.id} без скобок: объект не создан",
              [f"Без скобок здесь сам класс. Объект создают скобки, а в них данные: {call_shape(init, n.id) if init is not None else n.id + '()'}." +
               (f" Например, {sample}." if sample else "")], key=f"nocreate:{n.id}", node=n)


def constructor_call(unit, call):
    cls = unit.classes[call.func.id]
    methods = methods_of(cls)
    sheet = sheet_classes(unit).get(cls.name) or {}
    init = methods.get("__init__")
    if call.args and isinstance(call.args[0], ast.Name) and call.args[0].id == "self":
        drop_self(unit, call)
        return
    if any(isinstance(a, ast.Starred) for a in call.args) or call.keywords or any(magic_twin(n) == "__init__" for n in methods):
        return
    given = len(call.args)
    if init is None and (cls.bases or cls.decorator_list):
        return                                  # конструктор достался от родителя или его пишет dataclass
    if init is None:
        if given and not any(isinstance(n, ast.FunctionDef) and n.name == "__init__" for n in ast.walk(cls)):
            names = sheet.get("init") or [f"value{i + 1}" for i in range(given)]
            code = [f"    def __init__(self, {', '.join(names)}):"] + [f"        self.{x} = {x}" for x in names]
            class_add(unit, cls.lineno, f"у класса {cls.name} нет конструктора, а в скобках ему передают данные",
                      ["Данные из скобок получает метод __init__. Напиши его первым в классе:"] + ["    " + x for x in code],
                      f"Иначе TypeError: {cls.name}() takes no arguments.", key=f"noinit:{cls.name}", node=cls)
        return
    ps = params_of(init)
    if ps[:1] != ["self"] or init.args.vararg or init.args.kwarg:
        return
    ps, free = ps[1:], len(init.args.defaults)
    if len(ps) - free <= given <= len(ps):
        return
    want = sheet.get("init")
    extra = [p for p in ps if want is not None and p not in want]
    if given < len(ps) and want is not None and given == len(want) and extra:
        line = source_line(unit.file, init.lineno).strip()
        value = (sheet.get("attrs") or {}).get(extra[0])
        class_add(unit, init.lineno, f"конструктор ждёт лишнее значение: {names_text(extra)}",
                  [f"По листу объект создают так: {sheet['sample']}. Для {names_text(extra)} значения в скобках нет, начальное значение "
                   f"пишут в самом конструкторе{': self.' + extra[0] + ' = ' + value if value else ''}. Убери параметр:"],
                  f"Иначе TypeError: не хватает значения для {extra[0]}.", key=f"extrainit:{cls.name}", node=init, before=line,
                  after=re.sub(r"\s*,\s*" + re.escape(extra[0]) + r"(?=\s*[,)])", "", line, count=1))
        return
    lost = ps[given:]
    if given < len(ps):
        title = f"{cls.name}: в скобках не хватает {names_text(lost)}"
        text = f"Конструктор ждёт {names_text(ps)}. Значения пишут в скобках в том же порядке: {call_shape(init, cls.name)}."
    else:
        title = f"{cls.name}: в скобках {given} {plural(given, 'значение', 'значения', 'значений')}, а конструктор ждёт {len(ps)}"
        text = f"В заголовке __init__ после self {'стоит' if len(ps) == 1 else 'стоят'} {names_text(ps) if ps else 'пусто'}. Каждому " \
               "значению в скобках нужен свой параметр."
    if sheet.get("sample") and (want is None or len(want) != len(ps) or given < len(ps)):
        text += f" По листу: {sheet['sample']}."
    old = next((f for f in FOUND if f["key"] == f"class:{unit.cell}:args:{cls.name}" and f["file"] == unit.file), None)
    if old is not None:
        old["more"] = old.get("more", []) + [call.lineno]
        old["fix"][0] = old["fix"][0].split(" Так же")[0] + also_rows(old["more"])
        return
    k = len(lost)
    error = f"missing {k} required positional argument{'s' if k > 1 else ''}" if lost else \
        f"takes {len(ps) + 1} positional arguments but {given + 1} were given"
    class_add(unit, call.lineno, title, [text], f"Иначе TypeError: {cls.name}.__init__() {error}.", key=f"args:{cls.name}", node=call)


def method_as_function(unit, call, kinds):
    """introduce(kurt), bark(rex), free_places(): метод вызван как обычная функция."""
    name = call.func.id
    owner = next((c for c in unit.classes.values() if name in methods_of(c)), None)
    if owner is None or name in unit.funcs or name in unit.top:
        return
    first = call.args[0] if call.args else None
    who = holder(unit, kinds, first) if first is not None else None
    names = [k for k, v in kinds.items() if v[-1][1] == "obj" and v[-1][2] == owner.name]
    before = after = None
    if who and who[0] == owner.name:
        rest = ", ".join(segment(unit, a) for a in call.args[1:])
        before, after = swap_node(unit, call, f"{segment(unit, first)}.{name}({rest})")
        fix = [f"{name} живёт внутри класса {owner.name}. Его вызывают у объекта: объект, точка, метод:"]
    else:
        fix = [f"{name} живёт внутри класса {owner.name}. Его вызывают у объекта: "
               f"{names[0] if names else 'объект'}.{call_shape(methods_of(owner)[name], name)}."]
    class_add(unit, call.lineno, f"{name} - метод, а вызван как функция", fix, f"Иначе NameError: name '{name}' is not defined.",
              key=f"asfunc:{name}", names=(name,), node=call.func, before=before, after=after)


def object_attribute(unit, n, kinds):
    """Всё, что стоит после точки у объекта, у словаря объектов и у самого класса."""
    up = unit.parent.get(n)
    call = up if isinstance(up, ast.Call) and up.func is n else None
    text = segment(unit, n.value)
    if isinstance(n.value, ast.Name) and n.value.id in unit.classes and call is not None:
        cls = unit.classes[n.value.id]
        names = [k for k, v in kinds.items() if v[-1][1] == "obj" and v[-1][2] == cls.name]
        if n.attr in methods_of(cls) and not n.attr.startswith("__") and not call.args and not special(methods_of(cls)[n.attr]):
            before, after = swap_node(unit, n, f"{names[0]}.{n.attr}") if names else (None, None)
            class_add(unit, n.lineno, f"{n.attr} вызван у класса, а не у объекта",
                      [f"{cls.name} - это описание. Команду отдают одному объекту: его имя стоит перед точкой:"],
                      "Иначе TypeError: missing 1 required positional argument: 'self'.", key=f"viaclass:{cls.name}", node=n.value,
                      before=before, after=after)
        return
    who = holder(unit, kinds, n.value)
    if who is None:
        k = kind_at(kinds, n.value.id, n) if isinstance(n.value, ast.Name) else None
        if k and k[1] in ("dict", "list") and not hasattr({} if k[1] == "dict" else [], n.attr):
            cls = unit.classes[k[2]]
            if n.attr in methods_of(cls) or n.attr in attrs_of(cls):
                box_attribute(unit, n, k, cls)
        rows = kind_at(kinds, n.value.value.id, n) if isinstance(n.value, ast.Subscript) and isinstance(n.value.value, ast.Name) else None
        if rows and rows[1] == "rows" and any(n.attr in methods_of(c) for c in unit.classes.values()):
            rows_not_objects(unit, n, rows)
        return
    cls = unit.classes[who[0]]
    methods, attrs = methods_of(cls), attrs_of(cls)
    sheet = sheet_classes(unit).get(cls.name) or {}
    if who[1] is not None and who[1][1] == "loop" and isinstance(n.value, ast.Name) and n.attr in methods:
        stale_loop_object(unit, n, who[1])
    if n.attr in methods:
        if special(methods[n.attr]):
            return
        if call is None:
            method_without_call(unit, n, cls, methods[n.attr], text)
        else:
            method_arguments(unit, call, n, cls, methods[n.attr], sheet)
    elif n.attr in attrs:
        if call is not None:
            before, after = swap_node(unit, call, f"{text}.{n.attr}")
            class_add(unit, n.lineno, f"{n.attr} - атрибут, скобки ему не нужны", ["Скобки ставят только после методов:"],
                      "Иначе TypeError: ... object is not callable.", key=f"attrcall:{n.lineno}", node=call, before=before, after=after)
    elif not hasattr(object, n.attr) and not cls.bases:
        unknown_attribute(unit, n, cls, methods, attrs, sheet, call)


def unknown_attribute(unit, n, cls, methods, attrs, sheet, call):
    """.introduse(), .Name: такого в классе нет."""
    if any(isinstance(x, ast.FunctionDef) and x.name == n.attr for x in ast.walk(cls)) or n.attr in (sheet.get("methods") or {}) or \
            n.attr in (sheet.get("attrs") or {}):
        return                                  # метод сдвинут внутрь __init__ или ещё не написан: скажут другие проверки
    if any(isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Store) and x.attr == n.attr for x in ast.walk(unit.tree)):
        return                                  # kurt.age = 20 в программе: атрибут создали снаружи
    have = [x for x in list(methods) + list(attrs) if not x.startswith("__")]
    near = close_name(n.attr, have) or class_twin(n.attr, have, None, False)
    before, after = swap_node(unit, n, f"{segment(unit, n.value)}.{near}") if near else (None, None)
    class_add(unit, n.lineno, f"в классе {cls.name} нет {n.attr}",
              [f"Опечатка? Есть похожее имя {near}:" if near else f"Есть только {names_text(have)}." if have else "Класс пока пустой."],
              f"Иначе AttributeError: '{cls.name}' object has no attribute '{n.attr}'.", key=f"unknown:{cls.name}:{n.attr}", node=n,
              before=before, after=after)


def value_for(unit, node, param, text):
    """Чем в программе заполнить параметр метода: переменная с тем же именем или последнее введённое значение (не номер записи)."""
    names = {x.id for x in ast.walk(unit.tree) if isinstance(x, ast.Name) and inside(x, unit.parent, (ast.ClassDef,)) is None}
    if param in names:
        return param
    typed = [a for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < node.lineno and isinstance(a.targets[0], ast.Name) and
             any(is_input_call(c) for c in ast.walk(a.value)) and not re.search(rf"(?<!\w){a.targets[0].id}(?!\w)", text)]
    last = max(typed, key=lambda a: a.lineno, default=None)
    return last.targets[0].id if last is not None and isinstance(last.value, ast.Call) and call_name(last.value) == "int" else None


def method_without_call(unit, n, cls, m, text):
    args = params_of(m)[1:]
    values = [value_for(unit, n, a, text) for a in args]
    before, after = swap_node(unit, n, f"{text}.{n.attr}({', '.join(values)})") if None not in values else (None, None)
    key = f"nocall:{cls.name}:{n.attr}"
    old = next((f for f in FOUND if f["key"] == f"class:{unit.cell}:{key}" and f["file"] == unit.file), None)
    if old is not None:                         # та же ошибка в нескольких строках - одна находка
        old["more"] = old.get("more", []) + [n.lineno]
        old["fix"][0] = old["fix"][0].split(" Так же")[0].rstrip(":.") + tail(old["more"])
        return
    use = "в условии такой if всегда верен" if isinstance(unit.parent.get(n), ast.If) else "сам он не выполнится"
    class_add(unit, n.lineno, f"метод {n.attr} не вызван: нет скобок",
              [f"Без скобок это сам метод, а не его ответ: {use}. Вызывают со скобками" +
               (":" if after else f": {call_shape(m, n.attr)}.")], key=key, node=n, before=before, after=after)


def method_arguments(unit, call, n, cls, m, sheet):
    if call.args and isinstance(call.args[0], ast.Name) and call.args[0].id == "self":
        drop_self(unit, call)
        return
    ps = params_of(m)
    if ps[:1] != ["self"] or m.args.vararg or m.args.kwarg or call.keywords or any(isinstance(a, ast.Starred) for a in call.args):
        return
    ps, free, given = ps[1:], len(m.args.defaults), len(call.args)
    if len(ps) - free <= given <= len(ps):
        for p, a in zip(ps, call.args):         # book(number), а введённое количество лежит в count и нигде не нужно
            used = [x for x in ast.walk(unit.tree) if isinstance(x, ast.Name) and x.id == p and inside(x, unit.parent, (ast.ClassDef,)) is None]
            key = n.value.slice.id if isinstance(n.value, ast.Subscript) and isinstance(n.value.slice, ast.Name) else None
            other = value_for(unit, call, p, segment(unit, call.func)) if isinstance(a, ast.Name) and a.id == key and p != key else None
            if other and other != a.id:         # cards[number].pay(number): в скобки попал номер карты
                before, after = swap_node(unit, a, other)
                class_add(unit, a.lineno, f"в {m.name} передан номер {a.id}, а нужно {other}",
                          [f"{segment(unit, n.value)} - объект уже выбран по номеру. В скобках метод ждёт {p}, а это значение лежит в {other}:"],
                          key=f"wrongarg:{call.lineno}", node=a, before=before, after=after)
                return
            if isinstance(a, ast.Name) and a.id != p and used and not any(isinstance(x.ctx, ast.Load) for x in used):
                before, after = swap_node(unit, a, p)
                class_add(unit, a.lineno, f"в {m.name} передан {a.id}, а нужен {p}",
                          [f"Метод ждёт {p}. Это значение ввели в строке {used[0].lineno}, но дальше оно нигде не используется:"],
                          key=f"wrongarg:{call.lineno}", node=a, before=before, after=after)
        return
    want = ((sheet.get("methods") or {}).get(n.attr) or {}).get("params")
    line = source_line(unit.file, m.lineno).strip()
    if given < len(ps):
        own = [p for p in ps if p in attrs_of(cls) or p in (sheet.get("attrs") or {})]
        if own and (want is None and not given or want is not None and len(want) == given):
            after = line
            for p in own:
                after = re.sub(r"\s*,\s*" + re.escape(p) + r"(?=\s*[,)=:])[^,)]*", "", after, count=1)
            class_add(unit, m.lineno, f"{names_text(own)} в заголовке {m.name} лишний: это атрибут объекта",
                      [f"{names_text(own)} уже лежит в объекте. Передавать его в скобках не нужно, внутри метода пиши "
                       f"{names_text('self.' + x for x in own)}:"], f"Иначе TypeError: вызову {segment(unit, call)} не хватает значения.",
                      key=f"ownparam:{cls.name}:{m.name}", node=m, before=line, after=after)
            return
        values = [value_for(unit, call, p, segment(unit, call.func)) for p in ps]
        before, after = swap_node(unit, call, f"{segment(unit, call.func)}({', '.join(values)})") if None not in values else (None, None)
        class_add(unit, call.lineno, f"{m.name} вызван без {names_text(ps[given:])}",
                  [f"В заголовке метода {m.name} после self {'стоит' if len(ps) == 1 else 'стоят'} {names_text(ps)}: в скобках вызова "
                   f"{'нужно это значение' if len(ps) == 1 else 'нужны эти значения'}" + (":" if after else ".")],
                  f"Иначе TypeError: {cls.name}.{m.name}() missing required positional argument: '{ps[given]}'.", key=f"few:{call.lineno}",
                  node=call, before=before, after=after)
        return
    if want is not None and len(want) == len(ps):          # метод как в листе, лишнее - в вызове
        keep = [a for a in call.args if isinstance(a, ast.Name) and a.id in ps]
        new = f"{segment(unit, call.func)}({', '.join(segment(unit, a) for a in keep)})"
        before, after = swap_node(unit, call, new) if len(keep) == len(ps) else (None, None)
        class_add(unit, call.lineno, f"в вызове {m.name} лишнее значение",
                  [f"Метод {m.name} ждёт только {names_text(ps) if ps else 'пустые скобки'}: сам объект уже стоит перед точкой" +
                   (":" if after else ".")], f"Иначе TypeError: {cls.name}.{m.name}() takes {len(ps) + 1} positional arguments but {given + 1} were "
                  "given.", key=f"extra:{call.lineno}", node=call, before=before, after=after)
        return
    names = want if want is not None and len(want) == given else \
        [a.id if isinstance(a, ast.Name) else ("count" if i == 0 else f"value{i + 1}") for i, a in enumerate(call.args)]
    CLASS_SPOTS.update((unit.file, r, x) for r in range(m.lineno, m.end_lineno + 1) for x in names)
    class_add(unit, m.lineno, f"в заголовке {m.name} нет места для {names_text(names[len(ps):])}",
              [f"При вызове в скобках {plural(given, 'стоит', 'стоят', 'стоят')} {given} {plural(given, 'значение', 'значения', 'значений')}: "
               f"{segment(unit, call)}. Каждому нужен свой параметр после self:"],
              f"Иначе TypeError: {cls.name}.{m.name}() takes {len(ps) + 1} positional argument{'s' if ps else ''} but {given + 1} were given.",
              key=f"many:{cls.name}:{m.name}", node=m, before=line,
              after=re.sub(r"\(.*?\)", f"({', '.join(['self'] + list(names))})", line, count=1))


def box_attribute(unit, n, k, cls):
    """events.book(count): метод вызван у словаря, а не у объекта в нём."""
    box = n.value.id
    key = key_name(unit, box, n) if k[1] == "dict" else None
    what = "словарь" if k[1] == "dict" else "список"
    before, after = swap_node(unit, n.value, f"{box}[{key}]") if key else (None, None)
    fix = [f"{box} - {what} объектов, сам он {n.attr} не умеет. Сначала возьми из него один объект" +
           (f" по номеру: {box}[{key}]:" if key else ", потом вызывай метод.")]
    class_add(unit, n.lineno, f"{n.attr} есть у {cls.name}, а перед точкой {what} {box}", fix,
              f"Иначе AttributeError: '{'dict' if k[1] == 'dict' else 'list'}' object has no attribute '{n.attr}'.", key=f"box:{box}:{n.attr}",
              node=n.value, before=before, after=after)


def rows_not_objects(unit, n, rows):
    """events = {1: {"title": ...}}, а дальше events[number].book(...): в словаре записи-словари, а не объекты."""
    box = n.value.value.id
    cls = next(c for c in unit.classes.values() if n.attr in methods_of(c))
    row = next((v for v in rows[3].value.values if isinstance(v, ast.Dict)), None)
    init = methods_of(cls).get("__init__")
    fields = {k.value: v for k, v in zip(row.keys, row.values) if isinstance(k, ast.Constant)} if row is not None else {}
    ps = params_of(init)[1:] if init is not None else []
    before = after = None
    if ps and all(p in fields for p in ps):
        before, after = swap_node(unit, row, f"{cls.name}({', '.join(segment(unit, fields[p]) for p in ps)})")
    class_add(unit, row.lineno if row is not None else rows[0], f"в {box} лежат словари, а не объекты {cls.name}",
              [f"У словаря нет метода {n.attr}. Каждую запись создают через класс" + (". Первая будет такой, остальные так же:" if after else
                                                                                      f": {cls.name}(...).")],
              f"Иначе AttributeError: 'dict' object has no attribute '{n.attr}'.", key=f"rows:{box}", node=row, before=before, after=after)


def stale_loop_object(unit, n, k):
    """event.book(count) после цикла печати: event - последнее мероприятие, а не то, что ввели (частая ошибка)."""
    loop = k[3]
    if any(x is n for x in ast.walk(loop)) or any(isinstance(x, ast.Break) for x in ast.walk(loop)):
        return                                  # с break цикл остановился на найденном объекте - так можно
    it = loop.iter
    box = it.func.value.id if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and isinstance(it.func.value, ast.Name) \
        else it.id if isinstance(it, ast.Name) else None
    key = key_name(unit, box, n) if box else None
    if box is None or key is None:
        return
    before, after = swap_node(unit, n.value, f"{box}[{key}]")
    name = n.value.id
    old = next((f for f in FOUND if f["key"] == f"class:{unit.cell}:stale:{name}" and f["file"] == unit.file), None)
    if old is not None:
        old["more"] = sorted(set(old.get("more", []) + [n.lineno]))
        old["fix"][1] = f"Нужен тот, чей номер ввели, - {box}[{key}]" + tail(old["more"])
        return
    class_add(unit, n.lineno, f"{name} здесь - последний из цикла, а не тот, чей номер ввели",
              [f"В {name} лежит последний объект из {box}: переменная осталась от цикла в строке {loop.lineno}.",
               f"Нужен тот, чей номер ввели, - {box}[{key}]:"], key=f"stale:{name}", node=n.value, before=before, after=after)


def object_as_dict(unit, n, kinds):
    """events[number]["booked"], event["title"]: у объекта точка, а не скобки."""
    who = holder(unit, kinds, n.value)
    if who is None:
        return
    cls = unit.classes[who[0]]
    name = n.slice.value
    if not name.isidentifier():
        return
    store = isinstance(n.ctx, ast.Store)
    before, after = swap_node(unit, n, f"{segment(unit, n.value)}.{name}")
    line = source_line(unit.file, n.lineno)
    if after:                                   # все такие места строки сразу
        after = re.sub(r"\[([\"'])([A-Za-z_]\w*)\1\]", r".\2", line).strip()
    key = f"asdict:{cls.name}"
    old = next((f for f in FOUND if f["key"] == f"class:{unit.cell}:{key}" and f["file"] == unit.file), None)
    if old is not None:
        if n.lineno != old["line"]:
            old["more"] = sorted(set(old.get("more", []) + [n.lineno]))
            old["fix"][0] = old["fix"][0].split(" Так же")[0].rstrip(":.") + tail(old["more"])
        return
    text = f"{segment(unit, n.value)} - объект {cls.name}, а не словарь. Его данные берут через точку, без кавычек:"
    class_add(unit, n.lineno, f"[\"{name}\"] - так берут из словаря, а здесь объект", [text],
              f"Иначе TypeError: '{cls.name}' object {'does not support item assignment' if store else 'is not subscriptable'}.", key=key,
              node=n, before=before, after=after)


def text_keys(unit, kinds):
    """events = {"1": Event(...)}, а number = int(input(...)): ключи - текст, номер - число."""
    for box, rows in kinds.items():
        d = rows[0][3].value if rows[0][1] == "dict" and isinstance(rows[0][3], ast.Assign) else None
        keys = d.keys if isinstance(d, ast.Dict) else []
        if not keys or not all(isinstance(k, ast.Constant) and isinstance(k.value, str) and k.value.isdigit() for k in keys):
            continue
        key = key_name(unit, box, unit.tree.body[-1])
        made = [x for x in ast.walk(unit.tree) if isinstance(x, ast.Assign) and isinstance(x.targets[0], ast.Name) and
                x.targets[0].id == key and isinstance(x.value, ast.Call) and call_name(x.value) == "int"]
        if made:
            before, after = swap_node(unit, keys[0], keys[0].value)
            class_add(unit, keys[0].lineno, f"ключи в {box} - текст, а {key} - число",
                      [f"\"1\" и 1 - разные ключи, поэтому номер никогда не найдётся. В строке {made[0].lineno} номер переводят в число - пусть "
                       "и ключи будут числами" + tail(sorted({k.lineno for k in keys[1:]} - {keys[0].lineno}))], key=f"textkeys:{box}",
                      node=keys[0], before=before, after=after)


def changes_self(m):
    return any(isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and is_self(n.value, m) for n in ast.walk(m))


def yes_no(m):
    """Метод отвечает True или False."""
    values = [r.value.value for r in own_statements(m) if isinstance(r, ast.Return) and isinstance(r.value, ast.Constant)]
    return len(set(values)) == 2 and all(isinstance(v, bool) for v in values)


def method_called(unit, kinds, call):
    """(класс, метод) для вызова объект.метод(...) или None."""
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)):
        return None
    who = holder(unit, kinds, call.func.value)
    m = methods_of(unit.classes[who[0]]).get(call.func.attr) if who else None
    return (unit.classes[who[0]], m) if m is not None else None


def object_lost(unit, kinds):
    """events[number] = events[number].book(count), kurt = kurt.birthday(): вместо объекта теперь лежит ответ метода."""
    for st in [n for n in ast.walk(unit.tree) if isinstance(n, ast.Assign) and len(n.targets) == 1]:
        got = method_called(unit, kinds, st.value)
        if not got or inside(st, unit.parent, (ast.ClassDef,)) is not None or \
                segment(unit, st.targets[0]) != segment(unit, st.value.func.value):
            continue
        who, m = segment(unit, st.targets[0]), got[1]
        returns = [r.value for r in own_statements(m) if isinstance(r, ast.Return) and r.value is not None]
        if any(not isinstance(r, ast.Constant) for r in returns):
            continue                            # b = b.kuerzen() возвращает новый объект - так и пишут
        answers = bool(returns)
        before, after = swap_node(unit, st, ("ok = " if answers else "") + segment(unit, st.value))
        class_add(unit, st.lineno, f"в {who} теперь не объект, а ответ метода {m.name}",
                  [f"Метод сам меняет объект, записывать его заново не нужно." + (" Ответ положи в другую переменную:" if answers else
                                                                                   " Просто вызови метод:")],
                  f"Иначе следующий вызов упадёт: у {'True' if yes_no(m) else 'None' if not answers else 'этого ответа'} нет методов "
                  f"{got[0].name}.", key=f"lostobj:{st.lineno}", node=st.targets[0], before=before, after=after)


def answer_as_text(unit, kinds):
    """if events[number].book(count) == "True": ответ метода - True, а сравнивают его с текстом."""
    for c in [n for n in ast.walk(unit.tree) if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.Eq, ast.NotEq))]:
        text = c.comparators[0]
        got = method_called(unit, kinds, c.left)
        if got and yes_no(got[1]) and isinstance(text, ast.Constant) and text.value in ("True", "False"):
            good = (text.value == "True") == isinstance(c.ops[0], ast.Eq)
            before, after = swap_node(unit, c, ("" if good else "not ") + segment(unit, c.left))
            class_add(unit, c.lineno, f"\"{text.value}\" в кавычках - текст, а {got[1].name} отвечает {text.value} без кавычек",
                      ["True и текст \"True\" не равны никогда. Ответ да/нет сравнивать не нужно, его ставят прямо в if:"],
                      key=f"astext:{c.lineno}", node=c, before=before, after=after)


def double_calls(unit, kinds):
    """book(count) отдельной строкой, а потом ещё раз в if: действие выполнится дважды."""
    for body in stmt_lists(unit.tree):
        for st, nxt in zip(body, body[1:]):
            first = st.value if isinstance(st, (ast.Expr, ast.Assign)) and isinstance(st.value, ast.Call) else None
            got = method_called(unit, kinds, first) if first is not None else None
            if not got or not isinstance(nxt, ast.If) or not changes_self(got[1]):
                continue
            twin = next((c for c in ast.walk(nxt.test) if isinstance(c, ast.Call) and ast.dump(c) == ast.dump(first)), None)
            if twin is None:
                continue
            name = got[1].name
            if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name):
                var = st.targets[0].id
                before, after = swap_node(unit, twin, var)
                fix = [f"Каждый вызов {name} меняет объект ещё раз. Ответ первого вызова уже лежит в {var} - его и проверяй:"]
                class_add(unit, nxt.lineno, f"{name} вызван дважды: в строках {st.lineno} и {nxt.lineno}", fix, key=f"twice:{nxt.lineno}",
                          node=twin, before=before, after=after)
            else:
                class_add(unit, st.lineno, f"{name} вызван дважды: в строках {st.lineno} и {nxt.lineno}",
                          [f"Каждый вызов {name} меняет объект ещё раз. Оставь тот, что в if, а строку {st.lineno} удали."],
                          key=f"twice:{st.lineno}", node=first)


def forgotten_answer(unit, kinds):
    """cards[number].pay(amount) отдельной строкой, а под ним print("Оплачено."): ответ True/False никто не спросил."""
    for body in stmt_lists(unit.tree):
        for i, st in enumerate(body):
            call = st.value if isinstance(st, ast.Expr) else None
            got = method_called(unit, kinds, call) if call is not None else None
            if not got or not yes_no(got[1]):
                continue
            say_next = body[i + 1] if i + 1 < len(body) else None
            if not (isinstance(say_next, ast.Expr) and isinstance(say_next.value, ast.Call) and call_name(say_next.value) == "print" and
                    len(say_next.value.args) == 1 and isinstance(say_next.value.args[0], (ast.Constant, ast.JoinedStr))) or \
                    inside(st, unit.parent, (ast.While, ast.For, ast.If)) is None:
                continue                        # подготовка данных в начале программы: ответ там не нужен
            up, asked = unit.parent.get(st), False
            who = segment(unit, call.func.value)
            while up is not None and not asked:         # места уже проверены своим if над вызовом
                asked = isinstance(up, ast.If) and who in ast.unparse(up.test)
                up = unit.parent.get(up)
            if asked or any(f["key"] == f"class:{unit.cell}:twice:{st.lineno}" for f in FOUND):
                continue
            pad = " " * st.col_offset
            text = source_line(unit.file, say_next.lineno).strip()
            class_add(unit, st.lineno, f"ответ {got[1].name} никто не проверил",
                      [f"{got[1].name} возвращает True или False: получилось или нет. А сообщение печатается всегда. Спроси ответ в if:",
                       f"    {pad}if {segment(unit, call)}:", f"    {pad}    {text}", f"    {pad}else:", f"    {pad}    print(\"...\")"],
                      key=f"ignored:{st.lineno}", node=call)


def print_calls(unit):
    return [c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and call_name(c) == "print" and
            inside(c, unit.parent, (ast.ClassDef,)) is None]


def shown_in(call):
    """Что печатает print: сами аргументы и то, что стоит в {} его f-строк."""
    return list(call.args) + [v.value for a in call.args if isinstance(a, ast.JoinedStr) for v in a.values if isinstance(v, ast.FormattedValue)]


def printed_objects(unit, kinds):
    """print(events) - словарь объектов целиком; print(event), а у класса нет __str__."""
    for call in sorted(print_calls(unit), key=lambda c: c.lineno):
        for a in shown_in(call):
            k = kind_at(kinds, a.id, a) if isinstance(a, ast.Name) else None
            if k and k[1] in ("dict", "list") and "__repr__" not in methods_of(unit.classes[k[2]]):
                one = k[2].lower()
                pad = " " * call.col_offset
                loop = [f"for number, {one} in {a.id}.items():", f"    print(number, {one})"] if k[1] == "dict" else \
                    [f"for {one} in {a.id}:", f"    print({one})"]
                class_add(unit, call.lineno, f"print({a.id}) показывает не объекты, а их адреса в памяти",
                          ["Объекты печатают по одному, в цикле:"] + [f"    {pad}{x}" for x in loop],
                          f"На экране будет <__main__.{k[2]} object at 0x...>.", key=f"printbox:{a.id}", node=a, level=3)
                return
            who = holder(unit, kinds, a) if isinstance(a, (ast.Name, ast.Subscript)) else None
            cls = unit.classes[who[0]] if who else None
            if cls is None or cls.bases or "__str__" in methods_of(cls) or "__repr__" in methods_of(cls) or \
                    any(magic_twin(n) == "__str__" for n in methods_of(cls)):
                continue
            sheet = sheet_classes(unit).get(cls.name) or {}
            note = (sheet.get("about") or {}).get("__str__")
            class_add(unit, call.lineno, f"объект печатают через print, а в классе {cls.name} нет __str__",
                      [f"Как показать объект, описывает метод __str__: он возвращает строку{' (по листу: ' + note + ')' if note else ''}. "
                       "Допиши его в класс:", "        def __str__(self):", "            return f\"...\""],
                      f"Сейчас на экране <__main__.{cls.name} object at 0x...>.", key=f"nostr:{cls.name}", node=a, level=3)
            return


def answer_used(unit, call):
    """Ответ вызова нужен: он в if, в print, справа от =, в выражении. Отдельной строкой - не нужен."""
    return not isinstance(unit.parent.get(call), ast.Expr)


def method_answers(unit, kinds):
    """Метод печатает ответ вместо return, доходит до конца без return - а его ответ нужен."""
    for cls in unit.classes.values():
        sheet = sheet_classes(unit).get(cls.name) or {}
        for m in methods_of(cls).values():
            if m.name.startswith("__") or is_empty(m):
                continue
            calls = [c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == m.name]
            used = [c for c in calls if answer_used(unit, c)]
            want = ((sheet.get("methods") or {}).get(m.name) or {}).get("returns")
            returns = [n for n in own_statements(m) if isinstance(n, ast.Return) and n.value is not None]
            prints = sorted((n for n in own_statements(m) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and
                             call_name(n.value) == "print"), key=lambda n: n.lineno)
            quoted_answer = next((r for r in returns if isinstance(r.value, ast.Constant) and r.value.value in ("True", "False", "None")), None)
            if quoted_answer is not None:
                more = [r.lineno for r in returns if isinstance(r.value, ast.Constant) and r.value.value in ("True", "False", "None") and
                        r is not quoted_answer]
                before, after = swap_node(unit, quoted_answer.value, quoted_answer.value.value)
                class_add(unit, quoted_answer.lineno, f"{quoted_answer.value.value} в кавычках - это текст, а не ответ «да» или «нет»",
                          ["if считает верным любой непустой текст, даже \"False\". True и False пишут без кавычек" + tail(sorted(more))],
                          key=f"quoted:{cls.name}:{m.name}", node=quoted_answer.value, before=before, after=after)
            elif want is False and returns and not prints and calls and not used and not changes_self(m):
                r, note = returns[-1], (sheet.get("about") or {}).get(m.name) or ""
                if isinstance(r.value, ast.BinOp) and isinstance(r.value.left, ast.Attribute) and is_self(r.value.left.value, m):
                    name = segment(unit, r.value.left)
                    before, after = swap_node(unit, r, f"{name} = {segment(unit, r.value)}")
                    class_add(unit, r.lineno, f"{segment(unit, r.value)} посчитано, но в объект не записано",
                              ["return только отдаёт число тому, кто вызвал метод, а сам объект остаётся прежним. Чтобы он изменился, "
                               "запиши новое значение в атрибут:"], key=f"sum:{r.lineno}", node=r, before=before, after=after)
                else:
                    before, after = swap_node(unit, r, f"print({segment(unit, r.value)})")
                    class_add(unit, r.lineno, f"{m.name} возвращает строку, но её никто не печатает",
                              [f"По листу {m.name} {note.split(':')[0] if note.startswith('печатает') else 'печатает сам'}. Поставь print вместо "
                               "return:"], key=f"notprinted:{m.name}", node=r, before=before, after=after)
            elif not returns and not prints and not want and used and all(isinstance(unit.parent.get(c), ast.Call) and
                                                                         call_name(unit.parent[c]) == "print" for c in used):
                outer = unit.parent[used[0]]
                before, after = swap_node(unit, outer, segment(unit, used[0])) if len(outer.args) == 1 else (None, None)
                class_add(unit, outer.lineno, f"{m.name} ничего не возвращает, поэтому print покажет None",
                          [f"{m.name} только меняет объект. Вызови его отдельной строкой, а сообщение для пользователя напечатай под ним:"],
                          key=f"printnone:{m.name}", node=outer, before=before, after=after)
            elif not returns and prints:
                only_shown = used and all(isinstance(unit.parent.get(c), ast.Call) and call_name(unit.parent[c]) == "print" and
                                          len(unit.parent[c].args) == 1 for c in used)
                if want is False and only_shown or want is None and only_shown and len(prints[-1].value.args) == 1 and isinstance(
                        prints[-1].value.args[0], ast.JoinedStr):
                    outer = [unit.parent[c] for c in used]
                    before, after = swap_node(unit, outer[0], segment(unit, used[0]))
                    class_add(unit, outer[0].lineno, f"лишний print: {m.name} печатает сам",
                              [f"{m.name} уже напечатал строку и ничего не вернул, поэтому второй print показывает None. Вызови метод без "
                               "print" + tail([c.lineno for c in outer[1:]])], key=f"printprint:{m.name}",
                              node=outer[0], before=before, after=after)
                elif used and want is not False or want:
                    st = prints[0]
                    args = st.value.args
                    if ((sheet.get("methods") or {}).get(m.name) or {}).get("bool") and not all(
                            len(p.value.args) == 1 and isinstance(p.value.args[0], ast.Constant) and isinstance(p.value.args[0].value, bool)
                            for p in prints):
                        class_add(unit, st.lineno, f"{m.name} печатает сообщение, а должен ответить True или False",
                                  [f"Сообщение печатает программа под классом - по ответу метода. Внутри {m.name} вместо print поставь return True, "
                                   "если получилось, и return False, если нет" + (tail([x.lineno for x in prints[1:]]) if prints[1:] else ".")],
                                  "Сейчас программа получает от метода None.", key=f"noreturn:{cls.name}:{m.name}", node=st)
                        continue
                    new = segment(unit, args[0]) if len(args) == 1 else joined(unit, args)
                    before, after = swap_node(unit, st.value, f"return {new}") if new else (None, None)
                    class_add(unit, st.lineno, f"{m.name} печатает ответ, а не возвращает",
                              ["Напечатанное программа использовать не может: вместо ответа она получает None. Нужен return" +
                               tail([x.lineno for x in prints[1:]])], key=f"noreturn:{cls.name}:{m.name}", node=st,
                              before=before, after=after)
            elif returns and falls_off_end(m.body) and (used or want):
                values = {r.value.value for r in returns if isinstance(r.value, ast.Constant)}
                other = f"return {not next(iter(values))}" if len(values) == 1 and isinstance(next(iter(values)), bool) and \
                    len(returns) == sum(isinstance(r.value, ast.Constant) for r in returns) else None
                pad = " " * (m.col_offset + 4)
                class_add(unit, m.end_lineno, f"{m.name} отвечает не всегда: в конце метода нет return",
                          ["Если ни один return не сработал, ответ метода - None, а None в if значит «нет». Допиши последней строкой метода" +
                           (":" if other else " return с ответом для этого случая.")] + ([f"    {pad}{other}"] if other else []),
                          key=f"noend:{cls.name}:{m.name}", node=m.body[-1] if m.body[-1].lineno == m.end_lineno else None)
            elif not returns and not prints and (want or used and want is None and changes_self(m) and any(
                    isinstance(unit.parent.get(c), (ast.If, ast.UnaryOp, ast.Compare)) for c in used)):
                note = (sheet.get("about") or {}).get(m.name)
                class_add(unit, m.lineno, f"{m.name} ничего не возвращает, а его ответ нужен",
                          [f"По листу {m.name} {note}. Ответ возвращают через return." if note else
                           "Ответ метода возвращают через return. Без него программа получает None."], key=f"silent:{cls.name}:{m.name}", node=m)


# -------------------------------------------------------------- класс и лист
def check_class_names(unit, task):
    """Класс, методы и атрибуты - с именами из листа; чего ещё нет - следующий шаг. True - всё на месте."""
    classes = task.get("classes") or {}
    ready = True
    for want, sheet in classes.items():
        cls = unit.classes.get(want)
        if cls is None:
            ready = False
            missing_class(unit, want, sheet, classes, task)
            continue
        methods, attrs = methods_of(cls), attrs_of(cls)
        twins = {magic_twin(n) for n in methods} - {None}
        extra = [n for n in methods if n not in sheet["methods"] and not n.startswith("__") and magic_twin(n) is None]
        lost = [n for n in sheet["methods"] if n not in methods]
        renamed = []
        for name in list(lost):
            twin = class_twin(name, extra, lambda x: len(params_of(methods[x])[1:]) == len(sheet["methods"][name]["params"]), len(lost) == 1)
            if twin:
                extra.remove(twin)
                lost.remove(name)
                renamed.append((methods[twin], twin, name))
        extra_attrs = [n for n in attrs if n not in sheet["attrs"] and n not in methods]
        lost_attrs = [n for n in sheet["attrs"] if n not in attrs]
        for name in list(lost_attrs):
            twin = class_twin(name, extra_attrs, None, len(lost_attrs) == 1 and len(extra_attrs) == 1)
            if twin:
                extra_attrs.remove(twin)
                lost_attrs.remove(name)
                renamed.append((attrs[twin], twin, name))
        if renamed:
            ready = False
            node, old, new = min(renamed, key=lambda x: x[0].lineno)
            line = source_line(unit.file, node.lineno)
            what = "метод" if isinstance(node, ast.FunctionDef) else "атрибут"
            more = [f"{o} -> {n}" for _, o, n in renamed if o != old]
            class_add(unit, node.lineno, f"{what} называется {old}, а в листе - {new}",
                      [f"Имена - такие, как в листе. Поменяй {old} на {new} во всей ячейке" + (f" (и ещё {', '.join(more)})" if more else "") + ":"],
                      f"Работу проверяют по именам из листа: {new}.", key=f"sheetname:{want}:{new}", level=3,
                      span=text_span(unit.file, node.lineno, old), before=line.strip(),
                      after=re.sub(rf"(?<!\w){re.escape(old)}(?!\w)", new, line).strip())
            continue
        hollow = next((methods[n] for n in sheet["methods"] if n in methods and is_empty(methods[n])), None)
        if hollow is not None:
            ready = False
            if not class_trouble(unit):
                note = ((sheet.get("about") or {}).get(hollow.name) or "").rstrip(".")
                class_add(unit, hollow.lineno, f"метод {hollow.name} пока пустой", [f"По листу: {note}." if note else "Допиши его."], level=3,
                          key=f"hollow:{hollow.name}", node=hollow)
            continue
        for n, info in sheet["methods"].items():
            m = methods.get(n)
            if m is None or class_trouble(unit) or not info.get("changes") or falls_off_end(m.body) and info["returns"]:
                continue
            done = {x.attr for x in ast.walk(m) if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Store) and is_self(x.value, m)}
            silent = [x for x in info["changes"] if x not in done]
            if silent and not done:
                ready = False
                note = ((sheet.get("about") or {}).get(n) or "").rstrip(".")
                class_add(unit, m.lineno, f"{n} ничего не меняет в объекте", [f"По листу: {note}." if note else "",
                          f"Новое значение нужно записать в self.{silent[0]}, иначе объект останется прежним."], level=3, key=f"nochange:{n}",
                          node=m)
                FOUND[-1]["fix"] = [x for x in FOUND[-1]["fix"] if x]
        need = [n for n in lost if n not in twins]
        if sheet.get("str") and "__str__" not in methods and "__str__" not in twins:
            need.append("__str__")
        if "__init__" not in methods and "__init__" not in twins:
            need.insert(0, "__init__")
        elif lost_attrs and not class_trouble(unit):
            ready = False
            missing_attribute(unit, methods["__init__"] if "__init__" in methods else None, lost_attrs, sheet)
            continue
        if need:
            ready = False
            if not class_trouble(unit):
                next_method(unit, cls, need, sheet)
    return ready


def class_twin(name, have, fits, alone):
    """Имя, которым ученик назвал то же самое: free вместо free_places, taken вместо booked (если больше не из чего выбрать)."""
    near = [x for x in have if x.lower() == name.lower() or close_name(name, [x]) or
            len(x) > 2 and (x in name.split("_") or name in x.split("_") or x.replace("_", "") == name.replace("_", ""))]
    if len(near) == 1 and (fits is None or fits(near[0])):
        return near[0]
    return have[0] if alone and len(have) == 1 and (fits is None or fits(have[0])) else None


def missing_class(unit, want, sheet, classes, task):
    have = [c for c in unit.classes if c not in classes]
    near = next((c for c in have if c.lower() == want.lower() or close_name(want, [c])), None) or \
        (have[0] if len(have) == 1 and len(classes) == 1 else None)
    first = unit.tree.body[0].lineno if unit.tree.body else 0
    if near:
        cls = unit.classes[near]
        line = source_line(unit.file, cls.lineno)
        rows = sorted({n.lineno for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and n.id == near})
        class_add(unit, cls.lineno, f"класс называется {near}, а в листе - {want}",
                  ["Имена классов - такие, как в листе." + also_rows(rows).replace("Так же исправь", "Поменяй и")], level=3,
                  key=f"sheetclass:{want}", span=text_span(unit.file, cls.lineno, near), before=line.strip(),
                  after=line.strip().replace(near, want, 1))
        return
    home = next((u for u in EVERY if u is not unit and u.tree is not None and want in u.classes), None)
    used = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and n.id == want), None)
    where = f"из ячейки {quoted(cell_name(home.cell))}" if home is not None and home.cell else "из прошлой задачи"
    if task.get("copied") and (used is not None or home is not None):
        for n in ast.walk(unit.tree):
            if isinstance(n, ast.Name) and n.id == want:
                CLASS_SPOTS.add((unit.file, n.lineno, want))
        class_add(unit, used.lineno if used is not None else first, f"в этой ячейке нет класса {want}",
                  [f"Каждая ячейка запускается отдельно (Ctrl+Enter). Скопируй класс {want} {where} в начало этой ячейки."],
                  f"Иначе NameError: name '{want}' is not defined.", key=f"noclass:{want}", node=used)
        return
    if used is not None:
        for n in ast.walk(unit.tree):
            if isinstance(n, ast.Name) and n.id == want:
                CLASS_SPOTS.add((unit.file, n.lineno, want))
    class_add(unit, first, f"класса {want} в ячейке ещё нет",
              [f"Начни с него. Что в нём должно быть, сказано в таблице листа. Первые строки:", f"    class {want}:",
               f"        def __init__(self, {', '.join(sheet['init'])}):", "            ..."] if sheet["init"] else
              ["Начни с него:", f"    class {want}:"], key=f"noclass:{want}", level=3)


def missing_attribute(unit, init, lost, sheet):
    name = lost[0]
    value = sheet["attrs"].get(name)
    row = init.end_lineno if init is not None else 0
    pad = " " * ((init.col_offset if init is not None else 4) + 4)
    note = (sheet.get("about") or {}).get(name)
    class_add(unit, row, f"в объекте нет {name}" + (f" ({note})" if note else ""),
              ["По листу он есть у каждого объекта. Допиши в конструктор:", f"    {pad}self.{name} = {value or name}"], level=3,
              key=f"noattr:{name}", node=init.body[-1] if init is not None and init.body[-1].lineno == row else None)


def next_method(unit, cls, need, sheet):
    """Класс написан не до конца: следующий метод и что о нём сказано в листе."""
    name = need[0]
    note = (sheet.get("about") or {}).get(name)
    params = (sheet["methods"].get(name) or {}).get("params", []) if name != "__init__" else sheet["init"]
    head = f"def {name}({', '.join(['self'] + list(params))}):"
    many = f"класс {cls.name} ещё не дописан: нет {names_text(need)}"
    class_add(unit, cls.lineno if name == "__init__" else cls.end_lineno, many if len(many) < 80 else f"класс {cls.name} ещё не дописан: нет {need[0]} и ещё {len(need) - 1}",
              [f"Следующий - {name}" + (f". По листу: {note.rstrip('.')}." if note else ".") + " Начало:", f"        {head}"], level=3,
              key=f"next:{cls.name}")


def check_class_sheet(unit):
    task = sheet_task(unit)
    if not task or not task.get("classes"):
        return
    plain = (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom)
    if check_class_names(unit, task) and all(isinstance(st, plain) or isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant)
                                             for st in unit.tree.body) and not class_trouble(unit):
        cls = unit.classes[next(iter(task["classes"]))]
        sample = task["classes"][cls.name]["sample"]
        class_add(unit, max(n.end_lineno for n in unit.tree.body), "под классом ещё нет программы",
                  [f"Класс описан, теперь программа: ниже, без отступа. Создай объекты, например {sample}, и сделай с ними то, что сказано в "
                   "листе."], key="noprogram", level=4)


def check_class_run(unit, sandbox, profile):
    task = task_for(unit, profile)
    if task and task.get("objects") and unit.classes:
        check_objects(unit, sandbox, task)


# -------------------------------------------------------------- проверка объекта по шагам
def run_steps(unit, sandbox, steps, tree=None):
    """Шаги из профиля на классе ученика: [(шаг, ответ, что напечатано, ошибка)] до первой ошибки включительно."""
    code = compile(tree or defs_only(unit), unit.path, "exec")
    ns = {"__name__": "__main__", "__file__": unit.path}
    out = []
    files = {unit.path}
    r = run_code(code, ns, sandbox, inputs=[], files=files, limit=20000)
    if r["error"] or r["limit"]:
        return [({"do": ""}, None, "", r)]
    for step in steps:
        line = step.get("do") or step.get("ask") or step.get("shows")
        kind = "exec" if "do" in step else "eval"
        text = compile(line, "<шаг>", kind)
        r = run_code((lambda c=text: eval(c, ns)) if kind == "eval" else text, ns, sandbox, inputs=[], files=files, limit=20000)
        out.append((step, r["value"], r["out"].rstrip("\n"), r if r["error"] or r["limit"] or r["waiting"] else None))
        if out[-1][3]:
            break
    return out


def step_ok(done):
    step, value, shown, bad = done
    if bad:
        return False
    if "ask" in step:
        try:
            want = ast.literal_eval(step["want"])
        except (ValueError, SyntaxError):
            return repr(value) == step["want"]
        return type(value) is type(want) and value == want or isinstance(want, (int, float)) and not isinstance(want, bool) and \
            isinstance(value, (int, float)) and not isinstance(value, bool) and value == want
    if "shows" in step:
        if not shown.strip() and isinstance(value, str):       # вернул строку, а печатает её программа - тоже верно
            shown = value
        return normalize_output(shown) == normalize_output(step["want"])
    return True


def check_objects(unit, sandbox, task):
    """Объект создан и испытан по шагам: ровно последние места, отказ без изменений, вторая бронь поверх первой. На первом
    расхождении - шаги, которые ученик повторит сам, причина и, если нашлась, проверенная замена строки."""
    steps = task.get("objects") or []
    if not steps or class_trouble(unit) or any(
            f["sign"] == "✗" and f["file"] == unit.file and f["level"] <= 3 and any(
                c.lineno <= f["line"] <= c.end_lineno for c in unit.classes.values()) for f in FOUND):
        return True                             # нет f перед кавычкой, скобка, return в цикле - сначала это
    res = run_steps(unit, sandbox, steps)
    bad = next((i for i, x in enumerate(res) if not step_ok(x)), None)
    if bad is None:
        if len(res) == len(steps):
            names = names_text(task["classes"])
            PASSED.append(f"{quoted(task['title'])}: класс {names} работает по листу")
            CELL_FACTS.setdefault(unit.cell, []).append(f"класс {names} работает")
        return True
    step, value, shown, broken = res[bad]
    cls = unit.classes[step["cls"]] if step.get("cls") in unit.classes else next(iter(unit.classes.values()))
    line = step.get("ask") or step.get("shows") or step.get("do")
    path = [x[0].get("do") or x[0].get("ask") or x[0].get("shows") for x in res[:bad]]
    path = [p for p, x in zip(path, res) if "do" in x[0] or x[0].get("move")]      # только то, что меняет объект
    name = re.search(r"\.(\w+)\(", line)
    m = methods_of(cls).get(name.group(1) if name else "__str__" if line.startswith("print") else "")
    moved = [re.search(r"\.(\w+)\(", p) for p in path] if not step.get("move") and "ask" in step else []
    m = methods_of(cls).get(moved[-1].group(1), m) if moved and moved[-1] else m      # спросили число, а испортил его прошлый вызов
    where = m or cls
    try_it = ["Проверь сам в консоли:"] + [f"    {p}" for p in path]
    if broken:
        if broken["limit"]:
            class_add(unit, where.lineno, f"{line} не заканчивается: бесконечный цикл", try_it + [f"    {line}"], key="steploop", node=where)
            return False
        if broken["waiting"]:
            asks = next((n.lineno for n in ast.walk(cls) if is_input_call(n)), where.lineno)
            class_add(unit, asks, "внутри класса стоит input", ["Вопросы задаёт программа под классом. Метод получает готовые значения "
                                                               "через параметры."], key="stepinput")
            return False
        etype, emsg, row = broken["error"][:3]
        made = class_crash(unit, broken, etype, emsg, row or where.lineno)
        if made:
            r_line, title, fix, before, after, node = made
            class_add(unit, r_line, title, fix, f"Вызов {line} упал: {etype}: {emsg}.", key="stepcrash", node=node, before=before, after=after)
        else:
            class_add(unit, row or where.lineno, f"{line} падает: {etype}",
                      [cap(hint_for(etype, emsg, None, unit, row)) + "."] + try_it + [f"    {line}"], f"Python пишет: {etype}: {emsg}.",
                      key="stepcrash")
        return False
    want = step["want"]
    got = short_repr(value, 60) if "ask" in step else clip_code(shown.replace("\n", " / ")) if shown else "ничего не напечатано"
    title = f"{line}: по листу {want}, а у тебя {got}" if len(line) + len(want) + len(got) < 60 else \
        f"{'print показывает' if line.startswith('print') else line + ' печатает' if 'shows' in step else line + ' отвечает'} не то, что в листе"
    if "shows" in step and m is not None:
        made = str_text(unit, m, want, shown)
        if made:
            row, note, before, after = made
            class_add(unit, row, f"{line} печатает не то, что в листе", [f"    по листу: {want}", f"    у тебя:   {got}", note], key="step",
                      before=before, after=after, level=3)
            return False
    fixed = class_fix(unit, sandbox, cls, steps)
    turned = None if fixed else check_first(unit, sandbox, cls, steps)
    if turned:                                  # booked увеличен до проверки
        node, code = turned
        class_add(unit, node.lineno, title, [step.get("why") or "", "Поставь проверку выше, а изменение под ней:"] + ["    " + x for x in code],
                  "Проверить можно так: " + "; ".join(path + [line]) + ".", key="step", node=node, level=3)
        FOUND[-1]["fix"] = [x for x in FOUND[-1]["fix"] if x]
        return False
    steps_shown = try_it + [f"    {line if line.startswith('print') or 'shows' in step else 'print(' + line + ')'}", f"    по листу: {want}",
                     f"    у тебя:   {got}"]
    if fixed:
        row, before, after = fixed
        reason = step.get("why") or ""
        class_add(unit, row, title, [reason + (" Строка " + str(row) + ":" if reason else "Дело в строке " + str(row) + ":")], "", key="step",
                  before=before, after=after, level=3)
        FOUND[-1]["why"] = "Проверить можно так: " + "; ".join(path + [line]) + "."
    else:
        class_add(unit, where.lineno, title, ([step["why"]] if step.get("why") else []) + steps_shown, "", key="step", node=where, level=3)
    return False


def str_text(unit, m, want, got):
    """Текст __str__ (или print внутри метода) отличается от листа: (строка, что поправить, было, стало) или None."""
    texts = [n.value for n in own_statements(m) if isinstance(n, ast.Return)] if m.name == "__str__" else \
        [n.args[0] for n in own_statements(m) if isinstance(n, ast.Call) and call_name(n) == "print" and len(n.args) == 1]
    text = next((t for t in texts if isinstance(t, (ast.JoinedStr, ast.Constant))), None)
    if text is None or text.lineno != text.end_lineno or not got.strip():
        return None
    src = segment(unit, text)
    before = after = None
    if want.startswith(got) and src[-1] not in want[len(got):]:
        before, after = swap_node(unit, text, src[:-1] + want[len(got):] + src[-1])
    note = "Сверь строку с листом буква в букву: слова, пробелы, двоеточие, точка" + (":" if after else ".")
    return text.lineno, note, before, after


def check_first(unit, sandbox, cls, steps):
    """self.booked = self.booked + count, а под ним if self.booked > self.places: return False. Проверка и изменение меняются
    местами; вариант проверен всеми шагами: (узел, строки кода) или None."""
    for m in methods_of(cls).values():
        for i, st in enumerate(m.body[:-1]):
            test = m.body[i + 1]
            target = st.targets[0] if isinstance(st, ast.Assign) else st.target if isinstance(st, ast.AugAssign) else None
            if not (isinstance(target, ast.Attribute) and is_self(target.value, m) and isinstance(test, ast.If) and
                    not test.orelse and not falls_off_end(test.body) and st.lineno == st.end_lineno):
                continue
            name = segment(unit, target)
            new = segment(unit, st.value) if isinstance(st, ast.Assign) else \
                f"{name} {'+' if isinstance(st.op, ast.Add) else '-'} {segment(unit, st.value)}"
            rows = [source_line(unit.file, n) for n in range(test.lineno, test.end_lineno + 1)]
            if name not in rows[0]:
                continue
            rows[0] = re.sub(re.escape(name) + r"(?!\w)", lambda _: new, rows[0], count=1)
            code = [rows[0]] + rows[1:] + [source_line(unit.file, st.lineno)]
            lines = unit.source.split("\n")
            lines[st.lineno - 1:test.end_lineno] = code
            try:
                tree = ast.parse("\n".join(lines))
                keep = ast.Module(body=[x for x in tree.body if isinstance(x, (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom))],
                                  type_ignores=[])
                res = run_steps(unit, sandbox, steps, keep)
            except Exception:
                continue
            if len(res) == len(steps) and all(step_ok(x) for x in res):
                return st, [x.rstrip() for x in code]
    return None


def class_fix(unit, sandbox, cls, steps):
    """Замена в одной строке класса, после которой проходят все шаги: (строка, было, стало) или None. Каждая проверена запуском."""
    attrs = [a for a in attrs_of(cls)]
    methods = methods_of(cls)
    init = methods.get("__init__")
    given = {}                                  # атрибут -> выражение из конструктора, где параметры уже через self.
    if init is not None:
        same = {st.value.id: st.targets[0].attr for st in own_statements(init) if isinstance(st, ast.Assign) and
                isinstance(st.targets[0], ast.Attribute) and isinstance(st.value, ast.Name)}
        for st in own_statements(init):
            if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Attribute) and isinstance(st.value, ast.BinOp):
                text = swap_names(segment(unit, st.value), {p: f"self.{a}" for p, a in same.items()})
                given[st.targets[0].attr] = text
    edits = []
    for st in own_statements(init) if init is not None else []:        # self.name = "Курт" вместо self.name = name
        if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Attribute) and isinstance(st.value, ast.Constant) and \
                st.targets[0].attr in params_of(init):
            edits.append((st, f"{segment(unit, st.targets[0])} = {st.targets[0].attr}"))
    for m in methods.values():
        if m.name == "__init__":
            continue
        for n in own_statements(m):
            if not hasattr(n, "lineno") or n.lineno != getattr(n, "end_lineno", None):
                continue
            if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in SIGN:
                left, right = segment(unit, n.left), segment(unit, n.comparators[0])
                for sign in ("<", "<=", ">", ">="):
                    if sign != SIGN[type(n.ops[0])]:
                        edits.append((n, f"{left} {sign} {right}"))
                for side, other, text in ((n.comparators[0], left, "right"), (n.left, right, "left")):
                    if isinstance(side, ast.Attribute) and is_self(side.value, m):
                        for free in methods.values():
                            if len(params_of(free)) == 1 and not free.name.startswith("__") and free is not m:
                                call = f"self.{free.name}()"
                                sign = SIGN[type(n.ops[0])]
                                edits.append((n, f"{other} {sign} {call}" if text == "right" else f"{call} {sign} {other}"))
            elif isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub)):
                left, right = segment(unit, n.left), segment(unit, n.right)
                edits.append((n, f"{left} {'-' if isinstance(n.op, ast.Add) else '+'} {right}"))
                if isinstance(n.op, ast.Sub):
                    edits.append((n, f"{right} - {left}"))
            elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Attribute) and is_self(n.targets[0].value, m):
                name, right = segment(unit, n.targets[0]), segment(unit, n.value)
                if name not in right:
                    edits += [(n, f"{name} = {name} + {right}"), (n, f"{name} = {name} - {right}")]
            elif isinstance(n, ast.Return) and isinstance(n.value, ast.BinOp) and isinstance(n.value.left, ast.Attribute) and \
                    is_self(n.value.left.value, m):
                edits.append((n, f"{segment(unit, n.value.left)} = {segment(unit, n.value)}"))
            elif isinstance(n, ast.Return) and isinstance(n.value, ast.Attribute) and is_self(n.value.value, m):
                name = segment(unit, n.value)
                if n.value.attr in given:
                    edits.append((n, f"return {given[n.value.attr]}"))
                edits += [(n, f"return {name} - self.{b}") for b in attrs if b != n.value.attr]
    for node, new in edits[:80]:
        line = source_line(unit.file, node.lineno)
        a, b = char_col(line, node.col_offset), char_col(line, node.end_col_offset)
        text = line[:a] + new + line[b:]
        rows = unit.source.split("\n")
        rows[node.lineno - 1] = text
        try:
            tree = ast.parse("\n".join(rows))
        except SyntaxError:
            continue
        keep = ast.Module(body=[x for x in tree.body if isinstance(x, (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom))],
                          type_ignores=[])
        try:
            res = run_steps(unit, sandbox, steps, keep)
        except Exception:
            continue
        if len(res) == len(steps) and all(step_ok(x) for x in res):
            return node.lineno, line.strip(), text.strip()
    return None


# -------------------------------------------------------------- падения и вывод
def class_crash(unit, r, etype, emsg, line_no):
    """Ошибка запуска, понятная по классу: (строка, заголовок, шаги, было, стало, узел) или None."""
    m = re.search(r"'(\w+)' object has no attribute '(\w+)'", emsg) if etype == "AttributeError" else None
    if m and m.group(1) in unit.classes:
        cls, name = unit.classes[m.group(1)], m.group(2)
        have = [x for x in list(methods_of(cls)) + list(attrs_of(cls)) if not x.startswith("__")]
        value = ((sheet_classes(unit).get(cls.name) or {}).get("attrs") or {}).get(name)
        init = methods_of(cls).get("__init__")
        if value and init is not None:
            pad = " " * (init.col_offset + 4)
            return init.lineno, f"в конструкторе не создан {name}", \
                [f"Методам нужен self.{name}, а у нового объекта его ещё нет. Допиши в конструктор:", f"    {pad}self.{name} = {value}"], \
                None, None, init
        node = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.Attribute) and n.attr == name and n.lineno == line_no), None)
        near = close_name(name, have) or class_twin(name, have, None, False)
        if near and near != name and node is not None:
            before, after = swap_node(unit, node, f"{segment(unit, node.value) or 'self'}.{near}")
            if after is None:
                line = source_line(unit.file, line_no)
                before, after = line.strip(), line.replace(f".{name}", f".{near}").strip()
            return line_no, f"в объекте {cls.name} нет {name}", [f"Опечатка? Есть похожее имя {near}:"], before, after, node
        first = attrs_of(cls).get(name)
        if first is not None:
            owner = inside(first, unit.parent, (ast.FunctionDef,))
            return line_no, f"{name} у объекта ещё не появился", \
                [f"self.{name} создаётся только в методе {owner.name}, а его ещё не вызывали. Все атрибуты создавай в конструкторе __init__ "
                 "с начальным значением."], None, None, node
        return line_no, f"в объекте {cls.name} нет {name}", \
            [f"Есть только {names_text(have)}. " if have else "" + f"Проверь имя или создай self.{name} в конструкторе."], None, None, node
    if etype == "KeyError":
        made = number_not_checked(unit, emsg, line_no)
        if made:
            return made
    if etype == "TypeError":
        m = re.search(r"__str__ returned non-string \(type (\w+)\)", emsg)
        if m:
            return str_not_text(unit, r, m.group(1))
        if re.search(r"'(method|builtin_function_or_method)'", emsg):
            row = source_line(unit.file, line_no)
            names = {n for c in unit.classes.values() for n in methods_of(c)}
            hit = re.search(r"\.(%s)(?!\s*\(|\w)" % "|".join(map(re.escape, names)), row) if names else None
            if hit:
                return line_no, f"метод {hit.group(1)} не вызван: нет скобок", \
                    ["Без скобок это сам метод, а не его ответ. Вызывают метод со скобками:"], row.strip(), \
                    (row[:hit.end()] + "()" + row[hit.end():]).strip(), None
        typed = text_argument(unit, r, emsg, line_no)
        if typed:
            return typed
        if "concatenate str" in emsg or re.search(r"for \+: '(str|int|float)' and '(str|int|float)'", emsg):
            made = plus_to_text(unit, line_no)
            if made:
                return made
    return None


def plus_to_text(unit, line_no):
    """self.title + ": свободно " + self.free_places(): текст с числом через + не склеивается, f-строке всё равно."""
    top = [n for n in ast.walk(unit.tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and n.lineno == line_no and
           not isinstance(unit.parent.get(n), ast.BinOp)]
    for n in top:
        parts, cur = [], n
        while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Add):
            parts.insert(0, cur.right)
            cur = cur.left
        parts.insert(0, cur)
        if not any(isinstance(p, (ast.JoinedStr, ast.Constant)) and segment(unit, p)[-1:] in "\"'" for p in parts):
            continue
        text = ""
        for p in parts:
            src = segment(unit, p)
            if isinstance(p, ast.Constant) and isinstance(p.value, str):
                text += p.value.replace("{", "{{").replace("}", "}}")
            elif isinstance(p, ast.Call) and call_name(p) == "str" and len(p.args) == 1:
                text += "{" + segment(unit, p.args[0]) + "}"
            else:
                text += "{" + src + "}"
        if '"' in text or "\\" in text or "\n" in text:
            return None
        before, after = swap_node(unit, n, f'f"{text}"')
        return line_no, "текст и число через + не склеиваются", \
            ["+ складывает текст только с текстом. f-строка сама превращает числа в текст:"], before, after, n
    return None


def number_not_checked(unit, emsg, line_no):
    """events[number], а номера 7 в словаре нет: до обращения нужна проверка."""
    kinds = object_vars(unit)
    n = next((x for x in ast.walk(unit.tree) if isinstance(x, ast.Subscript) and x.lineno == line_no and isinstance(x.value, ast.Name) and
              isinstance(x.slice, ast.Name) and (kind_at(kinds, x.value.id, x) or ("", ""))[1] == "dict"), None)
    if n is None:
        return None
    box, key = n.value.id, n.slice.id
    tests = [c for c in ast.walk(unit.tree) if isinstance(c, ast.Compare) and len(c.ops) == 1 and isinstance(c.ops[0], (ast.In, ast.NotIn)) and
             isinstance(c.left, ast.Name) and isinstance(c.comparators[0], ast.Name) and c.comparators[0].id == box and c.lineno < line_no]
    other = next((c for c in tests if c.left.id != key), None)
    if other is not None and not any(c.left.id == key for c in tests):
        before, after = swap_node(unit, n, f"{box}[{other.left.id}]")
        return line_no, f"в скобках {box}[...] стоит {key}, а номер лежит в {other.left.id}", \
            [f"В строке {other.lineno} проверен {other.left.id} - его и ставь в скобки:"], before, after, n
    for c in tests:
        up = unit.parent.get(c)
        if c.left.id == key and isinstance(c.ops[0], ast.In) and isinstance(up, ast.If) and any(isinstance(x, ast.Continue) for x in up.body):
            line = source_line(unit.file, c.lineno)
            return c.lineno, "условие наоборот: программа отказывает как раз тем номерам, которые есть", \
                [f"in - «есть в словаре», not in - «нет в словаре». Отказ нужен, когда номера нет:"], line.strip(), \
                line.replace(segment(unit, c), segment(unit, c).replace(" in ", " not in ", 1), 1).strip(), c
    made = [x for x in ast.walk(unit.tree) if isinstance(x, ast.Assign) and x.lineno < line_no and isinstance(x.targets[0], ast.Name) and
            x.targets[0].id == key]
    st = max(made, key=lambda x: x.lineno) if made else None
    pad = " " * (st.col_offset if st is not None else 0)
    loop = inside(st, unit.parent, (ast.While, ast.For)) if st is not None else None
    code = [f"{pad}if {key} not in {box}:", f"{pad}    print(\"...\")"] + ([f"{pad}    continue"] if loop is not None else [])
    where = f"сразу после строки {st.lineno}" if st is not None else f"до {box}[{key}]"
    return line_no, f"номера {emsg} в {box} нет, а программа этого не проверила", \
        [f"Номер вводит человек, и он может ошибиться. Проверь его {where}:"] + ["    " + x for x in code], None, None, n


def str_not_text(unit, r, kind):
    """__str__ вернул число, None или кортеж."""
    cls = next((c for c in unit.classes.values() if "__str__" in methods_of(c)), None)
    if cls is None:
        return None
    m = methods_of(cls)["__str__"]
    ret = next((n for n in own_statements(m) if isinstance(n, ast.Return) and n.value is not None), None)
    if ret is None:
        return m.lineno, "в __str__ нет return", ["__str__ должен вернуть строку: return f\"...\""], None, None, m
    what = {"int": "число", "float": "число", "tuple": "несколько значений", "NoneType": "None", "list": "список"}.get(kind, kind)
    before, after = swap_node(unit, ret.value, f'f"{{{segment(unit, ret.value)}}}"') if '"' not in segment(unit, ret.value) else (None, None)
    return ret.lineno, f"__str__ возвращает {what}, а нужна строка", \
        ["print ждёт от __str__ текст. Собери его f-строкой, как в примере листа:"], before, after, ret


def text_argument(unit, r, emsg, line_no):
    """count пришёл из input() без int(): падает внутри метода, а исправлять нужно строку с input."""
    if not re.search(r"'(<|<=|>|>=)' not supported between instances of '(str|int|float)' and '(str|int|float)'|"
                     r"unsupported operand type\(s\) for [-+*/]+=?: '(int|float|str)' and '(int|float|str)'|"
                     r"can only concatenate str", emsg):
        return None
    m = next((x for c in unit.classes.values() for x in methods_of(c).values() if x.lineno <= line_no <= x.end_lineno), None)
    chain = [row for name, row in r.get("chain", []) if name == "<module>" or name == "main"]
    if m is None or not chain:
        return None
    calls = [c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == m.name and
             c.lineno <= chain[-1] <= (c.end_lineno or c.lineno)]
    for c in calls:
        for a in c.args:
            if not isinstance(a, ast.Name):
                continue
            made = [x for x in ast.walk(unit.tree) if isinstance(x, ast.Assign) and x.lineno < c.lineno and
                    isinstance(x.targets[0], ast.Name) and x.targets[0].id == a.id and is_input_call(x.value)]
            if made:
                st = max(made, key=lambda x: x.lineno)
                before, after = swap_node(unit, st.value, f"int({segment(unit, st.value)})")
                return st.lineno, f"{a.id} из input() - текст, а метод {m.name} ждёт число", \
                    ["input всегда даёт текст: \"4\", а не 4. Переведи в число сразу при вводе:"], before, after, st.value
    return None


def class_output(unit, r, i, w, g, line_no):
    """Вывод не как в примере, а строку собирает класс: (строка, заголовок, первый шаг, было, стало) или None."""
    if not unit.classes or not line_no:
        return None
    stmt = stmt_at(unit, line_no)
    call = stmt.value if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and call_name(stmt.value) == "print" else None
    if call is None:
        return None
    cls = inside(stmt, unit.parent, (ast.ClassDef,))
    if cls is not None:
        return None
    kinds = object_vars(unit)
    part = [(a, a.func.value if isinstance(a, ast.Call) else a.value) for a in shown_in(call)
            if isinstance(a, ast.Attribute) or isinstance(a, ast.Call) and isinstance(a.func, ast.Attribute)]
    part = [(a, who) for a, who in part if holder(unit, kinds, who)]
    if part and "__str__" in methods_of(unit.classes[holder(unit, kinds, part[0][1])[0]]):
        a, who = part[0]
        before, after = swap_node(unit, a, segment(unit, who)) if len(part) == 1 else (None, None)
        return line_no, f"Печатается только {segment(unit, a)}. Печатай сам объект, строку для него соберёт __str__", before, after
    if g and w.endswith(g) or difflib.SequenceMatcher(None, w, g).ratio() < 0.6:
        return None                             # не хватает только начала строки (номера) или это вообще другая строка
    shown = [a for a in shown_in(call) if isinstance(a, (ast.Name, ast.Subscript)) and holder(unit, kinds, a)]
    if len(shown) != 1:
        return None
    owner = unit.classes[holder(unit, kinds, shown[0])[0]]
    m = methods_of(owner).get("__str__")
    ret = next((n for n in own_statements(m) if isinstance(n, ast.Return) and isinstance(n.value, (ast.JoinedStr, ast.Constant))), None) \
        if m is not None else None
    if ret is None or line_shape(w) == line_shape(g) and w != g and re.sub(r"-?\d+(?:\.\d+)?", "0", w) == re.sub(r"-?\d+(?:\.\d+)?", "0", g):
        return None                             # текст верный, а число другое: дело не в __str__
    src = segment(unit, ret.value)
    quote = src[-1]
    before = after = None
    if w.startswith(g) and quote not in w[len(g):]:
        before, after = swap_node(unit, ret.value, src[:-1] + w[len(g):] + quote)
    return ret.lineno, f"Эту строку собирает __str__ класса {owner.name}: сверь её с листом буква в букву", before, after


def never_called(unit, task, run, i):
    """Строка i вывода зависит от метода (в примере его к этому месту уже вызвали), а программа не вызывает его нигде:
    (имя, что сказано в листе) или None."""
    called = {n.func.attr for n in ast.walk(unit.tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    for m, row in sorted((run.get("uses") or {}).items(), key=lambda x: x[1]):
        for name, sheet in (task.get("classes") or {}).items():
            if row <= i and name in unit.classes and m in methods_of(unit.classes[name]) and m not in called:
                return m, ((sheet.get("about") or {}).get(m) or "").rstrip(".")
    return None


def output_of_objects(unit, sandbox, task, run, r, want, got, i, printed):
    """Вывод программы с объектами разошёлся с листом, а класс проверен и верен: находка с точной причиной. True - сказано."""
    last = max((n.end_lineno for n in unit.tree.body), default=0)
    zero = re.compile(r"-?\d+(?:\.\d+)?")
    early = i >= len(got) and i < len(want) and not r["waiting"]
    lost = None if early and i > 0 and not never_called(unit, task, run, i) else never_called(unit, task, run, i)
    if lost:
        name, note = lost
        shape = next(call_shape(methods_of(c)[name], name) for c in unit.classes.values() if name in methods_of(c))
        class_add(unit, last, f"программа ни разу не вызывает {name}", [f"По листу {name} - {note}." if note else "",
                  f"Сам метод написан верно. Вызови его у нужного объекта там, где это происходит по условию: объект.{shape}."],
                  "Поэтому вывод не такой, как в примере.", key="nevercalled", level=3)
        FOUND[-1]["fix"] = [x for x in FOUND[-1]["fix"] if x]
        return True
    if left_early(unit, run, got, printed):
        return True
    if early:                                   # в конце лист печатает тот же список ещё раз
        k = next((k for k in range(min(i, len(printed))) if printed[k] and zero.sub("0", want[k]) == zero.sub("0", want[i])), None)
        loop = inside(stmt_at(unit, printed[k]), unit.parent, (ast.For,)) if k is not None else None
        if loop is not None and loop.col_offset == 0:
            rows = [source_line(unit.file, n).rstrip() for n in range(loop.lineno, loop.end_lineno + 1)]
            class_add(unit, last, "в конце не хватает списка: его печатают ещё раз",
                      [f"По листу после цикла программа снова печатает «{want[i]}» и остальные строки. Повтори цикл печати в самом конце, без "
                       "отступа:"] + ["    " + x for x in rows], key="printagain", level=3)
            return True
        tops = r.get("out_tops") or []
        same = stmt_at(unit, tops[k]) if k is not None and k < len(tops) and tops[k] else None
        left = len(want) - i
        class_add(unit, last, "программа дописана не до конца",
                  [f"Пока вывод такой же, как в листе, но в листе дальше ещё {left} {plural(left, 'строка', 'строки', 'строк')}. Следующая: "
                   f"«{want[i]}»." + (f" Похожую строку у тебя печатает {source_line(unit.file, same.lineno).strip()} (строка {same.lineno})."
                                      if same is not None and same.lineno == same.end_lineno else "")], key="unfinished", level=4)
        return True
    if not early and swapped_messages(unit, sandbox, run, want, got, i, printed):
        return True
    top = (r.get("out_tops") or [])[i] if i < len(got) and i < len(r.get("out_tops") or []) else 0
    if i < len(want) and i < len(got) and i < len(printed) and top and any(c.lineno <= (printed[i] or 0) <= c.end_lineno
                                                                         for c in unit.classes.values()):
        class_add(unit, top, f"здесь по листу «{want[i]}»", [f"    у тебя: {got[i]}",
                  "Сам класс верный, он проверен отдельно. Дело в программе под ним: у какого объекта и в какой момент вызваны методы. "
                  "Пройди по программе сверху вниз и сверь каждый вызов с условием."], key="whichobject", level=3)
        return True
    if r["waiting"]:                            # вводы листа кончились, а программа спрашивает дальше
        asks = [n for n in ast.walk(unit.tree) if is_input_call(n)]
        loop = next((x for n in asks for x in [inside(n, unit.parent, (ast.While,))] if x is not None and isinstance(x.test, ast.Constant) and
                     not any(isinstance(b, (ast.Break, ast.Return)) for b in ast.walk(x))), None)
        first = next((st for st in loop.body if isinstance(st, ast.Assign) and any(is_input_call(c) for c in ast.walk(st))), None) \
            if loop is not None else None
        if first is not None and isinstance(first.targets[0], ast.Name):
            pad, name = " " * first.col_offset, first.targets[0].id
            stop = "0" if isinstance(first.value, ast.Call) and call_name(first.value) == "int" else '"0"'
            class_add(unit, loop.lineno, "цикл while True никогда не заканчивается: в нём нет break",
                      [f"По листу 0 - конец работы. Допиши сразу после строки {first.lineno}:", f"    {pad}if {name} == {stop}:", f"    {pad}    break"],
                      key="nobreak", node=loop.test, level=3)
            return True
    return not early and other_question(unit, run, want, got, i, printed)


def left_early(unit, run, got, printed):
    """Вводы листа ещё не кончились, а программа уже вышла из цикла: условие над break срабатывает не тогда."""
    def asks(row):
        st = stmt_at(unit, row) if row else None
        return st is not None and any(is_input_call(n) for n in ast.walk(st))
    if not run["in"] or sum(asks(x) for x in printed[:len(got)]) >= len(run["in"]):
        return False
    stop = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.If) and any(isinstance(x, ast.Break) for x in n.body) and
                 inside(n, unit.parent, (ast.While,)) is not None), None)
    if stop is None or not any(asks(x) for x in printed[:len(got)]):
        return False
    line = source_line(unit.file, stop.lineno)
    flipped = isinstance(stop.test, ast.Compare) and len(stop.test.ops) == 1 and isinstance(stop.test.ops[0], ast.NotEq)
    class_add(unit, stop.lineno, "программа выходит из цикла раньше времени",
              [f"break под условием {segment(unit, stop.test)} сработал сразу, а по листу работа заканчивается только на 0" +
               (":" if flipped else ". Проверь это условие.")], key="leftearly", node=stop.test, level=3, before=line.strip() if flipped else None,
              after=line.replace("!=", "==", 1).strip() if flipped else None)
    return True


def swapped_messages(unit, sandbox, run, want, got, i, printed):
    """Под if стоит сообщение для else и наоборот. Проверено запуском: с переставленными текстами вывод как в примере."""
    st = stmt_at(unit, printed[i]) if i < len(want) and i < len(got) and i < len(printed) and printed[i] else None
    up = unit.parent.get(st)
    if not isinstance(up, ast.If) or not up.orelse:
        return False

    def says(body, text):
        return next((x for x in body if isinstance(x, ast.Expr) and isinstance(x.value, ast.Call) and call_name(x.value) == "print" and
                     len(x.value.args) == 1 and isinstance(x.value.args[0], ast.Constant) and x.value.args[0].value == text), None)
    here, there = (up.body, up.orelse) if st in up.body else (up.orelse, up.body)
    a, b = says(here, got[i]), says(there, want[i])
    if a is None or b is None:
        return False
    first, second = sorted((a.lineno, b.lineno))
    rows = unit.source.split("\n")
    for x, text in ((a, want[i]), (b, got[i])):
        rows[x.lineno - 1] = " " * x.col_offset + f"print({text!r})"
    try:
        again = run_code(compile("\n".join(rows), unit.path, "exec"), {"__name__": "__main__"}, sandbox, inputs=run["in"], files={unit.path})
    except SyntaxError:
        return False
    if normalize_output(again["out"]) != want:
        return False
    class_add(unit, first, "сообщения под if и else перепутаны",
              [f"Когда {segment(unit, up.test)} {'верно' if st in up.body else 'неверно'}, по листу на экране «{want[i]}», а у тебя «{got[i]}». Поменяй "
               f"местами тексты в строках {first} и {second}."], key="swapped", level=3)
    return True


def other_question(unit, run, want, got, i, printed):
    """Программа с меню написана не до конца: вместо нужного вопроса или ответа она возвращается к первому вопросу."""
    if not (0 < i < len(want) and i < len(got) and i < len(printed) and printed[i]) or "asks" not in run:
        return False
    row = stmt_at(unit, printed[i])
    if row is None or not any(is_input_call(n) for n in ast.walk(row)):
        return False
    texts = [n.value for n in ast.walk(unit.tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    place = printed[i - 1] or printed[i]
    if i in run["asks"]:
        typed = run["in"][run["asks"].index(i)]
        need = want[i][:len(want[i]) - len(typed)].strip()
        if any(difflib.SequenceMatcher(None, need, t.strip()).ratio() > 0.75 for t in texts):
            return False                        # такой вопрос есть, просто написан чуть иначе или стоит не там
        class_add(unit, place, f"программа не спрашивает «{need}»",
                  [f"По листу после строки «{want[i - 1]}» идёт вопрос «{need}», а у тебя сразу «{got[i]}». Допиши этот вопрос там, где он "
                   "нужен по условию."], key="noquestion", level=3)
        return True
    fixed = [n for n in ast.walk(unit.tree) if isinstance(n, ast.Constant) and n.value == want[i]]
    late = inside(fixed[0], unit.parent, (ast.If,)) if fixed else None
    if late is not None and late.lineno > row.lineno and unit.parent.get(late) is unit.parent.get(row):
        class_add(unit, row.lineno, "этот вопрос стоит слишком рано",
                  [f"По листу после «{want[i - 1]}» сразу «{want[i]}», без этого вопроса. Перенеси строку {row.lineno} ниже, под проверку в строке "
                   f"{late.lineno}."], key="earlyquestion", node=row, level=3)
        return True
    class_add(unit, place, f"после «{want[i - 1]}» программа ничего не печатает",
              [f"По листу здесь «{want[i]}», а у тебя сразу следующий вопрос. " +
               (f"Такая строка в программе есть (строка {fixed[0].lineno}), но до неё не дошло: проверь условие над ней." if fixed else
                "Допиши эту часть программы.")], key="silentstep", level=3)
    return True


def twice_printed(unit, got, i, printed):
    """Лишняя строка вывода - повтор соседней: её печатают и метод, и программа под ним."""
    for k in (i - 1, i + 1):
        if not (0 <= k < len(got) and got[k] == got[i] and k < len(printed) and i < len(printed)):
            continue
        rows = sorted({printed[k], printed[i]})
        inner = [n for n in rows if any(c.lineno <= n <= c.end_lineno for c in unit.classes.values())]
        if len(rows) == 2 and len(inner) == 1:
            m = next(x for c in unit.classes.values() for x in methods_of(c).values() if x.lineno <= inner[0] <= x.end_lineno)
            outer = next(n for n in rows if n != inner[0])
            return inner[0], f"«{got[i]}» печатается дважды", \
                [f"Один раз - в методе {m.name} (строка {inner[0]}), второй - в программе (строка {outer}). Метод только меняет объект, а "
                 f"сообщает об этом программа: удали строку {inner[0]}."]
    return None
# ============================================================== запросы в интернет: подставной requests
# Задачи с requests (РНО2: agify.io, zippopotam.us, frankfurter.dev; МК2-5: API НБУ, снимок курсов из
# src/MK2_5/nbu_rates.py) проверяются без сети и всегда одинаково:
# ответы этих сайтов на запросы из листа сняты с сайтов 16.12.2026 и лежат здесь. Остальные запросы уходят в
# настоящий requests (если он установлен и есть интернет). Подстановка живёт только пока идёт проверка: потом
# в консоли снова настоящий requests. NET["offline"] = True - «интернета нет», как на КР.
NET_SOURCE = r'''
import json, sys, types, urllib.parse

OFFLINE = False
REAL = None
LAST = {"status": None, "url": None, "keys": [], "deep": {}, "lists": set(), "good": 0}    # deep: ключ -> внутри какого он; good: сколько ответов 200
AGIFY = {"anna": (371297, 50), "lukas": (30184, 37), "qzxwvk": (0, None)}   # сверено с сайтом 16.12.2026
GENDERIZE = {"anna": (1674217, "female", 0.99), "peter": (1352696, "male", 1.0), "lukas": (126419, "male", 0.99),
             "maria": (4097023, "female", 0.99), "qzxwvk": (0, None, 0.0)}   # сверено с сайтом 16.12.2026
EUR_RATES = {      # курсы на 2.12.2024 для 1 и 20 евро - все валюты, которые знает сайт (снято 24.12.2026)
    1.0: {"AUD": 1.6211, "BGN": 1.9558, "BRL": 6.3323, "CAD": 1.4748, "CHF": 0.9316, "CNY": 7.6421, "CZK": 25.266,
          "DKK": 7.4583, "GBP": 0.82898, "HKD": 8.1753, "HUF": 414.95, "IDR": 16703.82, "ILS": 3.8205, "INR": 89.001,
          "ISK": 145.9, "JPY": 157.74, "KRW": 1475.53, "MXN": 21.5341, "MYR": 4.6851, "NOK": 11.659, "NZD": 1.7842,
          "PHP": 61.655, "PLN": 4.2905, "RON": 4.977, "SEK": 11.527, "SGD": 1.4138, "THB": 36.207, "TRY": 36.4772,
          "USD": 1.0507, "ZAR": 19.1038},
    20.0: {"AUD": 32.422, "BGN": 39.116, "BRL": 126.65, "CAD": 29.496, "CHF": 18.632, "CNY": 152.84, "CZK": 505.32,
           "DKK": 149.17, "GBP": 16.5796, "HKD": 163.51, "HUF": 8299, "IDR": 334076, "ILS": 76.41, "INR": 1780.02,
           "ISK": 2918.0, "JPY": 3154.8, "KRW": 29511, "MXN": 430.68, "MYR": 93.7, "NOK": 233.18, "NZD": 35.684,
           "PHP": 1233.1, "PLN": 85.81, "RON": 99.54, "SEK": 230.54, "SGD": 28.276, "THB": 724.14, "TRY": 729.54,
           "USD": 21.014, "ZAR": 382.08}}
NBU_DAY = '21.12.2026'
NBU = {   # курс гривны НБУ на NBU_DAY: код -> (r030, название, курс, special); снимок сайта
    "DZD": (12, 'Алжирський динар', 0.32315, None),
    "AUD": (36, 'Австралійський долар', 29.2465, None),
    "BDT": (50, 'Така', 0.36289, None),
    "CAD": (124, 'Канадський долар', 31.3204, None),
    "CNY": (156, 'Юань Женьміньбі', 6.7448, None),
    "CZK": (203, 'Чеська крона', 1.9776, None),
    "DKK": (208, 'Данська крона', 6.483, None),
    "HKD": (344, 'Гонконгівський долар', 5.7721, None),
    "HUF": (348, 'Форинт', 0.132441, None),
    "INR": (356, 'Індійська рупія', 0.48963, None),
    "IDR": (360, 'Рупія', 0.0024557, None),
    "ILS": (376, 'Новий ізраїльський шекель', 13.6262, None),
    "JPY": (392, 'Єна', 0.2801, None),
    "KZT": (398, 'Теньге', 0.097488, None),
    "KRW": (410, 'Вона', 0.03358, None),
    "LBP": (422, 'Ліванський фунт', 0.000504, None),
    "MYR": (458, 'Малайзійський ринггіт', 10.8123, None),
    "MXN": (484, 'Мексиканське песо', 2.2673, None),
    "MDL": (498, 'Молдовський лей', 2.4149, None),
    "NZD": (554, 'Новозеландський долар', 24.2146, None),
    "NOK": (578, 'Норвезька крона', 4.5222, None),
    "SAR": (682, 'Саудівський ріял', 12.0545, None),
    "SGD": (702, 'Сінгапурський долар', 34.7438, None),
    "VND": (704, 'Донг', 0.0017354, None),
    "ZAR": (710, 'Ренд', 2.5536, None),
    "SEK": (752, 'Шведська крона', 4.2919, None),
    "CHF": (756, 'Швейцарський франк', 52.132, None),
    "THB": (764, 'Бат', 1.32294, None),
    "AED": (784, 'Дирхам ОАЕ', 12.3126, None),
    "TND": (788, 'Туніський динар', 14.4753, None),
    "EGP": (818, 'Єгипетський фунт', 0.8354, None),
    "GBP": (826, 'Фунт стерлінгів', 57.8439, None),
    "USD": (840, 'Долар США', 45.2247, 'N'),
    "RSD": (941, 'Сербський динар', 0.41156, None),
    "AZN": (944, 'Азербайджанський манат', 26.5854, None),
    "RON": (946, 'Румунський лей', 9.0604, None),
    "TRY": (949, 'Турецька ліра', 0.8796, None),
    "XDR": (960, 'СПЗ (спеціальні права запозичення)', 60.1216, None),
    "EUR": (978, 'Євро', 48.4643, None),
    "GEL": (981, 'Ларі', 17.4786, None),
    "PLN": (985, 'Злотий', 10.9089, None),
    "XAU": (959, 'Золото', 165316.29, None),
    "XAG": (961, 'Срібло', 1926.66, None),
    "XPT": (962, 'Платина', 59211, None),
    "XPD": (964, 'Паладій', 41132.58, None),
}
NBU_PATH = "/nbustatservice/v1/statdirectory/exchange"
PLACES = {"10115": ("Berlin", "13.3922", "52.532", "Berlin", "BE"),
          "04109": ("Leipzig", "51.342", "14713", "Sachsen", "SN")}
REASONS = {400: "Bad Request", 404: "Not Found", 422: "Unprocessable Entity", 429: "Too Many Requests",
           500: "Internal Server Error"}


class RequestException(OSError):
    pass


class HTTPError(RequestException):
    pass


class ConnectionError(RequestException):
    pass


class Timeout(RequestException):
    pass


class ConnectTimeout(ConnectionError, Timeout):
    pass


class ReadTimeout(Timeout):
    pass


class MissingSchema(RequestException, ValueError):
    pass


class JSONDecodeError(RequestException, ValueError):
    pass


exceptions = types.ModuleType("requests.exceptions")
for _cls in (RequestException, HTTPError, ConnectionError, Timeout, ConnectTimeout, ReadTimeout, MissingSchema,
             JSONDecodeError):
    _cls.__module__ = "requests.exceptions"
    setattr(exceptions, _cls.__name__, _cls)


def _deep_keys(node, inside):
    """Все ключи ответа в глубину: какой внутри какого (rates -> USD, places -> place name)."""
    if isinstance(node, dict):
        for key, value in node.items():
            if inside is not None and len(LAST["deep"]) < 200:
                LAST["deep"].setdefault(str(key), inside)
            _deep_keys(value, str(key))
    elif isinstance(node, list):
        if inside is not None:
            LAST["lists"].add(inside)
        for value in node[:3]:
            _deep_keys(value, inside)


class Response:
    def __init__(self, url, status_code, text):
        self.url, self.status_code, self.text = url, status_code, text
        self.ok = status_code < 400
        self.reason = REASONS.get(status_code, "")
        self.content = text.encode("utf-8")
        self.encoding = "utf-8"

    def json(self, **kwargs):
        try:
            data = json.loads(self.text, **kwargs)
        except ValueError as exc:
            raise JSONDecodeError(str(exc)) from None
        LAST["keys"], LAST["deep"], LAST["lists"] = list(data)[:8] if isinstance(data, dict) else [], {}, set()
        _deep_keys(data, None)
        return data

    def raise_for_status(self):
        if self.status_code >= 400:
            kind = "Client" if self.status_code < 500 else "Server"
            raise HTTPError(f"{self.status_code} {kind} Error: {self.reason} for url: {self.url}")

    def __bool__(self):
        return self.ok

    def __repr__(self):
        return f"<Response [{self.status_code}]>"


def _known(host, path, query):
    """Ответ сайта, если он известен заранее (проверен на сайте): (код, адрес или None, текст); иначе None."""
    if host == "api.genderize.io" and path in ("", "/") and query.get("name", "").lower() in GENDERIZE:
        count, gender, probability = GENDERIZE[query["name"].lower()]
        return 200, None, json.dumps({"count": count, "name": query["name"], "gender": gender,
                                      "probability": probability})
    if host == "api.agify.io" and path in ("", "/"):
        if "name" not in query:
            return 422, None, json.dumps({"error": "Missing 'name' parameter"})
        name = query["name"]
        if name.lower() in AGIFY:
            count, age = AGIFY[name.lower()]
            return 200, None, json.dumps({"count": count, "name": name, "age": age}, ensure_ascii=False)
    if host in ("api.frankfurter.dev", "api.frankfurter.app") and \
            path == ("/v1/2024-12-02" if host.endswith(".dev") else "/2024-12-02") and \
            query.get("from", "EUR").upper() == "EUR":
        wanted = [c.strip().upper() for c in query.get("to", "").split(",") if c.strip()]
        try:
            amount = float(query.get("amount", "1"))
        except ValueError:
            return None
        url = "https://api.frankfurter.dev/v1/2024-12-02?" + urllib.parse.urlencode(query)
        if "to" in query and "EUR" not in wanted and not any(c in EUR_RATES[1.0] for c in wanted):
            return 404, url, json.dumps({"message": "not found"})
        if amount in EUR_RATES and "EUR" not in wanted:             # без to сайт отдаёт все валюты, без amount - 1 евро
            rates = {c: v for c, v in EUR_RATES[amount].items() if not wanted or c in wanted}
            return 200, url, json.dumps({"amount": amount, "base": "EUR", "date": "2024-12-02", "rates": rates})
    if host in ("bank.gov.ua", "www.bank.gov.ua") and path.lower().rstrip("/") == NBU_PATH:
        code = query.get("valcode")
        codes = list(NBU) if code is None else [code.strip().upper()]
        rows = [{"r030": NBU[c][0], "txt": NBU[c][1], "rate": NBU[c][2], "cc": c, "exchangedate": NBU_DAY,
                 "special": NBU[c][3]} for c in codes if c in NBU]
        return 200, None, json.dumps(rows, ensure_ascii=False)      # код, которого НБУ не знает, -> []
    if host == "api.zippopotam.us":
        code = path[4:] if path.startswith("/de/") else None
        if code in PLACES:
            name, lon, lat, state, short = PLACES[code]
            return 200, None, json.dumps({"country": "Germany", "country abbreviation": "DE", "post code": code,
                                          "places": [{"place name": name, "longitude": lon, "latitude": lat,
                                                      "state": state, "state abbreviation": short}]},
                                         ensure_ascii=False)
        if code == "99999" or code and "/" not in code and not (len(code) == 5 and code.isdigit()):
            return 404, None, "{}"                      # не индекс Германии («Test», «123») - пустой ответ с кодом 404
        if code == "" or (code and code.endswith("/")):       # индекс не в адресе или лишняя / в конце
            return 404, None, ("Error: 404 Not Found\n\nSorry, the requested URL 'https://api.zippopotam.us:80"
                               f"{path}' caused an error:\n\nNot found: '{path}'")
    return None


def _no_connection(host, path, query):
    where = (path or "/") + ("?" + urllib.parse.urlencode(query) if query else "")
    return ConnectionError(f"HTTPSConnectionPool(host='{host}', port=443): Max retries exceeded with url: {where} "
                           "(Caused by NameResolutionError: Failed to resolve '" + host + "')")


def get(url, params=None, **kwargs):
    url = str(url)
    if not url.lower().startswith(("http://", "https://")):
        raise MissingSchema(f"Invalid URL '{url}': No scheme supplied. Perhaps you meant https://{url}?")
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    query = {k: v[-1] for k, v in urllib.parse.parse_qs(parts.query, keep_blank_values=True).items()}
    if OFFLINE:
        raise _no_connection(host, parts.path, query)
    known = _known(host, parts.path, query)
    if known is not None:
        status, final, text = known
        LAST.update(status=status, url=final or url)
        LAST["good"] += status == 200
        return Response(final or url, status, text)
    if REAL is None:
        raise _no_connection(host, parts.path, query)
    real = REAL.exceptions
    try:
        r = REAL.get(url, timeout=kwargs.get("timeout") or 10)
    except real.Timeout as exc:
        raise ReadTimeout(str(exc)) from None
    except real.ConnectionError as exc:
        raise ConnectionError(str(exc)) from None
    except real.RequestException as exc:
        raise RequestException(str(exc)) from None
    LAST.update(status=r.status_code, url=r.url)
    return Response(r.url, r.status_code, r.text)
'''

NET = {"module": None, "saved": None, "offline": False}


def net_on():
    """Поставить подставной requests на время проверки (до net_off)."""
    if NET["saved"] is not None:
        return NET["module"]
    saved = {k: sys.modules.get(k) for k in ("requests", "requests.exceptions")}
    real = saved["requests"]
    if real is None or getattr(real, "CHECK_FAKE", False):
        for k in saved:                     # прошлая проверка оборвалась - её подстановка ещё в консоли
            sys.modules.pop(k, None)
        try:
            real = importlib.import_module("requests")
        except Exception:
            real = None
        saved = {k: sys.modules.get(k) for k in ("requests", "requests.exceptions")}
    mod = types.ModuleType("requests")
    mod.__spec__ = importlib.machinery.ModuleSpec("requests", None)
    mod.CHECK_FAKE = True
    exec(compile(NET_SOURCE, "<check.py: requests>", "exec"), mod.__dict__)
    mod.REAL = real
    sys.modules["requests"] = mod
    sys.modules["requests.exceptions"] = mod.exceptions
    NET["module"], NET["saved"] = mod, saved
    return mod


def net_off():
    """Вернуть в консоль то, что было до проверки (настоящий requests или ничего)."""
    if NET["saved"] is None:
        return
    for k, v in NET["saved"].items():
        if v is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = v
    NET["module"] = NET["saved"] = None


def net_offline(flag):
    if NET["module"] is not None:
        NET["module"].OFFLINE = flag


def net_last_status():
    return NET["module"].LAST["status"] if NET["module"] is not None else None


def net_reset():
    if NET["module"] is not None:
        NET["module"].LAST.update(status=None, url=None, keys=[], deep={}, lists=set(), good=0)
        NET["module"].OFFLINE = False


def fake_requests_package(folder):
    """Подставной requests для запусков в отдельном процессе (обход меню, старт программы): пакет requests в папке
    запуска - его import находит раньше настоящего. Ответы - те же, что при проверке ячеек; незнакомый сайт - «нет
    связи». CHECK_OFFLINE=1 в окружении - интернета нет совсем, как на КР."""
    pack = os.path.join(folder, "requests")
    os.makedirs(pack, exist_ok=True)
    with open(os.path.join(pack, "__init__.py"), "w", encoding="utf-8") as f:
        f.write(NET_SOURCE + "\nimport os as _os\nOFFLINE = _os.environ.get(\"CHECK_OFFLINE\") == \"1\"\n"
                "sys.modules[\"requests.exceptions\"] = exceptions\n")


def uses_requests(units):
    return any(u.tree is not None and any(
        (isinstance(n, ast.Import) and any(a.name.split(".")[0] == "requests" for a in n.names)) or
        (isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "requests")
        for n in ast.walk(u.tree)) for u in units)


NET_ERRORS = {"ConnectionError", "ReadTimeout", "ConnectTimeout", "Timeout", "HTTPError", "RequestException",
              "JSONDecodeError"}


def inside_try(unit, line):
    """Строка line - в теле try этой ячейки?"""
    if unit is None or unit.tree is None or not line:
        return False
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Try) and node.body and \
                node.body[0].lineno <= line <= (getattr(node.body[-1], "end_lineno", 0) or node.body[-1].lineno):
            return True
    return False


def hint_for(etype, emsg, default=None, unit=None, line=None):
    """Подсказка к ошибке; у ошибок запроса в интернет и ответа сайта - своя, по тексту ошибки."""
    default = default or "Посмотри строку и переменные в ней."
    if etype == "TypeError" and "'Response' object is not subscriptable" in emsg:
        return "ответ сайта - ещё не словарь: сначала словарь из ответа через .json(), потом [ключ]"
    if etype == "TypeError" and "list indices must be integers or slices, not str" in emsg:
        return "здесь список, а не словарь: сначала номер элемента ([0] - первый), потом [ключ]"
    if etype == "AttributeError" and "'dict' object has no attribute 'json'" in emsg:
        return ".json() уже был: в этой переменной словарь, второй раз .json() не нужен"
    if (etype == "TypeError" and "cannot unpack non-iterable" in emsg) or (
            etype == "ValueError" and "values to unpack" in emsg and unit is not None and line and
            re.match(r"\s*for\s+\w+\s*,\s*\w+\s+in\s", source_line(unit.file, line) or "")):
        return ("в for два имени, а каждый элемент - одно значение. Цикл по словарю даёт только ключ (номер); ключ и "
                "запись вместе даёт словарь.items(): for number, room in rooms.items()")
    m = re.match(r"'(tuple|list|dict|str|int|float)' object has no attribute '(\w+)'", emsg) if etype == "AttributeError" else None
    if m and m.group(2) != "isdigit":
        have, attr = m.groups()
        here = {"tuple": "кортеж", "list": "список", "dict": "словарь", "str": "текст", "int": "число", "float": "число"}[have]
        if hasattr(str, attr) and have != "str":
            return f"здесь {here}, а .{attr}() есть только у текста" + {
                "tuple": ". Нужную часть кортежа берут по номеру: [0] - первая", "list": ". Нужный элемент списка берут по номеру: [0] - "
                "первый", "dict": ". Нужное поле словаря берут по ключу: [\"...\"]"}.get(have, "")
        owner = "у списка" if hasattr(list, attr) else "у словаря" if hasattr(dict, attr) else "у множества" if hasattr(set, attr) else ""
        if owner:
            return f"здесь {here}, а .{attr}(...) есть только {owner}" + (
                ". Кортеж не меняют: собирай список" if have == "tuple" and attr in ("append", "remove", "sort", "insert") else "")
    if etype == "AttributeError" and re.match(r"'(int|float)' object has no attribute 'isdigit'", emsg):
        return "isdigit() есть только у текста, а здесь уже число. Тип значения проверяют так: type(имя) != int"
    if etype == "TypeError" and "type() takes 1 or 3 arguments" in emsg:
        return "type(...) берёт одно значение: проверь каждое отдельно, type(имя) != int, и соедини проверки через or"
    parts = re.search(r"values to unpack \(expected (\d+)(?:, got (\d+))?\)", emsg) if etype == "ValueError" else None
    if parts and unit is not None and line and ".split(" in (source_line(unit.file, line) or ""):
        got = f"вышло {parts.group(2)}" if parts.group(2) else "вышло больше"
        return (f"имён слева от = {parts.group(1)}, а частей после split {got}. Проверь, по какому знаку режешь строку. Если "
                "строка может быть и неправильной, сначала parts = ...split(...) и проверка len(parts)")
    if etype == "TypeError" and "is not JSON serializable" in emsg:
        return ("json.dump умеет только dict, list, str, int, float, bool и None: set сохраняй как list(...), а после "
                "загрузки снова делай set(...)")
    if etype == "JSONDecodeError" and unit is not None and line and "json.load" in (source_line(unit.file, line) or ""):
        return "файл данных пустой или испорчен - в нём не JSON: загрузку оберни в try и лови json.JSONDecodeError"
    if etype == "IndexError" and unit is not None and line and "[0]" in (source_line(unit.file, line) or "") and \
            uses_requests([unit]):
        return ("сайт ответил пустым списком [] (так API НБУ отвечает на код, которого не знает), а [0] берут без "
                "проверки: сначала if len(data) == 0: return None")
    if etype == "ValueError" and re.search(r"\b(max|min)\(\) (arg is an empty sequence|iterable argument is empty)",
                                           emsg):
        word = re.search(r"\b(max|min)\(\)", emsg).group(1)
        return (f"{word}() от пустого словаря или списка: сравнивать не из чего. Пустой случай проверяют до {word}(): "
                "if len(...) == 0: - и делают то, что сказано для него в спецификации")
    if etype in ("TypeError", "AttributeError") and "'NoneType'" in emsg:
        return ("в переменной None: функция, чей ответ в неё положили, ничего не вернула - нет return (или return "
                "внутри if, который не сработал)")
    if etype == "RuntimeError" and "changed size during iteration" in emsg:
        return ("словарь (или множество) меняют прямо во время цикла по нему - так нельзя. Собери новый: result = {} "
                "до цикла, result[...] = ... в цикле, return result после цикла")
    if etype == "KeyError" and re.fullmatch(r"\d+", emsg.strip()) and uses_json(unit=unit):
        return ("ключа-числа нет: после json.load ключи словаря - строки (\"1001\", а не 1001). Сразу после загрузки: "
                "data = {int(k): v for k, v in data.items()}")
    if etype == "NameError" and "'requests'" in emsg:
        return "в этой ячейке нет import requests - каждая ячейка работает сама по себе"
    if etype in NET_ERRORS and etype != "JSONDecodeError" and inside_try(unit, line):
        return ("эта строка внутри try, но except ловит другую ошибку: ошибки запроса ловит except "
                "requests.exceptions.RequestException (и нет связи, и ошибку сайта)")
    status = net_last_status()
    if etype in ("KeyError", "TypeError", "IndexError") and status is not None and status >= 400:
        return (f"сайт ответил кодом {status} (ошибка) - в его ответе нет этих данных. Проверь адрес и параметры; "
                "ошибку сайта ловит answer.raise_for_status() внутри try")
    if etype == "KeyError" and status is not None and NET["module"].LAST["keys"]:
        keys, deep = NET["module"].LAST["keys"], NET["module"].LAST["deep"]
        key = emsg.strip("'\"")
        head = f"в ответе сайта нет ключа {emsg}"
        near = difflib.get_close_matches(key.lower().replace("_", " "), [k.lower() for k in keys + list(deep)], n=1, cutoff=0.8)
        twin = next((k for k in keys + list(deep) if near and k.lower() == near[0] and k != key), None)
        if key in deep:
            box = deep[key]
            many = box in NET["module"].LAST["lists"]
            return (f"{head} снаружи: он лежит глубже, внутри {box}" + (" (это список: [0] - первый)" if many else "") +
                    f". Путь к нему: [\"{box}\"]" + ("[0]" if many else "") + f", а потом уже ключ {emsg} - как в ответе на листе")
        if twin:
            return f"{head} - похоже, нужен \"{twin}\": ключ пишут буква в букву, как в ответе сайта на листе"
        return (f"{head}. " + ("" if key else "Пустые кавычки - это тоже ключ, а такого нет. ") + f"Есть: {', '.join(keys)}. "
                "Ключ пишут буква в букву; нужное значение может лежать и глубже - тогда ключей два подряд (смотри ответ на "
                "листе)")
    if etype == "KeyError" and status is not None:
        return (f"в ответе сайта нет ключа {emsg}: ключ пишут буква в букву, как в ответе сайта на листе (весь "
                "ответ покажет print(answer.json()))")
    return ERROR_HINTS.get(etype, default)


def none_by_design(unit, line_no):
    """print в строке line_no печатает ответ своей функции, а та нарочно может вернуть None (return None или поле
    из ответа сайта, где null). Вернёт (переменная или None, имя функции) или None."""
    stmt = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and
                 call_name(n.value) == "print" and n.lineno == line_no), None)
    if stmt is None:
        return None

    def designed(fn):
        return returns_none_somewhere(fn) or none_through(unit.funcs, fn) or any(isinstance(r, ast.Return) and r.value is not None and
                                                 may_be_none(r.value, fn) for r in own_statements(fn))
    for node in ast.walk(stmt):
        if isinstance(node, ast.Call) and call_name(node) in unit.funcs and designed(unit.funcs[call_name(node)]):
            return None, call_name(node)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            for a in ast.walk(unit.tree):
                if isinstance(a, ast.Assign) and a.lineno < line_no and isinstance(a.value, ast.Call) and \
                        call_name(a.value) in unit.funcs and \
                        any(isinstance(t, ast.Name) and t.id == node.id for t in a.targets) and \
                        designed(unit.funcs[call_name(a.value)]):
                    return node.id, call_name(a.value)
    return None


# ============================================================== запуск кода у себя (без файлов в твоей папке)
class NeedInput(Exception):
    pass


class StepLimit(Exception):
    pass


class Sandbox:
    """Временная папка с копиями своих модулей; код выполняется в чистом пространстве имён."""

    def __init__(self, folder):
        self.folder = folder
        self.tmp = tempfile.mkdtemp(prefix="check_")
        self.local_mods = []
        for name in os.listdir(folder):
            if name.endswith(".py") and name not in SELF_NAMES:
                try:
                    shutil.copy(os.path.join(folder, name), os.path.join(self.tmp, name))
                    self.local_mods.append(name[:-3])
                except OSError:
                    pass

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class LineOut(io.StringIO):
    """Вывод программы и для каждой строки вывода - строка кода, которая её напечатала (print в файле target)."""
    def __init__(self, target):
        super().__init__()
        self.target, self.chunks = target, []
        self.clock = lambda: 0                  # сколько вызовов своих функций уже закончилось (ставит run_code)

    def write(self, text):
        if text and self.target:
            line, top, frame = 0, 0, sys._getframe(1)
            while frame is not None:
                if frame.f_code.co_filename == self.target:
                    line = line or frame.f_lineno
                    if frame.f_code.co_name == "<module>":
                        top = frame.f_lineno
                        break
                frame = frame.f_back
            self.chunks.append((text, line, top, self.clock()))
        return super().write(text)

    def lines(self, which=1):
        """Для каждой строки вывода: строка кода с print (which=1), строка верхнего уровня, откуда её вызвали (2),
        или сколько вызовов своих функций закончилось до неё (3)."""
        out, cur = [], None
        for chunk in self.chunks:
            text, line = chunk[0], chunk[which]
            parts = text.split("\n")
            for k, part in enumerate(parts):
                if cur is None and (part or k < len(parts) - 1):
                    cur = line
                if k < len(parts) - 1:
                    out.append(cur)
                    cur = None
        if cur is not None:
            out.append(cur)
        return out


def short_repr(value, width=40):
    """Значение для подсказки: короткое, как его напечатал бы Python (длинный словарь - только номера)."""
    try:
        text = repr(value)
    except Exception:
        return "..."
    if len(text) <= width:
        return text
    if isinstance(value, dict):
        keys = list(value)[:3]
        return "{" + ", ".join(f"{k!r}: ..." for k in keys) + (", ..." if len(value) > 3 else "") + "}"
    if isinstance(value, (list, tuple)):
        inner = ", ".join(short_repr(x, 12) for x in list(value)[:3])
        o, c = ("[", "]") if isinstance(value, list) else ("(", ")")
        return o + inner + (", ..." if len(value) > 3 else "") + c
    return text[:width - 3] + "..."


def run_code(code_obj, ns, sandbox, inputs=None, limit=400000, files=None, echo=True, trace_file=None, calls=None):
    """Выполняет code_obj (или функцию без аргументов) в ns. Вернёт словарь: out - вывод (с вводом, как в примере
    работы), error - (тип, текст, строка, функция) или None, waiting - кончился ввод, steps - сколько строк.
    calls - список: в него запишется каждый вызов своей функции (имя, аргументы, ответ, строка верхнего уровня)."""
    asker = inputs if callable(inputs) else None
    queue = [] if asker else list(inputs or [])
    out = LineOut(trace_file)
    state = {"steps": 0, "top": 0, "ret": 0, "at": 0}
    out.clock = lambda: state["ret"]
    watch = set(files or [])
    live = {}                               # кадр функции -> его запись в calls (до return)

    def fake_input(prompt=""):
        out.write(str(prompt))
        if asker is not None:
            value = asker(str(prompt))
            if value is None:
                raise NeedInput()
        elif not queue:
            raise NeedInput()
        else:
            value = queue.pop(0)
        if echo:
            out.write(value + "\n")
        return value

    def mine(filename):
        return not watch or filename in watch or filename.startswith(sandbox.tmp)

    def tracer(frame, event, arg):
        if event == "call":
            if not mine(frame.f_code.co_filename):
                return None
            code = frame.f_code
            if calls is not None and not code.co_name.startswith("<") and len(calls) < 3000:
                names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
                try:
                    vals = [short_repr(frame.f_locals.get(a)) for a in names]
                    brief = [a if len(v) > 24 and isinstance(frame.f_locals.get(a), (dict, list, set, tuple)) else v
                             for a, v in zip(names, vals)]
                except Exception:
                    vals = brief = ["..."]
                entry = {"name": code.co_name, "args": ", ".join(vals), "vals": vals, "ret": None, "done": False,
                         "top": state["top"], "depth": len(live), "call": f"{code.co_name}({', '.join(brief)})",
                         "raised": False, "line": 0}
                calls.append(entry)
                live[id(frame)] = entry
            return tracer
        if event == "line":
            state["steps"] += 1
            if frame.f_code.co_name == "<module>":
                state["top"] = frame.f_lineno
            if state["steps"] > limit:
                state["at"] = frame.f_lineno
                raise StepLimit()
            if calls is not None and id(frame) in live:
                live[id(frame)]["raised"] = False       # ошибку поймал свой except - функция идёт дальше
        elif event == "exception" and id(frame) in live:
            live[id(frame)]["raised"] = True            # «return» после ошибки - не ответ функции
        elif event == "return" and calls is not None:
            entry = live.pop(id(frame), None)
            if entry is not None:
                entry["ret"], entry["done"], entry["order"] = short_repr(arg), True, state["ret"]
                entry["line"] = frame.f_lineno
                state["ret"] += 1
        return tracer

    old_input, old_cwd, old_trace = builtins.input, os.getcwd(), sys.gettrace()
    old_path = list(sys.path)
    for m in sandbox.local_mods:
        sys.modules.pop(m, None)
    result = {"out": "", "error": None, "waiting": False, "steps": 0, "value": None, "limit": False}
    try:
        builtins.input = fake_input
        os.chdir(sandbox.tmp)
        sys.path.insert(0, sandbox.tmp)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            sys.settrace(tracer)
            try:
                if callable(code_obj):
                    result["value"] = code_obj()
                else:
                    exec(code_obj, ns)
            finally:
                sys.settrace(old_trace)
    except NeedInput:
        result["waiting"] = True
    except StepLimit:
        result["limit"] = True
    except SystemExit:
        pass
    except KeyboardInterrupt:
        raise
    except BaseException as exc:
        frames = [f for f in traceback.extract_tb(exc.__traceback__) if mine(f.filename)]
        line = frames[-1].lineno if frames else 0
        func = frames[-1].name if frames else ""
        fname = os.path.basename(frames[-1].filename) if frames else ""
        result["error"] = (type(exc).__name__, str(exc), line, func, fname)
        result["exc"] = exc
        result["chain"] = [(f.name, f.lineno) for f in frames]
    finally:
        sys.settrace(old_trace)
        builtins.input = old_input
        os.chdir(old_cwd)
        sys.path[:] = old_path
        for m in sandbox.local_mods:
            sys.modules.pop(m, None)
    result["out"] = out.getvalue()[:200000]
    result["out_lines"] = out.lines() if trace_file else []
    result["out_tops"] = out.lines(2) if trace_file else []
    result["out_rets"] = out.lines(3) if trace_file else []
    result["at"] = state["at"]
    result["steps"] = state["steps"]
    result["calls"] = calls if calls is not None else []
    return result


SAFE_CALLS = {"list", "dict", "set", "tuple", "range", "int", "float", "str", "len", "sorted", "frozenset", "bool"}


def safe_value(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            if not (isinstance(n.func, ast.Name) and n.func.id in SAFE_CALLS):
                return False
        if isinstance(n, (ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr)):
            return False
    return True


def defs_only(unit):
    """Код без вызовов на верхнем уровне: import, def, class и простые присваивания (данные тестов)."""
    keep = []
    for st in unit.tree.body:
        if isinstance(st, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            keep.append(st)
        elif isinstance(st, (ast.Assign, ast.AnnAssign)) and st.value is not None and safe_value(st.value):
            keep.append(st)
    return ast.Module(body=keep, type_ignores=[])


ERROR_HINTS = {
    "NameError": "имя не задано: опечатка или переменная из другой функции/ячейки",
    "TypeError": "действие с данными не того типа (часто None или текст из input вместо числа)",
    "ZeroDivisionError": "деление на ноль: нужен особый случай (пустой список, 0) до деления",
    "IndexError": "номер элемента за концом списка (часто - список пустой)",
    "KeyError": "в словаре нет такого ключа: проверь номер (if number in data) и имя поля",
    "ValueError": "не тот текст для int()/float() или не столько значений слева от =",
    "AttributeError": "нет такого метода/атрибута (часто - в переменной None)",
    "UnboundLocalError": "переменную используют раньше, чем ей что-то присвоили",
    "RecursionError": "функция вызывает сама себя без конца",
    "AssertionError": "assert не выполнился",
    "FileNotFoundError": "файла нет: при первом запуске его ещё нет - нужен try",
    "ConnectionError": "нет связи с сайтом (как на КР без интернета): запрос - внутри try, ошибку ловит except "
                       "requests.exceptions.RequestException",
    "ReadTimeout": "сайт не ответил за timeout секунд: запрос - внутри try",
    "HTTPError": "сайт ответил ошибкой (код 4xx или 5xx), это сообщил raise_for_status(): проверь адрес и параметры, "
                 "а сам запрос - внутри try",
    "MissingSchema": "адрес сайта должен начинаться с https://",
    "JSONDecodeError": "ответ сайта - не JSON (часто это страница ошибки 404): проверь адрес",
}


def error_title(err):
    etype, emsg, line, func, fname = err
    hint = ERROR_HINTS.get(etype, "")
    return f"{etype}: {emsg}" + (f" - {hint}" if hint else "")


# ============================================================== тесты: запуск и подсчёт
class Recorder:
    def __init__(self):
        self.checks = []

    def equal(self, original):
        def check_equal(actual, expected, name="", *rest):
            ok = values_equal(actual, expected)
            self.checks.append({"ok": ok, "actual": actual, "expected": expected, "name": name,
                                "line": sys._getframe(1).f_lineno, "kind": "equal"})
        return check_equal

    def close(self, original):
        def check_close(actual, expected, name="", *rest):
            try:
                ok = actual is not None and abs(actual - expected) < 0.000001
            except Exception:
                ok = False
            self.checks.append({"ok": ok, "actual": actual, "expected": expected, "name": name,
                                "line": sys._getframe(1).f_lineno, "kind": "close"})
        return check_close


def values_equal(a, b):
    try:
        return bool(a == b)
    except Exception:
        return False


def fresh_namespace(unit, sandbox, mutant=None):
    """Пространство имён с функциями ячейки (и, если надо, одной испорченной функцией)."""
    ns = {"__name__": "__check__", "__file__": unit.path}
    code = compile(defs_only(unit), unit.path, "exec")
    res = run_code(code, ns, sandbox, files={unit.path}, limit=200000)
    if res["error"] or res["waiting"] or res["limit"]:
        return None, res
    if mutant is not None:
        mod = ast.Module(body=[mutant], type_ignores=[])
        ast.fix_missing_locations(mod)
        try:
            exec(compile(mod, unit.path, "exec"), ns)
        except Exception as exc:
            return None, {"error": (type(exc).__name__, str(exc), 0, "", "")}
    return ns, res


PROFILE = [None]                # профиль лабы (примеры из задания), если файл - лаба 11-15 или РНО2
CRASH_AT = {}                   # тест -> строка в нём, где упало (для подсказки «тест ждёт None»)
CELL_CRASH = {}                 # ячейка -> (ошибка, строка): ячейка падает сама по себе (для «ФИНИШ» самостоятельной)
EXPLAINED = set()                # (файл, строка) падений, причину которых уже показали в другом месте


def none_case(unit, test_line):
    """Строка теста check_equal(f(args), None, ...): f падает, а тест ждёт None -> (f, [условия]) или None."""
    for node in ast.walk(unit.tree):
        if not (isinstance(node, ast.Call) and call_name(node) in ASSERT_HELPERS and len(node.args) >= 2):
            continue
        call, expected = assertion_call(unit, node), node.args[1]
        if getattr(node, "lineno", 0) != test_line and getattr(call, "lineno", 0) != test_line:
            continue                    # упало в erg = f(...) строкой выше annahme_gleich(erg, None, ...) - тоже наш
        if not (isinstance(expected, ast.Constant) and expected.value is None and isinstance(call, ast.Call) and
                isinstance(call.func, ast.Name) and call.func.id in unit.funcs):
            continue
        fn = unit.funcs[call.func.id]
        conds = []
        for p, a in zip(params_of(fn), call.args):
            try:
                v = ast.literal_eval(a)
            except Exception:
                continue
            if isinstance(v, (list, str, dict, tuple, set)) and len(v) == 0:
                conds.append(f"len({p}) == 0")
            elif v is None:
                conds.append(f"{p} is None")
            elif isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0:
                conds.append(f"{p} == 0")
            elif isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0:
                conds.append(f"{p} < 0")
        return fn, conds, segment(unit, call)
    return None


def run_tests(unit, sandbox, tests, mutant=None):
    """Запускает тесты. Вернёт [(тест, проверки, ошибка или None, завис ли, ждал ли ввода)] или None."""
    ns, res = fresh_namespace(unit, sandbox, mutant)
    if ns is None:
        return None
    rec = Recorder()
    if "check_equal" in ns:
        ns["check_equal"] = rec.equal(ns["check_equal"])
    if "check_close" in ns:
        ns["check_close"] = rec.close(ns["check_close"])
    if "annahme_gleich" in ns:                  # лектор 19.12: annahme_gleich(ist, soll, msg); с допуском - если в
        tolerant = "abs(" in segment(unit, unit.funcs["annahme_gleich"]) if "annahme_gleich" in unit.funcs else False
        ns["annahme_gleich"] = (rec.close if tolerant else rec.equal)(ns["annahme_gleich"])   # ней abs(ist-soll)
    outcome = []
    for t in tests:
        if t.name not in ns:
            continue
        start = len(rec.checks)
        r = run_code(ns[t.name], ns, sandbox, files={unit.path}, limit=150000)
        error = r["error"]
        if mutant is None and error:
            CRASH_AT[t.name] = next((line for name, line in r.get("chain", []) if name == t.name), 0)
        if error and error[0] == "AssertionError":
            rec.checks.append({"ok": False, "actual": None, "expected": None, "name": "assert", "line": error[2],
                               "kind": "assert"})
            error = None
        outcome.append((t, rec.checks[start:], error, r["limit"], r["waiting"]))
    return outcome


def short_repr(value, limit=60):
    text = repr(value)
    return text if len(text) <= limit else text[:limit - 3] + "..."


def tested_functions(unit, tests):
    names = set()
    for t in tests:
        for c in ast.walk(t):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in unit.funcs and \
                    not is_helper(c.func.id):
                names.add(c.func.id)
    return [unit.funcs[n] for n in sorted(names, key=lambda n: unit.funcs[n].lineno)]


def check_helpers(unit, sandbox):
    """Своя check_equal / check_close: отличает ли верное от неверного, не падает ли на None."""
    ns, res = fresh_namespace(unit, sandbox)
    if ns is None:
        return
    for name, good, bad in (("check_equal", (5, 5, "x"), (5, 6, "x")), ("check_close", (0.1 + 0.2, 0.3, "x"),
                                                                        (None, 1.0, "x")),
                            ("annahme_gleich", (5, 5, "x"), (5, 6, "x"))):
        if name not in ns or not callable(ns[name]):
            continue
        fn = unit.funcs.get(name)
        r1 = run_code(lambda: ns[name](*good), ns, sandbox, files={unit.path}, limit=20000)
        r2 = run_code(lambda: ns[name](*bad), ns, sandbox, files={unit.path}, limit=20000)
        line = fn.lineno if fn else 0
        if r2["error"] and name == "check_close":
            add(3, "✗", unit.file, line, "check_close падает, если функция вернула None",
                ["Сначала проверь, что результат не None, потом сравнивай:",
                 "    if actual is not None and abs(actual - expected) < 0.000001:"],
                f"Python пишет: {r2['error'][0]}: {r2['error'][1]}. Тест с None (неправильные данные) уронит все тесты.",
                kind="helpernone", key=f"helpernone:{unit.cell}")
            continue
        if r1["error"] or r2["error"]:
            continue
        o1, o2 = r1["out"].lower(), r2["out"].lower()
        fail_words = ("ошиб", "fail", "fehler", "falsch", "не прош", "неверн", "error", "не совпад")
        if o1 == o2 or not any(w in o2 for w in fail_words) or any(w in o1 for w in fail_words):
            sample = (["Образец с лекции 19.12:", "    def annahme_gleich(ist, soll, msg):", "        if ist == soll:",
                       "            print(\"Test ok: \", msg)", "        else:",
                       "            print(\"Fail: \", msg, \"erwartet: \", soll, \" bekommen \", ist)"]
                      if name == "annahme_gleich" else
                      ["Образец с лекции 13:", "    def check_equal(actual, expected, name):",
                       "        if actual == expected:", "            print(\"Тест пройден:\", name)", "        else:",
                       "            print(f\"ОШИБКА в {name}: ожидалось {expected}, получено {actual}\")"])
            add(3, "✗", unit.file, line, f"твоя {name} не отличает верный результат от неверного",
                [f"{name}({good[0]!r}, {good[1]!r}) пишет «{r1['out'].strip()[:40]}», а {name}({bad[0]!r}, {bad[1]!r}) "
                 f"- «{r2['out'].strip()[:40]}». " + sample[0]] + sample[1:],
                "С такой проверкой тесты «проходят» всегда.", kind="helper", key=f"helper:{name}:{unit.cell}")


def check_tests_runtime(unit, sandbox):
    tests = test_functions(unit)
    if not tests:
        return
    check_helpers(unit, sandbox)
    outcome = run_tests(unit, sandbox, tests)
    if outcome is None:
        return
    total = sum(len(c) for _, c, _, _, _ in outcome)
    passed = sum(1 for _, c, _, _, _ in outcome for x in c if x["ok"])
    failed = [(t, x) for t, c, _, _, _ in outcome for x in c if not x["ok"]]
    crashed = [(t, e) for t, _, e, _, _ in outcome if e]
    hung = [t for t, _, _, lim, _ in outcome if lim]
    waited = [t for t, _, _, _, w in outcome if w]
    label = f"{quoted(unit.cell)}: " if unit.cell else ""
    if unit.cell and total and passed == total and not crashed:
        CELL_FACTS.setdefault(unit.cell, []).append(f"тесты {passed} из {total}")
    if total or crashed:
        NOTES.append(f"Тесты {label}проверок {total}, прошли {passed}" +
                     (f", не прошли {len(failed)}" if failed else "") +
                     (f", упало тестов {len(crashed)}" if crashed else "") + ".")
    task = task_for(unit, PROFILE[0]) if PROFILE[0] is not None and unit.cell else None
    if task and task.get("bugs") and failed:
        NOTES.append(f"В задаче {quoted(task['title'])} тесты и должны находить ошибки в данном коде - твои нашли "
                     f"{len(failed)}: " + "; ".join(f"{short_repr(x['name'], 30) if x['name'] else t.name} (получено "
                                                    f"{short_repr(x['actual'], 20)})" for t, x in failed[:4]) +
                     (" ..." if len(failed) > 4 else "") + ". Проверь, что ожидаемое в каждом - из спецификации.")
        failed = []
    for t, x in failed[:6]:
        a, e = x["actual"], x["expected"]
        fix = []
        if x["kind"] == "assert":
            title = f"assert в {t.name} не выполнился"
            fix.append("Либо ошибка в функции (исправь её), либо в тесте неверное ожидание - пересчитай вручную по "
                       "спецификации.")
        else:
            shown = (f"«{x['name'].strip()[:40]}»" if isinstance(x["name"], str) else short_repr(x["name"], 40)) \
                if x["name"] else t.name
            title = f"тест {shown} не прошёл: получено {short_repr(a)}, " \
                    f"ожидалось {short_repr(e)}"
            if isinstance(a, float) and isinstance(e, (int, float)) and not isinstance(e, bool) and \
                    abs(a - e) < 0.0001:
                line = source_line(unit.file, x["line"])
                if "annahme_gleich" in line:
                    fix.append("Числа почти равны: дробные числа в компьютере неточные (0.1 + 0.2 = "
                               "0.30000000000000004). Сравнивай с допуском, как в комментарии лектора на слайде 97 - "
                               "в annahme_gleich вместо if ist == soll:")
                    fix.append("    if abs(ist - soll) < 0.000001:")
                else:
                    fix.append("Числа почти равны: дробные числа в компьютере неточные (0.1 + 0.2 = "
                               "0.30000000000000004). Для дробных пиши check_close вместо check_equal.")
                if "check_equal" in line:
                    add(3, "✗", unit.file, x["line"], title, fix, kind="testfloat", key=f"testfail:{x['line']}",
                        span=text_span(unit.file, x["line"], "check_equal"), before=line.strip(),
                        after=line.strip().replace("check_equal", "check_close", 1))
                    continue
            elif a is None and e is not None:
                fix.append("Функция вернула None: в ней нет return для этого случая, или она печатает вместо return.")
            elif e is None:
                fix.append("Тест ждёт None (неправильные данные), а функция вернула значение: в ней нет особого случая "
                           "if ...: return None.")
            else:
                fix.append("Это либо ошибка в функции (тогда исправь функцию), либо в тесте неверное ожидаемое значение "
                           "(пересчитай вручную по спецификации).")
        word = "annahme" if "annahme" in source_line(unit.file, x["line"]) else "check"
        add(3, "!", unit.file, x["line"], title, fix, "Тест для того и нужен, чтобы находить такие места.",
            kind="testfail", key=f"testfail:{x['line']}", span=text_span(unit.file, x["line"], word))
    for t, e in crashed[:4]:
        etype, emsg, line, func, _ = e
        fix = [cap(hint_for(etype, emsg, "Посмотри строку, где упало, и переменные в ней.", unit, line)) + ".",
               f"Python пишет: {etype}: {emsg}"]
        case = none_case(unit, CRASH_AT.get(t.name, 0))
        made = guard_advice(unit, sandbox, case[0], [x for x in test_answers(unit, case[0]) if x[2] is None or not any(
            f["kind"] == "testfail" and f["line"] == x[3] for f in FOUND)]) if case else None
        if made and not any(x[3] == CRASH_AT[t.name] and wrong_inputs(param_types(case[0], test_answers(unit, case[0])), x[1])
                            for x in test_answers(unit, case[0])):
            made = None                         # упало на входе, который неправилен не типом и не знаком: parse_time("135")
        if made:                                # тест ждёт None, а функция падает: проверенная правка
            fix = [f"Тест (строка {CRASH_AT[t.name]}) ждёт от {case[2]} ответ None, а функция падает раньше."] + made["fix"] + \
                [f"Python пишет: {etype}: {emsg}"]
        elif case and case[1]:
            fn, conds, shown = case
            spec = parse_spec(ast.get_docstring(fn) or "")
            said = spec and spec.get("result") and "None" in spec["result"]
            pad = " " * (fn.body[0].col_offset if fn.body else fn.col_offset + 4)
            fix = [f"Тест (строка {CRASH_AT[t.name]}) ждёт от {shown} ответ None, а функция падает раньше." +
                   (" В спецификации так и сказано - а в коде этого случая нет." if said else ""),
                   f"Первыми строками функции {fn.name} (сразу после спецификации) напиши особый случай:",
                   f"    {pad}if {' or '.join(conds)}:", f"    {pad}    return None",
                   f"Python пишет: {etype}: {emsg}"]
        add(2, "✗", unit.file, line or t.lineno, f"тест {t.name} упал: {etype}" + (f" в функции {func}" if func and
                                                                                 func != t.name else ""),
            fix, "Пока тест падает, остальные проверки в нём не выполняются.",
            kind="testcrash", key=f"testcrash:{t.name}", before=made and made["before"], after=made and made["after"])
    for t in hung:
        add(2, "✗", unit.file, t.lineno, f"тест {t.name} не закончился - похоже, бесконечный цикл в функции",
            ["Проверь while в тестируемой функции: переменная из условия должна меняться в теле цикла."],
            kind="testhang", key=f"testhang:{t.name}")
    for t in waited:
        add(6, "✗", unit.file, t.lineno, f"тест {t.name} остановился: функция спросила input()",
            ["Функцию с input() тест проверить не может. Пусть она получает значение параметром, а input() - в main."],
            kind="testwait", key=f"testwait:{t.name}")
    good = [o for o in outcome if not o[2] and not o[3] and not o[4]]
    if good:
        check_mutants(unit, sandbox, [o[0] for o in good], good)
        check_negative_tests(unit, sandbox, [o[0] for o in good])


# ============================================================== мутанты: ловят ли тесты ошибки
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Div,
            ast.Mod: ast.FloorDiv}


def mutation_points(fn):
    """[(номер узла в ast.walk, вид, подробность)] - по важности: границы, return, and/or, арифметика, числа."""
    points = {"cmp": [], "ret": [], "bool": [], "bin": [], "num": [], "aug": [], "not": []}
    for k, node in enumerate(ast.walk(fn)):
        if isinstance(node, ast.Compare):
            for j, op in enumerate(node.ops):
                if type(op) in SWAP:
                    points["cmp"].append((k, "cmp", j))
        elif isinstance(node, ast.Return) and node.value is not None and not \
                (isinstance(node.value, ast.Constant) and node.value.value is None):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool):
                points["ret"].append((k, "flip", None))
            else:
                points["ret"].append((k, "none", None))
        elif isinstance(node, ast.BoolOp):
            points["bool"].append((k, "bool", None))
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
            points["bin"].append((k, "bin", None))
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool) \
                and abs(node.value) <= 100000:
            points["num"].append((k, "num", 1))
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, (ast.Add, ast.Sub)):
            points["aug"].append((k, "aug", None))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            points["not"].append((k, "not", None))
    order = points["cmp"] + points["ret"] + points["bool"] + points["bin"] + points["num"] + points["aug"] + points["not"]
    return order


def make_mutant(fn, point):
    """Копия функции с одной «ошибкой». Вернёт (копия, узел-место, было, стало) или None."""
    k, kind, extra = point
    copy_fn = copy.deepcopy(fn)
    node = list(ast.walk(copy_fn))[k]
    before = unparse(node)
    if kind == "cmp":
        node.ops[extra] = SWAP[type(node.ops[extra])]()
    elif kind == "none":
        node.value = ast.Constant(value=None)
    elif kind == "flip":
        node.value = ast.Constant(value=not node.value.value)
    elif kind == "bool":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind == "bin":
        node.op = BIN_SWAP[type(node.op)]()
    elif kind == "num":
        node.value = node.value + extra
    elif kind == "aug":
        node.op = ast.Sub() if isinstance(node.op, ast.Add) else ast.Add()
    elif kind == "not":
        parent = None
        for p in ast.walk(copy_fn):
            for field, value in ast.iter_fields(p):
                if value is node:
                    parent = (p, field, None)
                elif isinstance(value, list) and node in value:
                    parent = (p, field, value.index(node))
        if parent is None:
            return None
        p, field, idx = parent
        if idx is None:
            setattr(p, field, node.operand)
        else:
            getattr(p, field)[idx] = node.operand
        after = unparse(node.operand)
        return copy_fn, node, before, after
    after = unparse(node)
    ast.fix_missing_locations(copy_fn)
    return copy_fn, node, before, after


def signature_of(outcome):
    """Что прошло у тестов: по каждой проверке - прошла ли, плюс упал ли тест."""
    sig = []
    for t, checks, error, limit, waiting in outcome:
        sig.append((t.name, tuple(x["ok"] for x in checks), bool(error), limit, waiting))
    return sig


def killed(base, now):
    """Тесты заметили подмену, если хоть одна проверка дала другой результат или тест упал/завис по-другому."""
    return now is None or now != base


def literal_args(unit, tests, fname):
    """Аргументы из тестов: [(аргументы, строка теста)] - только то, что можно прочитать как данные."""
    out = []
    for t in tests:
        for c in ast.walk(t):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == fname and not c.keywords:
                try:
                    args = tuple(ast.literal_eval(a) for a in c.args)
                except Exception:
                    continue
                if args not in [a for a, _ in out]:
                    out.append((args, c.lineno))
    return out


def variations(args, consts):
    """Похожие входы: соседние числа, константы из функции, сумма двух (граница треугольника), пустые."""
    out = []
    for i, a in enumerate(args):
        flip = None
        if isinstance(a, bool):
            flip = not a
        elif isinstance(a, str) and a:
            flip = ""
        elif isinstance(a, (list, tuple)) and a:
            flip = type(a)()
        if flip is not None:
            new = list(args)
            new[i] = flip
            out.append(tuple(new))
    nums = [i for i, a in enumerate(args) if isinstance(a, (int, float)) and not isinstance(a, bool)]
    for i in nums:
        a = args[i]
        steps = [1, -1, 0.5, -0.5, 0.1, -0.1]
        cands = [a + s for s in steps] + [0, -a] + [c for c in consts] + [c + d for c in consts for d in (1, -1, 0.1, -0.1)]
        for v in cands:
            if isinstance(a, int) and isinstance(v, float) and not float(v).is_integer():
                vv = v
            else:
                vv = int(v) if isinstance(a, int) and float(v).is_integer() else v
            new = list(args)
            new[i] = vv
            out.append(tuple(new))
    if len(nums) >= 3:
        a, b = args[nums[0]], args[nums[1]]
        for i in nums:
            others = [args[j] for j in nums if j != i]
            for v in (sum(others[:2]), abs(others[0] - others[1]), others[0]):
                new = list(args)
                new[i] = v
                out.append(tuple(new))
        same = list(args)
        for i in nums:
            same[i] = args[nums[0]]
        out.append(tuple(same))
    for i, a in enumerate(args):
        if isinstance(a, str):
            for v in ("", " ", a + " ", " " + a, a.upper(), a[:1], a * 2):
                new = list(args)
                new[i] = v
                out.append(tuple(new))
        elif isinstance(a, list):
            for v in ([], a[:1], a + a[:1], list(reversed(a))):
                new = list(args)
                new[i] = v
                out.append(tuple(new))
    seen, uniq = set(), []
    for v in out:
        key = repr(v)
        if key not in seen and v != args:
            seen.add(key)
            uniq.append(v)
    return uniq[:120]


def int_positions(fn):
    """Номера параметров с аннотацией int: туда не подставляем дробные числа (kuerzen(6, 0.1) - не по сигнатуре)."""
    return {i for i, a in enumerate(fn.args.args) if isinstance(a.annotation, ast.Name) and a.annotation.id == "int"}


def fits_signature(fn, cand, ints=None):
    ints = int_positions(fn) if ints is None else ints
    return not any(i < len(cand) and isinstance(cand[i], float) for i in ints)


def call_safely(fn, args, sandbox, unit):
    r = run_code(lambda: fn(*copy.deepcopy(args)), {}, sandbox, files={unit.path}, limit=20000)
    if r["error"] or r["limit"] or r["waiting"]:
        return ("ошибка", r["error"][0] if r["error"] else "зависла")
    return ("ok", r["value"])


def check_mutants(unit, sandbox, tests, outcome):
    funcs = tested_functions(unit, tests)
    failed_lines = {x["line"] for _, c, _, _, _ in outcome for x in c if not x["ok"]}
    broken = set()
    for node in ast.walk(unit.tree):
        if isinstance(node, ast.Call) and getattr(node, "lineno", 0) in failed_lines:
            broken |= {c.func.id for c in ast.walk(node) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                       and c.func.id in unit.funcs}
    for t, _, err, lim, _ in outcome:
        if err or lim:
            broken |= {c.func.id for c in ast.walk(t) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                       and c.func.id in unit.funcs}
    funcs = [f for f in funcs if f.name not in broken]
    if not funcs:
        return
    base = signature_of(outcome)
    started = time.time()
    total = caught = 0
    survivors = []
    cut = False
    for fn in funcs:
        consts = sorted({n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and
                         isinstance(n.value, (int, float)) and not isinstance(n.value, bool)})
        for point in mutation_points(fn)[:40]:
            if time.time() - started > MUTANT_SECONDS:
                cut = True
                break
            made = make_mutant(fn, point)
            if made is None:
                continue
            mutant, node, before, after = made
            total += 1
            now = run_tests(unit, sandbox, tests, mutant)
            if killed(base, None if now is None else signature_of(now)):
                caught += 1
            else:
                survivors.append((fn, mutant, node, before, after, consts))
    found = []                  # подмена без входа, на котором она отвечает иначе, - почти всегда равносильна
    for fn, mutant, node, before, after, consts in survivors:      # (x < 0 и x <= 0 в betrag: -0.0 == 0.0):
        suggestion = distinguish(unit, sandbox, tests, fn, mutant, consts)        # такой тест не написать - молчим
        if suggestion is None:
            total -= 1
        else:
            found.append((fn, mutant, node, before, after, consts, suggestion))
    survivors = found
    if not total:
        return
    label = f"{quoted(unit.cell)}: " if unit.cell else ""
    if not survivors:
        NOTES.append(f"Сила тестов {label}я {total} {plural(total, 'раз', 'раза', 'раз')} чуть-чуть испортил функции - тесты "
                     f"поймали все {total}. Отлично.")
        return
    NOTES.append(f"Сила тестов {label}я {total} {plural(total, 'раз', 'раза', 'раз')} чуть-чуть испортил функции, "
                 f"тесты поймали {caught} из {total}. "
                 f"Не заметили {len(survivors)} - смотри пункты «тесты не заметят ошибку».")
    if cut:
        NOTES.append(f"(Проверку силы тестов я остановил через {MUTANT_SECONDS} секунд - функций много.)")
    shown = set()
    offered = {}
    for fn, mutant, node, before, after, consts, suggestion in survivors:
        line = node.lineno
        if (fn.name, line) in shown or len(shown) >= 5:
            continue
        fix = []
        if suggestion:
            args, value = suggestion
            shown_args = ", ".join(repr(a) for a in args)
            check = f"{fn.name}({shown_args}) -> {short_repr(value, 80)}"
            if check in offered:
                offered[check]["title"] += f" (и в строке {line})"
                shown.add((fn.name, line))
                continue
            boundary = any(op in before for op in ("<", ">", "==", "!=")) or before.strip("-").isdigit()
            label = f"граница {shown_args}" if boundary else f"случай {shown_args}"
            fix += [f"Добавь в тест такую проверку ({short_repr(value)} - это ответ твоей функции сейчас; сверь его "
                    "со спецификацией):",
                    "    " + test_check_line(unit, f"{fn.name}({shown_args})", short_repr(value, 80), label,
                                             shown_args)]
        else:
            fix.append(f"Добавь тест, где «{before}» и «{after}» дают разный ответ - обычно это вход ровно на границе "
                       "(равенство).")
        shown.add((fn.name, line))
        kind_word = "границе" if any(op in before for op in ("<", ">", "==", "!=")) else "этом месте"
        add(6, "!", unit.file, line, f"тесты не заметят ошибку: если в строке {line} написать «{after}» вместо "
            f"«{before}», все тесты всё равно проходят", fix,
            f"Значит, нет теста на {kind_word}. На PL4 сильные тесты ловят такие подмены.", kind="mutant",
            key=f"mutant:{fn.name}:{line}", span=text_span(unit.file, line, before) or node_span(unit.file, node, line))
        if suggestion:
            offered[check] = FOUND[-1]


def distinguish(unit, sandbox, tests, fn, mutant, consts):
    """Вход, на котором функция и испорченная копия отвечают по-разному: (аргументы, ответ функции) или None."""
    ns_orig, _ = fresh_namespace(unit, sandbox)
    ns_mut, _ = fresh_namespace(unit, sandbox, mutant)
    if ns_orig is None or ns_mut is None:
        return None
    base_args = literal_args(unit, tests, fn.name)
    ints = int_positions(fn)
    for args, _ in base_args:
        for cand in [args] + [c for c in variations(args, consts) if fits_signature(fn, c, ints)]:
            a = call_safely(ns_orig[fn.name], cand, sandbox, unit)
            b = call_safely(ns_mut[fn.name], cand, sandbox, unit)
            if a[0] == "ok" and (b[0] != "ok" or not values_equal(a[1], b[1])):
                if any(values_equal(cand, x) for x, _ in base_args):
                    continue
                return cand, a[1]
    return None


def check_negative_tests(unit, sandbox, tests):
    """Функция возвращает None на неправильных данных, а ни один тест этого не проверяет."""
    for fn in tested_functions(unit, tests):
        if not returns_none_somewhere(fn) or unfinished(unit.file, fn):
            continue
        expects_none = False
        for t in tests:
            for c in ast.walk(t):
                if isinstance(c, ast.Call) and call_name(c) in ASSERT_HELPERS and len(c.args) >= 2 and \
                        isinstance(c.args[1], ast.Constant) and c.args[1].value is None and \
                        any(isinstance(x, ast.Call) and call_name(x) == fn.name
                            for x in ast.walk(assertion_call(unit, c) or c.args[0])):
                    expects_none = True
            for a in ast.walk(t):
                if isinstance(a, ast.Assert) and "None" in unparse(a.test) and fn.name in unparse(a.test):
                    expects_none = True
        if expects_none:
            continue
        ns, _ = fresh_namespace(unit, sandbox)
        example = None
        if ns is not None and fn.name in ns:
            consts = sorted({n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and
                             isinstance(n.value, (int, float)) and not isinstance(n.value, bool)})
            for args, _ in literal_args(unit, tests, fn.name):
                for cand in [c for c in variations(args, consts) if fits_signature(fn, c)]:
                    r = call_safely(ns[fn.name], cand, sandbox, unit)
                    if r[0] == "ok" and r[1] is None:
                        example = cand
                        break
                if example:
                    break
        fix = [f"{fn.name} возвращает None на неправильных данных - добавь негативный тест:"]
        shown_args = ", ".join(repr(a) for a in example) if example is not None else "..."
        fix.append("    " + test_check_line(unit, f"{fn.name}({shown_args})", "None", "неправильные данные",
                                            shown_args))
        add(6, "!", unit.file, fn.lineno, f"нет негативного теста для {fn.name}: случай с None никто не проверяет", fix,
            "Негативный тест - неправильный вход и ожидаемый None (лекция 14). На PL4 его ждут.", kind="negtest",
            key=f"negtest:{fn.name}", span=text_span(unit.file, fn.lineno, fn.name))


# ============================================================== ячейка сама по себе и пример из задания
def str_arg_example(unit, fn, param):
    """Какой текст передают в параметр param в вызовах fn в этом файле ("Физика") - для понятного сообщения."""
    index = params_of(fn).index(param)
    for c in ast.walk(unit.tree):
        if isinstance(c, ast.Call) and call_name(c) == fn.name and index < len(c.args) and \
                isinstance(c.args[index], ast.Constant) and isinstance(c.args[index].value, str):
            return c.args[index].value
    return None


def str_index_fix(unit, line_no):
    """TypeError: string indices must be integers: в строке у параметра-текста берут ["поле"] (subject["grades"]).
    Если в функции один неиспользованный параметр-набор (grades) - писать нужно в него: grades[subject] = grade
    (РНО2, задача 6). Вернёт (заголовок, шаги, было, стало, ключи находок-эхо) или None."""
    if unit is None or unit.tree is None:
        return None
    for n in ast.walk(unit.tree):
        if not (isinstance(n, ast.Subscript) and getattr(n, "lineno", 0) == line_no and isinstance(n.value, ast.Name)
                and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)):
            continue
        fn = inside(n, unit.parent, (ast.FunctionDef, ast.AsyncFunctionDef))
        if fn is None or n.value.id not in params_of(fn):
            continue
        text, key = n.value.id, n.slice.value
        example = str_arg_example(unit, fn, text)
        shown = f" (в вызове - \"{example}\")" if example else ""
        title = f"{text} - это текст{shown}, а у текста нет поля [\"{key}\"]"
        loaded = names_loaded(fn)
        unused = [p for p in params_of(fn) if p not in loaded and p not in ("self", "cls")]
        fix = [f"[\"{key}\"] берут у словаря-записи, а в {text} лежит текст. Проверь, у какого словаря здесь нужно поле."]
        before = after = None
        drop = set()
        if len(unused) == 1:
            top = n
            while isinstance(unit.parent.get(top), ast.Subscript) and unit.parent.get(top).value is top:
                top = unit.parent.get(top)
            new = f"{unused[0]}[{segment(unit, top.slice)}]" if top is not n else unused[0]
            line = source_line(unit.file, line_no)
            old = segment(unit, top)
            if old and old in line:
                fix = [f"[\"{key}\"] берут у словаря, а в {text} лежит текст. Словарь пришёл в функцию параметром "
                       f"{unused[0]} - он сейчас нигде не используется. Пиши в него:"]
                before, after = line.strip(), line.replace(old, new, 1).strip()
                drop = {f"unusedparam:{fn.name}:{unused[0]}"}
        return title, fix, before, after, drop
    return None


def endless_loop(unit, at):
    """Цикл while, в котором программа застряла (строка at), и что с ним делать: (цикл или None, шаги)."""
    loop = max((n for n in ast.walk(unit.tree) if isinstance(n, ast.While) and
                n.lineno <= at <= (n.end_lineno or n.lineno)), key=lambda n: n.lineno, default=None)
    steps = ["Проверь while: условие должно когда-то стать неверным, а в while True нужен break."]
    if loop is None or isinstance(loop.test, ast.Constant):
        return loop, steps
    used = names_loaded(loop.test)
    moved = {n.id for st in loop.body for n in ast.walk(st) if isinstance(n, ast.Name) and
             isinstance(n.ctx, ast.Store)} | {call_name(n).split(".")[0] for st in loop.body for n in ast.walk(st)
                                              if isinstance(n, ast.Call) and "." in call_name(n)}
    if used and not used & moved:               # while n > 0: total += n % 10 - n так и не меняется
        names, one = " и ".join(sorted(used)), len(used) == 1
        steps = [f"Внутри цикла не {'меняется' if one else 'меняются'} {names}, поэтому условие "
                 f"{segment(unit, loop.test)} всегда верно. Допиши в цикл, как {'меняется' if one else 'меняются'} "
                 f"{names}."]
    return loop, steps


def net_crash(unit, etype, line, task):
    """Функцию уронила ошибка сайта или нет связи, а по листу она возвращает None (есть пример без интернета). Запрос сам
    по себе верный: до ошибки сайт уже ответил нормально или интернета нет совсем. Вернёт (строка, заголовок, шаги, было,
    стало) или None: где поставить try, что перенести в него или что должен ловить except."""
    net, code = NET["module"], net_last_status() or 0
    fn = next((f for f in unit.funcs.values() if f.lineno <= line <= f.end_lineno), None)
    if net is None or fn is None or task is None or not any(x.get("offline") for x in task["runs"]):
        return None
    if etype in NET_ERRORS and etype != "JSONDecodeError":
        if not net.LAST["good"] and not net.OFFLINE:
            return None                         # упал самый первый запрос: дело в адресе или параметрах
    elif etype not in ("KeyError", "TypeError", "IndexError", "JSONDecodeError") or code < 400 or not net.LAST["good"]:
        return None
    title = f"сайт ответил кодом {code}, а программа упала" if code >= 400 else "нет связи с сайтом, и программа упала"
    right = "requests.exceptions.RequestException"

    def asks(node):
        return any(isinstance(c, ast.Call) and call_name(c) == "requests.get" for c in ast.walk(node))

    def rows(a, b, shift=0):
        return [" " * shift + x.rstrip() for x in (source_line(unit.file, n) for n in range(a, b + 1)) if x.strip()]

    block = next((n for n in ast.walk(fn) if isinstance(n, ast.Try) and any(asks(st) for st in n.body)), None)
    host = block.body if block is not None else fn.body
    k = next((k for k, st in enumerate(host) if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name) and
              asks(st.value)), None)
    if k is None:
        return None
    var, last = host[k].targets[0].id, host[-1].end_lineno
    check = next((st for st in host[k + 1:] if "raise_for_status" in unparse(st)), None)
    pad = " " * host[k].col_offset
    if block is not None:
        kinds = [unparse(h.type) if h.type is not None else "" for h in block.handlers]
        if not any(x in ("", "Exception") or right in x for x in kinds):                # except ловит другую ошибку
            if len(kinds) != 1 or not block.body[0].lineno <= line <= last:
                return None
            h = block.handlers[0]
            row = source_line(unit.file, h.lineno)
            return (h.lineno, f"except ловит {kinds[0].rsplit('.', 1)[-1]}, а упала другая ошибка: {etype}",
                    ["Ошибки запроса - и нет связи, и ошибка сайта - это RequestException:"], row.strip(),
                    f"except {right}:" + (f"  {row[row.index('#'):].rstrip()}" if "#" in row else ""))
        if check is not None or code < 400:
            return None
        out = rows(block.lineno, host[k].end_lineno) + [f"{pad}{var}.raise_for_status()"] + \
            rows(host[k].end_lineno + 1, block.end_lineno)              # try есть, но об ошибке сайта он не узнаёт
        low = next((st for st in fn.body if st.lineno > block.end_lineno and "raise_for_status" in unparse(st)), None)
        text = (f"{var}.raise_for_status() в строке {low.lineno} стоит под try - там его ошибку никто не ловит. Перенеси эту "
                "строку внутрь try, сразу под requests.get:") if low is not None else \
            (f"Код {code} сам по себе не ошибка Python: о нём сообщает {var}.raise_for_status(). Допиши эту строку внутрь "
             "try, сразу под requests.get:")
        return line, title, [text] + ["    " + x for x in out], None, None
    under = host[k + 1] if k + 1 < len(host) and isinstance(host[k + 1], ast.Try) else None
    if under is not None and any(right in unparse(h.type) for h in under.handlers if h.type is not None):
        out = rows(under.lineno, under.lineno) + rows(host[k].lineno, host[k].end_lineno, 4) + \
            rows(under.lineno + 1, under.end_lineno)
        return line, title, [f"Запрос стоит над try - там его ошибку никто не ловит. Перенеси строку {host[k].lineno} внутрь "
                             "try, первой:"] + ["    " + x for x in out], None, None
    out = [pad + "try:"] + rows(host[k].lineno, (check or host[k]).end_lineno, 4)
    out += [f"{pad}    {var}.raise_for_status()"] if check is None else []
    out += [f"{pad}except {right}:", pad + "    return None"]
    return line, title, ["По условию при такой ошибке функция возвращает None, а программа не падает. Поставь запрос внутрь "
                         "try (остальные строки функции остаются ниже, как были):"] + ["    " + x for x in out], None, None


def check_cell_alone(unit, sandbox):
    """Запуск ячейки отдельно (как Ctrl+Enter) до первого вопроса input: не падает ли сразу."""
    code = compile(unit.source, unit.path, "exec")
    ns = {"__name__": "__main__", "__file__": unit.path}
    answer = cell_answerer()
    net_reset()
    r = run_code(code, ns, sandbox, inputs=answer, files={unit.path} | {m.path for m in MODULES.values()},
                 limit=300000, calls=[])
    given = answer.given
    if class_trouble(unit):                     # причина уже найдена в классе или в вызове его метода
        return
    if r["error"]:
        etype, emsg, line, func, fname = r["error"]
        if given and (etype in ("ValueError", "IndexError", "KeyError") or etype in NET_ERRORS):
            return                              # мой ответ мог не подойти по формату (дата, «a; b; c») или сайт такого
                                                # кода не знает - не её ошибка
        CELL_CRASH[unit.cell] = (etype, line)
        file = fname if fname and fname != unit.file and fname + "" in SOURCES else unit.file
        if file == unit.file and unfinished_crash(unit, r):
            return
        shown = ", ".join(given[:6]) + (" ..." if len(given) > 6 else "")
        if (file, line) in EXPLAINED:           # middle = middle(...), а потом снова middle(...): уже сказано
            return
        if file == unit.file and explored_crash(unit, r, etype):
            EXPLAINED.add((file, line))
            return
        same = [f for f in FOUND if f["line"] == line and f["file"] == file and f["level"] <= 3]
        if same:
            if given and "Запуск ячейки это подтвердил" not in same[0]["why"]:
                same[0]["why"] = (same[0]["why"] + " " if same[0]["why"] else "") + \
                    f"Запуск ячейки это подтвердил (ввод: {shown})."
            return
        special = str_index_fix(unit, line) if etype == "TypeError" and "string indices must be integers" in emsg \
            and file == unit.file else None
        if special:
            title, fix, before, after, drop = special
            add(2, "✗", file, line, title, fix, f"Запуск ячейки упал здесь: {etype}: {emsg}.", kind="strindex",
                key=f"strindex:{unit.cell}:{line}", before=before, after=after)
            FOUND[:] = [f for f in FOUND if f.get("key") not in drop]
            return
        if file == unit.file and argument_told(unit, line):
            return
        own = class_crash(unit, r, etype, emsg, line) if unit.classes and file == unit.file else None
        mix = type_mix_fix(file, line, emsg) if etype == "TypeError" and not own else None
        if mix and "по сигнатуре" in mix[0] and any(f.get("kind") == "sigarg" and f["sign"] == "✗" for f in FOUND):
            return                      # вызов не того типа уже найден - с готовой строкой на самом вызове
        if mix:                         # лаба 12: new_numbers // 2 - делят список, а нужна длина
            title, fix, before, after, node = mix
            add(2, "✗", file, line, title, fix, f"Python упадёт здесь: {etype}: {emsg}." +
                (f" Ответы на вопросы подбирала проверка: {shown}." if given else ""), kind="cellrun",
                key=f"cellrun:{unit.cell}:{line}", node=node, before=before, after=after)
            return
        exact = crash_reason(unit, r, etype, emsg, line) if file == unit.file else None
        if exact:                       # лаба 12: half = len(ordered) / 2 - дробный номер
            row, title, fix, before, after, node = exact
            add(2, "✗", file, row, title, fix, f"Python упадёт в строке {line}: {etype}: {emsg}." +
                (f" Ответы на вопросы подбирала проверка: {shown}." if given else ""), kind="cellrun",
                key=f"cellrun:{unit.cell}:{line}", node=node, before=before, after=after)
            EXPLAINED.add((file, line))
            return
        record = record_crash_fix(unit, line, etype, emsg) if file == unit.file and not given else None
        if record:                      # словарь записей: поле у всего словаря, номера нет, номер - строка
            title, fix, before, after = record
            add(2, "✗", file, line, title, fix, f"Python упадёт здесь: {etype}: {emsg}.", kind="cellrun",
                key=f"cellrun:{unit.cell}:{line}", before=before, after=after)
            return
        crash = net_crash(unit, etype, line, task_for(unit, PROFILE[0]) if PROFILE[0] is not None and unit.cell else None) \
            if file == unit.file and not given else None
        if crash:                       # РНО2, задача 8: USD сайт знает, а на XYZ отвечает 404 - это обычный случай
            where, title, fix, before, after = crash
            add(2, "✗", file, where, title, fix, f"Python упадёт в строке {line}: {etype}.", kind="cellrun",
                key=f"cellrun:{unit.cell}:{line}", before=before, after=after)
            EXPLAINED.add((unit.file, line))
            return
        title = f"ячейка падает при вводе {shown}: {etype}" if given else \
            f"ячейка падает, если запустить её одну: {etype}" if etype == "NameError" else f"ячейка падает: {etype}"
        add(2, "✗", file, line, title,
            [cap(none_step(unit, r) if "NoneType" in emsg and none_step(unit, r) else
                 hint_for(etype, emsg, None, unit, line)) + ".",
             f"Python пишет: {etype}: {emsg}"],
            "Ответы на вопросы подбирала проверка." if given else
            "Каждая ячейка должна работать сама по себе (Ctrl+Enter).",
            kind="cellrun", key=f"cellrun:{unit.cell}:{line}")
    elif r["limit"] and explored_crash(unit, r, None):
        pass
    elif r["limit"]:
        loop, steps = endless_loop(unit, r["at"])
        add(2, "✗", unit.file, loop.lineno if loop is not None else unit.tree.body[0].lineno if unit.tree.body else 0,
            "ячейка не заканчивается - похоже, бесконечный цикл", steps, kind="cellhang",
            key=f"cellhang:{unit.cell}", node=loop.test if loop is not None else None)
    else:
        PASSED.append(f"{quoted(unit.cell)} запускается сама по себе" if unit.cell else "файл запускается")
        if unit.cell:
            CELL_FACTS.setdefault(unit.cell, []).append("запускается")


def normalize_output(text):
    lines = [l.rstrip() for l in text.replace("\r", "").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


LATIN_LOOK = str.maketrans("aceopxyABCEHKMOPTX", "асеорхуАВСЕНКМОРТХ")
KIND_WORD = {dict: "словарь", list: "список", tuple: "кортеж", set: "множество", str: "строка в кавычках",
             int: "число", float: "число", bool: "True или False", type(None): "None"}


def literal_hint(want, got):
    """Строки вывода - значения Python ({...}, [...], (...), '...'): чем отличаются по сути - словарь или кортеж,
    номера или записи, строки или числа."""
    try:
        lw, lg = ast.literal_eval(want.strip()), ast.literal_eval(got.strip())
    except Exception:
        return None
    kw, kg = KIND_WORD.get(type(lw)), KIND_WORD.get(type(lg))
    if kw and kg and kw != kg:
        return f"в примере {kw}, а у тебя {kg}" + (" - запись должна быть словарём с ключами, как у остальных."
                                                    if isinstance(lw, dict) and isinstance(lg, tuple) else ".")
    if isinstance(lw, (list, tuple)) and isinstance(lg, (list, tuple)) and lw and lg:
        tw, tg = {type(x) for x in lw}, {type(x) for x in lg}
        if tw <= {int} and tg == {dict}:
            return "в примере в списке номера, а у тебя записи-словари: в список кладут номер, а не запись."
        if tw == {str} and tg <= {int, float}:
            return (f"в примере в списке строки в кавычках ({lw[0]!r}), а у тебя числа ({lg[0]!r}).")
        if tw <= {int, float} and tg == {str}:
            return (f"в примере в списке числа ({lw[0]!r}), а у тебя строки в кавычках ({lg[0]!r}).")
    return None


def unchanged_record_hint(fn, want, got):
    """give(books, number) берёт запись book = books[number], ничего в ней не меняет, а число в ответе на 1 не то
    (СР2-5: «осталось 1» вместо «осталось 0» - нет book["given"] += 1). Подсказка или None."""
    for n in ast.walk(fn):
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AugAssign) else []
        if any(isinstance(t, ast.Subscript) for t in targets):
            return None                         # что-то в записи меняет - дело не в этом
    nw = re.findall(r"-?\d+(?:\.\d+)?", want)
    ng = re.findall(r"-?\d+(?:\.\d+)?", got)
    if not nw or len(nw) != len(ng) or abs(float(ng[-1]) - float(nw[-1])) != 1 or \
            re.sub(r"-?\d+(?:\.\d+)?", "#", want) != re.sub(r"-?\d+(?:\.\d+)?", "#", got):
        return None
    ps = params_of(fn)
    rec = next((n.targets[0].id for n in ast.walk(fn) if isinstance(n, ast.Assign) and len(n.targets) == 1 and
                isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Subscript) and
                isinstance(n.value.value, ast.Name) and n.value.value.id in ps and
                isinstance(n.value.slice, ast.Name) and n.value.slice.id in ps), None)
    if rec is None:
        return None
    sub = next((b.right.slice.value for b in ast.walk(fn) if isinstance(b, ast.BinOp) and isinstance(b.op, ast.Sub)
                and isinstance(b.right, ast.Subscript) and isinstance(b.right.value, ast.Name) and
                b.right.value.id == rec and isinstance(b.right.slice, ast.Constant) and
                isinstance(b.right.slice.value, str)), None)
    field = f'{rec}["{sub}"] += 1' if sub and float(ng[-1]) > float(nw[-1]) else f'{rec}["поле"] += 1'
    return (f"Она ничего не меняет в записи {rec}, а число в ответе на 1 не такое, как в примере. Если функция что-то "
            f"выдаёт, продаёт или записывает, измени поле прямо в записи - перед return: {field}")


def w_g_minus(w, g):
    return w.lstrip("-") == g.lstrip("-") and w.startswith("-") != g.startswith("-")


def diff_hint(want, got):
    if got.replace(" ", "") == want.replace(" ", ""):
        return "отличаются только пробелы - поставь пробелы как в примере."
    if "None" in got and "None" not in want:
        return "вместо значения напечатано None - функция ничего не вернула (нет return или print вместо return)."
    typed = literal_hint(want, got)
    if typed:
        return typed
    minus = [(w, g) for w, g in zip(re.findall(r"-?\d+(?:\.\d+)?", want), re.findall(r"-?\d+(?:\.\d+)?", got)) if w != g]
    if minus and w_g_minus(*minus[0]):
        return f"у числа другой знак: у тебя {minus[0][1]}, в примере {minus[0][0]} - проверь, из чего что вычитаешь."
    if re.sub(r"[^\w]", "", got) == re.sub(r"[^\w]", "", want):
        return "отличаются знаки препинания (двоеточие, запятая, точка) - пиши как в примере."
    nums_w, nums_g = re.findall(r"-?\d+(?:\.\d+)?", want), re.findall(r"-?\d+(?:\.\d+)?", got)
    if nums_w and nums_w != nums_g and line_shape(want) == line_shape(got) and \
            [float(x) for x in nums_w] == [float(x) for x in nums_g]:
        return "числа те же, но записаны иначе - формат как в примере (например, f\"{x:.2f}\" - два знака после точки)."
    if any(ch.isascii() and ch.isalpha() for ch in got) and not any(ch.isascii() and ch.isalpha() for ch in want) \
            and got.translate(LATIN_LOOK) == want:
        return "в твоём тексте есть латинские буквы - перепечатай слово на русской раскладке."
    if want != got and sorted(re.findall(r"\w+", want)) == sorted(re.findall(r"\w+", got)):
        return "части те же, но в другом порядке - переставь их, как в примере."
    if nums_w and nums_g and line_shape(want) == line_shape(got):
        pair = next(((w, g) for w, g in zip(nums_w, nums_g) if w != g), (nums_w[0], nums_g[0]))
        return f"текст тот же, а число другое: у тебя {pair[1]}, в примере {pair[0]} - проверь, как считается это число."
    if difflib.SequenceMatcher(None, want, got).ratio() < 0.5:
        return "в примере здесь совсем другая строка."
    return "сравни эту строку с примером буква в букву."


def add_unfinished(unit, level, fn, title, fix, why):
    """«sell не дописана: для вызова sell(shows, 11) ...» - вместо общей находки check_unfinished: здесь виден вызов."""
    key = f"unfinished:{fn.name}"
    FOUND[:] = [f for f in FOUND if not (f["file"] == unit.file and (f["key"] == key or (
        f["kind"] == "noreturn-end" and f["key"] == f"noreturn:{fn.name}")))]
    add(level, "✗", unit.file, fn.end_lineno, title, fix, why, kind="unfinished", key=key)


def prints_answer(unit, fn):
    """Про эту функцию уже сказано «печатает ответ, а не возвращает» - None от неё объяснён, вторая находка не нужна."""
    return any(f["key"] == f"noreturn:{fn.name}" and f["sign"] == "✗" and f["file"] == unit.file for f in FOUND)


def fell_off(unit, e):
    """Вызов e дошёл до конца своей функции-ответа, и ни один return не сработал: None никто не писал. Функция или
    None. Если None обещан в спецификации, а явного return None нет, - может, так и задумано: тогда тоже None."""
    fn = unit.funcs.get(e["name"])
    if fn is None or not e["done"] or e["raised"] or e["ret"] != "None" or is_empty(fn) or \
            not answers(unit.file, fn) or not explicit_none(fn) and (none_promised(unit.file, fn) or
                                                                     none_expected(unit, fn)):
        return None
    if any(isinstance(n, ast.Return) and n.lineno <= e["line"] <= (n.end_lineno or n.lineno)
           for n in own_statements(fn)):
        return None
    return fn


def last_fell_off(unit, r, before=None):
    """Последний такой вызов (до того, как закончились before вызовов): (функция, вызов) или None."""
    for e in sorted((e for e in r.get("calls", []) if e["done"] and (before is None or e["order"] < before)),
                    key=lambda e: e["order"], reverse=True):
        fn = fell_off(unit, e)
        if fn is not None:
            return fn, e["call"]
    return None


def unfinished_call(unit, r, line_no, want):
    """Строка line_no напечатала None вместо want, потому что своя функция не дописана: (функция, вызов, напечатан ли
    её ответ как есть) или None. Если функция отдаёт числа, а в примере текст - None там задуман (программа сама
    печатает «данных нет»), это не про неё."""
    stmt = stmt_at(unit, line_no)
    if stmt is None or not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
        return None
    calls = [(c, c in stmt.value.args and len(stmt.value.args) == 1) for c in ast.walk(stmt.value)
             if isinstance(c, ast.Call) and c is not stmt.value]
    for a in [a for a in stmt.value.args if isinstance(a, ast.Name)]:       # answer = sell(...); print(answer)
        made = [s for s in ast.walk(unit.tree) if isinstance(s, ast.Assign) and s.lineno < line_no and
                isinstance(s.value, ast.Call) and any(isinstance(t, ast.Name) and t.id == a.id for t in s.targets)]
        if made:
            calls.append((max(made, key=lambda s: s.lineno).value, len(stmt.value.args) == 1))
    plain = re.fullmatch(r"-?\d+(?:\.\d+)?|True|False|[\[({].*[\])}]", want.strip())
    for call, alone in calls:
        fn = unit.funcs.get(call_name(call))
        if fn is None or not (plain or gives_text(unit.file, fn)):
            continue
        done = [e for e in r.get("calls", []) if e["name"] == fn.name and fell_off(unit, e) is not None]
        near = [e for e in done if call.lineno <= e["top"] <= (call.end_lineno or call.lineno)] or done
        if near:
            text = segment(unit, call)
            return fn, text if len(text) <= 40 else near[-1]["call"], alone
    return None


def should_return(unit, fn):
    """«median отдаёт ...» - что по спецификации должно быть в return (для недописанной функции)."""
    result = parse_spec(ast.get_docstring(fn) or "").get("result") or ""
    ret = declared_types(unit.file, fn)[1]
    if result:
        return f" По спецификации это: {clip(result, 140)}"
    return f" По сигнатуре это {SIG_WORD[ret]}, а что именно - сказано в задании." if ret else \
        f" Что {fn.name} должна вернуть, сказано в задании."


def unfinished_steps(unit, fn, want, alone):
    """Что дописать: какой ответ нужен в этом случае. Запись по номеру ещё не взята - сначала она."""
    pad = " " * fn.body[0].col_offset
    if not alone or re.fullmatch(r"-?\d+(?:\.\d+)?|True|False|[\[({].*[\])}]", want.strip()):
        return ["Допиши return и для этого случая - под if, последней строкой функции." + should_return(unit, fn)]
    steps = []
    kinds = declared_types(unit.file, fn)[0]
    ps = [a.arg for a in fn.args.args]
    data = next((p for p, k in zip(ps, kinds) if k == "dict"), None)
    key = next((p for p, k in zip(ps, kinds) if k in ("int", "str") and p != data), None)
    nodes = own_statements(fn)
    taken = any((isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == data and
                 isinstance(n.slice, ast.Name) and n.slice.id == key) or
                (isinstance(n, ast.Call) and call_name(n) == f"{data}.get") for n in nodes)
    if data and key and not taken:
        rec = data[:-1] if data.endswith("s") and len(data) > 2 else "record"
        steps = [f"Этого случая в {fn.name} ещё нет. Сначала достань запись по номеру:", f"    {pad}{rec} = {data}[{key}]"]
    if re.search(r"\d", want):
        changed = any(isinstance(n, (ast.Assign, ast.AugAssign)) and any(
            isinstance(t, ast.Subscript) for t in (n.targets if isinstance(n, ast.Assign) else [n.target])) for n in nodes)
        tail = f"В примере ответ - «{want}»: число в нём посчитай, а не пиши готовым."
        if changed:
            steps.append(f"Осталось отдать ответ - последней строкой, под остальными: return с текстом. {tail}")
        else:
            steps.append(("Потом допиши" if steps else f"Этого случая в {fn.name} ещё нет. Допиши") + " последние строки: "
                         f"что {fn.name} делает, когда все проверки выше прошли, и return с ответом. {tail}")
        return steps
    quote = "'" if '"' in want else '"'
    steps.append(("Потом напиши" if steps else f"Этого случая в {fn.name} ещё нет. Напиши") + f" if с условием, когда "
                 f"отвечать «{want}» (оно в задании), а под ним:")
    steps.append(f"    {pad}    return {quote}{want}{quote}")
    return steps


def unfinished_crash(unit, r):
    """Программа упала на None: своя функция дошла до конца без return (discount(100.0) с одним if). Находка сделана -
    True. EXPLAINED помнит строку падения: второй раз о ней не говорим."""
    etype, emsg, line = r["error"][:3]
    hit = last_fell_off(unit, r) if "NoneType" in emsg else None
    if hit is None:
        return False
    fn, call = hit
    EXPLAINED.add((unit.file, line))
    if not prints_answer(unit, fn):
        add_unfinished(unit, 2, fn, f"{fn.name} не дописана: для вызова {call} в ней нет return",
                       ["Допиши return и для этого случая - под if, последней строкой функции." + should_return(unit, fn)],
                       f"Функция дошла до конца и отдала None, поэтому строка {line} упала: {etype}.")
    return True


def unfinished_branch(unit, r, i, want, got):
    """Вывод не тот, потому что функция-ответ отдала None, и программа пошла не в ту ветку: median([5, 1, 3]) ещё без
    последнего return - «Чисел нет» вместо «Медиана: 3.0» (лаба 12). Находка сделана - True."""
    rets = r.get("out_rets") or []
    hit = last_fell_off(unit, r, rets[i] if i < len(rets) else None)
    if hit is None:
        return False
    fn, call = hit
    if not prints_answer(unit, fn):
        shown = f"напечатала «{got[i]}», а в примере здесь «{want[i]}»" if i < len(got) else \
            f"дальше ничего не печатает, а в примере здесь «{want[i]}»"
        add_unfinished(unit, 2, fn, f"{fn.name} не дописана: для вызова {call} в ней нет ответа",
                       ["Допиши return и для этого случая - под if, последней строкой функции." + should_return(unit, fn)],
                       f"Функция дошла до конца без return и отдала None, поэтому программа {shown}.")
    return True


def literal_items(unit, node):
    """Элементы готового списка: [..] прямо в for или в переменной. Иначе None."""
    if isinstance(node, ast.Name):
        made = [a.value for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < node.lineno and
                isinstance(a.targets[0], ast.Name) and a.targets[0].id == node.id]
        node = made[0] if len(made) == 1 else None
    return node.elts if isinstance(node, (ast.List, ast.Tuple)) else None


def extra_input(unit, want, where):
    """В примере ввода нет, а программа спрашивает: (шаги, было, стало). Цикл по значениям уже есть - вместо input
    берут его переменную; цикла нет, а строки примера начинаются с разных значений («anna: 50», «qzxwvk: ...») - нужен
    цикл по ним."""
    first = (f"В примере программа ничего не спрашивает: всё, что ей нужно, задано в условии. А твоя ждёт ввод (input в "
             f"строке {where}). ")
    stmt = stmt_at(unit, where)
    asks = next((c for c in ast.walk(stmt) if is_input_call(c)), None) if stmt is not None else None
    target = stmt.targets[0] if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name) else None
    own = next((c for c in ast.walk(stmt) if isinstance(c, ast.Call) and call_name(c) in unit.funcs and asks in c.args),
               None) if asks is not None else None
    loop = loop_block(unit, stmt)[0] if stmt is not None else None
    if asks is not None and isinstance(loop, ast.For) and isinstance(loop.target, ast.Name) and \
            literal_items(unit, loop.iter) and asks.lineno == asks.end_lineno:
        v = loop.target.id
        text = f"Цикл в строке {loop.lineno} уже сам кладёт в {v} каждое значение"
        if own is None and target is not None and target.id == v:
            return [text + f", а строка {where} его затирает. Удали строку {where}."], None, None
        line = source_line(unit.file, where)
        new = answer_name(call_name(own), set(unit.top) | {v}) if own is not None and target is not None and \
            target.id == v else None
        fixed = line[:char_col(line, asks.col_offset)] + v + line[char_col(line, asks.end_col_offset):]
        if new:
            fixed = fixed[:char_col(line, target.col_offset)] + new + fixed[char_col(line, target.end_col_offset):]
            text += f" - спрашивать нечего. Передай {v} вместо input(...), а ответ положи в {new} (дальше проверяй и " \
                    f"печатай {new}):"
        else:
            text += f" - спрашивать нечего. Поставь {v} вместо input(...):"
        return [text], line.strip(), fixed.strip()
    steps = [first + "Убери input и возьми значения из условия - пример из задания печатает:"] + ["    " + w for w in want[:4]]
    labels = [m.group(1) for m in (re.match(r"^([\w-]+): \S", x) for x in want) if m]
    if len(labels) < 2 or len(labels) != len(want) or len(set(labels)) != len(labels):
        return steps, None, None
    names = params_of(unit.funcs[call_name(own)]) if own is not None else []
    k = own.args.index(asks) if own is not None else 0
    call = own
    if own is None and target is not None:      # code = input(...) отдельной строкой, а city(code) - ниже
        call = next((c for c in program_nodes(unit) if isinstance(c, ast.Call) and call_name(c) in unit.funcs and any(
            isinstance(a, ast.Name) and a.id == target.id for a in c.args) and c.lineno > stmt.lineno), None)
        k = next((j for j, a in enumerate(call.args) if isinstance(a, ast.Name) and a.id == target.id), 0) if call is not None else 0
    if call is not None and k < len(params_of(unit.funcs[call_name(call)])) and call.lineno == call.end_lineno:
        return steps + ["Значений несколько - пройди по ним циклом, а всё, что для одного, сдвинь внутрь. Должно получиться так:"] + [
            "    " + x for x in value_loop(unit, call, k, labels)], None, None
    var = names[k] if k < len(names) else target.id if target is not None and own is None else "value"
    values = ", ".join(f'"{x}"' for x in labels)
    return steps + ["Значений несколько - пройди по ним циклом, а всё, что для одного, сдвинь внутрь:",
                    f"    for {var} in [{values}]:"], None, None


def below_loop(unit, want, got, printed):
    """for name in [...]: age = guess_age(name), а if с print стоит под циклом без отступа: печатается только последнее
    значение (РНО2: сдвинул одну строку из пяти). Доказательство - сам пример: в каждой его строке своё значение цикла
    («anna: 50», «qzxwvk: ...»); итоги после цикла («Сумма», «Среднее») сюда не попадают. Находка сделана - True."""
    if not got or len(want) <= len(got):
        return False
    for k, loop in enumerate(unit.tree.body):
        items = literal_items(unit, loop.iter) if isinstance(loop, ast.For) and isinstance(loop.target, ast.Name) else None
        if not items or len(items) * len(got) != len(want) or any(
                isinstance(c, ast.Call) and call_name(c) == "print" for c in ast.walk(loop)):
            continue
        size = len(got)
        if not all(isinstance(x, ast.Constant) and re.search(rf"(?<!\w){re.escape(str(x.value))}(?!\w)",
                                                             " ".join(want[j * size:(j + 1) * size]))
                   for j, x in enumerate(items)):
            continue
        inside_names = {loop.target.id} | {n.id for st in loop.body for n in ast.walk(st)
                                           if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        moved = []
        for st in unit.tree.body[k + 1:]:
            if not isinstance(st, (ast.If, ast.Expr, ast.Assign, ast.AugAssign)) or not names_loaded(st) & inside_names:
                break
            moved.append(st)
        if not moved or not all(moved[0].lineno <= n <= moved[-1].end_lineno for n in printed if n):
            continue
        a, b = moved[0].lineno, moved[-1].end_lineno
        what = "if с print стоит" if isinstance(moved[0], ast.If) else "print стоит"
        rows = f"строки {a}-{b}" if b > a else f"строку {a}"
        code = [source_line(unit.file, n).rstrip() for n in range(loop.lineno, loop.end_lineno + 1)] + \
            ["    " + source_line(unit.file, n).rstrip() for n in range(a, b + 1)]
        add(2, "✗", unit.file, a, f"{what} под циклом, а не внутри: печатается только последнее значение",
            [f"Без отступа {plural(b - a + 1, 'эта строка выполняется', 'эти строки выполняются', 'эти строки выполняются')} "
             f"один раз, когда цикл уже закончился. Выдели {rows} и нажми Tab. Должно получиться так:"] +
            ["    " + x for x in code], f"В примере {len(want)} {plural(len(want), 'строка', 'строки', 'строк')} вывода, а у "
            f"тебя {len(got)}.", kind="belowloop", key=f"belowloop:{a}", node=moved[0])
        return True
    return False


def lost_answer(unit, r, i, want, got):
    """guess_age(name) отдельной строкой: ответ никуда не сохранён, а в примере он нужен («anna: 50»). Совет «результат
    никуда не попадает» становится ошибкой с готовой строкой. Сделано - True."""
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    for f in FOUND:
        st = stmt_at(unit, f["line"]) if f["kind"] == "lost" and f["sign"] == "!" and f["file"] == unit.file else None
        if not isinstance(st, ast.Expr) or not isinstance(st.value, ast.Call):
            continue
        name = call_name(st.value)
        past = [e for e in r.get("calls", []) if e["name"] == name and e["done"] and not e["raised"] and
                (upto is None or e["order"] < upto)]
        ret = max(past, key=lambda e: e["order"])["ret"].strip("'\"") if past else ""
        word = rf"(?<!\w){re.escape(ret)}(?!\w)"
        if not ret or ret == "None" or not re.search(word, want) or re.search(word, got):
            continue
        new, call = answer_name(name, set(unit.top)), segment(unit, st.value)
        f.update(sign="✗", level=2, title=f"ответ {name}(...) никуда не сохранён, а он нужен в выводе",
                 why=f"По листу здесь «{want}», а у тебя «{got}».", before=call, after=f"{new} = {call}",
                 fix=[f"{name} вернула {ret}, но эта строка ответ выбрасывает. Положи его в переменную, а дальше проверяй и "
                      f"печатай {new}:"])
        return True
    return False


def print_edit(unit, line_no, head="", tail=""):
    """print с одним аргументом: в начало текста дописать head, в конец - tail ({имя}): (было, стало) или (None, None)."""
    stmt = stmt_at(unit, line_no)
    call = stmt.value if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) else None
    if call is None or call_name(call) != "print" or len(call.args) != 1 or call.keywords or call.lineno != call.end_lineno:
        return None, None
    arg = call.args[0]
    src = segment(unit, arg)
    text = re.fullmatch(r"[fF]?([\"'])(.*)\1", src) if isinstance(arg, (ast.Constant, ast.JoinedStr)) else None
    if text:
        q, body = text.groups()
        if tail and body and not body[-1].isspace() and tail[:1] == "{":
            tail = " " + tail
        new = f"f{q}{head}{body}{tail}{q}"
    elif not isinstance(arg, (ast.Constant, ast.JoinedStr)) and head and not tail and '"' not in src:
        new = f'f"{head}{{{src}}}"'
    else:
        return None, None
    line = source_line(unit.file, line_no)
    return line.strip(), (line[:char_col(line, arg.col_offset)] + new + line[char_col(line, arg.end_col_offset):]).strip()


def missing_head(unit, r, i, want, got, line_no):
    """Ответ в строке верный, не хватает только начала: «Berlin» вместо «10115: Berlin». Подсказка или None."""
    tail = got.strip()
    if not tail or not want.endswith(tail) or want == tail:
        return None
    head = want[:-len(tail)]
    if not (head[-1].isspace() or head[-1] in ":=»>)"):     # «95.0» и «5.0» - это другое число, а не «нет начала»
        return None
    label = head.strip().rstrip(":-= ").strip()
    if not label:
        return None
    text = f"Сама строка «{tail}» верная, не хватает только её начала: «{head.strip()}»."
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    past = [e for e in r.get("calls", []) if e["done"] and (upto is None or e["order"] < upto)]
    e = max(past, key=lambda e: e["order"], default=None)
    for c in ast.walk(unit.tree) if e is not None else ():
        if isinstance(c, ast.Call) and call_name(c) == e["name"]:
            for a, v in zip(c.args, e.get("vals", [])):
                if isinstance(a, ast.Name) and v.strip("'\"") == label:
                    before, after = print_edit(unit, line_no, head=head.replace(label, f"{{{a.id}}}", 1))
                    return (text + f" «{label}» лежит в {a.id} - допиши {{{a.id}}} в print в строке {line_no}.",
                            before, after)
    once = (r.get("out_lines") or []).count(line_no) == 1 and not re.search(r"[\d{}\"'\\]", head)
    before, after = print_edit(unit, line_no, head=head) if once else (None, None)
    return text + f" Допиши его в print в строке {line_no}.", before, after


def other_none_test(unit, r, i, line_no, designed):
    """print стоит в ветке «ответ есть» от if name is None, а None лежит в другой переменной (age): (if, имя в проверке)
    или None. Доказательство - запуск: последний вызов функции перед этой строкой вернул None."""
    var, fname = designed
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    past = [e for e in r.get("calls", []) if e["name"] == fname and e["done"] and (upto is None or e["order"] < upto)]
    if not past or max(past, key=lambda e: e["order"])["ret"] != "None":
        return None
    child = stmt_at(unit, line_no)
    cond = unit.parent.get(child) if child is not None else None
    while isinstance(cond, (ast.If, ast.For, ast.While)):
        if isinstance(cond, ast.If):
            test, empty = cond.test, None               # empty - ветка для None: body или orelse
            if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
                test, empty = test.operand, cond.body
            elif isinstance(test, ast.Compare) and len(test.ops) == 1 and unparse(test.comparators[0]) == "None":
                empty = cond.body if isinstance(test.ops[0], (ast.Is, ast.Eq)) else cond.orelse
                test = test.left
            elif isinstance(test, ast.Name):
                empty = cond.orelse
            good = empty is not None and child not in empty
            return (cond, test) if good and isinstance(test, ast.Name) and test.id != var and \
                test.lineno == cond.lineno else None
        child, cond = cond, unit.parent.get(cond)
    return None


def changeable(r, call, name):
    """Функция могла изменить то, что ей передали под именем name: это список, словарь или множество. Число и строку
    изменить нельзя (РНО2: «to передавали в convert - похоже, функция изменила его» - так говорить нельзя)."""
    k = next((k for k, x in enumerate(call.args) if isinstance(x, ast.Name) and x.id == name), None)
    seen = [e["vals"][k] for e in r.get("calls", []) if e["name"] == call_name(call) and k is not None and
            k < len(e.get("vals", []))]
    return not seen or any(v[:1] in "[{" or v.startswith("set(") for v in seen)


def answer_shown(unit, r, i, names, line_no):
    """В строке печатается ответ своей функции, сохранённый в переменной (total = convert(20, to)): какой вызов его дал и
    что вернул. Предложение или None."""
    made = [a for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < line_no and
            isinstance(a.value, ast.Call) and call_name(a.value) in unit.funcs and isinstance(a.targets[0], ast.Name) and
            a.targets[0].id in names]
    if not made:
        return None
    a = max(made, key=lambda a: a.lineno)
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    past = [e for e in r.get("calls", []) if e["name"] == call_name(a.value) and e["done"] and not e["raised"] and
            (upto is None or e["order"] < upto)]
    if not past:
        return None
    e, fn = max(past, key=lambda e: e["order"]), unit.funcs[call_name(a.value)]
    idle = [x for x in params_of(fn) if x not in names_loaded(fn)]
    return (f"{a.targets[0].id} в ней - ответ {e['call']}: сейчас это {e['ret']} (строка {a.lineno}). Проверь, верно ли "
            f"{fn.name} его получает" + (f": параметр {idle[0]} в ней нигде не используется." if idle else "."))


def answer_name(fname, taken):
    """Имя для ответа функции: guess_age -> age, если такого ещё нет, иначе result, answer."""
    tail = fname.split("_")[-1] if "_" in fname else ""
    return next((x for x in (tail if len(tail) > 2 else "result", "result", "answer", "value") if x not in taken), "result")


def lost_value(unit, r, i, want, got, line_no):
    """for name in [...]: name = guess_age(name) - в name был "anna", а стал возраст; в примере нужны оба («anna: 50», а
    напечатано «50: »). Находка сделана - True. Доказательство - сам пример: старое значение в нём есть, в выводе нет."""
    stmt = stmt_at(unit, line_no)
    if stmt is None:
        return False
    fn = inside(stmt, unit.parent, (ast.FunctionDef,))
    nodes = own_statements(fn) if fn is not None else scope_nodes(unit, unit.tree)
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    for a in sorted((n for n in nodes if isinstance(n, ast.Assign) and n.lineno < line_no and len(n.targets) == 1 and
                     isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call) and
                     call_name(n.value) in unit.funcs), key=lambda n: n.lineno, reverse=True):
        name, fname = a.targets[0].id, call_name(a.value)
        k = next((k for k, x in enumerate(a.value.args) if isinstance(x, ast.Name) and x.id == name), None)
        past = [e for e in r.get("calls", []) if e["name"] == fname and e["done"] and (upto is None or e["order"] < upto)]
        if k is None or not past or k >= len(past[-1].get("vals", [])):
            continue
        e = max(past, key=lambda e: e["order"])
        try:
            old = ast.literal_eval(e["vals"][k])
        except Exception:
            continue
        if not isinstance(old, (str, int, float)) or isinstance(old, bool) or not str(old).strip():
            continue
        word = rf"(?<!\w){re.escape(str(old))}(?!\w)"
        if not re.search(word, want) or re.search(word, got):
            continue
        new = answer_name(fname, assigned_names(fn) | set(params_of(fn)) if fn is not None else set(unit.top))
        line = source_line(unit.file, a.lineno)
        x = a.targets[0]
        fixed = line[:char_col(line, x.col_offset)] + new + line[char_col(line, x.end_col_offset):]
        rows = sorted({n.lineno for n in nodes if isinstance(n, ast.Name) and n.id == name and n.lineno > a.lineno})
        rest = f"Дальше ({plural(len(rows), 'строка', 'строки', 'строки')} {', '.join(map(str, rows))}) проверяй и печатай " \
               f"{new}, а {name} остаётся {old!r}. " if rows else ""
        add(2, "✗", unit.file, a.lineno, f"значение потеряно: в {name} было {old!r}, а стал ответ {fname}",
            [f"В примере нужны оба. {rest}Держи их в разных переменных:"], f"По листу здесь «{want}», а у тебя «{got}».",
            kind="lostvalue", key=f"lostvalue:{a.lineno}", node=x, before=line.strip(), after=fixed.strip())
        return True
    return False


def cut_line(unit, r, i, want, got, line_no):
    """Строка вывода обрывается («anna: » вместо «anna: 50»), а недостающее - ответ своей функции, который лежит в
    переменной: подсказка, что допечатать, или None."""
    head = got.rstrip()
    if not want.startswith(head) or not want[len(head):].strip():
        return None
    if head and head[-1].isalnum() and not want[len(head)].isspace():      # «50» и «5» - это другое число
        return None
    rest = want[len(head):].strip()
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    past = [e for e in r.get("calls", []) if e["done"] and not e["raised"] and (upto is None or e["order"] < upto)]
    e = max(past, key=lambda e: e["order"], default=None)
    if e is None or e["ret"].strip("'\"") != rest:
        return None
    made = [a for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < line_no and
            isinstance(a.value, ast.Call) and call_name(a.value) == e["name"] and isinstance(a.targets[0], ast.Name)]
    if not made:
        return None
    a = max(made, key=lambda a: a.lineno)
    before, after = print_edit(unit, line_no, tail=f"{{{a.targets[0].id}}}")
    return (f"Строка обрывается: не хватает «{rest}». Это ответ {e['name']}, он лежит в {a.targets[0].id} (строка "
            f"{a.lineno}) - допиши {{{a.targets[0].id}}} в print в строке {line_no}.", before, after)


def wrong_branch(unit, r, stmt, i):
    """print с готовым текстом стоит в ветке if, а в примере на этом месте совсем другая строка: дело в условии, а не в
    тексте. Подсказка или None."""
    cond = unit.parent.get(stmt)
    while cond is not None and not isinstance(cond, (ast.If, ast.FunctionDef, ast.Module)):
        cond = unit.parent.get(cond)
    if not isinstance(cond, ast.If):
        return None
    own = {call_name(c) for c in ast.walk(cond.test) if isinstance(c, ast.Call) and call_name(c) in unit.funcs}
    for x in names_loaded(cond.test):           # result = median(numbers); if result is None:
        for a in ast.walk(unit.tree):
            if isinstance(a, ast.Assign) and a.lineno < cond.lineno and isinstance(a.value, ast.Call) and \
                    call_name(a.value) in unit.funcs and any(isinstance(t, ast.Name) and t.id == x for t in a.targets):
                own.add(call_name(a.value))
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    past = [e for e in r.get("calls", []) if e["name"] in own and e["done"] and not e["raised"] and
            (upto is None or e["order"] < upto)]
    text = f"Программа пришла в эту ветку из-за if в строке {cond.lineno} ({segment(unit, cond.test)})."
    if past:
        e = max(past, key=lambda e: e["order"])
        return f"{text} Сейчас {e['call']} вернула {e['ret']} - проверь, верно ли это для примера."
    return f"{text} Проверь это условие: в примере здесь должна сработать другая ветка."


def sheet_twin(name, unit, task):
    """Функция ячейки, которую назвали почти как в листе (parce_book вместо parse_book), или None."""
    extra = [f for f in unit.funcs if f not in task["funcs"] and not is_helper(f)]
    near = difflib.get_close_matches(name.lower().replace("_", ""), [f.lower().replace("_", "") for f in extra], n=1,
                                     cutoff=0.8)
    return next((unit.funcs[f] for f in extra if near and f.lower().replace("_", "") == near[0]), None)


def check_sheet_names(unit, task):
    """Имя функции не как в листе: проверяют вызовом по имени из листа, а такой функции нет (лаба 11, parce_book)."""
    for want in task.get("named", []):
        if want in unit.funcs:
            continue
        fn = sheet_twin(want, unit, task)
        if fn is None:
            continue
        line = source_line(unit.file, fn.lineno)
        rows = sorted({n.lineno for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and n.id == fn.name})
        doc = ast.get_docstring(fn) or ""
        also = []
        if re.search(rf"(?<!\w){re.escape(fn.name)}(?!\w)", doc):
            also.append("в строке «Сигнатура»")
        if rows:
            also.append(f"{plural(len(rows), 'в строке', 'в строках', 'в строках')} {', '.join(map(str, rows))}")
        add(3, "✗", unit.file, fn.lineno, f"функция называется {fn.name}, а в листе - {want}",
            ["Имена функций - такие, как в листе. Поменяй имя в def" +
             (" и " + " и ".join(also) if also else "") + ":"],
            f"Работу проверяют вызовом {want}(...), а такой функции в файле нет.", kind="sheetname",
            key=f"sheetname:{want}", span=text_span(unit.file, fn.lineno, fn.name), before=line.strip(),
            after=re.sub(rf"(def\s+){re.escape(fn.name)}(?=\s*\()", lambda m: m.group(1) + want, line, count=1).strip())


def same_answer(got, want):
    """Ответ такой же, как в листе. 14 и 14.0 - одно и то же; True и 1 - нет; дробные - с точностью до миллионных."""
    if isinstance(got, bool) != isinstance(want, bool) or (got is None) != (want is None):
        return False
    if isinstance(want, (list, tuple)):
        return type(got) is type(want) and len(got) == len(want) and all(same_answer(x, y) for x, y in zip(got, want))
    if isinstance(want, dict):
        return isinstance(got, dict) and set(got) == set(want) and all(same_answer(got[k], want[k]) for k in want)
    if isinstance(want, (int, float)):
        return isinstance(got, (int, float)) and abs(got - want) < 0.000001
    return values_equal(got, want)


def answer_hint(want, got, what="ответ"):
    """Чем ответ функции отличается от ответа по листу: одно предложение или ""."""
    if same_answer(got, want):
        return ""
    kw, kg = KIND_WORD.get(type(want)), KIND_WORD.get(type(got))
    kw, kg = ("текст" if k == KIND_WORD[str] else k for k in (kw, kg))
    if kw and kg and kw != kg:
        cast = {int: "int(...)", float: "float(...)"}.get(type(want)) if isinstance(got, str) else None
        return f"По листу {what} - {kw}, а у тебя {kg}" + (f": переведи через {cast}." if cast else ".")
    if isinstance(want, str) and isinstance(got, str):
        if got.strip() == want:
            return f"Лишние пробелы по краям ({what} {got!r}) - их убирает strip()."
        if got.lower() == want.lower():
            return f"Отличаются только большие и маленькие буквы ({what} {got!r})."
        return ""
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        if abs(want) > 1 and abs(got - want ** 2) < 0.000001:
            return f"У тебя квадрат нужного числа: {want!r} ** 2 = {got!r}. Осталось взять корень: ** 0.5."
        return f"Отличается только знак: {what} по листу {want!r}, а у тебя {got!r}." if abs(got + want) < 0.000001 else ""
    if isinstance(want, (list, tuple)):
        if len(got) != len(want):
            lost = [x for x in want if x not in got]
            return f"В {'списке' if isinstance(want, list) else 'кортеже'} по листу {len(want)}, а у тебя {len(got)}" + \
                (f" - нет, например, {lost[0]!r}." if lost and got else ".")
        k = next(i for i, (x, y) in enumerate(zip(want, got)) if not same_answer(y, x))
        return answer_hint(want[k], got[k], f"{k + 1}-й элемент") or \
            f"Отличается {k + 1}-й элемент: по листу {want[k]!r}, а у тебя {got[k]!r}."
    return ""


def fired_return(unit, fn, r):
    """Какой return функции fn сработал на этом вызове: «Ответ отдала строка 131: return None - условие ... в строке 130
    оказалось верным». Если return в функции один - "" (и так понятно)."""
    e = next((e for e in r.get("calls", []) if e["name"] == fn.name and e["depth"] == 0 and e["done"]), None)
    rets = [n for n in own_statements(fn) if isinstance(n, ast.Return)]
    st = next((n for n in rets if e and n.lineno <= e["line"] <= (n.end_lineno or n.lineno)), None)
    if st is None or len(rets) < 2:
        return ""
    up = unit.parent.get(st)
    while up is not None and not isinstance(up, (ast.If, ast.FunctionDef)):
        up = unit.parent.get(up)
    text = f"Этот ответ отдала строка {st.lineno}: {clip_code(segment(unit, st))}"
    if isinstance(up, ast.If) and st in up.body:
        return text + ("" if text.endswith("...") else ".") + f" Значит, условие {clip_code(segment(unit, up.test))} (строка {up.lineno}) для этих данных верно, а не " \
                      "должно."
    return text + ("" if text.endswith("...") else ".")


def clip_code(text, limit=60):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def none_step(unit, r):
    """Упали на None, который функция вернула нарочно (triple_product вернула None: вектор неправильный): что делать.
    Предложение или None."""
    past = [e for e in r.get("calls", []) if e["done"] and not e["raised"] and e["name"] in unit.funcs]
    e = max(past, key=lambda e: e["order"], default=None)
    if e is None or e["ret"] != "None" or fell_off(unit, e) is not None:
        return None
    fn = unit.funcs[e["name"]]
    if not (explicit_none(fn) or none_promised(unit.file, fn)):
        return None
    return (f"{e['call']} вернула None, и это задумано: так она сообщает об особом случае. Положи её ответ в переменную и до "
            f"счёта проверь: if ... is None: - и реши, что вернуть тогда")


def run_sheet_calls(unit, sandbox, calls, mutant=None):
    """Выполняет вызовы из листа на функциях ячейки: [(вызов, функция, что по листу, запуск, верно ли)]. Вызовы, которые
    зависят от ещё не написанной функции, пропускает. None - функции ячейки не читаются."""
    ns, _ = fresh_namespace(unit, sandbox, mutant)
    if ns is None:
        return None
    out, spoiled, touched, was = [], set(), {}, {}
    for item in calls:
        if "do" in item:
            exec(item["do"], ns)
            for t in ast.parse(item["do"]).body[0].targets:
                spoiled.discard(t.id)
                touched.pop(t.id, None)
                was[t.id] = copy.deepcopy(ns[t.id])
            continue
        tree = ast.parse(item["call"], mode="eval")
        used = [call_name(c) for c in ast.walk(tree) if isinstance(c, ast.Call) and call_name(c) not in dir(builtins)]
        data = names_loaded(tree) - set(used) - set(dir(builtins))
        name = used[0] if used else next((touched[x] for x in sorted(data) if x in touched), None)
        fn = unit.funcs.get(name)
        if fn is None or is_empty(fn) or data & spoiled:
            spoiled |= data                     # add_book ещё нет - проверять, что стало со списком, рано
            continue
        try:
            argv = [copy.deepcopy(eval(unparse(a), ns)) for a in tree.body.args] if used else []
        except Exception:
            argv = []
        r = run_code(lambda: eval(compile(tree, "sheet", "eval"), ns), {}, sandbox, files={unit.path}, limit=60000,
                     trace_file=unit.path, calls=[])
        r["argv"], r["was"], r["spec"], r["rule"] = argv, was.get(item["call"]), item.get("spec", False), item.get("rule", "")
        want = ast.literal_eval(item["want"])
        good = not (r["error"] or r["limit"] or r["waiting"]) and same_answer(r["value"], want)
        out.append((item["call"], fn, item["want"], r, good, bool(used)))
        if used:
            touched.update((x, name) for x in data)
    return out


SIGN = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}


def sign_fix(unit, sandbox, fn, calls):
    """Если на всех примерах листа функция верна после замены одного знака сравнения (> на >=), вернёт (узел, знак,
    новый знак, строка, исправленная строка); иначе None."""
    hits = []
    for point in mutation_points(fn):
        if point[1] != "cmp":
            continue
        node = list(ast.walk(fn))[point[0]]
        old = SIGN.get(type(node.ops[point[2]]))
        made = make_mutant(fn, point) if old else None
        if made is None:
            continue
        res = run_sheet_calls(unit, sandbox, calls, made[0])
        if not res or not all(good for _, f, _, _, good, _ in res if f is fn):
            continue
        left = node.left if point[2] == 0 else node.comparators[point[2] - 1]
        right = node.comparators[point[2]]
        line = source_line(unit.file, right.lineno)
        if left.end_lineno != right.lineno:
            continue
        a, b = char_col(line, left.end_col_offset), char_col(line, right.col_offset)
        new = SIGN[SWAP[type(node.ops[point[2]])]]
        hits.append((left, right, old, new, line, line[:a] + line[a:b].replace(old, new, 1) + line[b:]))
    return hits[0] if len(hits) == 1 else None


def half_compare_fix(unit, sandbox, fn, calls):
    """if check_a or check_b == False - с False сравнивается только check_b (лаба 12). Само по себе такое условие бывает
    и верным, поэтому находка - только если с полным сравнением сходятся все примеры листа: (узел, что сравнивается,
    что нет, строка, исправленная строка) или None."""
    for k, node in enumerate(ast.walk(fn)):
        if not (isinstance(node, ast.BoolOp) and node.lineno == node.end_lineno):
            continue
        last, rest = node.values[-1], node.values[:-1]
        if not (isinstance(last, ast.Compare) and len(last.ops) == 1 and isinstance(last.ops[0], (ast.Eq, ast.Is)) and
                isinstance(last.comparators[0], ast.Constant) and isinstance(last.left, (ast.Name, ast.Call)) and
                all(isinstance(v, (ast.Name, ast.Call)) for v in rest)):
            continue
        fixed = copy.deepcopy(fn)
        twin = list(ast.walk(fixed))[k]
        twin.values = [ast.Compare(left=v, ops=[copy.deepcopy(last.ops[0])], comparators=[copy.deepcopy(
            last.comparators[0])]) for v in twin.values[:-1]] + [twin.values[-1]]
        ast.fix_missing_locations(fixed)
        res = run_sheet_calls(unit, sandbox, calls, fixed)
        if not res or not all(good for _, f, _, _, good, _ in res if f is fn):
            continue
        line, value = source_line(unit.file, node.lineno), segment(unit, last.comparators[0])
        sign, new, pos = "is" if isinstance(last.ops[0], ast.Is) else "==", "", 0
        for v in rest:
            end = char_col(line, v.end_col_offset)
            new += line[pos:end] + f" {sign} {value}"
            pos = end
        return node, segment(unit, last.left), ", ".join(segment(unit, v) for v in rest), value, line, new + line[pos:]
    return None


def check_sheet_calls(unit, sandbox, task):
    """Примеры вызовов из листа: выполняем их на функциях ячейки и сверяем ответы (лаба 11: count_long_words("Мама мыла
    раму", 4) - по листу 3, а с > вместо >= выходит 0). На функцию - одна находка. True - всё, что можно было проверить,
    верно."""
    calls = rule_calls(unit, task)
    res = run_sheet_calls(unit, sandbox, calls) if calls else None
    if not res:
        return True
    told = set()
    for text, fn, want, r, good, direct in res:
        inner = {call_name(c) for c in ast.walk(fn) if isinstance(c, ast.Call)}
        if good or fn.name in told:
            continue
        told.add(fn.name)
        if inner & (told - {fn.name}):
            continue                            # виновата функция внутри - о ней уже сказано
        if r["rule"]:
            drop_symptoms(unit, fn)
        if r["rule"] and not r["limit"]:        # лаба 14: сначала точная ошибка в самой функции, потом новое требование
            if any(f["sign"] == "✗" and f["file"] == unit.file and f["kind"] in ("typeword", "nonetext", "unfinished", "noreturn", "empty")
                   and fn.lineno <= f["line"] <= fn.end_lineno for f in FOUND):
                continue
            if explain_rule(unit, sandbox, task, fn, text, want, r):
                continue
        if prints_answer(unit, fn) or any(f["sign"] == "✗" and f["file"] == unit.file and f["kind"] != "example" and
                                          fn.lineno <= f["line"] <= fn.end_lineno for f in FOUND):
            continue                            # печатает вместо return, не дописана, return в цикле - сначала это
        key, span = f"sheetcall:{unit.cell}:{fn.name}", text_span(unit.file, fn.lineno, fn.name)
        rule = parse_spec(ast.get_docstring(fn) or "").get("result") or ""
        rule = f" По спецификации она возвращает: {clip(rule, 170)}" if rule else ""
        if r["limit"]:
            loop, steps = endless_loop(unit, r["at"])
            if not any(f["kind"] == "cellhang" and f["file"] == unit.file for f in FOUND):
                add(2, "✗", unit.file, loop.lineno if loop is not None else fn.lineno,
                    f"{text} - вызов из листа - не заканчивается: бесконечный цикл", steps, kind="sheetcall", key=key,
                    node=loop.test if loop is not None else None)
            continue
        if r["error"]:
            etype, emsg, line = r["error"][:3]
            if any(f["line"] == line and f["file"] == unit.file and f["sign"] == "✗" for f in FOUND) or \
                    unfinished_crash(unit, r):
                continue
            mix = type_mix_fix(unit.file, line, emsg) if etype == "TypeError" else None
            why = f"Это вызов из листа: {text}. Python пишет: {etype}: {emsg}."
            exact = None if r["spec"] or want == "None" or not direct else sheet_gives_ready(unit, sandbox, fn, r, emsg, calls)
            exact = exact or (None if r["spec"] else crash_reason(unit, r, etype, emsg, line))
            weak = bad_input(unit, r, line) if want == "None" and "NoneType" not in emsg else None
            if weak:                            # лаба 12: cross_product((1, 2), ...) падает, а спецификация обещает None
                call, name, guard = weak
                add(2, "✗", unit.file, line, f"{call}: по спецификации None, а {name} падает",
                    ["Вход здесь неправильный, и спецификация обещает для него None. Проверь параметры в самом начале "
                     f"{name}, до счёта" + (f" (для этого есть {guard})" if guard else "") + ", и верни None."],
                    f"Вызов {'по спецификации' if r['spec'] else 'из листа'}: {text}. Python пишет: {etype}: {emsg}.",
                    kind="cellrun", key=key)
            elif exact:
                row, title, fix, before, after, node = exact
                add(2, "✗", unit.file, row, title, fix, why, kind="cellrun", key=key, node=node, before=before, after=after)
            elif mix:
                title, fix, before, after, node = mix
                add(2, "✗", unit.file, line, title, fix, why, kind="cellrun", key=key, node=node, before=before, after=after)
            else:
                step = none_step(unit, r) if "NoneType" in emsg else None
                add(2, "✗", unit.file, line or fn.lineno, f"{fn.name} падает на вызове из листа: {etype}",
                    [cap(step or hint_for(etype, emsg, None, unit, line)) + "."], why, kind="cellrun", key=key)
            continue
        got = short_repr(r["value"], 60)
        hit = last_fell_off(unit, r) if direct and r["value"] is None else None
        by = "по спецификации" if r["spec"] else "по листу"
        if hit is not None:
            add_unfinished(unit, 2, hit[0], f"{hit[0].name} не дописана: для вызова {text} в ней нет ответа",
                           ["Допиши return и для этого случая - под if, последней строкой функции." +
                            should_return(unit, hit[0])],
                           f"{cap(by)} здесь {want}, а функция дошла до конца, и ни один return не сработал.")
            continue
        state = next((x for x in res if x[1] is fn and not x[5] and not x[4]), None)
        made = state_fix(unit, fn, ast.literal_eval(state[2]), state[3]["value"], state[3]["was"],
                         r["value"] if direct else None, state[0]) if state else None
        if made:                                # список должен измениться (или остаться прежним), а вышло наоборот
            add(2, "✗", unit.file, made["line"], made["title"], made["fix"],
                f"По листу после вызова {state[0]} = {clip_code(state[2])}, а у тебя {clip_code(short_repr(state[3]['value'], 60))}.",
                kind="notstored", key=key, node=made["node"], before=made["before"], after=made["after"])
            continue
        shown = [f"    {by}: {want}", f"    {'у тебя:':<{len(by) + 1}} {got}"]
        told_why = "Такого вызова на листе нет, но так обещает спецификация с листа." if r["spec"] else \
            r["rule"] if r["rule"] and want == "None" else "Это вызов из листа - сверяй с ним свой ответ."
        title = f"{text}: {by} {want}, а у тебя {got}" if direct and len(text) + len(want) + len(got) < 90 else \
            f"{fn.name} отвечает не как {'в спецификации' if r['spec'] else 'в листе'}" if direct else \
            f"после вызова {fn.name} в {text} не то, что в листе"
        if text not in title:
            told_why = f"Вызов: {text}. {r['rule']}" if r["rule"] else f"Вызов из листа: {text}. Сверяй с ним свой ответ."
        lost = next((f for f in FOUND if f["kind"] == "lost" and f["sign"] == "!" and f["file"] == unit.file and
                     fn.lineno <= f["line"] <= fn.end_lineno), None)
        if lost:                                # лаба 12: cross_product(a, b) отдельной строкой в triple_product
            st = stmt_at(unit, lost["line"])
            inner_call = segment(unit, st.value)
            new = answer_name(call_name(st.value), assigned_names(fn) | set(params_of(fn)))
            lost.update(sign="✗", level=2, title=f"ответ {inner_call} никуда не сохранён, а {fn.name} он нужен",
                        why=f"{text}: {by} {want}, а у тебя {got}.", before=inner_call, after=f"{new} = {inner_call}",
                        fix=[f"Строка посчитала ответ и сразу его выбросила. Сохрани его и дальше в {fn.name} бери {new}:"])
            continue
        made = counter_fix(unit, fn, r, ast.literal_eval(want)) if direct else None
        if made:
            add(2, "✗", unit.file, made["line"], made["title"], made["fix"], f"{text}: {by} {want}, а у тебя {got}.",
                kind="counter", key=key, node=made["node"])
            continue
        sign = sign_fix(unit, sandbox, fn, calls)
        if sign:
            left, right, old, new, line, fixed = sign
            a, b = segment(unit, left), segment(unit, right)
            fix = shown + [(f"Дело в границе: знак {old} не берёт случай, когда {a} и {b} равны, а по листу он нужен."
                            if old in ("<", ">") else
                            f"Дело в границе: знак {old} берёт и случай, когда {a} и {b} равны, а по листу он не нужен.") +
                           f"{rule} С {new} все примеры листа для {fn.name} сходятся:"]
            add(2, "✗", unit.file, right.lineno, title, fix, told_why,
                kind="sheetcall", key=key, span=(char_col(line, left.col_offset), char_col(line, right.end_col_offset)),
                before=line.strip(), after=fixed.strip())
            continue
        half = half_compare_fix(unit, sandbox, fn, calls)
        if half:
            node, compared, names, value, line, fixed = half
            word = "or" if isinstance(node.op, ast.Or) else "and"
            add(2, "✗", unit.file, node.lineno, title,
                shown + [f"С {value} здесь сравнивается только {compared}, а {names} - нет: {word} соединяет целые условия, "
                         f"каждое пишут полностью. Так все примеры листа для {fn.name} сходятся:"], told_why,
                kind="sheetcall", key=key, node=node, before=line.strip(), after=fixed.strip())
            continue
        turned = turned_test(unit, sandbox, fn, calls)
        if turned:
            node, before, after = turned
            add(2, "✗", unit.file, node.lineno, title, shown + [
                f"Условие в строке {node.lineno} наоборот: оно верно как раз тогда, когда не должно. С обратным условием все "
                f"примеры листа для {fn.name} сходятся:"], told_why, kind="sheetcall", key=key, node=node.test, before=before,
                after=after)
            continue
        order = sorted_first(unit, sandbox, fn, text, ast.literal_eval(want)) if direct else None
        side = parse_spec(ast.get_docstring(fn) or "").get("side") or ""
        if order:
            p, right = order
            fix = shown + [f"Если список упорядочить заранее ({right}), ответ верный. Значит, в {fn.name} числа стоят не по "
                           f"порядку: сначала возьми sorted({p}) - новый список по возрастанию - и считай по нему."]
        elif direct:
            near = answer_hint(ast.literal_eval(want), r["value"])
            fired = fired_return(unit, fn, r)
            if near and r["value"] is not None:
                fired = ""                      # чем ответ отличается, уже понятно
            elif fired:
                near = ""                       # не «по листу число, а у тебя None», а почему сработал return None
            fix = shown + [((near or fired or f"Проверь, как {fn.name} получает этот ответ.") + rule).strip()]
        else:                                   # words после uppercase(words): функция не изменила сам список
            fix = shown + [f"{fn.name} должна изменить сам переданный объект, а не его копию и не переменную цикла." +
                           (f" По спецификации: {clip(side, 170)}" if side else "")]
        add(2, "✗", unit.file, fn.lineno, title, fix, told_why, kind="sheetcall", key=key, span=span)
    if not told and sum("call" in c for c in calls) == len(res):
        PASSED.append(f"{quoted(task['title'])}: вызовы функций дают то же, что в листе ({len(res)})")
        CELL_FACTS.setdefault(unit.cell, []).append("вызовы как в листе")
    return not told


def program_missing(unit, task, asks=True):
    """В ячейке пока только функции и данные, а программы под ними (ввод, вызов, print) ещё нет: шаги и строка, после
    которой её писать. Иначе None."""
    defs = [st for st in unit.tree.body if isinstance(st, ast.FunctionDef)]
    classes = [st for st in unit.tree.body if isinstance(st, ast.ClassDef)]
    for st in unit.tree.body:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)) or \
                isinstance(st, ast.Expr) and isinstance(st.value, (ast.Constant, ast.Name)) or \
                isinstance(st, (ast.Assign, ast.AnnAssign)) and st.value is not None and safe_value(st.value):
            continue
        return None
    if not defs and classes:
        name = classes[0].name
        sample = (sheet_classes(unit).get(name) or {}).get("sample") or f"{name}(...)"
        return (f"Под классом ещё нет программы. Начни её без отступа: создай объект ({sample}) и вызови его методы - как в "
                "примере.", classes[-1].end_lineno)
    if not defs:
        return None
    empty = [f.name for f in defs if is_empty(f)]
    absent = [n for n in task.get("named", []) if n not in unit.funcs and sheet_twin(n, unit, task) is None]
    empty += [f"{n} (её в ячейке ещё нет)" for n in absent]
    text = "Под функцией" if len(defs) == 1 else "Под функциями"
    what = f"вызов {defs[0].name}(...)" if len(defs) == 1 else "вызов функций"
    first = f"Сначала напиши {', '.join(empty)} - по одной, после каждой F5. " if empty else ""
    return (f"{first}{text} ещё нет программы, которая это печатает: допиши {'ввод, ' if asks else ''}{what} и print - как в "
            "примере.",
            defs[-1].end_lineno)


def expected_printer(unit, r, i):
    """Функция, которая должна напечатать строку i вывода, а вывод уже кончился: её вызывают на верхнем уровне сразу
    после того, что напечатано (СР2-6: после трёх print(sell(...)) - free_shows(shows), а не sell). Или None."""
    tops = r.get("out_tops") or []
    last = tops[i - 1] if 0 < i <= len(tops) else 0
    found = []                                  # (функция, сама печатает) по порядку
    body = []
    for st in unit.tree.body:                   # if __name__ == "__main__": main()
        body += st.body if isinstance(st, ast.If) and "__name__" in names_loaded(st.test) else [st]
    for st in body:
        if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)) or (st.end_lineno or st.lineno) < last or \
                call_name(st.value).startswith(("test", "run_all")):
            continue
        name = call_name(st.value)
        if name in unit.funcs:
            found.append((unit.funcs[name], st.lineno <= last))
        elif st.lineno > last:
            inner = next((call_name(c) for c in ast.walk(st.value) if isinstance(c, ast.Call) and
                          call_name(c) in unit.funcs), None)
            if inner:
                found.append((unit.funcs[inner], False))
    if not found:
        return None
    return next((fn for fn, now in found[:2] if is_empty(fn)), found[0][0])


def total_steps(unit, fn, want, shown):
    """«Всего сеансов: 1» ещё никто не печатает, а цикл в функции уже есть: итог печатают после цикла. shown - сколько
    строк эта функция уже напечатала. Шаги или None."""
    label = re.match(r"^(.*\S:)\s*(-?\d+)$", want)
    at = max((k for k, st in enumerate(fn.body) if isinstance(st, ast.For)), default=None)
    if not label or at is None or any(isinstance(n, ast.Call) and call_name(n) == "print" for st in fn.body[at + 1:]
                                      for n in ast.walk(st)):
        return None
    loop = fn.body[at]
    pad = " " * loop.col_offset
    grows = {n.target.id for n in ast.walk(loop) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
    zero = [t.id for st in fn.body[:at] if isinstance(st, ast.Assign) and isinstance(st.value, ast.Constant) and
            st.value.value == 0 for t in st.targets if isinstance(t, ast.Name)]
    ready = next((z for z in zero if z in grows), None)
    if ready:
        return ["Это итог. Его печатают один раз, после цикла - на одном уровне с for:",
                f"    {pad}print(\"{label.group(1)}\", {ready})"]
    if int(label.group(2)) != shown:
        return ["Это итог. Его печатают один раз, после цикла - на одном уровне с for."]
    inner = next((n for n in ast.walk(loop) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and
                  call_name(n.value) == "print"), None)
    gap = " " * (inner.col_offset if inner is not None else loop.col_offset + 4)
    name = zero[0] if zero else "count"
    steps = [f"Это итог, а считать для него пока некому" + (f": {name} так и остаётся 0." if zero else
                                                            f". До цикла заведи {name} = 0.") +
             " В цикле, сразу под print, допиши:", f"    {gap}{name} += 1",
             "А после цикла, на одном уровне с for:", f"    {pad}print(\"{label.group(1)}\", {name})"]
    return steps


def without_test_calls(unit):
    """Код ячейки без запуска тестов на верхнем уровне: пример работы в листе показан без протокола тестов."""
    keep = [st for st in unit.tree.body if not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and
                                                call_name(st.value).startswith(("test", "run_all")))]
    return ast.Module(body=keep, type_ignores=[])


def compare_example(unit, sandbox, task, run, number):
    if class_trouble(unit) or value_told(unit) or any(f["kind"] == "inttext" and f["file"] == unit.file and cell_of(unit.file, f["line"]) == unit.cell
                                  for f in FOUND):
        return False                            # причина уже найдена: вывод - её следствие
    code = compile(without_test_calls(unit), unit.path, "exec")
    ns = {"__name__": "__main__", "__file__": unit.path}
    offline = bool(run.get("offline"))
    net_reset()
    net_offline(offline)
    try:
        r = run_code(code, ns, sandbox, inputs=run["in"], files={unit.path} | {m.path for m in MODULES.values()},
                     trace_file=unit.path, calls=[])
    finally:
        net_offline(False)
    want = normalize_output(run["out"])
    got = normalize_output(r["out"])
    title = f"пример {number} задачи {quoted(task['title'])}" + (" (без интернета)" if offline else "")
    shown_in = ", ".join(x or "просто Enter" for x in run["in"]) if run["in"] else "без ввода"
    with_in = f" (ввод: {shown_in})" if run["in"] else ""
    if r["error"]:
        etype, emsg, line, func, fname = r["error"]
        if (unit.file, line) in EXPLAINED or any(f["line"] == line and f["file"] == unit.file and f["level"] <= 3
                                                 for f in FOUND) or unfinished_crash(unit, r):
            return False
        if argument_told(unit, line):
            return False
        where = "без интернета" if offline else f"из задания (ввод: {shown_in})"
        own = class_crash(unit, r, etype, emsg, line) if unit.classes else None
        mix = type_mix_fix(unit.file, line, emsg) if etype == "TypeError" and not own else None
        if mix and "по сигнатуре" in mix[0] and any(f.get("kind") == "sigarg" and f["sign"] == "✗" for f in FOUND):
            return False
        if mix:                         # лаба 12: new_numbers // 2 - делят список, а нужна длина
            title_r, fix_r, before, after, node = mix
            add(2, "✗", unit.file, line, title_r, fix_r, f"На примере {where} программа падает здесь: {etype}: {emsg}.",
                kind="example", key=f"example:{unit.cell}:{number}", node=node, before=before, after=after)
            return False
        exact = crash_reason(unit, r, etype, emsg, line)
        if exact:
            row, title_r, fix_r, before, after, node = exact
            add(2, "✗", unit.file, row, title_r, fix_r, f"На примере {where} программа падает в строке {line}: {etype}: {emsg}.",
                kind="example", key=f"example:{unit.cell}:{number}", node=node, before=before, after=after)
            return False
        record = record_crash_fix(unit, line, etype, emsg) if not run["in"] else None
        if record:
            title_r, fix_r, before, after = record
            add(2, "✗", unit.file, line, title_r, fix_r, f"На примере {where} программа падает здесь: {etype}: {emsg}.",
                kind="example", key=f"example:{unit.cell}:{number}", before=before, after=after)
            return False
        if offline:
            net_offline(True)
            crash = net_crash(unit, etype, line, task)
            net_offline(False)
            if crash:
                spot, head, fix, before, after = crash
                if not any(f["kind"] in ("cellrun", "example") and f["file"] == unit.file and
                           (f["fix"] == fix or f["line"] == spot) for f in FOUND):       # 404 и «нет связи» - одна причина
                    add(2, "✗", unit.file, spot, head, fix, f"Без интернета Python упадёт в строке {line}: {etype}.",
                        kind="example", key=f"example:{unit.cell}:{number}", before=before, after=after)
                return False
        add(2, "✗", unit.file, line, f"на примере {where} программа падает: {etype}",
            [cap(none_step(unit, r) if "NoneType" in emsg and none_step(unit, r) else
                 hint_for(etype, emsg, None, unit, line)) + ".",
             f"Python пишет: {etype}: {emsg}"], kind="example", key=f"example:{unit.cell}:{number}")
        return False
    if r["waiting"] and len(got) >= len(want) and got[:len(want)] == want:
        return True
    if got == want:
        return True
    if not run["in"] and one_value_only(unit, task, r, title, number):
        return False
    i = first_diff(want, got)
    if r["waiting"] and i >= len(got) - 1:
        asks = sorted(n.lineno for n in ast.walk(unit.tree) if is_input_call(n))
        where = asks[0] if asks else (unit.tree.body[0].lineno if unit.tree.body else 0)
        if run["in"]:
            k = len(run["in"])
            add(3, "✗", unit.file, where, f"{title}: программа спрашивает больше, чем в примере",
                [f"В примере {k} {plural(k, 'ввод', 'ввода', 'вводов')} ({shown_in}) - и на этом всё, а программа "
                 "ждёт ещё ответ. Проверь, сколько раз вызывается input()."],
                kind="example", key=f"example:{unit.cell}:{number}")
        elif not any(f["kind"] == "example" and f["file"] == unit.file and f["line"] == where and
                     "в примере ввода нет" in f["title"] for f in FOUND):
            steps, before, after = extra_input(unit, want, where)
            add(3, "✗", unit.file, where, f"{title}: в примере ввода нет, а программа спрашивает", steps, kind="example",
                key=f"example:{unit.cell}:{number}", before=before, after=after)
        return False
    w = want[i] if i < len(want) else "(строки нет)"
    g = got[i] if i < len(got) else "(строки нет)"
    if "<function " in g and any(f["kind"] == "funcprint" and f["file"] == unit.file for f in FOUND):
        return False                            # печатается сама функция - уже сказано, где и что поменять
    printed = r.get("out_lines") or []
    if i < len(want) and i < len(got) and "None" in g and "None" not in w and i < len(printed) and printed[i]:
        half = unfinished_call(unit, r, printed[i], w)
        if half:                        # СР2-6: sell ещё не дописана - None не «так и задумано»
            fn, call_text, alone = half
            if prints_answer(unit, fn):
                return False
            add_unfinished(unit, 2, fn, f"{fn.name} не дописана: для вызова {call_text} в ней нет ответа",
                           unfinished_steps(unit, fn, w, alone),
                           f"В примере здесь «{w}», а у тебя None: функция дошла до конца, и ни один return не "
                           "сработал.")
            return False
    if i < len(want) and not ("None" in w) and not (i < len(got) and "None" in g) and unfinished_branch(unit, r, i, want,
                                                                                                         got):
        return False
    if i < len(want) and i < len(got) and i < len(printed) and printed[i] and (
            lost_value(unit, r, i, w, g, printed[i]) or lost_answer(unit, r, i, w, g)):
        return False
    if i < len(want) and i < len(got) and bool_answer(unit, r, i, want[i]):
        return False
    if unit.classes:
        twice = twice_printed(unit, got, i, printed) if i < len(got) else None
        if twice:                       # лаба 16: «Карта пополнена.» печатают и метод, и программа
            row, head, steps = twice
            class_add(unit, row, head, steps, "В примере эта строка одна.", key="twiceout", level=3)
            return False
        if output_of_objects(unit, sandbox, task, run, r, want, got, i, printed):
            return False
    if below_loop(unit, want, got, printed):
        return False
    shape = shift_shape(want, got, i)
    if shape:          # строка лишняя (напечатана раньше времени) или пропущена - дальше вывод снова как в примере
        shifted = shift_finding(unit, task, want, got, i, printed, shape)
        if shifted:
            line_no, head, fix = shifted
            add(3, "✗", unit.file, line_no, f"{title}{with_in}: {head}", fix,
                "Лектор сверяет вывод с примером буква в букву.", kind="example", key=f"example:{unit.cell}:{number}")
            return False
    if i >= len(got):
        hint = "У тебя на этом вывод кончился - программа печатает меньше, чем в примере."
    elif i >= len(want):
        hint = "У тебя лишняя строка - программа печатает то, чего в примере нет."
    else:
        hint = diff_hint(w, g)
        hint = hint[:1].upper() + hint[1:] if hint else hint
    caret = first_diff(list(w), list(g)) if i < len(want) and i < len(got) else 0
    line_no = printed[i] if i < len(printed) and printed[i] else find_print_line(unit, w if i < len(want) else g)
    fix = [hint, f"    ожидалось: {w}", f"    у тебя:    {g}", "    " + " " * (12 + caret) + "^"]
    if i < len(want) and i < len(got) and none_too_late(unit, r, w, g):
        return False                        # лаба 12: perimeter для двух вершин должна вернуть None
    same_numbers = hint.startswith("Числа те же")
    if same_numbers:
        whole = whole_number_fix(unit, w, g)
        if whole:                           # лаба 12: int(part) вместо float(part) - «3» вместо «3.0»
            text, before, after, row = whole
            add(3, "✗", unit.file, row, f"{title}{with_in}: строка {i + 1} вывода не как в примере", [text] + fix[1:],
                "Лектор сверяет вывод с примером буква в букву.", kind="example", key=f"example:{unit.cell}:{number}",
                before=before, after=after)
            return False
    designed = none_by_design(unit, line_no) if line_no and i < len(want) and i < len(got) and \
        "None" in g and "None" not in w else None
    other = other_none_test(unit, r, i, line_no, designed) if designed and designed[0] else None
    if other:                               # РНО2: ответ теперь в age, а if над print всё ещё проверяет name
        cond, seen = other
        line = source_line(unit.file, cond.lineno)
        add(3, "✗", unit.file, cond.lineno, f"if проверяет {seen.id}, а ответ {designed[1]} лежит в {designed[0]}",
            [f"Поэтому if не сработал, и напечаталось «{g}» вместо «{w}». Проверяй {designed[0]}:"],
            f"В {designed[0]} сейчас None, а в {seen.id} его нет.", kind="nonetest", key=f"nonetest:{cond.lineno}", node=seen,
            before=line.strip(), after=(line[:char_col(line, seen.col_offset)] + designed[0] +
                                        line[char_col(line, seen.end_col_offset):]).strip())
        return False
    if designed:
        var, fname_ = designed
        fix[0] = (f"Вместо текста из примера напечатано None: {fname_} вернула None - для этого случая так и "
                  "задумано. Программа сама проверяет это перед печатью: " +
                  (f"if {var} is None: - печатает текст как в примере, else: - как сейчас (строка {line_no})."
                   if var else f"сохрани ответ {fname_}(...) в переменную; если в ней None - печатай текст как в "
                               "примере, иначе - как сейчас."))
    elif line_no and i < len(got):
        stmt = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.stmt) and getattr(n, "lineno", 0) == line_no),
                    None)
        own = [call_name(c) for c in ast.walk(stmt) if isinstance(c, ast.Call) and call_name(c) in unit.funcs] \
            if stmt is not None else []
        where_fn = function_of(stmt, unit.parent) if stmt is not None else None
        args = stmt.value.args if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and \
            call_name(stmt.value) == "print" else []
        passed = None
        shown_names = [n for a in args for n in ast.walk(a) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                       and n.id not in unit.funcs and n.id not in dir(builtins)]
        for a in shown_names:
            for c in ast.walk(unit.tree):
                if isinstance(c, ast.Call) and call_name(c) in unit.funcs and c.lineno < line_no and \
                        any(isinstance(x, ast.Name) and x.id == a.id for x in c.args) and changeable(r, c, a.id):
                    passed = (a.id, call_name(c), c.lineno)
        answer = None if own or passed else answer_shown(unit, r, i, {n.id for n in shown_names}, line_no)
        if own and not same_numbers:
            node = unit.funcs.get(own[0])
            inner = []
            for c in (sorted((c for c in ast.walk(node) if isinstance(c, ast.Call)), key=lambda c: (c.lineno,
                      c.col_offset)) if node is not None else []):
                name = call_name(c)
                if name in unit.funcs and name != own[0] and name not in inner:
                    inner.append(name)
            more = (f" Она берёт ответы {' и '.join(inner)} - проверь и их: что каждая возвращает для этого "
                    f"вызова." if inner else "")
            change = unchanged_record_hint(node, w, g) if node is not None and i < len(want) and i < len(got) \
                else None
            seen = [c for c in r.get("calls", []) if c["top"] == line_no and c["done"]] if where_fn is None else []
            if change:                          # СР2-5: give без given += 1 - «осталось 1» вместо «осталось 0»
                fix.append(f"Эту строку печатает строка {line_no}, а значение для неё даёт функция {own[0]}. " + change)
            elif len(seen) >= 2 and sum(c["name"] == own[0] for c in seen) == 1:
                # СР2-6: 9 минут на «проверь basket_sum и discount» - покажем, что каждая вернула (его числа)
                fix.append(f"Эту строку печатает строка {line_no}. Вот что вернула каждая функция в этом вызове "
                           f"(сдвинутые вправо вызваны внутри функции над ними) - сверь каждый ответ с условием: "
                           f"какая отвечает не то?")
                fix += [f"    {'  ' * c['depth']}{c['name']}({c['args']}) → {c['ret']}" for c in seen[:8]]
            else:
                fix.append(f"Эту строку печатает строка {line_no}, а значение для неё даёт функция {own[0]}. Проверь "
                           f"в ней условие и return - для этого вызова она отвечает не то." + more)
        elif answer and hint.startswith("Части те же") or same_numbers:
            fix.append(f"Эту строку печатает строка {line_no}.")
        elif answer:
            fix.append(f"Эту строку печатает строка {line_no}. " + answer)
        elif passed and designed_change(unit, passed[1]):
            fix.append(f"Эту строку печатает строка {line_no}. {passed[0]} меняет функция {passed[1]} (строка "
                       f"{passed[2]}) - так и задумано по её спецификации. Проверь, что именно она туда кладёт.")
        elif passed:
            fix.append(f"Эту строку печатает строка {line_no}. {passed[0]} передавали в функцию {passed[1]} (строка "
                       f"{passed[2]}) - похоже, функция изменила его. Если нужен новый список или словарь, функция "
                       "собирает его заново (новый [] или {}), а старый не трогает.")
        elif args and all(isinstance(a, ast.Constant) for a in args) and i < len(want) and \
                difflib.SequenceMatcher(None, w, g).ratio() < 0.6 and wrong_branch(unit, r, stmt, i):
            fix[0] = "В примере здесь совсем другая строка."
            fix.append(f"Эту строку печатает строка {line_no}. " + wrong_branch(unit, r, stmt, i))
        elif args and all(isinstance(a, ast.Constant) for a in args):
            fix.append(f"Эту строку печатает строка {line_no}: текст в ней не такой, как в примере - исправь его.")
        elif i < len(want) and line_shape(w) == line_shape(g) and len(
                {n.id for a in args for n in ast.walk(a) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
                - set(unit.funcs) - {"round", "len", "int", "float", "str", "sum", "max", "min"}) == 1:
            name = next(iter({n.id for a in args for n in ast.walk(a) if isinstance(n, ast.Name) and
                              isinstance(n.ctx, ast.Load)} - set(unit.funcs) -
                             {"round", "len", "int", "float", "str", "sum", "max", "min"}))
            fix.append(f"Эту строку печатает строка {line_no}, число в ней - {name}. Проверь, где и когда меняется "
                       f"{name}.")
        elif where_fn and where_fn in unit.funcs:
            fix.append(f"Эту строку печатает строка {line_no} в функции {where_fn}. Проверь, что и при каком условии "
                       "она печатает.")
        elif printed_early(unit, line_no, [n.id for n in shown_names]):
            fix.append(printed_early(unit, line_no, [n.id for n in shown_names]))
        else:
            fix.append(f"Эту строку печатает строка {line_no}. Посмотри, откуда берётся то, что она печатает.")
    cut = cut_line(unit, r, i, w, g, line_no) if line_no and i < len(want) and i < len(got) else None
    cut = cut or (missing_head(unit, r, i, w, g, line_no) if line_no and i < len(want) and i < len(got) else None)
    if not cut and line_no and i < len(want) and i < len(got) and not designed and (hint.startswith("В примере здесь совсем") or
                                                                                    hint.startswith("Сравни эту строку")):
        cut = whole_line(unit, r, i, w, line_no)
    before = after = None
    if cut:
        text, before, after = cut
        fix = [text] + fix[1:4]
    elif line_no and i < len(want) and i < len(got) and list_shown(unit, line_no, w, g):
        text, before, after = list_shown(unit, line_no, w, g)
        fix = [text] + fix[1:4]
    elif same_numbers and line_no:
        before, after, form = number_format(unit, line_no, w)
        if after:
            fix[0] = f"Число то же, но записано иначе: по листу у него {form}."
    text = class_output(unit, r, i, w, g, line_no) if i < len(want) and i < len(got) else None
    if text:                            # лаба 16: строку собирает __str__, а не print
        line_no, note, before, after = text
        fix = fix[:4] + [note + (":" if after else ".")]
    if line_no and i >= len(got):       # такой print в программе есть, но до него не дошло
        fix.append(f"Её должна напечатать строка {line_no}, но программа до неё не дошла - проверь if перед ней.")
    no_program = program_missing(unit, task, bool(run["in"])) if i >= len(got) and not line_no else None
    if no_program:                      # лаба 12 «Большие буквы»: функция есть, а ввода, вызова и print под ней нет
        if any(f["kind"] == "example" and f["file"] == unit.file and no_program[0] in f["fix"] for f in FOUND):
            return False                # у задачи два примера, а причина одна - уже сказано
        fix[0] = no_program[0]
        line_no = no_program[1]
    if not line_no:     # строку никто не напечатал (функция ещё пустая): находка - у def задачи, то есть в её ячейке
        own_def = (expected_printer(unit, r, i) if i >= len(got) else None) or \
            next((unit.funcs[name] for name in task.get("funcs", []) if name in unit.funcs), None)
        line_no = own_def.lineno if own_def is not None else (unit.tree.body[0].lineno if unit.tree.body else 0)
        if own_def is not None and i >= len(got):
            if is_empty(own_def):
                fix.append(f"Эту строку должна напечатать функция {own_def.name} (строка {line_no}), а она пока пустая - "
                           "напиши её.")
            else:
                fix.append(f"Эту строку должна напечатать функция {own_def.name} (строка {line_no}) - она пока "
                           "печатает меньше, чем нужно.")
                tops = r.get("out_tops") or []
                shown = sum(1 for t in tops if tops and t == tops[-1])
                fix += total_steps(unit, own_def, w, shown) or []
    if (designed or after) and any(f["kind"] == "example" and f["file"] == unit.file and f["line"] == line_no and
                                   f["fix"][:1] == fix[:1] and f.get("after") == after for f in FOUND):
        return False                    # у задачи два примера, а причина одна
    add(3, "✗", unit.file, line_no, f"{title}{with_in}: строка {i + 1} вывода не как в примере", fix,
        "Лектор сверяет вывод с примером буква в букву.", kind="example", key=f"example:{unit.cell}:{number}",
        before=before, after=after)
    return False


def designed_change(unit, name):
    """Функция по своей спецификации меняет параметр («Побочные эффекты: в students появляется новая запись»)."""
    fn = unit.funcs.get(name)
    doc = ast.get_docstring(fn) if fn is not None else None
    side = (parse_spec(doc).get("side") or "") if doc else ""
    return bool(side) and not side.strip().lower().startswith(("нет", "keine", "none", "no"))


def alike(a, b):
    """Строки вывода совпадают или почти (без чисел): «Свободных мест нет» ~ «Свободных комнат нет». Строки с числами -
    только точно: «102: свободно 2» и «103: свободно 1» похожи, но это разные строки."""
    if a == b:
        return True
    if re.search(r"\d", a + b):
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.75


def line_shape(text):
    """Строка вывода без чисел: «Студентов: 3» и «Студентов: 2» - одна и та же строка с разными числами."""
    return re.sub(r"-?\d+(?:\.\d+)?", "#", text)


def shift_shape(want, got, i):
    """Вывод разошёлся в строке i, но дальше снова как в примере: "extra" - у тебя лишняя строка i (следующие 1-2
    совпадают с примером со сдвигом), "missing" - в примере здесь строка, которой у тебя нет; иначе None.
    Если строки i - одна строка с разными числами («Студентов: 3» и «Студентов: 2»), это скорее не то число, а не
    сдвиг: тогда сдвиг засчитывается, только если совпали две строки подряд."""
    same = i < len(got) and i < len(want) and line_shape(got[i]) == line_shape(want[i])
    need = 2 if same else 1
    k = min(2, len(want) - i, len(got) - i - 1)
    if i < len(got) and k >= need and all(alike(got[i + 1 + j], want[i + j]) for j in range(k)):
        return "extra"
    k = min(2, len(got) - i, len(want) - i - 1)
    if i < len(want) and k >= need and all(alike(got[i + j], want[i + 1 + j]) for j in range(k)):
        return "missing"
    return None


def stmt_at(unit, line_no):
    """Самый внутренний оператор, который начинается в строке line_no (print(...) - а не if над ним)."""
    found = [n for n in ast.walk(unit.tree) if isinstance(n, ast.stmt) and getattr(n, "lineno", 0) == line_no]
    return max(found, key=lambda n: n.col_offset) if found else None


def loop_block(unit, stmt):
    """Цикл, внутри которого стоит stmt (в той же функции), и оператор тела цикла, в котором stmt лежит: (цикл,
    блок) или (None, None)."""
    cur, child = unit.parent.get(stmt), stmt
    while cur is not None and not isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
        if isinstance(cur, (ast.For, ast.While)) and child in cur.body:
            return cur, child
        cur, child = unit.parent.get(cur), cur
    return None, None


def zero_if(fn):
    """if found == 0: (или if not found:) без else прямо в теле функции после цикла: (if, имя счётчика) или None."""
    seen_loop = False
    for st in fn.body:
        if isinstance(st, (ast.For, ast.While)):
            seen_loop = True
        if not (seen_loop and isinstance(st, ast.If) and not st.orelse):
            continue
        t = st.test
        if isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and len(t.ops) == 1 and \
                isinstance(t.ops[0], ast.Eq) and isinstance(t.comparators[0], ast.Constant) and t.comparators[0].value == 0:
            return st, t.left.id
        if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not) and isinstance(t.operand, ast.Name):
            return st, t.operand.id
    return None


def shift_finding(unit, task, want, got, i, printed, shape):
    """Подсказка к лишней или пропущенной строке вывода: (строка программы, заголовок, шаги) или None."""
    if shape == "extra":
        g = got[i]
        line_no = printed[i] if i < len(printed) else 0
        stmt = stmt_at(unit, line_no) if line_no else None
        good = printed[i + 1] if i + 1 < len(printed) else 0
        fix = [f"Строка «{g}» здесь лишняя: в примере на этом месте «{want[i]}», а у тебя она только следующая.",
               f"    ожидалось: {want[i]}", f"    у тебя:    {g}"]
        if stmt is None:
            return None
        loop, block = loop_block(unit, stmt)
        if line_no == good:
            cond = unit.parent.get(stmt)
            while cond is not None and not isinstance(cond, (ast.If, ast.For, ast.While, ast.FunctionDef, ast.Module)):
                cond = unit.parent.get(cond)
            if isinstance(cond, ast.If) and segment(unit, cond.test):
                fix.append(f"Её печатает та же строка {line_no}, что и нужные строки. Значит, условие в строке "
                           f"{cond.lineno} ({segment(unit, cond.test)}) пропускает лишнее: для «{g}» оно должно быть "
                           "неверным.")
            else:
                fix.append(f"Её печатает та же строка {line_no}, что и нужные строки, - проверь условие перед ней: кого "
                           "печатать, а кого нет.")
        elif loop is not None:
            end = getattr(block, "end_lineno", block.lineno) or block.lineno
            inner = good and block.lineno <= good <= end
            fix.append(f"Её печатает строка {line_no}, а она стоит внутри цикла (строка {loop.lineno}) - поэтому "
                       f"печатается уже на {'первом проходе' if i == 0 else 'проходе цикла'}.")
            if inner:
                fix.append("Итог и особый случай печатают один раз - после цикла, а не для каждой записи.")
            else:
                rows = f"строки {block.lineno}-{end}" if end > block.lineno else f"строку {block.lineno}"
                fix.append(f"Итог и особый случай печатают после цикла: выдели {rows} и сдвинь влево (Shift+Tab), чтобы "
                           f"{'if' if isinstance(block, ast.If) else 'она'} стоял{'' if isinstance(block, ast.If) else 'а'} "
                           f"на одном уровне с {'for' if isinstance(loop, ast.For) else 'while'}:")
                pad = " " * loop.col_offset
                fix.append("    " + source_line(unit.file, loop.lineno).rstrip())
                fix.append("    " + pad + "    ...")
                for n in range(block.lineno, end + 1):
                    text = source_line(unit.file, n).rstrip()
                    fix.append("    " + pad + text[block.col_offset:] if text[:block.col_offset].strip() == "" else
                               "    " + text)
        else:
            fix.append(f"Её печатает строка {line_no} - в примере такой строки здесь нет.")
        return line_no, f"строка {i + 1} вывода лишняя", fix
    w = want[i]
    before = f"после «{got[i - 1]}» " if i > 0 else ""
    fix = [f"Не хватает строки «{w}»: у тебя {before}сразу «{got[i]}».", f"    ожидалось: {w}", f"    у тебя:    {got[i]}"]
    near = [stmt_at(unit, printed[k]) for k in (i, i - 1) if 0 <= k < len(printed) and printed[k]]
    fn = next((unit.funcs[function_of(st, unit.parent)] for st in near if st is not None and
               function_of(st, unit.parent) in unit.funcs), None) or \
        next((unit.funcs[name] for name in task.get("funcs", []) if name in unit.funcs), None)
    line_no = printed[i] if i < len(printed) and printed[i] else 0
    label = re.match(r"^(.*\S:)\s*-?\d+(?:\.\d+)?$", w)
    zero = zero_if(fn) if fn is not None else None
    if zero and label:
        st, counter = zero
        pad = " " * st.col_offset
        fix.append(f"Строку «{w}» не печатает ни одна строка программы. Похоже, это итог после цикла: у if в строке "
                   f"{st.lineno} нет else - допиши его:")
        end = getattr(st, "end_lineno", st.lineno) or st.lineno
        fix += ["    " + source_line(unit.file, n).rstrip() for n in range(st.lineno, end + 1)]
        fix += [f"    {pad}else:", f"    {pad}    print(\"{label.group(1)}\", {counter})"]
        return st.lineno, f"не хватает строки {i + 1} вывода", fix
    fix.append(f"Строку «{w}» не печатает ни одна строка программы - допиши print, который её печатает.")
    if not line_no:
        line_no = fn.lineno if fn is not None else (unit.tree.body[0].lineno if unit.tree.body else 0)
    return line_no, f"не хватает строки {i + 1} вывода", fix


def find_print_line(unit, text):
    """Строка с print, который печатает этот текст: по началу строки до первого числа («К оплате: 6 евро» - «К
    оплате:») или по первому слову, если оно не короче трёх букв."""
    start = re.match(r"\s*([^\d{]*)", text).group(1).strip()
    word = re.match(r"\s*([^\s:]+)", text)
    for piece in (start, word.group(1) if word else ""):
        if len(piece) < 3:
            continue
        for node in ast.walk(unit.tree):
            if isinstance(node, ast.Call) and call_name(node) == "print" and piece in segment(unit, node):
                return node.lineno
    return 0


# ============================================================== проверка данных принимает свои же данные (PL3)
def check_start_data(ctx, sandbox):
    """data_ok(start_data()) должно быть True - иначе после перезапуска данные пропадают (так было на PL3)."""
    units = [u for u in [ctx["prog"]] + list(ctx["mods"].values()) if u.tree is not None and u.compiled]
    for unit in units:
        starts = [f for n, f in unit.funcs.items() if n.startswith(("start", "initial", "empty")) and not params_of(f)]
        oks = [f for n, f in unit.funcs.items() if n.endswith("_ok") and len(params_of(f)) == 1]
        if not starts or not oks:
            continue
        ns, res = fresh_namespace(unit, sandbox)
        if ns is None:
            continue
        for start in starts:
            for ok in oks:
                r1 = run_code(lambda: ns[start.name](), ns, sandbox, files={unit.path}, limit=20000)
                if r1["error"] or r1["waiting"] or r1["limit"]:
                    continue
                data = r1["value"]
                r2 = run_code(lambda: ns[ok.name](data), ns, sandbox, files={unit.path}, limit=20000)
                if r2["error"] or r2["value"] is not False:
                    continue
                fix = [f"{ok.name}({start.name}()) даёт False: проверка не узнаёт данные, которые программа сама создаёт "
                       "и сохраняет."]
                before = after = None
                where = ok.lineno
                names = []
                for st in ast.walk(ok):
                    if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Tuple) and isinstance(st.value, ast.Name):
                        names = [e.id for e in st.targets[0].elts if isinstance(e, ast.Name)]
                parts = list(data) if isinstance(data, tuple) and len(names) == len(data) else []
                types = dict(zip(names, [type(p).__name__ for p in parts]))
                for cmp in [n for n in ast.walk(ok) if isinstance(n, ast.Compare)]:
                    left = cmp.left
                    if isinstance(left, ast.Call) and call_name(left) == "type" and left.args and \
                            isinstance(left.args[0], ast.Name) and left.args[0].id in types:
                        want = unparse(cmp.comparators[0])
                        real = types[left.args[0].id]
                        if want != real and want in ("dict", "list", "set", "tuple", "str", "int", "float"):
                            where = cmp.lineno
                            line = source_line(unit.file, where)
                            fix = [f"{start.name} кладёт в {left.args[0].id} {real}, а {ok.name} ждёт {want} - и "
                                   "считает твои же данные испорченными:"]
                            before = line.strip()
                            after = re.sub(r"type\(\s*" + re.escape(left.args[0].id) + r"\s*\)\s*(!=|is not|==|is)\s*"
                                           + re.escape(want), lambda m: m.group(0)[:-len(want)] + real, before, count=1)
                            break
                add(3, "✗", unit.file, where, f"{ok.name} не принимает твои же начальные данные - после перезапуска "
                    "все данные пропадают", fix,
                    "Так было на PL3: файл честный, а программа каждый раз «начинает с начальных данных».",
                    kind="startok", key=f"startok:{ok.name}", before=before, after=after)


# ============================================================== программа целиком: запуск в отдельном процессе
FRAME = re.compile(r'File "([^"]+)", line (\d+), in (.+)')


def data_file(ctx):
    for unit in [ctx["prog"]] + list(ctx["mods"].values()):
        if unit.tree is None:
            continue
        main_fn = unit.funcs.get("main")
        for scope in ([main_fn] if main_fn else []) + [unit.tree]:
            for node in ast.walk(scope):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and \
                        node.value.lower().endswith(DATA_ENDINGS) and "/" not in node.value and "\\" not in node.value:
                    return node.value
    return None


def none_on_purpose(ctx, file, line):
    """В строке line используется имя, которому раньше присвоили ответ своей функции, а та нарочно возвращает None
    (return None: «курса нет»). (имя, функция) или None."""
    text = source_line(file, line) if line else ""
    units = [ctx["prog"]] + list(ctx["mods"].values())
    funcs = {name: fn for u in units if u.tree is not None for name, fn in u.funcs.items()}
    for u in units:
        if u.tree is None or u.file != file:
            continue
        for a in ast.walk(u.tree):
            if isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name) and \
                    isinstance(a.value, ast.Call) and call_name(a.value) in funcs and a.lineno <= line and \
                    returns_none_somewhere(funcs[call_name(a.value)]) and \
                    re.search(r"\b" + re.escape(a.targets[0].id) + r"\b", text):
                return a.targets[0].id, call_name(a.value)
    return None


def run_once(ctx, code_text, inputs, prep):
    tmp = tempfile.mkdtemp(prefix="check_run_")
    try:
        for name in os.listdir(ctx["folder"]):
            if name.endswith(".py") and name not in SELF_NAMES:
                shutil.copy(os.path.join(ctx["folder"], name), os.path.join(tmp, name))
        with open(os.path.join(tmp, "_check_program.py"), "w", encoding="utf-8") as f:
            f.write(code_text)
        if prep is not None:
            with open(os.path.join(tmp, prep[0]), "wb") as f:
                f.write(prep[1])
        if uses_requests([ctx["prog"]] + list(ctx["mods"].values())):
            fake_requests_package(tmp)
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        try:
            r = subprocess.run([sys.executable, "_check_program.py"], cwd=tmp, input="\n".join(inputs) + "\n",
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, env=env)
        except subprocess.TimeoutExpired:
            return None, tmp
        return r, tmp
    except OSError as exc:
        return exc, tmp


def runtime_checks(ctx):
    """Программа для КР: старт и выход; испорченный и пустой файл данных."""
    prog = ctx["prog"]
    units = [prog] + list(ctx["mods"].values())
    if not all(u.compiled for u in units) or ctx["missing"]:
        return
    key = ctx.get("exit_key")
    inputs = [key] if key is not None else []
    how = f"ввод {key}" if key is not None else "без ввода"
    data = data_file(ctx)
    scenarios = [(f"старт без файла данных и выход ({how})", None, "старт и выход")]
    if data:
        scenarios += [(f"файл {data} испорчен (в нём текст), старт и выход", (data, b"kaputt\nkein pickle\n"),
                       f"испорченный файл {data}"),
                      (f"файл {data} пустой, старт и выход", (data, b""), f"пустой файл {data}")]
    code_text = prog.source
    start_ok = True
    for title, prep, short in scenarios:
        result, tmp = run_once(ctx, code_text, inputs, prep)
        try:
            if isinstance(result, OSError):
                PASSED.append(f"(запуск-проверку пропускаю: {result})")
                return
            if result is None:
                start_ok = False
                add(2, "✗", prog.file, 0, f"программа зависла: за 10 секунд не закончилась ({title})",
                    ["Проверь циклы. В while True должен быть break на пункте выхода. В while с условием переменная "
                     "условия должна меняться внутри цикла. Внутри цикла должен быть input(), иначе он крутится "
                     "без остановки."], kind="hang", key="hang")
                return
            err = result.stderr.strip()
            if result.returncode == 0 or not err:
                PASSED.append(f"{short}: программа не падает")
                continue
            last = err.splitlines()[-1]
            if last.startswith("EOFError") and "EOF when reading a line" in last:
                PASSED.append(f"{short}: программа не падает")
                continue
            if prep is None:
                start_ok = False
            runtime_finding(ctx, title, err, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if start_ok:
        walk_menu(ctx)


TYPE_WORDS_RU = {"int": "целое число", "float": "дробное число", "str": "текст (str)", "list": "список",
                 "dict": "словарь", "tuple": "кортеж", "set": "множество", "bool": "True/False"}


def attribute_hint(emsg):
    """AttributeError: 'int' object has no attribute 'append' -> (заголовок, как исправить)."""
    m = re.match(r"'(\w+)' object has no attribute '(\w+)'", emsg)
    if not m:
        m2 = re.match(r"module '(\w+)' has no attribute '(\w+)'", emsg)
        if m2:
            return (f"в модуле {m2.group(1)} нет {m2.group(2)}",
                    [f"Функция в модуле должна называться так же, как в вызове: проверь def {m2.group(2)} в "
                     f"{m2.group(1)}.py (или поправь имя в вызове)."])
        return "нет такого метода или атрибута", [f"Python пишет: {emsg}. Проверь имя."]
    kind, attr = m.groups()
    what = TYPE_WORDS_RU.get(kind, kind)
    title = f"у значения типа {kind} нет .{attr}"
    if attr == "append" and kind in ("int", "float"):
        fix = [f"Здесь лежит {what}, а append есть только у списка. Если нужно прибавить - пиши += 1 (или += число)."]
    elif attr == "append" and kind == "dict":
        fix = ["У словаря нет append. Новую запись в словарь кладут так: словарь[ключ] = значение."]
    elif attr == "append" and kind == "str":
        fix = ["У текста нет append. Текст дополняют так: text = text + \"...\". Если нужен список - создай его: []"]
    elif attr in ("keys", "values", "items") and kind == "list":
        fix = [f"Здесь список, а .{attr}() есть только у словаря. По списку идут так: for x in список:"]
    elif attr in ("strip", "lower", "upper", "split", "replace") and kind in ("int", "float"):
        fix = [f"Здесь уже {what}, а .{attr}() есть только у текста. Число переводят из текста один раз - сразу "
               "после input(); дальше с ним как с числом."]
    elif attr == "split" and kind == "list":
        fix = ["Здесь уже список (split сделан раньше). Второй раз делить не нужно - иди по нему for x in ...:"]
    else:
        fix = [f"Здесь лежит {what}, а у него нет .{attr}. Посмотри, что на самом деле кладётся в эту переменную "
               "(часто это не то поле записи или не та переменная)."]
    return title, fix


def json_in_code(text):
    """json.load / json.dump в самом коде - не в комментарии и не в строке (docstring «после json.load» - не JSON)."""
    try:
        names = [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline)
                 if t.type not in (tokenize.COMMENT, tokenize.STRING)]
    except Exception:
        return bool(re.search(r"\bjson\.(load|dump)", text))
    return any(a == "json" and b == "." and c.startswith(("load", "dump")) for a, b, c in zip(names, names[1:], names[2:]))


def uses_json(ctx=None, unit=None):
    """Программа сохраняет данные через json (лекция 19.12: «Persistenz mit JSON»), а не pickle. С unit - только эта
    ячейка (модуль): подсказка про ключи-строки уместна там, где json.load правда вызывается."""
    if unit is not None and getattr(unit, "source", None):
        return json_in_code(unit.source)
    units = [ctx["prog"]] + list(ctx["mods"].values()) if ctx else []
    texts = [u.source for u in units if getattr(u, "source", None)] or ["\n".join(v) for v in SOURCES.values()]
    return any(json_in_code(t) for t in texts)


def load_try_lines(json_mode):
    """Устойчивая загрузка: нет файла - пустые данные, испорчен - сообщение и пустые данные."""
    if json_mode:
        return ["    try:", "        with open(filename, \"r\", encoding=\"utf-8\") as f:",
                "            data = json.load(f)", "    except FileNotFoundError:", "        return {}",
                "    except json.JSONDecodeError:", "        print(\"Datei beschädigt, starte mit leeren Daten\")",
                "        return {}"]
    return ["    try:", "        with open(filename, \"rb\") as f:", "            data = pickle.load(f)",
            "    except FileNotFoundError:", "        return {}", "    except Exception:",
            "        print(\"Datei beschädigt, starte mit leeren Daten\")", "        return {}"]


def runtime_finding(ctx, scenario, err, tmp):
    last = err.splitlines()[-1]
    etype, _, emsg = last.partition(": ")
    etype = etype.strip()
    file, line, func = ctx["prog"].file, 0, ""
    for m in FRAME.finditer(err):
        path = m.group(1)
        if not os.path.isabs(path):
            path = os.path.join(tmp, path)
        if os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(os.path.abspath(tmp)) and \
                os.path.basename(path) != "_check_runner.py":
            base = os.path.basename(path)
            file = ctx["prog"].file if base == "_check_program.py" else base
            line, func = int(m.group(2)), m.group(3).strip()
    short = etype.split(".")[-1]
    title, fix = f"программа падает: {short}", []
    before = after = mix_node = None
    mix = type_mix_fix(file, line, emsg) if short == "TypeError" and line else None
    why = (f"Проверка сама прошла {scenario} - и программа упала в этой строке. Python пишет: {last}"
           if scenario.startswith("пункт") else f"Запуск-проверка ({scenario}): программа упала здесь. Python пишет: {last}")
    if short in ("UnpicklingError", "JSONDecodeError") or (short == "EOFError" and "Ran out of input" in emsg) or \
            (short in ("UnicodeDecodeError", "ValueError", "KeyError", "IndexError", "TypeError")
             and "load" in func.lower()):
        title = "загрузка падает на испорченном или пустом файле данных"
        fix = ["Оберни загрузку в try и лови любую ошибку файла (Exception):"] + load_try_lines(uses_json(ctx))
    elif short == "FileNotFoundError":
        title = "при первом запуске файла данных ещё нет - и программа падает"
        fix = ["Загрузку оберни в try и на FileNotFoundError верни пустые данные:", "    except FileNotFoundError:",
               "        return {}"]
    elif short == "NameError":
        found = re.findall("'(.+?)'", emsg)
        title = f"имя {found[0] if found else ''} не задано"
        fix = ["Задай это имя перед использованием или исправь опечатку (смотри похожие имена выше в программе)."]
    elif short == "IndexError" and line and "[0]" in source_line(file, line) and \
            uses_requests([ctx["prog"]] + list(ctx["mods"].values())):
        title = "сайт ответил пустым списком, а [0] берут без проверки"
        fix = ["На код, которого сайт не знает (например XYZ), API НБУ отвечает пустым списком [] - это не ошибка "
               "сайта, а обычный ответ. Перед [0] проверь, что список не пустой:",
               "    if len(data) == 0:", "        return None",
               "(data - то, что вернул answer.json(); вместо None - то, что у тебя значит «курса нет».)"]
    elif mix:
        title, fix, before, after, mix_node = mix
    elif short in ("AttributeError", "TypeError") and "NoneType" in emsg and none_on_purpose(ctx, file, line):
        name, fname = none_on_purpose(ctx, file, line)
        title = f"в {name} None: так {fname} отвечает, когда значения нет, - а считают с ним без проверки"
        fix = [f"{fname} нарочно возвращает None (например, курса нет). Сначала проверь {name}, потом считай:",
               f"    if {name} is None:", "        ...  # что делать без значения (сообщение)", "    else:",
               "        ...  # здесь считай и печатай"]
    elif short in ("AttributeError", "TypeError") and "NoneType" in emsg:
        title = "в переменной None: функция ничего не вернула"
        fix = ["Чаще всего это загрузка: в конце load-функции нет return data. Допиши return с данными в конце "
               "функции, чей результат используется в этой строке."]
    elif short == "AttributeError":
        title, fix = attribute_hint(emsg)
    elif short == "TypeError" and "JSON serializable" in emsg:
        title = "json.dump не умеет сохранять такие данные"
        fix = [cap(hint_for(etype, emsg)) + ".", f"Python пишет: {emsg}"]
    elif short == "KeyError" and re.fullmatch(r"\d+", emsg.strip()) and uses_json(ctx):
        title = f"нет ключа {emsg.strip()}: после json.load ключи-номера - строки"
        fix = ["JSON хранит ключи словаря только строками: после перезапуска запись лежит под "
               f"\"{emsg.strip()}\", а ищут {emsg.strip()}. Сразу после json.load верни ключам int:",
               "    data = {int(k): v for k, v in data.items()}"]
    elif short == "TypeError" and ("positional argument" in emsg or "takes" in emsg):
        title = "функцию вызвали не с тем числом значений"
        fix = [f"Python пишет: {emsg}. Сравни вызов со строкой def этой функции и передай все значения по порядку."]
    elif short == "TypeError":
        title = "действие с данными не того типа"
        fix = ["Чаще всего это текст из input() там, где нужно число: переведи его read_int(...) или int(...). "
               f"Python пишет: {emsg}"]
    elif short == "ValueError" and "unpack" in emsg:
        title = "слева от = столько переменных, сколько функция не возвращает"
        fix = ["Например, programs, students = load_data(...) ждёт ДВА значения, а функция вернула одно (или словарь). "
               "Сделай одинаково во всех return (и в except тоже): return programs, students."]
    elif short == "RecursionError":
        title = "функция вызывает сама себя без конца"
        fix = ["Не вызывай main() (или пункт меню) изнутри функции: возврат в меню - это просто конец функции."]
    else:
        fix = [cap(ERROR_HINTS.get(short, f"Python пишет: {last}. Посмотри строку и переменные в ней.")) + "."]
    for f in FOUND:
        if f["file"] == file and line in f["lines"] and f["sign"] in ("✗", "!"):
            f["sign"], f["level"] = "✗", min(f["level"], 2)
            if "Запуск-проверка это подтвердила" not in f["why"]:
                f["why"] = (f["why"] + " " if f["why"] else "") + f"Запуск-проверка это подтвердила ({scenario})."
            return
    level = 5 if ("испорч" in scenario or "пуст" in scenario) else 2
    add(level, "✗", file, line, title, fix, why, kind="runtime", key=f"runtime:{file}:{line}:{short}", node=mix_node,
        before=before, after=after)

# ============================================================== обход меню: каждый пункт с подобранными ответами
WALK_RUNNER = r"""
import builtins, json, os, re, runpy, sys

PLAN = json.loads(os.environ["CHECK_PLAN"])
LOG = {"inputs": [], "kinds": [], "prompts": [], "marks": [], "stuck": None, "item": None}
OUT = []


class Tee:
    def __init__(self, stream):
        self.stream = stream

    def write(self, text):
        OUT.append(text)
        return self.stream.write(text)

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


sys.stdout = Tee(sys.stdout)
CHOICES = list(PLAN["choices"])
KNOWN = list(PLAN["known"])
STATE = {"count": 0, "last": None, "repeat": 0, "menu": PLAN["menu_prompt"], "item": None}
RANGE = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*(?:-|–|bis|до|\.\.\.?)\s*(-?\d+(?:[.,]\d+)?)")
RULES = [tuple(r) for r in PLAN["rules"]]
LADDER = ["1", "Test", "2", "j", "a, b", "2.0", "101", "5", "0", "n", "y", "ja"]
NOTFOUND = re.compile(r"gibt es nicht|nicht gefunden|nicht vorhanden|unbekannt|existiert nicht|не найден|нет такого|"
                      r"такого .{0,20}нет|не существует|not found|does not exist|doesn't exist|unknown")
OPTIONS = re.compile(r"(?:vorhanden|verfügbar|möglich|erlaubt|zur auswahl|доступн\w*|есть|варианты|available|valid)"
                     r"\s*:\s*([^\n]+)", re.I)
LOG["options"] = {}
STATE_POS = {"pos": 0, "prompt": None}
ANSWERS = PLAN.get("answers", {})


def harvest():
    text = "".join(OUT)[STATE_POS["pos"]:]
    if STATE_POS["prompt"] and NOTFOUND.search(text.lower()):
        m = OPTIONS.search(text)
        if m:
            opts = [o.strip(" .") for o in re.split(r",|;|\|", m.group(1)) if o.strip(" .")]
            if opts:
                LOG["options"][STATE_POS["prompt"].strip()] = opts[:5]


def kind_of(prompt):
    low = prompt.lower()
    for kind, pattern in RULES:
        if re.search(pattern, low):
            return kind
    return "other"


def candidates(prompt):
    kind = kind_of(prompt)
    low = prompt.lower()
    out = []
    m = RANGE.search(low)
    if m and kind not in ("number", "fraction", "yesno", "list"):
        a, b = (float(x.replace(",", ".")) for x in m.groups())
        mid = (a + b) / 2
        if "." in m.group(1) or "," in m.group(1):
            out.append(f"{mid:.1f}")
        else:
            out.append(str(int(mid)))
        out.append(m.group(1).replace(",", "."))
    if kind == "yesno":
        out += ["j" if "j/" in low or "ja" in low else "y" if "y/" in low or "yes" in low else "да"]
    elif kind == "list":
        out += ["a, b"]
    elif kind == "fraction":
        out += ["1/2", "3/4"]
    elif kind == "year":
        out += ["2024"]
    elif kind == "number":
        if STATE["item"] in PLAN["add_keys"]:
            fresh = max([int(x) for x in KNOWN if str(x).isdigit()] + [100]) + 1
            out += [str(fresh), "1"]
        else:
            out += [str(x) for x in KNOWN] + ["1", "101"]
    elif kind == "currency":           # сначала знакомый код, во второй раз - код, которого сайт не знает
        order = ["EUR", "XYZ", "usd", "PLN"]
        n = sum(1 for k in LOG["kinds"] if k == "currency") % len(order)
        out += order[n:] + order[:n]
    elif kind == "count":
        out += ["5", "1"]
    elif kind == "money":
        out += ["100", "10.5"]
    elif kind == "grade":
        out += ["2.0", "2"]
    elif kind == "int":
        out += ["20", "5"]
    elif kind == "other":
        out += ["Test"]
    elif kind == "text":
        person = re.match(r"^\s*(name|vorname|nachname|vor- und nachname|имя|фамилия|фио|ваше имя|dein name|"
                          r"name des (studenten|studierenden|mieters|teilnehmers|kunden|mitglieds))\s*[:?]?\s*$", low)
        out += ["Anna Test" if person else "Test"]
    out += [x for x in LADDER if x not in out]
    return kind, out


def fake_input(prompt=""):
    prompt = str(prompt)
    harvest()
    sys.stdout.write(prompt)
    STATE["count"] += 1
    if STATE["count"] > PLAN["limit"]:
        LOG["stuck"] = {"prompt": prompt, "why": "limit", "item": STATE["item"]}
        raise SystemExit(97)
    menu = STATE["menu"]
    is_menu = (menu is not None and prompt.strip() == menu.strip()) or (menu is None and STATE["count"] == 1)
    if menu is None and STATE["count"] == 1:
        STATE["menu"] = prompt
    if is_menu:
        if CHOICES:
            answer = CHOICES.pop(0)
            STATE["item"] = answer
        elif PLAN["exit"] is not None:
            answer = PLAN["exit"]
            STATE["item"] = "exit"
        else:
            raise EOFError("EOF when reading a line")
        LOG["marks"].append([answer, len("".join(OUT))])
        STATE["last"], STATE["repeat"] = None, 0
        kind = "menu"
    else:
        if STATE["item"] == "exit" and STATE["count"] > PLAN["limit"] - 5:
            raise EOFError("EOF when reading a line")
        STATE["repeat"] = STATE["repeat"] + 1 if prompt == STATE["last"] else 0
        STATE["last"] = prompt
        kind, cands = candidates(prompt)
        if prompt.strip() in ANSWERS:
            cands = [ANSWERS[prompt.strip()]] + [c for c in cands if c != ANSWERS[prompt.strip()]]
        if STATE["repeat"] >= 8:
            LOG["stuck"] = {"prompt": prompt, "why": "repeat", "item": STATE["item"],
                            "tried": cands[:8]}
            raise SystemExit(97)
        answer = cands[min(STATE["repeat"], len(cands) - 1)]
    if kind == "number" and answer.isdigit() and answer not in KNOWN:
        KNOWN.append(answer)
    LOG["inputs"].append(answer)
    LOG["kinds"].append(kind)
    LOG["prompts"].append(prompt)
    LOG["item"] = STATE["item"]
    sys.stdout.write(answer + "\n")
    STATE_POS["pos"] = len("".join(OUT))
    STATE_POS["prompt"] = None if kind == "menu" else prompt
    return answer


builtins.input = fake_input
try:
    runpy.run_path(os.path.abspath("_check_program.py"), run_name="__main__")
finally:
    harvest()
    LOG["out_len"] = len("".join(OUT))
    with open("_check_log.json", "w", encoding="utf-8") as f:
        json.dump(LOG, f, ensure_ascii=False)
"""


PROMPT_RULES = [
    ("yesno", r"\(j/n\)|\(y/n\)|ja/nein|yes/no|\(д/н\)|да/нет|\(ja/nein\)"),
    ("currency", r"валют|währung|currency|devise"),
    ("list", r"komma|запят|comma|getrennt|через ,"),
    ("fraction", r"bruch|z/n|дроб"),
    ("year", r"\bjahr\b|\bгод\b|\byear\b"),
    ("number", r"nummer|номер|\bnr\b|matrikel|\bid\b|kennung"),
    ("count", r"anzahl|plätze|platz|мест|teilnehmer|kapazit|количеств|personen|stück|menge|wie viele|сколько"),
    ("money", r"betrag|preis|eur\b|€|miete|сумм|цен|kosten|gehalt|guthaben"),
    ("grade", r"\bnote\b|оценк|bewertung|punkte|балл"),
    ("int", r"возраст|\balter\b|\bage\b|dauer|минут|minut|stunde|час|kilometer|\bкм\b|процент|prozent|"
            r"рейтинг|rating|stufe|уровень|level|zahl|число|wert|значени|größe|размер|höhe|высот|breite|ширин|länge|"
            r"длин|gewicht|вес"),
    ("text", r"name|имя|titel|назван|raum|аудитор|thema|тем|text|wofür|ort|wohnung|studiengang|fach|beschreib|"
             r"bezeichn|stadt|город|kategor|vorname|nachname|e-mail|адрес|adresse|kurs|курс|tag\b|день"),
]
RANGE_RE = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*(?:-|–|bis|до|\.\.\.?)\s*(-?\d+(?:[.,]\d+)?)")
PERSON_RE = re.compile(r"^\s*(name|vorname|nachname|vor- und nachname|имя|фамилия|фио|ваше имя|dein name|"
                       r"name des (studenten|studierenden|mieters|teilnehmers|kunden|mitglieds))\s*[:?]?\s*$")


def cell_candidates(prompt):
    """Ответы на вопрос ячейки - по словам вопроса. Неизвестный вопрос - сначала число: в лабах это чаще всего оно."""
    low = prompt.lower()
    kind = next((k for k, pattern in PROMPT_RULES if re.search(pattern, low)), "other")
    out = []
    m = RANGE_RE.search(low)
    if m and kind not in ("number", "fraction", "yesno", "list"):
        a, b = (float(x.replace(",", ".")) for x in m.groups())
        out.append(f"{(a + b) / 2:.1f}" if "." in m.group(1) or "," in m.group(1) else str(int((a + b) / 2)))
    out += {"yesno": ["j" if "j/" in low or "ja" in low else "y" if "y/" in low or "yes" in low else "да"],
            "list": ["a, b"], "fraction": ["1/2", "3/4"], "year": ["2024"], "number": ["1", "101"],
            "count": ["5", "1"], "money": ["100", "10.5"], "grade": ["2.0", "2"], "int": ["20", "5"],
            "text": ["Anna Test" if PERSON_RE.match(low) else "Test"], "other": ["5", "Test"]}[kind]
    return out + [x for x in ("1", "2", "Test", "a, b", "j", "0") if x not in out]


def cell_answerer(limit=25):
    """Функция-ответчик для run_code: отвечает на вопросы по их тексту, не больше limit раз."""
    state = {"n": 0, "last": None, "rep": 0}
    given = []

    def answer(prompt):
        state["n"] += 1
        if state["n"] > limit:
            return None
        state["rep"] = state["rep"] + 1 if prompt == state["last"] else 0
        state["last"] = prompt
        cands = cell_candidates(prompt)
        if state["rep"] >= len(cands):
            return None
        given.append(cands[state["rep"]])
        return cands[state["rep"]]
    answer.given = given
    return answer


def menu_plan(ctx):
    """Главное меню программы: вопрос меню, пункты (ключ, подпись, вид), ключ выхода. None, если меню нет."""
    prog = ctx["prog"]
    best = None
    for fn in list(prog.funcs.values()) + [prog.tree]:
        for loop in [n for n in ast.walk(fn) if isinstance(n, ast.While)]:
            groups = {}
            for node in ast.walk(loop):
                if not isinstance(node, ast.If):
                    continue
                if is_choice_test(node.test):
                    groups.setdefault(node.test.left.id, []).append((node.test.comparators[0].value, node))
                else:
                    keys = in_test_keys(node.test)
                    if keys:
                        groups.setdefault(node.test.left.id, []).extend((k, node) for k in keys)
            for var_name, keys in groups.items():
                seen, uniq = set(), []
                for k, node in keys:
                    if str(k) not in seen and re.fullmatch(r"\w{1,2}", str(k)):
                        seen.add(str(k))
                        uniq.append((k, node))
                digits = sum(1 for k, _ in uniq if str(k).isdigit())
                score = (digits >= 2, digits, len(uniq), getattr(fn, "name", "") == "main")
                if best is None or score > best[3]:
                    best = (fn, uniq, var_name, score)
    if best is None or len(best[1]) < 2:
        return None
    best = best[:3]
    fn, keys, var = best
    prompt = None
    scope = fn if isinstance(fn, ast.FunctionDef) else prog.tree
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == var for t in n.targets):
            for c in ast.walk(n.value):
                if isinstance(c, ast.Call) and (call_name(c) == "input" or call_name(c).split(".")[-1].startswith("read")) \
                        and c.args:
                    a = c.args[0]
                    if isinstance(a, ast.Constant) and isinstance(a.value, str):
                        prompt = a.value
                    break
            if prompt is not None:
                break
    exit_key = None
    items = []
    texts = [c.value for c in ast.walk(prog.tree) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
    for value, node in keys:
        key = str(value)
        if has_exit(node.body) and exit_key is None:
            exit_key = key
            continue
        label = None
        for t in texts:
            m = re.search(r"(?:^|\n|\|)\s*(" + re.escape(key) + r"\s*[-–:)][^\n|]*)", t)
            if m:
                label = m.group(1).strip()
                break
        called = [call_name(c) for c in ast.walk(ast.Module(body=node.body, type_ignores=[]))
                  if isinstance(c, ast.Call)]
        words = ((label or "") + " " + " ".join(called)).lower()
        model = next((mdl for ws, mdl in MENU_WORDS if any(w in words for w in ws)), None)
        items.append({"key": key, "label": label or f"пункт {key}", "model": model})
    if not items:
        return None
    for it in items:                                     # «все записи» - лучший пункт для проверки перезапуска
        if it["model"] == "menu_overview" and re.search(r"alle|übersicht|liste|все|обзор|список", it["label"].lower()):
            it["all"] = True
    return {"prompt": prompt, "items": items, "exit": exit_key}


def walk_once(tmp, plan, choices, known, add_keys, answers=None, offline=False):
    """Один запуск в общей временной папке: пункты choices по очереди, потом выход. offline - интернета нет."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               CHECK_OFFLINE="1" if offline else "0",
               CHECK_PLAN=json.dumps({"menu_prompt": plan["prompt"], "choices": choices, "exit": plan["exit"],
                                      "known": known, "add_keys": add_keys, "limit": 60,
                                      "answers": answers or {}, "rules": PROMPT_RULES}))
    log_path = os.path.join(tmp, "_check_log.json")
    if os.path.exists(log_path):
        os.remove(log_path)
    try:
        r = subprocess.run([sys.executable, "_check_runner.py"], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=10, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, None
    log = None
    try:
        with open(log_path, encoding="utf-8") as f:
            log = json.load(f)
    except (OSError, ValueError):
        pass
    return r, log


def item_text(item):
    return item["label"] if item["label"].startswith("пункт ") else f"пункт «{item['label']}»"


def data_hints(prog):
    """Из начальных данных в коде: номера записей (ключи-числа словарей) и слова из списков внутри записей."""
    numbers, words = [], []
    for node in ast.walk(prog.tree):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, int) and not isinstance(k.value, bool) and \
                        k.value > 0 and str(k.value) not in numbers:
                    numbers.append(str(k.value))
                if isinstance(v, (ast.List, ast.Set, ast.Tuple)):
                    for e in v.elts:
                        if isinstance(e, ast.Constant) and isinstance(e.value, str) and e.value.strip() and \
                                e.value not in words:
                            words.append(e.value)
    return numbers[:6], words[:6]


def walk_menu(ctx):
    """Каждый пункт меню - отдельным запуском с подобранными ответами; потом перезапуск: запись не пропала?
    Для пунктов с вопросами ещё два запуска: со словом из данных (чтобы цикл по записям что-то нашёл) и с номером,
    которого нет (программа не должна падать)."""
    plan = menu_plan(ctx)
    if plan is None:
        return
    prog = ctx["prog"]
    items = plan["items"]
    by_key = {it["key"]: it for it in items}
    adds = [it for it in items if it["model"] == "menu_new"]
    shows = sorted([it for it in items if it["model"] == "menu_overview"], key=lambda it: not it.get("all"))[:1]
    last = [it for it in items if it["model"] in ("menu_delete", "menu_cancel")]
    middle = [it for it in items if it not in adds and it not in shows and it not in last]
    numbers, words = data_hints(prog)
    tmp = tempfile.mkdtemp(prefix="check_walk_")
    known, texts, ok, bad, learned = list(numbers), [], [], set(), {}
    started = time.time()
    lang_ru = any(re.search(r"[А-Яа-я]", c.value) for c in ast.walk(prog.tree)
                  if isinstance(c, ast.Constant) and isinstance(c.value, str))
    try:
        for name in os.listdir(ctx["folder"]):
            if name.endswith(".py") and name not in SELF_NAMES:
                shutil.copy(os.path.join(ctx["folder"], name), os.path.join(tmp, name))
        with open(os.path.join(tmp, "_check_program.py"), "w", encoding="utf-8") as f:
            f.write(prog.source)
        with open(os.path.join(tmp, "_check_runner.py"), "w", encoding="utf-8") as f:
            f.write(WALK_RUNNER)
        net = uses_requests([prog] + list(ctx["mods"].values()))
        if net:
            fake_requests_package(tmp)
        add_keys = [it["key"] for it in adds]
        queue = []
        if adds:
            queue.append({"items": adds + adds + shows, "kind": "add"})
        if adds and shows:
            queue.append({"items": shows, "kind": "reload"})
        queue += [{"items": [it], "kind": "item"} for it in (shows if not adds else []) + middle + last]
        # сначала каждый пункт без записей (файла данных ещё нет): деление на 0, max([]) и т. п.
        queue = [{"items": [it], "kind": "empty"} for it in shows + middle + last] + queue
        baseline = None
        while queue:
            run = queue.pop(0)
            if time.time() - started > WALK_SECONDS:
                NOTES.append(f"(Обход меню остановил через {WALK_SECONDS} секунд - пунктов много.)")
                break
            chosen = run["items"]
            if any(it["key"] in bad for it in chosen):
                continue
            if run["kind"] == "empty":           # каждый такой запуск - без файла данных
                for name in os.listdir(tmp):
                    if not name.endswith(".py") and not name.startswith("_check_"):
                        path = os.path.join(tmp, name)
                        if os.path.isfile(path):
                            os.remove(path)
            answers = dict(learned)
            answers.update(run.get("answers", {}))
            r, log = walk_once(tmp, plan, [it["key"] for it in chosen], known, add_keys, answers)
            fresh = {k: v[0] for k, v in ((log or {}).get("options") or {}).items() if k not in learned}
            if fresh and r is not None and r.returncode == 0 and run["kind"] != "probe":
                learned.update(fresh)           # программа сама назвала допустимые значения - пробуем их
                answers.update(fresh)
                r, log = walk_once(tmp, plan, [it["key"] for it in chosen], known, add_keys, answers)
            current = by_key.get((log or {}).get("item") or "", chosen[-1])
            inputs = (log or {}).get("inputs", [])
            shown_inputs = ", ".join(inputs[:8]) + (" ..." if len(inputs) > 8 else "")
            if r is None:
                it = current
                bad.add(it["key"])
                add(2, "✗", prog.file, 0, f"{item_text(it)} не заканчивается - похоже, бесконечный цикл",
                    ["Проверь while в функции этого пункта: переменная из условия должна меняться в цикле, а в "
                     "while True нужен break или return, когда ответ правильный."],
                    f"Обход меню (ввод: {shown_inputs}): за 10 секунд пункт не закончился.", kind="walkhang",
                    key=f"walkhang:{it['key']}")
                continue
            err = r.stderr.strip()
            if r.returncode == 97 and log and log.get("stuck"):
                st = log["stuck"]
                it = by_key.get(str(st.get("item")), current)
                if run["kind"] in ("probe", "empty"):
                    continue
                bad.add(it["key"])
                if (plan["prompt"] and st["prompt"].strip() == plan["prompt"].strip()) or \
                        any(f.get("kind") == "walkstuck" for f in FOUND):
                    continue
                add(5, "!", prog.file, 0, f"{item_text(it)}: программа снова и снова спрашивает «{st['prompt'].strip()}»",
                    [f"Я пробовал ответы: {', '.join(st.get('tried', [])[:6])}. Если правильный ответ - другой, всё в "
                     "порядке. Если нет - проверь условие, по которому вопрос повторяется."],
                    kind="walkstuck", key=f"walkstuck:{it['key']}")
                continue
            crashed = r.returncode != 0 and err and not (err.splitlines()[-1].startswith("EOFError") and
                                                         "EOF when reading a line" in err.splitlines()[-1])
            if crashed and run["kind"] == "probe":
                probe_finding(ctx, current, run["prompt"], err, tmp, lang_ru, shown_inputs)
                continue
            if crashed and run["kind"] == "empty":
                bad.add(current["key"])
                asked = list(zip((log or {}).get("kinds", []), (log or {}).get("prompts", [])))
                num_prompt = next((pr for k, pr in asked if k == "number"), None)
                if num_prompt and err.splitlines()[-1].startswith("KeyError"):
                    probe_finding(ctx, current, num_prompt.strip(), err, tmp, lang_ru, shown_inputs)
                    continue                    # номера нет среди записей - та же ошибка, что с номером 9999
                runtime_finding(ctx, f"{item_text(current)}, когда записей ещё нет" +
                                (f" (ввод: {shown_inputs})" if inputs else ""), err, tmp)
                continue
            if run["kind"] == "empty":
                continue
            if crashed:
                bad.add(current["key"])
                if current in ok:
                    ok.remove(current)
                runtime_finding(ctx, f"{item_text(current)}, ввод: {shown_inputs}", err, tmp)
                continue
            for it in chosen:
                if it["key"] not in bad and it not in ok:
                    ok.append(it)
            out = r.stdout
            marks = (log or {}).get("marks", [])
            for kind, value in zip((log or {}).get("kinds", []), inputs):
                if kind == "number" and value not in known and value.isdigit():
                    known.append(value)
                if kind == "text" and value not in texts:
                    texts.append(value)
            for x in re.findall(r"(?m)^\s*(\d{1,6})\b", out):
                if x not in known and int(x) > 0 and x not in [m[0] for m in marks]:
                    known.append(x)
            if run["kind"] == "add":
                show_at = [i for i, m in enumerate(marks) if shows and m[0] == shows[0]["key"]]
                if show_at:
                    i = show_at[-1]
                    segment_out = out[marks[i][1]:marks[i + 1][1]] if i + 1 < len(marks) else out[marks[i][1]:]
                    baseline = [t for t in texts if t in segment_out]
            if run["kind"] == "reload" and baseline:
                if not any(t in out for t in baseline):
                    confirm = [f for f in FOUND if f.get("kind") in ("startok", "loadret", "noreturn", "unused")]
                    if confirm:
                        f = confirm[0]
                        f["why"] = (f["why"] + " " if f["why"] else "") + \
                            "Обход меню это подтвердил: после перезапуска добавленная запись пропала."
                    else:
                        add(3, "✗", prog.file, 0, f"после перезапуска запись пропала: в пункте «{shows[0]['label']}» "
                            f"нет «{baseline[0]}», добавленного в пункте «{adds[0]['label']}»",
                            (["Сохраняешь в JSON: после загрузки ключи-номера стали строками (\"1001\" вместо 1001), "
                              "поэтому запись не находится. Сразу после json.load верни ключам int:",
                              "    data = {int(k): v for k, v in data.items()}"] if uses_json(ctx) and json_int_keys(ctx) is not None
                             else []) +
                            ["Проверь по цепочке: после изменения вызывается save? load в конце возвращает прочитанное "
                             "(return data)? проверка данных (data_ok) принимает то, что ты сам сохранил?"],
                            "Лектор так и проверяет: добавляет запись, закрывает программу, открывает снова.",
                            kind="persist", key="persist")
                else:
                    PASSED.append(f"перезапуск: запись из пункта «{adds[0]['label']}» видна в пункте "
                                  f"«{shows[0]['label']}» после повторного запуска")
            if run["kind"] == "item":
                it = chosen[0]
                asked = list(zip((log or {}).get("kinds", []), (log or {}).get("prompts", [])))
                text_prompt = next((pr for k, pr in asked if k in ("text", "other")), None)
                num_prompt = next((pr for k, pr in asked if k == "number"), None)
                if text_prompt and words:
                    queue.insert(0, {"items": [it], "kind": "data", "answers": {text_prompt.strip(): words[0]}})
                if num_prompt:
                    queue.append({"items": [it], "kind": "probe", "prompt": num_prompt.strip(),
                                  "answers": {num_prompt.strip(): "9999"}})
        if ok:
            PASSED.append("пункты меню с обычными ответами не падают: " + ", ".join(it["key"] for it in ok) +
                          " (ответы подбирала проверка)")
        if net:                         # как на КР: интернета нет - пункты с запросами не должны падать
            calm = []
            for it in shows + middle:
                if time.time() - started > WALK_SECONDS + 20:
                    break
                r, log = walk_once(tmp, plan, [it["key"]], known, add_keys, dict(learned), offline=True)
                if r is None:
                    continue
                err = r.stderr.strip()
                if r.returncode != 0 and err and not err.splitlines()[-1].startswith("EOFError"):
                    runtime_finding(ctx, f"{item_text(it)} без интернета", err, tmp)
                else:
                    calm.append(it["key"])
            if calm:
                PASSED.append("без интернета не падают пункты " + ", ".join(calm))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def probe_finding(ctx, item, prompt, err, tmp, lang_ru, shown_inputs):
    """Пункт падает, если ввести номер, которого нет: нужна проверка if number not in ... ."""
    last = err.splitlines()[-1]
    file, line = ctx["prog"].file, 0
    for m in FRAME.finditer(err):
        path = m.group(1) if os.path.isabs(m.group(1)) else os.path.join(tmp, m.group(1))
        if os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(os.path.abspath(tmp)) and \
                os.path.basename(path) != "_check_runner.py":
            base = os.path.basename(path)
            file = ctx["prog"].file if base == "_check_program.py" else base
            line = int(m.group(2))
    code = source_line(file, line) if line else ""
    m = re.search(r"(\w+)\[(\w+)\]", code)
    data, key = (m.group(1), m.group(2)) if m else ("data", "number")
    pad = " " * (len(code) - len(code.lstrip()))
    loop = re.search(r"\bwhile\b|\bfor\b", "".join(source_line(file, k) for k in range(max(1, line - 15), line)))
    message = "Такого номера нет" if lang_ru else "Diese Nummer gibt es nicht"
    missing = last.split(": ", 1)[1].strip() if last.startswith("KeyError: ") else "9999"
    add(5, "✗", file, line, f"{item_text(item)} падает, если ввести номер, которого нет ({missing})",
        [f"Перед тем как брать запись {data}[{key}], проверь номер:", f"    {pad}if {key} not in {data}:",
         f"    {pad}    print(\"{message}\")", f"    {pad}    return" if not loop else f"    {pad}    continue",
         "(return - если это функция пункта меню; если код прямо в цикле меню - continue.)"],
        f"Проверка ввела номер, которого нет (ввод: {shown_inputs}). Python пишет: {last}. На КР лектор всегда "
        "пробует неправильный номер.", kind="probe", key=f"probe:{item['key']}")
# ============================================================== лист лабы: чужой код, протокол, список, который меняют (лаба 12)
EVERY = []                      # все ячейки файла, и когда проверяют одну: комментарии к задаче бывают в соседней ячейке
TEXT_CHANGERS = {"upper", "lower", "strip", "lstrip", "rstrip", "title", "capitalize", "replace"}
LIST_CHANGERS = {"sort", "reverse", "append", "remove", "pop", "insert", "clear", "extend"}


def lab_key(profile):
    return next((k for k, v in PROFILES.items() if v is profile), "")


def bare_body(fn):
    """Тело функции без docstring: его и типы в заголовке студент пишет свои."""
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and \
            isinstance(body[0].value.value, str):
        body = body[1:]
    return body


HEAD_OF = {ast.If: ("test",), ast.While: ("test",), ast.For: ("target", "iter")}


def code_changes(mine, given):
    """Чем операторы mine отличаются от данных в листе: [(мой узел или None, узел листа или None)]. У if, for и while
    отдельно сравниваются строка с условием и то, что внутри."""
    out = []
    a, b = [ast.dump(x) for x in mine], [ast.dump(x) for x in given]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        left, right = mine[i1:i2], given[j1:j2]
        if len(left) != len(right):
            out += [(m, None) for m in left] + [(None, g) for g in right]
            continue
        for m, g in zip(left, right):
            if type(m) is type(g) and type(m) in HEAD_OF:
                if any(ast.dump(getattr(m, f)) != ast.dump(getattr(g, f)) for f in HEAD_OF[type(m)]):
                    out.append((m, g))
                out += code_changes(m.body, g.body) + code_changes(m.orelse, g.orelse)
            else:
                out.append((m, g))
    return out


def given_task(unit):
    """Задача листа для этой ячейки, если в ней есть чужой код, который менять нельзя."""
    task = task_for(unit, PROFILE[0]) if PROFILE[0] is not None and unit.cell else None
    return task if task and task.get("given") else None


def as_given(unit, fn, task):
    """Функция такая же, как в листе (docstring, типы и комментарии не считаются)."""
    text = (task or {}).get("given", {}).get(fn.name)
    if not text:
        return False
    origin = ast.parse(text).body[0]
    return params_of(fn) == params_of(origin) and not code_changes(bare_body(fn), bare_body(origin))


def check_given_code(unit):
    """Чужой код из листа изменён, а менять его нельзя (лаба 12: у heron вместо return -1 - текст): что вернуть как было."""
    task = given_task(unit)
    for name, text in (task or {}).get("given", {}).items():
        fn = unit.funcs.get(name)
        if fn is None or is_empty(fn):
            continue
        origin, rows = ast.parse(text).body[0], text.split("\n")
        changes = code_changes(bare_body(fn), bare_body(origin))
        renamed = params_of(fn) != params_of(origin)
        if not changes and not renamed:
            continue
        codes = (task.get("explore") or {}).get("codes") or []
        tail = f"А что значат ответы {word_list(codes)}, напиши словами: в протоколе и в «Результат» спецификации." if codes else \
            "Ошибку коллеги не исправляют, а описывают комментарием под тестами." if task.get("bugs") else ""
        pairs = [(m, g) for m, g in changes if m is not None and g is not None]
        single = len(pairs) == len(changes) and all(
            type(m) in HEAD_OF or m.lineno == m.end_lineno and g.lineno == g.end_lineno for m, g in pairs)
        extra = [m for m, g in changes if g is None]
        before = after = None
        if renamed:
            fix = [f"В листе параметры называются {', '.join(params_of(origin))} - верни эти имена и код под ними:"] + \
                ["    " + rows[0].rstrip()]
        elif single and len(pairs) == 1:
            m, g = pairs[0]
            before, after = source_line(unit.file, m.lineno).strip(), rows[g.lineno - 1].strip()
            fix = ["Верни строку, как на листе:"]
        elif single and len(pairs) <= 6:
            fix = [f"Верни {len(pairs)} {plural(len(pairs), 'строку', 'строки', 'строк')}, как на листе:"] + \
                [f"    {rows[g.lineno - 1].strip()}   # строка {m.lineno}" for m, g in pairs]
        elif len(extra) == len(changes):
            a, b = extra[0].lineno, extra[-1].end_lineno
            where = f"строку {a}" if a == b else f"строки {a}-{b}"
            fix = [f"На листе этого в функции нет - удали {where}:"] + \
                ["    " + x.rstrip() for x in (source_line(unit.file, n) for n in range(a, b + 1)) if x.strip()][:6]
        else:
            first = min(g.lineno for g in bare_body(origin))
            fix = ["Скопируй код с листа заново, а свои типы в заголовке и docstring оставь:"] + \
                ["    " + x.rstrip() for x in rows[first - 1:]]
        lost = sorted({n for m, g in changes if m is None for n in range(g.lineno, g.end_lineno + 1)})
        if len(lost) and all(m is None for m, g in changes) and not renamed:      # ещё копирует
            add(2, "✗", unit.file, fn.end_lineno, f"{name} скопирована с листа не полностью",
                [f"Не хватает {plural(len(lost), 'строки', 'строк', 'строк')} - допиши, как на листе:"] +
                ["    " + rows[n - 1].rstrip() for n in lost], "Эту функцию берут с листа без изменений.", kind="givencode",
                key=f"givencode:{unit.cell}:{name}")
            continue
        spot = next((m.lineno for m, g in changes if m is not None), fn.lineno)
        if tail and after is None:
            fix.append(tail)
        elif tail:
            fix[0] = tail + " " + fix[0]
        add(2, "✗", unit.file, spot, f"код {name} изменён, а по листу его менять нельзя", fix,
            "Эту функцию написал коллега: её изучают и описывают такой, какая она есть.", kind="givencode",
            key=f"givencode:{unit.cell}:{name}", before=before, after=after)


def word_list(items):
    """-1, -2 и -3"""
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " и " + items[-1]


def explored_crash(unit, r, what):
    """Вызов чужой функции упал или завис, а лист как раз просит найти такой вход (лаба 12: heron(10, "")). Вызов - в
    комментарий, иначе по F5 файл останавливается на нём. Находка сделана - True."""
    task = given_task(unit)
    e = next((e for e in reversed(r.get("calls", [])) if not e["done"] or e["raised"]), None)
    if not task or "explore" not in task or e is None:
        return False
    first = next((x for x in r["calls"] if x["name"] in task["given"] and x["top"] == e["top"] and
                  (not x["done"] or x["raised"])), None)
    fn = unit.funcs.get(first["name"]) if first else None
    if fn is None or not as_given(unit, fn, task):
        return False
    stmt = next((st for st in unit.tree.body if st.lineno <= first["top"] <= st.end_lineno), None)
    if stmt is None or isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
        return False
    line = source_line(unit.file, stmt.lineno)
    ready = stmt.lineno == stmt.end_lineno and isinstance(stmt, (ast.Expr, ast.Assign))
    end = "не заканчивает работу" if what is None else f"падает: {what}"
    note = f"{first['call']} -> {'не заканчивается' if what is None else what}"
    add(2, "✗", unit.file, stmt.lineno, f"{first['call']} {end}, и файл дальше не идёт",
        ["Сам вход удачный: лист просит найти такой, на котором функция падает или зависает. Запиши его в протокол, а вызов "
         "сделай комментарием: иначе по F5 файл останавливается здесь, и ячейки ниже не запускаются" + (":" if ready else ".")],
        kind="cellrun", key=f"cellrun:{unit.cell}:{stmt.lineno}", before=line.strip() if ready else None,
        after=f"# {note}" if ready else None)
    FOUND[:] = [f for f in FOUND if not (f["kind"] == "lost" and f["file"] == unit.file and f["line"] == stmt.lineno)]
    return True


# ------------------------------------------------ протокол запусков в комментариях
RESULT_WORD = r"(?:->|=>|→|вернул\w*|верн[её]т\w*|возвраща\w*|да[её]т|выда[её]т|получ\w+|выходит|равен\w*|равно)"
TWIN_LETTER = {"x": "[xх]", "a": "[aа]", "c": "[cс]", "e": "[eе]", "o": "[oо]", "p": "[pр]", "y": "[yу]"}


def comment_blocks(unit):
    """Комментарии ячейки, подряд идущие строки - вместе: [(номер первой строки, текст без решёток)]."""
    out, last = [], None
    for n, line in enumerate(unit.source.split("\n"), 1):
        note = code_and_comment(line)[1].lstrip("#").rstrip()
        if not note.strip() or note.lstrip().startswith("%%"):
            continue
        if last is not None and last == n - 1:
            out[-1][1].append(note)
        else:
            out.append((n, [note]))
        last = n
    return [(n, "\n".join(rows)) for n, rows in out]


def protocol_claims(fn, text):
    """Что в комментарии сказано про ответ функции: [(аргументы, число как записано, место в тексте)]. Две формы:
    «heron(9, 2) -> 3.0» и «если х = 10, а s = 2, то получается 3.0» (х бывает и русской)."""
    out = []
    for m in re.finditer(rf"\b{fn.name}\s*\(([^()\n]*)\)\s*(?:{RESULT_WORD}|=)\s*(-?\d+(?:\.\d+)?|\"[^\"\n]*\"|None\b)", text):
        try:
            out.append((ast.literal_eval(f"({m.group(1)},)"), m.group(2), m.start(2)))
        except (ValueError, SyntaxError):
            continue
    names = params_of(fn)
    for part in re.finditer(r"[^\n](?:[^\n]|\n(?!\s*\n))*?(?=\.\s|\.?$|\n\s*\n|\Z)", text):
        piece, values, end = part.group(0), [], 0
        for p in names:
            mask = "".join(TWIN_LETTER.get(ch, re.escape(ch)) for ch in p)
            m = re.search(rf"(?<![\w]){mask}\s*=\s*(-?\d+(?:\.\d+)?|\"[^\"\n]*\"|'[^'\n]*'|None|True|False)", piece)
            if m is None:
                break
            values.append(ast.literal_eval(m.group(1)))
            end = max(end, m.end())
        else:
            m = re.search(rf"{RESULT_WORD}\D{{0,12}}?(-?\d+(?:\.\d+)?)", piece[end:]) if names else None
            if m is not None:
                out.append((tuple(values), m.group(1), part.start() + end + m.start(1)))
    return out


def run_with(unit, sandbox, fn, args):
    """Ответ функции на этих аргументах: (значение, None) или (None, что случилось)."""
    ns, _ = fresh_namespace(unit, sandbox)
    if ns is None or fn.name not in ns:
        return None, ""
    r = run_code(lambda: ns[fn.name](*copy.deepcopy(args)), {}, sandbox, files={unit.path}, limit=60000,
                 trace_file=unit.path, calls=[])
    if r["error"]:
        return None, f"падает: {r['error'][0]}"
    return (None, "не заканчивается") if r["limit"] else (r["value"], None)


def check_protocol(sandbox, profile):
    """Лаба 11 (3a) и лаба 12 (3a): протокол запусков чужой функции - есть ли он, настоящие ли в нём ответы, объяснены
    ли коды ошибок."""
    for task in profile["tasks"]:
        if "explore" not in task:
            continue
        units = [u for u in EVERY if u.tree is not None and u.cell and task_for(u, profile) is task and
                 any(n in u.funcs for n in task["given"])]
        if not units:
            continue
        blocks = [(u, n, text) for u in units for n, text in comment_blocks(u)]
        name = next(iter(task["given"]))
        home = next(u for u in units if name in u.funcs)
        spot = home.funcs[name].end_lineno
        sample = f"    # {task['explore']['sample']}"
        if sum(len(re.findall(r"\w+", text)) for _, _, text in blocks) < 4:
            add(5, "✗", home.file, spot, f"нет протокола запусков {name}",
                [f"Лист просит вызвать {name} на разных входах и записать комментариями: {task['explore']['what']}. Сначала "
                 "запусти, потом запиши то, что увидел, например:", sample],
                "Без протокола пункт a) не засчитают.", kind="protocol", key=f"protocol:{name}")
            continue
        wrong = False
        for u, n, text in blocks:
            fn = u.funcs.get(name) or home.funcs[name]
            if not as_given(u if name in u.funcs else home, fn, task):
                continue
            for args, shown, at in protocol_claims(fn, text):
                if len(args) != len(params_of(fn)):
                    continue
                value, trouble = run_with(u if name in u.funcs else home, sandbox, fn, args)
                if shown[0] in "N\"":
                    if trouble is None and value == ast.literal_eval(shown):
                        continue
                else:
                    digits = len(shown.split(".")[1]) if "." in shown else 0
                    if trouble is None and isinstance(value, (int, float)) and not isinstance(value, bool) and \
                            abs(round(value, max(digits, 1)) - float(shown)) < 0.0000001:
                        continue
                if trouble == "":
                    continue
                call = f"{name}({', '.join(repr(a) for a in args)})"
                real = trouble if trouble else f"возвращает {value!r}"
                add(4, "✗", u.file, n + text[:at].count("\n"), f"в протоколе неверный ответ: {call} {real}, а записано {shown}",
                    [f"Запусти print({call}) и запиши то, что увидишь. Потом проверь, что ты из этого понял: вывод мог "
                     "измениться."], "Протокол - это настоящие ответы функции, а не то, чего ты ждёшь.", kind="protocol",
                    key=f"protocol:{name}:{call}")
                wrong = True
        said = " ".join(text for _, _, text in blocks) + " " + \
            " ".join(ast.get_docstring(u.funcs[name]) or "" for u in units if name in u.funcs)
        said = re.sub(r"минус\s+(?=\d)", "-", re.sub(r"[–—−]\s*(?=\d)", "-", said))
        lost = [c for c in task["explore"]["codes"] if not re.search(rf"(?<![\w.]){re.escape(c)}(?![\w.]*\d)", said)]
        if lost and not wrong:
            one = len(lost) == 1
            add(5, "✗", home.file, spot, f"в протоколе ничего нет про {'ответ' if one else 'ответы'} {word_list(lost)}",
                [f"Лист просит выяснить, что {'он означает' if one else 'они означают'}. Посмотри на if в начале {name}, вызови "
                 f"её так, чтобы она вернула {word_list(lost)}, и запиши комментарием, как здесь:", sample],
                kind="protocol", key=f"protocol:{name}")


# ------------------------------------------------ функция должна изменить сам список (или не трогать его)
def index_loops(fn):
    """Циклы по списку-параметру: [(цикл, имя списка, имя номера или None, имя элемента или None)]."""
    params, out = set(params_of(fn)), []
    for loop in own_statements(fn):
        if not isinstance(loop, ast.For):
            continue
        it, t = loop.iter, loop.target
        name = call_name(it) if isinstance(it, ast.Call) else None
        if name == "range" and it.args and isinstance(t, ast.Name):
            last = it.args[1] if len(it.args) > 1 else it.args[0]
            xs = last.args[0] if isinstance(last, ast.Call) and call_name(last) == "len" and last.args else None
            if isinstance(xs, ast.Name) and xs.id in params:
                out.append((loop, xs.id, t.id, None))
        elif name == "enumerate" and it.args and isinstance(it.args[0], ast.Name) and it.args[0].id in params and \
                isinstance(t, ast.Tuple) and len(t.elts) == 2 and all(isinstance(x, ast.Name) for x in t.elts):
            out.append((loop, it.args[0].id, t.elts[0].id, t.elts[1].id))
        elif isinstance(it, ast.Name) and it.id in params and isinstance(t, ast.Name):
            out.append((loop, it.id, None, t.id))
    return sorted(out, key=lambda x: x[0].lineno)


def writes_to(fn, xs):
    """Операторы, которые кладут что-то в список xs по номеру: xs[i] = ..."""
    return [n for n in own_statements(fn) if isinstance(n, (ast.Assign, ast.AugAssign)) and any(
        isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == xs
        for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))]


def is_element(node, xs, i, item):
    return isinstance(node, ast.Name) and node.id == item or i is not None and isinstance(node, ast.Subscript) and \
        isinstance(node.value, ast.Name) and node.value.id == xs and isinstance(node.slice, ast.Name) and node.slice.id == i


def lost_element(unit, fn):
    """Новое значение элемента посчитано, а в сам список не записано (лаба 12: word = text[i].upper() - и всё). Находка:
    {line, title, fix, before, after, node} или None."""
    for loop, xs, i, item in index_loops(fn):
        if writes_to(fn, xs):
            continue
        inner = sorted((n for st in loop.body for n in ast.walk(st) if isinstance(n, (ast.Assign, ast.Expr))),
                       key=lambda n: n.lineno)
        for st in inner:
            value = st.value
            if st.lineno != st.end_lineno or not any(is_element(n, xs, i, item) for n in ast.walk(value)) or \
                    is_element(value, xs, i, item):
                continue
            line = source_line(unit.file, st.lineno)
            pad = " " * indent_of(line)
            seg = segment(unit, value)
            if isinstance(st, ast.Expr):
                if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and
                        value.func.attr in TEXT_CHANGERS and is_element(value.func.value, xs, i, item)):
                    continue
                title = f"{value.func.attr}() возвращает новое слово, а строка {st.lineno} его выбрасывает"
                if i is not None:
                    return {"line": st.lineno, "title": title, "node": value, "before": line.strip(),
                            "after": f"{xs}[{i}] = {seg}",
                            "fix": [f"Само слово в списке {xs} от этого не меняется. Запиши новое на его место:"]}
                name = item
            else:
                if len(st.targets) != 1 or not isinstance(st.targets[0], ast.Name):
                    continue
                name = st.targets[0].id
                used = [n for n in own_statements(fn) if isinstance(n, ast.Name) and n.id == name and
                        isinstance(n.ctx, ast.Load) and not (st.lineno == n.lineno) and
                        inside(n, unit.parent, (ast.Compare,)) is None]
                if used:
                    continue                            # слово складывают в другой список, печатают - это другой случай
                title = f"{name} посчитан, но в список {xs} не записан"
            if i is None or name == item:               # for word in words: word = word.upper()
                rows = [f"for i in range(len({xs})):", f"    {xs}[i] = " + re.sub(rf"\b{re.escape(item)}\b", f"{xs}[i]", seg)]
                return {"line": st.lineno, "title": f"{item} - отдельная переменная, а список {xs} остаётся прежним",
                        "node": st, "before": None, "after": None,
                        "fix": [f"for {item} in {xs}: кладёт в {item} одно слово. Новое слово попадает в {item}, а в список - "
                                "нет. Пройди по номерам и записывай в сам список:"] + ["    " + x for x in rows]}
            guard = next((n for n in own_statements(fn) if isinstance(n, ast.If) and loop.lineno < n.lineno and
                          n.end_lineno <= loop.end_lineno and name in names_loaded(n.test) and
                          any(is_element(x, xs, i, item) for x in ast.walk(n.test))), None)
            put = f"{xs}[{i}] = {name}"
            if guard is not None:                       # if word != words[i]: count += 1 - записать там же
                deep = " " * indent_of(source_line(unit.file, guard.body[0].lineno))
                rows = [source_line(unit.file, guard.lineno).rstrip(), deep + put] + \
                    [source_line(unit.file, n).rstrip() for n in range(guard.body[0].lineno, guard.body[-1].end_lineno + 1)]
                text = f"{name} - отдельная переменная: от неё список не меняется. Запиши её в {xs} под этим же if:"
            else:
                rows = [line.rstrip(), pad + put]
                text = f"{name} - отдельная переменная: от неё список не меняется. Допиши под ней строку, которая кладёт новое " \
                       "слово на место старого:"
            return {"line": st.lineno, "title": title, "node": st.targets[0], "before": None, "after": None,
                    "fix": [text] + ["    " + x for x in rows]}
    return None


def replaced_list(unit, fn, xs):
    """words = new, words = [w.upper() for w in words]: имя получает другой список, а переданный остаётся прежним."""
    st = next((n for n in own_statements(fn) if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == xs for t in n.targets)), None)
    if st is None:
        return None
    return {"line": st.lineno, "title": f"{xs} = ... не меняет список, который передали", "node": st.targets[0], "before": None,
            "after": None, "fix": [f"Эта строка даёт имени {xs} другой список, а тот, что передали в функцию, остаётся прежним. "
                                   f"Записывай в сам список, по номеру: {xs}[i] = ... в цикле for i in range(len({xs}))."]}


def changed_list(unit, fn, xs):
    """Функция меняет переданный список, а по листу он должен остаться прежним: numbers.sort()."""
    twins = {t.id: a for a in own_statements(fn) if isinstance(a, ast.Assign) and isinstance(a.value, ast.Name) and
             a.value.id == xs for t in a.targets if isinstance(t, ast.Name)}
    for n in sorted((n for n in own_statements(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)),
                    key=lambda n: n.lineno):
        base = n.func.value
        if not isinstance(base, ast.Name) or n.func.attr not in LIST_CHANGERS or base.id != xs and base.id not in twins:
            continue
        line = source_line(unit.file, n.lineno)
        if base.id in twins:                            # ordered = numbers; ordered.sort() - это тот же список
            a = twins[base.id]
            row = source_line(unit.file, a.lineno)
            return {"line": a.lineno, "title": f"{base.id} и {xs} - это один и тот же список, а не копия", "node": a,
                    "before": row.strip(), "after": (row[:char_col(row, a.value.col_offset)] + f"{xs}.copy()" +
                                                     row[char_col(row, a.value.end_col_offset):]).strip(),
                    "fix": [f"Поэтому {base.id}.{n.func.attr}() (строка {n.lineno}) меняет и {xs}, который передали в функцию. "
                            "Возьми копию:"]}
        up = unit.parent.get(n)
        if n.func.attr == "sort" and isinstance(up, ast.Expr) and up.lineno == up.end_lineno:
            more = "".join(", " + segment(unit, k.value) if k.arg is None else f", {k.arg}={segment(unit, k.value)}"
                           for k in n.keywords)
            return {"line": n.lineno, "title": f"{xs}.sort() меняет список, который передали в функцию", "node": n,
                    "before": line.strip(), "after": f"{xs} = sorted({xs}{more})",
                    "fix": [f"sort() переставляет числа в самом списке. sorted({xs}) собирает новый, а старый не трогает:"]}
        return {"line": n.lineno, "title": f"{fn.name} меняет список, который ей передали", "node": n, "before": None,
                "after": None, "fix": [f"{xs}.{n.func.attr}(...) меняет сам переданный список. Работай с копией: в начале "
                                       f"функции {xs} = {xs}.copy()."]}
    st = min(writes_to(fn, xs), key=lambda n: n.lineno, default=None)
    if st is None:
        return None
    return {"line": st.lineno, "title": f"{fn.name} меняет список, который ей передали", "node": st, "before": None, "after": None,
            "fix": [f"{segment(unit, st)} записывает прямо в переданный список. Работай с копией: в начале функции "
                    f"{xs} = {xs}.copy()."]}


def state_fix(unit, fn, want, now, was, value, name):
    """После вызова список не такой, как по листу: что с этим сделать. want, now и was - по листу, сейчас и до вызова;
    value - ответ функции; name - как список называется в вызове."""
    lists = [p for p in params_of(fn)]
    xs = next((x for _, x, _, _ in index_loops(fn)), lists[0] if lists else name)
    if same_answer(was, want):                          # median: список должен остаться прежним
        return next((made for p in lists for made in [changed_list(unit, fn, p)] if made), None)
    if not same_answer(now, was):
        return None                                     # список меняется, но не так - сверка «по листу / у тебя» понятнее
    made = lost_element(unit, fn) or next((m for p in lists for m in [replaced_list(unit, fn, p)] if m), None)
    if made is None and isinstance(value, list) and same_answer(value, want):
        ret = next((r for r in own_statements(fn) if isinstance(r, ast.Return) and r.value is not None), None)
        made = {"line": ret.lineno if ret is not None else fn.lineno, "node": ret, "before": None, "after": None,
                "title": f"{fn.name} собирает новый список, а {xs} остаётся прежним",
                "fix": [f"По листу слова меняются прямо в {xs}, а вернуть нужно число. Новый список не нужен: записывай по "
                        f"номеру, {xs}[i] = ..., в цикле for i in range(len({xs}))."]}
    return made


# ------------------------------------------------ счётчик и условие
def counters(fn):
    """count += 1 в цикле, и этот count функция возвращает: [(строка счётчика, цикл, if над ним или None)]."""
    back = {r.value.id for r in own_statements(fn) if isinstance(r, ast.Return) and isinstance(r.value, ast.Name)}
    out = []
    for loop in own_statements(fn):
        if not isinstance(loop, (ast.For, ast.While)):
            continue
        stack = [(st, None) for st in loop.body]
        while stack:
            st, guard = stack.pop(0)
            if isinstance(st, ast.AugAssign) and isinstance(st.op, ast.Add) and isinstance(st.target, ast.Name) and \
                    st.target.id in back and isinstance(st.value, ast.Constant) and st.value.value == 1:
                out.append((st, loop, guard))
            elif isinstance(st, ast.If):
                stack = [(x, st) for x in st.body + st.orelse] + stack
    return out


def counter_fix(unit, fn, r, want):
    """Счётчик считает всех подряд или сравнивает слово уже после записи (лаба 12): находка или None."""
    value = r["value"]
    if type(value) is not int or type(want) is not int:
        return None
    sizes = {len(a) for a in r.get("argv", []) if isinstance(a, (list, tuple, dict, str))}
    for ret in own_statements(fn):
        v = ret.value if isinstance(ret, ast.Return) else None
        if isinstance(v, ast.Call) and call_name(v) == "len" and v.args and isinstance(v.args[0], ast.Name) and \
                v.args[0].id in params_of(fn) and value in sizes and want < value:
            return {"line": ret.lineno, "title": f"{segment(unit, v)} - это все слова подряд, а нужно не все", "node": v,
                    "before": None, "after": None,
                    "fix": [f"По листу здесь {want}, а всего в списке {value}. Заведи счётчик: count = 0 до цикла, а внутри цикла под "
                            "нужным if - count += 1. В конце return count."]}
    grows = {n.target.id for n in own_statements(fn) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
    loop = next((n for n in sorted((x for x in own_statements(fn) if isinstance(x, (ast.For, ast.While))),
                                   key=lambda x: x.lineno)), None)
    for ret in own_statements(fn):
        c = ret.value.id if isinstance(ret, ast.Return) and isinstance(ret.value, ast.Name) else None
        sets = [a.value for a in own_statements(fn) if isinstance(a, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == c for t in a.targets)]
        if c and loop is not None and c not in grows and sets and all(isinstance(v, ast.Constant) for v in sets) and \
                value == sets[-1].value and want > value:
            return {"line": loop.lineno, "title": f"{c} так и остаётся {value}: в цикле он не растёт", "node": loop,
                    "before": None, "after": None,
                    "fix": [f"Допиши внутрь цикла {c} += 1 - под if, который отбирает нужное."]}
    for st, loop, guard in counters(fn):
        c = st.target.id
        spot = next(((x, i, item) for lp, x, i, item in index_loops(fn) if lp is loop), None)
        xs, i, item = spot if spot else (None, None, None)
        store = next((w for w in writes_to(fn, xs) if loop.lineno < w.lineno <= loop.end_lineno and isinstance(w, ast.Assign) and
                      isinstance(w.value, ast.Name)), None) if xs and i else None
        ready = []
        if store is not None and guard in (None, inside(st, unit.parent, (ast.If,))):
            pad = " " * indent_of(source_line(unit.file, store.lineno)) if store in loop.body else ""
            ready = [f"{pad}if {store.value.id} != {xs}[{i}]:", f"{pad}    {xs}[{i}] = {store.value.id}", f"{pad}    {c} += 1"]
        if guard is None and value in sizes and want < value:
            fix = [f"{c} растёт на каждом круге цикла, поэтому вышло {value} - столько слов в списке. По листу считают только "
                   "изменившиеся, а это видно, пока новое слово ещё не записано в список:" if ready else
                   f"{c} растёт на каждом круге цикла, поэтому вышло {value} - столько всего в списке, а по листу {want}. Поставь "
                   f"над {c} += 1 нужный if."] + ["    " + x for x in ready]
            return {"line": st.lineno, "title": f"{c} считает все слова подряд, а нужно не все" if ready else
                    f"{c} считает всё подряд, а нужно не всё", "node": st, "before": None, "after": None, "fix": fix}
        if guard is not None and store is not None and store in loop.body and guard in loop.body and \
                loop.body.index(store) < loop.body.index(guard) and store.value.id in names_loaded(guard.test) and \
                any(is_element(n, xs, i, item) for n in ast.walk(guard.test)):
            return {"line": guard.lineno, "title": f"сравнение стоит после записи: {store.value.id} и {xs}[{i}] уже одинаковые",
                    "node": guard.test, "before": None, "after": None,
                    "fix": [f"В строке {store.lineno} новое слово уже легло в список, поэтому условие никогда не верно. Сначала "
                            "сравни, потом запиши:"] + ["    " + x for x in ready]}
    return None


def turned_test(unit, sandbox, fn, calls):
    """Если с условием наоборот все вызовы листа сходятся - вернёт (if, было, стало), иначе None."""
    hits = []
    for k, node in enumerate(ast.walk(fn)):
        if not isinstance(node, ast.If) or node.test.lineno != node.test.end_lineno:
            continue
        twin = copy.deepcopy(fn)
        test = list(ast.walk(twin))[k].test
        flip = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            new = test.operand
        elif isinstance(test, ast.Compare) and len(test.ops) == 1 and type(test.ops[0]) in flip:
            new = ast.Compare(left=test.left, ops=[flip[type(test.ops[0])]()], comparators=test.comparators)
        elif isinstance(test, (ast.Name, ast.Call, ast.Attribute)):
            new = ast.UnaryOp(op=ast.Not(), operand=test)
        else:
            continue
        list(ast.walk(twin))[k].test = new
        ast.fix_missing_locations(twin)
        res = run_sheet_calls(unit, sandbox, calls, twin)
        if res and all(good for _, f, _, _, good, _ in res if f is fn):
            hits.append((node, unparse(new)))
    if len(hits) != 1:
        return None
    node, new = hits[0]
    line = source_line(unit.file, node.lineno)
    a, b = char_col(line, node.test.col_offset), char_col(line, node.test.end_col_offset)
    return node, line.strip(), (line[:a] + new.replace("'", '"') + line[b:]).strip()


def sorted_first(unit, sandbox, fn, text, want):
    """Ответ верный, если список заранее упорядочить: значит, внутри функции его не упорядочили (лаба 12, медиана). Имя
    параметра и упорядоченный список или None."""
    try:
        args = [ast.literal_eval(a) for a in ast.parse(text, mode="eval").body.args]
    except (ValueError, AttributeError, SyntaxError):
        return None
    for k, a in enumerate(args):
        if isinstance(a, list) and len(a) > 1 and all(isinstance(x, (int, float)) for x in a) and a != sorted(a) and \
                k < len(params_of(fn)):
            value, trouble = run_with(unit, sandbox, fn, args[:k] + [sorted(a)] + args[k + 1:])
            if trouble is None and same_answer(value, want):
                return params_of(fn)[k], sorted(a)
    return None


# ------------------------------------------------ падения, у которых есть точная причина
def float_index_fix(unit, line_no):
    """list indices must be integers ... not float: номер посчитан через / (лаба 12: half = len(ordered) / 2)."""
    nodes = [n for n in ast.walk(unit.tree) if isinstance(n, ast.Subscript) and n.lineno <= line_no <= n.end_lineno]
    fn = next((f for f in functions_in(unit.tree) if f.lineno <= line_no <= f.end_lineno), None)
    scope = own_statements(fn) if fn is not None else scope_nodes(unit, unit.tree)
    for n in nodes:
        spots = [(x, line_no) for x in ast.walk(n.slice) if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Div)]
        for name in names_loaded(n.slice):
            for a in scope:
                if isinstance(a, ast.Assign) and a.lineno < line_no and any(
                        isinstance(t, ast.Name) and t.id == name for t in a.targets):
                    spots += [(x, a.lineno) for x in ast.walk(a.value) if isinstance(x, ast.BinOp) and
                              isinstance(x.op, ast.Div)]
        for x, row in spots:
            line = source_line(unit.file, row)
            a, b = char_col(line, x.left.end_col_offset), char_col(line, x.right.col_offset)
            if x.left.end_lineno == x.right.lineno == row and "/" in line[a:b]:
                return row, line.strip(), (line[:a] + line[a:b].replace("/", "//", 1) + line[b:]).strip(), x
    return None


def empty_argument(unit, r):
    """Функция упала на пустом списке: (вызов, имя параметра) или None."""
    e = next((e for e in reversed(r.get("calls", [])) if e["name"] in unit.funcs and (not e["done"] or e["raised"])), None)
    if e is None:
        return None
    names = params_of(unit.funcs[e["name"]])
    return next(((e["call"], p, e["name"]) for p, v in zip(names, e.get("vals", [])) if v in ("[]", "{}", "()", "''")), None)


def argument_told(unit, line_no):
    """Функция упала, потому что ей передали не то, и про этот вызов уже сказано (строка из input вместо списка)."""
    fn = next((f for f in unit.funcs.values() if f.lineno <= line_no <= f.end_lineno), None)
    return fn is not None and any(f["kind"] in ("unsplit", "sheetvalue") and f["file"] == unit.file and
                                  f["key"].startswith(f"{f['kind']}:{fn.name}:") for f in FOUND)


ORDINAL = ("", "первое", "второе", "третье", "четвёртое", "пятое", "шестое", "седьмое")


def last_call(unit, r, line_no):
    """Запись вызова функции, в которой упала строка line_no, и сама функция: (функция, запись) или (None, None)."""
    fn = next((f for f in unit.funcs.values() if f.lineno <= (line_no or 0) <= f.end_lineno), None)
    e = next((e for e in reversed(r.get("calls", [])) if fn is not None and e["name"] == fn.name and
              (not e["done"] or e["raised"])), None)
    return (fn, e) if e is not None else (None, None)


def past_the_end(unit, r, line_no):
    """Номер за концом: points[i + 1] на последнем круге или a[3] в векторе из трёх чисел (номера начинаются с 0)."""
    fn, e = last_call(unit, r, line_no)
    if fn is None:
        return None
    for loop, xs, i, _ in index_loops(fn):
        if not (loop.lineno <= line_no <= loop.end_lineno) or i is None or call_name(loop.iter) != "range":
            continue
        for n in ast.walk(loop):
            s = n.slice if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == xs else None
            if isinstance(s, ast.BinOp) and isinstance(s.op, ast.Add) and isinstance(s.left, ast.Name) and s.left.id == i and \
                    isinstance(s.right, ast.Constant) and s.right.value == 1 and n.lineno <= line_no <= n.end_lineno:
                last = loop.iter.args[1] if len(loop.iter.args) > 1 else loop.iter.args[0]
                line = source_line(unit.file, loop.lineno)
                b = char_col(line, last.end_col_offset)
                return loop.lineno, f"на последнем круге {xs}[{i} + 1] уже за концом списка", \
                    [f"{i} доходит до последнего номера, а следующего за ним элемента нет. Соседних пар на одну меньше, чем "
                     "элементов:"], line.strip(), (line[:b] + " - 1" + line[b:]).strip(), last
    names = params_of(fn)
    for n in sorted((n for n in ast.walk(fn) if isinstance(n, ast.Subscript) and n.lineno <= line_no <= n.end_lineno and
                     isinstance(n.value, ast.Name) and n.value.id in names and isinstance(n.slice, ast.Constant) and
                     type(n.slice.value) is int), key=lambda n: n.col_offset):
        p, k = n.value.id, n.slice.value
        try:
            size = len(ast.literal_eval(e["vals"][names.index(p)]))
        except (ValueError, SyntaxError, IndexError, TypeError):
            continue
        if not 0 < size <= k < len(ORDINAL) - 1:
            continue
        line = source_line(unit.file, n.lineno)
        spots = [x for x in ast.walk(fn) if isinstance(x, ast.Subscript) and x.lineno == x.end_lineno == n.lineno and
                 isinstance(x.value, ast.Name) and x.value.id in names and isinstance(x.slice, ast.Constant)]
        before = after = None
        if spots and all(type(x.slice.value) is int and 1 <= x.slice.value <= size for x in spots):       # считал с единицы
            fixed = line
            for x in sorted(spots, key=lambda x: -x.slice.col_offset):
                fixed = fixed[:char_col(line, x.slice.col_offset)] + str(x.slice.value - 1) + \
                    fixed[char_col(line, x.slice.end_col_offset):]
            before, after = line.strip(), fixed.strip()
        return n.lineno, f"{p}[{k}] нет: в {p} всего {size} {plural(size, 'элемент', 'элемента', 'элементов')}", \
            [f"Номера начинаются с 0: первое число - {p}[0], {ORDINAL[size]} - {p}[{size - 1}]" +
             (". Все номера в этой строке на один больше, чем нужно:" if after else ".")], before, after, n
    return None


def next_element(unit, line_no):
    """for p in points: distance(p, p + 1) - p это сама точка, а не номер."""
    for loop in ast.walk(unit.tree):
        if isinstance(loop, ast.For) and loop.lineno <= line_no <= loop.end_lineno and isinstance(loop.target, ast.Name) and \
                isinstance(loop.iter, ast.Name):
            p, xs = loop.target.id, loop.iter.id
            n = next((n for n in ast.walk(loop) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and
                      isinstance(n.left, ast.Name) and n.left.id == p and n.lineno == line_no), None)
            if n is not None:
                return line_no, f"{p} + 1 - это не следующий элемент списка", \
                    [f"В {p} лежит сам элемент {xs}, а не его номер. Чтобы взять соседа, пройди по номерам: "
                     f"for i in range(len({xs}) - 1): - тогда текущий - {xs}[i], следующий - {xs}[i + 1]."], None, None, n
    return None


def raw_text(unit, r, line_no):
    """(x1, y1) = p, а в p строка "0 0": её ещё не разобрали (или разбирают пустую строку - конец ввода)."""
    fn, e = last_call(unit, r, line_no)
    if fn is None:
        return None
    types = declared_types(unit.file, fn)[0]
    for k, (p, v) in enumerate(zip(params_of(fn), e.get("vals", []))):
        if v == "''":                                       # parse_point("") - пустая строка кончает ввод
            call = next((c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and call_name(c) == fn.name and k < len(c.args)
                         and isinstance(c.args[k], ast.Name)), None)
            text = c.args[k].id if (c := call) is not None else "text"
            test = next((n for n in ast.walk(unit.tree) if isinstance(n, ast.If) and call is not None and
                         unparse(n.test) in (f"{text} == ''", f"not {text}")), None)
            where = f" Подними строки {test.lineno}-{test.end_lineno} выше строки {call.lineno}." if test is not None and \
                test.lineno > call.lineno else ""
            return (call.lineno if call is not None else line_no), f"в {fn.name} пришла пустая строка", \
                [f"Пустая строка - это конец ввода, разбирать в ней нечего. Сначала проверь if {text} == \"\": break, и только потом "
                 f"вызывай {fn.name}({text}).{where}"], None, None, call
        if v[:1] not in "'\"" or k < len(types) and types[k] and sig_kind(types[k]) == "str":
            continue
        maker = next((g for g in unit.funcs.values() if g is not fn and sig_kind(declared_types(unit.file, g)[1] or "") == "tuple"
                      and (declared_types(unit.file, g)[0] or [None])[0] and
                      sig_kind(declared_types(unit.file, g)[0][0]) == "str"), None)
        if maker is None:
            continue
        adds = [c for c in ast.walk(unit.tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and
                c.func.attr == "append" and len(c.args) == 1 and isinstance(c.args[0], ast.Name) and c.lineno == c.end_lineno and
                inside(c, unit.parent, (ast.FunctionDef,)) is None]
        before = after = None
        row = line_no
        if len(adds) == 1:
            row, line, a = adds[0].lineno, source_line(unit.file, adds[0].lineno), adds[0].args[0]
            before = line.strip()
            after = (line[:char_col(line, a.col_offset)] + f"{maker.name}({a.id})" + line[char_col(line, a.end_col_offset):]).strip()
        return row, f"в {fn.name} пришла строка {v}, а не числа", \
            [f"Строку, которую ввёл пользователь, ещё не разобрали. Это делает {maker.name}" + (":" if after else ".")], before, \
            after, adds[0].args[0] if after else None
    return None


# ------------------------------------------------ в функцию приходит готовый кортеж, а она разбирает строку (лаба 11, add_book)
READY = {"tuple": "кортеж", "list": "список", "dict": "словарь"}
CUTS = ("split", "partition", "splitlines")


def ready_value(unit, r, emsg):
    """'tuple' object has no attribute 'split': метод текста вызвали у готового кортежа. (функция, куда он пришёл; узел: вызов
    функции-разборщика или x.split; имя переменной; вид; разборщик или None) или None."""
    m = re.match(r"'(tuple|list|dict)' object has no attribute '(\w+)'", emsg)
    chain = [(n, at) for n, at in r.get("chain", []) if n in unit.funcs]
    if m is None or not hasattr(str, m.group(2)) or not chain:
        return None
    inner, at = unit.funcs[chain[-1][0]], chain[-1][1]
    spot = next((n for n in ast.walk(inner) if isinstance(n, ast.Attribute) and n.attr == m.group(2) and isinstance(n.value, ast.Name) and
                 n.lineno <= at <= n.end_lineno), None)
    if spot is None:
        return None
    if len(chain) > 1 and spot.value.id in params_of(inner) and spot.attr in CUTS:
        fn, k = unit.funcs[chain[-2][0]], params_of(inner).index(spot.value.id)
        call = next((c for c in own_statements(fn) if isinstance(c, ast.Call) and call_name(c) == inner.name and k < len(c.args) and
                     isinstance(c.args[k], ast.Name) and c.lineno <= chain[-2][1] <= c.end_lineno), None)
        if call is not None and call.args[k].id in params_of(fn):
            return fn, call, call.args[k].id, m.group(1), inner
    return inner, spot, spot.value.id, m.group(1), None


def put_in_line(unit, node, text):
    """Строка, где вместо узла node стоит text."""
    line = source_line(unit.file, node.lineno)
    return line[:char_col(line, node.col_offset)] + text + line[char_col(line, node.end_col_offset):]


def text_maker(unit, fn, kind):
    """Функция ячейки, которая делает из строки такое значение (parse_book: str -> tuple), или None."""
    for g in unit.funcs.values():
        types, ret = declared_types(unit.file, g)
        if g is not fn and ret == kind and types[:1] == ["str"]:
            return g
    return None


def is_text(scope, node, line_no, depth=0):
    """Видно ли из кода, что это текст: input(...), .strip() и другие методы текста, переменная с таким значением."""
    if isinstance(node, ast.Call):
        return is_input_call(node) or isinstance(node.func, ast.Attribute) and node.func.attr in (
            "strip", "lower", "upper", "title", "capitalize", "replace", "lstrip", "rstrip")
    if isinstance(node, ast.Name) and depth < 3:
        last = max((a for a in own_statements(scope) if isinstance(a, ast.Assign) and a.lineno < line_no and any(
            isinstance(t, ast.Name) and t.id == node.id for t in a.targets)), key=lambda a: a.lineno, default=None)
        return last is not None and is_text(scope, last.value, last.lineno, depth + 1)
    return isinstance(node, ast.JoinedStr) or isinstance(node, ast.Constant) and isinstance(node.value, str)


def text_calls(unit, fn, k):
    """Вызовы fn в программе, где k-й аргумент - ещё не разобранный текст: [(узел вызова, узел аргумента)]."""
    out = []
    for scope in functions_in(unit.tree) + [unit.tree]:
        if scope is fn or getattr(scope, "name", "").startswith("test"):
            continue
        for c in own_statements(scope):
            if isinstance(c, ast.Call) and call_name(c) == fn.name and k < len(c.args) and c.args[k].lineno == c.args[k].end_lineno and \
                    is_text(scope, c.args[k], c.lineno):
                out.append((c, c.args[k]))
    return sorted(out, key=lambda x: x[0].lineno)


def parts_by_number(name, value):
    """book[0] - "мастер и маргарита", book[1] - "Булгаков" ... - что под каким номером в значении с листа."""
    shown = [f"{name}[{i}] - {short_repr(v, 24)}" for i, v in enumerate(value[:4])]
    return ", ".join(shown) + (" ..." if len(value) > 4 else "")


def element_fix(unit, sandbox, fn, node, size, calls):
    """b.lower() у целой книги: с каким номером (b[0].lower()) все вызовы листа для fn сходятся - номер или None."""
    if node.lineno != node.end_lineno:
        return None
    for i in range(min(size, 6)):
        rows = [source_line(unit.file, n) for n in range(fn.lineno, fn.end_lineno + 1)]
        rows[node.lineno - fn.lineno] = put_in_line(unit, node.value, f"{node.value.id}[{i}]")
        made = parsed_function(rows)
        res = run_sheet_calls(unit, sandbox, calls, made) if made is not None else None
        if res and all(good for _, f, _, _, good, _ in res if f is fn):
            return i
    return None


def parsed_function(rows):
    try:
        return ast.parse(textwrap.dedent("\n".join(rows))).body[0]
    except (SyntaxError, IndexError, ValueError):
        return None


def sheet_gives_ready(unit, sandbox, fn, r, emsg, calls):
    """Вызов с листа упал, потому что по листу в функцию приходит готовый кортеж, а она разбирает строку (или берёт метод текста
    у всего кортежа). (строка, заголовок, шаги, было, стало, узел) или None."""
    got = ready_value(unit, r, emsg)
    if got is None or got[0] is not fn:
        return None
    fn, node, name, kind, inner = got
    names = params_of(fn)
    k = names.index(name) if name in names else None
    value = r["argv"][k] if k is not None and k < len(r["argv"]) else None
    if inner is None and node.attr not in CUTS:                 # b.lower(): нужна одна часть
        size = len(value) if isinstance(value, (tuple, list)) else 4
        i = element_fix(unit, sandbox, fn, node, size, calls) if kind != "dict" else None
        if i is None:
            return None
        line = source_line(unit.file, node.lineno)
        return node.lineno, f"{name} - это весь {READY[kind]}, а .{node.attr}() есть только у текста", \
            [f"Нужна одна его часть, её берут по номеру: {name}[{i}]. Номера идут с нуля."], line.strip(), \
            put_in_line(unit, node.value, f"{name}[{i}]").strip(), node
    if k is None or not isinstance(value, (tuple, list)):
        return None
    maker = inner or text_maker(unit, fn, kind)
    fix, sites = [], text_calls(unit, fn, k) if maker is not None else []
    if sites:
        fix = ["Разбирать строку - дело программы, до вызова " + fn.name + ":"] + [
            f"    {put_in_line(unit, a, f'{maker.name}({segment(unit, a)})').strip()}   # строка {c.lineno}" for c, a in sites[:2]]
    elif maker is not None and not any(isinstance(c, ast.Call) and call_name(c) == fn.name for c in ast.walk(unit.tree)):
        fix = [f"Разбирать строку будет программа, до вызова {fn.name}: сначала {maker.name}(...), потом {fn.name}(...) с её ответом."]
    declared = declared_types(unit.file, fn)[0]
    if declared[k:k + 1] == ["str"]:
        fix.append(f"Тип {name} тогда {kind} - поменяй его в заголовке и в спецификации.")
    before = after = None
    if inner is not None and node.lineno == node.end_lineno:
        rows = [source_line(unit.file, n) for n in range(fn.lineno, fn.end_lineno + 1)]
        new = put_in_line(unit, node, name)
        rows[node.lineno - fn.lineno] = new
        made = parsed_function(rows)
        res = run_sheet_calls(unit, sandbox, calls, made) if made is not None else None
        if res and all(good for _, f, _, _, good, _ in res if f is fn):
            before, after = source_line(unit.file, node.lineno).strip(), new.strip()
            fix.append(f"Внутри {fn.name} разбирать уже нечего, {inner.name} здесь не нужна:")
    if after is None:
        fix.append(f"Внутри {fn.name} разбирать уже нечего, части берут по номеру: {parts_by_number(name, value)}.")
    return node.lineno, f"по листу в {fn.name} приходит готовый {READY[kind]}, а она разбирает строку", fix, before, after, node


def parsed_twice(unit, r, emsg):
    """Программа упала: строку разобрали до вызова, а функция разбирает её ещё раз. (строка, заголовок, шаги, было, стало, узел)
    или None."""
    got = ready_value(unit, r, emsg)
    if got is None or got[4] is None or got[1].lineno != got[1].end_lineno:
        return None
    fn, node, name, kind, inner = got
    return node.lineno, f"{name} - уже готовый {READY[kind]}, а {fn.name} разбирает его ещё раз", \
        [f"Строку разобрали до вызова {fn.name}, поэтому {inner.name} здесь не нужна:"], source_line(unit.file, node.lineno).strip(), \
        put_in_line(unit, node, name).strip(), node


def check_raw_argument(unit, task):
    """Функция сделана по листу (book - кортеж), а программа передаёт ей строку, которую ещё не разобрали. True - сказано."""
    said = False
    for item in task.get("calls") or []:
        call = ast.parse(item["call"], mode="eval").body if "call" in item and item["want"] != "None" else None
        fn = unit.funcs.get(call_name(call)) if isinstance(call, ast.Call) else None
        if fn is None:
            continue
        for k, a in enumerate(call.args):
            kind = {ast.Tuple: "tuple", ast.List: "list", ast.Dict: "dict"}.get(type(a))
            for c, arg in text_calls(unit, fn, k) if kind else []:
                key = f"rawarg:{fn.name}:{c.lineno}"
                if any(f["key"] == key or f["sign"] == "✗" and f["file"] == unit.file and f["line"] == c.lineno for f in FOUND):
                    continue
                maker = text_maker(unit, fn, kind)
                line = source_line(unit.file, c.lineno)
                add(2, "✗", unit.file, c.lineno, f"в {fn.name} передана строка, а по листу туда приходит {READY[kind]}",
                    [f"Сначала строку разбирают, а в {fn.name} отдают уже готовый {READY[kind]}" + (":" if maker is not None else ".")],
                    f"Вызов из листа: {item['call']}.", kind="rawarg", key=key, node=arg, before=line.strip() if maker is not None else None,
                    after=put_in_line(unit, arg, f"{maker.name}({segment(unit, arg)})").strip() if maker is not None else None)
                said = True
    return said


def check_sheet_types(unit, task):
    """Тип параметра в заголовке или в «Сигнатура» не тот, что приходит по листу: book: str, а в add_book дают кортеж."""
    seen = {}                                   # (функция, номер параметра) -> виды значений с листа
    for item in task.get("calls") or []:
        call = ast.parse(item["call"], mode="eval").body if "call" in item and item["want"] != "None" else None
        fn = unit.funcs.get(call_name(call)) if isinstance(call, ast.Call) else None
        for k, a in enumerate(call.args if fn is not None else []):
            kind = {ast.Tuple: "tuple", ast.List: "list", ast.Dict: "dict"}.get(type(a)) or (
                "str" if isinstance(a, ast.Constant) and isinstance(a.value, str) else None)
            seen.setdefault((fn.name, k), set()).add(kind)
    for (name, k), kinds in seen.items():
        fn = unit.funcs[name]
        kind = next(iter(kinds)) if len(kinds) == 1 else None
        if kind is None or k >= len(fn.args.args):
            continue
        arg = fn.args.args[k]
        have = arg.annotation.id if isinstance(arg.annotation, ast.Name) else None
        wrong = {"str": ("list", "tuple", "dict")}.get(kind, ("str",))
        word = READY.get(kind, "текст")
        doc = fn.body[0] if ast.get_docstring(fn) else None
        sig = next((n for n in range(doc.lineno, doc.end_lineno + 1) if FIELD["sig"].match(source_line(unit.file, n))), None) if doc else None
        types = split_types(parse_spec(ast.get_docstring(fn) or "").get("sig", "").split("->")[0].split(":", 1)[-1]) if sig else []
        if have in wrong:
            row, new = arg.lineno, put_in_line(unit, arg.annotation, kind)
            title = f"в заголовке {name} у {arg.arg} тип {have}, а по листу это {word}"
        elif len(types) == len(fn.args.args) and types[k] in wrong:
            line = source_line(unit.file, sig)
            head, tail = line.split("->", 1)
            spots = [m for m in re.finditer(r"[A-Za-z_]\w*", head)][-len(types):]
            row, new = sig, head[:spots[k].start()] + kind + head[spots[k].end():] + "->" + tail
            title = f"в «Сигнатура» {name} у {arg.arg} тип {types[k]}, а по листу это {word}"
        else:
            continue
        add(6, "✗", unit.file, row, title, ["Типы в заголовке и в спецификации - такие же, как у того, что в функцию приходит:"],
            "Спецификация должна точно описывать функцию.", kind="sheettype", key=f"sheettype:{name}:{k}",
            before=source_line(unit.file, row).strip(), after=new.strip())


def bad_input(unit, r, line_no):
    """Функция упала на неправильном входе, а по своей спецификации должна была вернуть None: (вызов, имя, функция-проверка
    вроде is_vector или None). Не так - None."""
    fn = next((f for f in unit.funcs.values() if f.lineno <= (line_no or 0) <= f.end_lineno), None)
    if fn is None or not none_promised(unit.file, fn):
        return None
    e = next((e for e in reversed(r.get("calls", [])) if e["name"] == fn.name and (not e["done"] or e["raised"])), None)
    guard = next((n for n, f in unit.funcs.items() if f is not fn and n.startswith("is_") and not is_empty(f)), None)
    return (e["call"] if e else fn.name, fn.name, guard)


def no_counter(unit, etype, emsg, line_no):
    """count += 1 или return count, а count = 0 до цикла нет: (заголовок, шаги) или None."""
    m = re.search(r"(?:name|variable) '(\w+)'", emsg)
    fn = next((f for f in unit.funcs.values() if f.lineno <= line_no <= f.end_lineno), None)
    if m is None or fn is None or not any(isinstance(n, (ast.For, ast.While)) for n in own_statements(fn)):
        return None
    name = m.group(1)
    adds = [n for n in own_statements(fn) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and
            n.target.id == name]
    sets = [n for n in own_statements(fn) if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if sets or not adds and name not in COUNT_NAMES or name in params_of(fn):
        return None
    return f"в {fn.name} нет начального значения {name}", \
        [f"До цикла напиши {name} = 0" + (f": {name} += ... прибавляет к тому, что уже есть." if adds else
                                          f", а внутри цикла прибавляй: {name} += 1 (под if, который отбирает нужное).")]


def crash_reason(unit, r, etype, emsg, line_no):
    """Точная причина падения там, где общий текст уводит в сторону: (строка, заголовок, шаги, было, стало, узел) или None."""
    made = class_crash(unit, r, etype, emsg, line_no) if unit.classes else None
    if made:
        return made
    if etype == "AttributeError":
        made = parsed_twice(unit, r, emsg)
        if made:
            return made
    if etype == "TypeError" and re.search(r"indices must be integers or slices, not float", emsg):
        made = float_index_fix(unit, line_no)
        if made:
            row, before, after, node = made
            return row, "номер элемента получился дробным", \
                ["Знак / всегда даёт дробное число (3 / 2 = 1.5), а номер элемента - целое. Для номера делят через //:"], \
                before, after, node
    if etype in ("NameError", "UnboundLocalError"):
        made = no_counter(unit, etype, emsg, line_no)
        if made:
            return line_no, made[0], made[1], None, None, None
    if etype == "IndexError":
        made = past_the_end(unit, r, line_no)
        if made:
            return made
    if etype == "ValueError" and "to unpack" in emsg:
        made = raw_text(unit, r, line_no)
        if made:
            return made
    if etype == "TypeError" and re.search(r"can't multiply sequence by non-int of type '(tuple|list)'", emsg):
        fn = next((f for f in unit.funcs.values() if f.lineno <= line_no <= f.end_lineno), None)
        rule = parse_spec(ast.get_docstring(fn) or "").get("result") if fn is not None else None
        return line_no, "знаком * умножают числа, а здесь два кортежа", \
            ["Сам Python не знает, как умножить вектор на вектор: это делают твои функции." +
             (f" По спецификации ответ: {clip(rule, 150)}" if rule else "")], None, None, None
    if etype == "TypeError" and re.search(r"can only concatenate (tuple|list) \(not \"int\"\)", emsg):
        made = next_element(unit, line_no)
        if made:
            return made
    if etype in ("IndexError", "ZeroDivisionError"):
        empty = empty_argument(unit, r)
        if empty:
            call, p, name = empty
            what = "делить не на что: в нём 0 элементов" if etype == "ZeroDivisionError" else "брать из него нечего"
            return line_no, f"{name} падает на пустом списке", \
                [f"Вызов {call}: список {p} пустой, {what}. Проверь это в самом начале функции: if len({p}) == 0: - и реши, что "
                 "вернуть тогда. Это же напиши в спецификации."], None, None, None
    return None


def whole_number_fix(unit, want, got):
    """По листу 3.0, а у тебя 3: числа читают через int(...), а они бывают дробными. (предложение, было, стало) или None."""
    a, b = re.findall(r"-?\d+(?:\.\d+)?", want), re.findall(r"-?\d+(?:\.\d+)?", got)
    if len(a) != len(b) or not any(re.fullmatch(r"-?\d+\.0", x) and x[:-2] == y for x, y in zip(a, b)) or \
            [float(x) for x in a] != [float(y) for y in b]:
        return None
    casts = [n for n in ast.walk(unit.tree) if isinstance(n, ast.Call) and call_name(n) == "int" and len(n.args) == 1 and
             not isinstance(n.args[0], ast.Constant)]
    if len(casts) != 1 or casts[0].lineno != casts[0].end_lineno:
        return None
    line = source_line(unit.file, casts[0].lineno)
    k = char_col(line, casts[0].func.col_offset)
    return ("По листу число дробное, а у тебя целое: числа могут быть дробными, поэтому читай их через float(...), а не "
            f"int(...) (строка {casts[0].lineno}):", line.strip(), (line[:k] + "float" + line[k + 3:]).strip(), casts[0].lineno)


def number_format(unit, line_no, want):
    """print(f"Периметр: {result}") - по листу два знака после точки: (было, стало, «2 знака после точки») или (None, None, "")."""
    stmt = stmt_at(unit, line_no)
    call = stmt.value if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) else None
    if call is None or call_name(call) != "print" or call.lineno != call.end_lineno:
        return None, None, ""
    spots = [v for a in call.args if isinstance(a, ast.JoinedStr) for v in a.values if isinstance(v, ast.FormattedValue)]
    numbers = re.findall(r"-?\d+\.(\d+)", want)
    if len(numbers) == 1 and len(call.args) == 2 and not call.keywords and isinstance(call.args[0], ast.Constant) and \
            isinstance(call.args[0].value, str) and isinstance(call.args[1], (ast.Name, ast.Call)):
        line, k = source_line(unit.file, line_no), len(numbers[0])
        head, name = segment(unit, call.args[0]), segment(unit, call.args[1])
        if head[:1] in "\"'" and head[:1] not in name:           # print("Периметр:", result)
            a, b = char_col(line, call.args[0].col_offset), char_col(line, call.args[1].end_col_offset)
            return line.strip(), (line[:a] + f"f{head[:-1]} {{{name}:.{k}f}}{head[-1]}" + line[b:]).strip(), \
                f"{k} {plural(k, 'знак', 'знака', 'знаков')} после точки"
    if len(spots) != 1 or spots[0].format_spec is not None or spots[0].conversion != -1 or len(numbers) != 1:
        return None, None, ""
    line, name = source_line(unit.file, line_no), segment(unit, spots[0].value)
    if line.count("{" + name + "}") != 1:
        return None, None, ""
    k = len(numbers[0])
    return line.strip(), line.strip().replace("{" + name + "}", f"{{{name}:.{k}f}}"), \
        f"{k} {plural(k, 'знак', 'знака', 'знаков')} после точки"


def list_shown(unit, line_no, want, got):
    """Напечатан сам список со скобками, а по листу слова через пробел: (предложение, было, стало) или None."""
    m = re.search(r"\[.*\]", got)
    try:
        items = ast.literal_eval(m.group(0)) if m else None
    except (ValueError, SyntaxError):
        items = None
    if not items or not isinstance(items, list):
        return None
    sep = next((s for s in (" ", ", ", ",", "; ", " - ", "-", "") if got.replace(m.group(0), s.join(map(str, items))) == want),
               None)
    if sep is None:
        return None
    text = "Напечатан сам список - со скобками и кавычками. Одну строку из списка собирает join: перед точкой - то, что стоит " \
           "между словами."
    stmt = stmt_at(unit, line_no)
    call = stmt.value if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) else None
    if call is None or call_name(call) != "print" or call.lineno != call.end_lineno or not all(isinstance(x, str) for x in items):
        return text, None, None
    line = source_line(unit.file, line_no)
    names = [a for a in call.args if isinstance(a, ast.Name)]
    if len(names) == 1:                                 # print("Слова:", text)
        a, b = char_col(line, names[0].col_offset), char_col(line, names[0].end_col_offset)
        return text, line.strip(), (line[:a] + f'"{sep}".join({names[0].id})' + line[b:]).strip()
    spots = [v.value for a in call.args if isinstance(a, ast.JoinedStr) for v in a.values if
             isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name)]
    if len(spots) == 1 and not names and line.count("{" + spots[0].id + "}") == 1 and "'" not in line:
        return text, line.strip(), line.strip().replace("{" + spots[0].id + "}", "{'" + sep + "'.join(" + spots[0].id + ")}")
    return text, None, None


def printed_early(unit, line_no, names):
    """print стоит раньше вызова функции, которая меняет этот список: предложение или ""."""
    for name in names:
        for c in ast.walk(unit.tree):
            if not (isinstance(c, ast.Call) and call_name(c) in unit.funcs and c.lineno >= line_no):
                continue
            k = next((k for k, a in enumerate(c.args) if isinstance(a, ast.Name) and a.id == name), None)
            fn = unit.funcs[call_name(c)]
            if k is None or k >= len(params_of(fn)) or not (writes_to(fn, params_of(fn)[k]) or designed_change(unit, fn.name)):
                continue
            same = c.lineno == line_no
            return f"Здесь {name} ещё прежний: {fn.name} меняет его только " + \
                (f"в этой же строке" if same else f"в строке {c.lineno}") + \
                f". Сначала вызови {fn.name} и сохрани ответ (count = {segment(unit, c)}), потом печатай."
    return ""


def none_too_late(unit, r, want, got):
    """Программа ждёт None, а функция посчитала обычный ответ (лаба 12: периметр двух вершин). Сколько элементов было в
    списке, видно по запуску: уточняем готовый if в находке «здесь ждут ответ None». Уточнили - True."""
    f = next((f for f in FOUND if f["kind"] == "nonecontract" and f["file"] == unit.file), None)
    if f is None:
        return False
    name = f["key"].split(":", 1)[1]
    e = max((e for e in r.get("calls", []) if e["name"] == name and e["done"]), key=lambda e: e["order"], default=None)
    if e is None or e["ret"] == "None":
        return False
    for v in e.get("vals", []):
        try:
            v = ast.literal_eval(v)
        except (ValueError, SyntaxError):
            continue
        if isinstance(v, (list, dict, tuple)) and v:
            f["fix"] = [re.sub(r"(if len\(\w+\)) == 0:", rf"\1 < {len(v) + 1}:", x) for x in f["fix"]]
            f["why"] = f"По листу здесь «{want}», а у тебя «{got}»: {name} посчитала ответ и для {len(v)} " + \
                f"{plural(len(v), 'элемента', 'элементов', 'элементов')}."
            return True
    return False


# ------------------------------------------------ спецификация - часть задания лабы, а не совет
SPEC_KINDS = {"nospec", "specfields", "annot", "specside", "specnone", "speccodes", "specpre"}


def spec_size(fn):
    """Сколько пунктов спецификации у функции уже есть - чтобы из двух копий чужой функции выбрать ту, где она описана."""
    spec = parse_spec(ast.get_docstring(fn) or "")
    return sum(bool(spec.get(k)) for k in ("desc", "sig", "params", "result", "pre", "side")) + fully_annotated(fn)


def spec_is_task(profile):
    """В лабах 11-15 лист требует у каждой функции типы и полную спецификацию: без них пункт не засчитывают."""
    if not re.fullmatch(r"lab1[1-5]", lab_key(profile)):
        return
    file, extra = PROGRAM_NAME[0], []                       # extra - (первая строка, последняя) функций, которые описаны в другой ячейке
    for task in profile["tasks"]:
        for name in task.get("given", {}):                  # лаба 11: в ячейке 3.1 чужая функция как на листе, а в 3.2 - с новой спецификацией
            copies = [u.funcs[name] for u in EVERY if u.tree is not None and name in u.funcs]
            if len(copies) > 1:
                best = max(copies, key=lambda fn: (spec_size(fn), fn.lineno))
                extra += [(fn.lineno, fn.end_lineno) for fn in copies if fn is not best]
    printing = {f["key"].split(":", 1)[1] for f in FOUND if f["kind"] == "noreturn" and f["sign"] == "✗" and f["file"] == file}
    FOUND[:] = [f for f in FOUND if not (f["kind"] in SPEC_KINDS and f["file"] == file and (
        any(a <= f["line"] <= b for a, b in extra) or
        f["kind"] == "specside" and f["key"].split(":", 1)[1] in printing))]        # print там лишний - его уберут, а не опишут
    for f in FOUND:
        if f["kind"] in SPEC_KINDS and f["sign"] == "!" and f["file"] == file:
            f["sign"] = "✗"


def error_codes(fn):
    """Коды ошибок, которые функция возвращает вместо обычного ответа: ["-1", "-2", "-3"] (лаба 12, heron)."""
    codes, plain = [], False
    for r in sorted((r for r in own_statements(fn) if isinstance(r, ast.Return) and r.value is not None),
                    key=lambda r: r.lineno):
        v = r.value
        if isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.USub) and isinstance(v.operand, ast.Constant) and \
                type(v.operand.value) is int:
            codes.append(f"-{v.operand.value}")
        elif not isinstance(v, ast.Constant):
            plain = True
    return list(dict.fromkeys(codes)) if plain else []


def codes_unsaid(fn, result):
    """Какие из кодов ошибок не названы в «Результат» спецификации."""
    said = re.sub(r"минус\s+(?=\d)", "-", re.sub(r"[–—−]\s*(?=\d)", "-", result or ""))
    return [c for c in error_codes(fn) if not re.search(rf"(?<![\w.]){re.escape(c)}(?!\d)", said)]


LESS_WORD = {"одного": 1, "одной": 1, "двух": 2, "трёх": 3, "трех": 3, "четырёх": 4, "четырех": 4, "пяти": 5}


def none_limit(file, fn):
    """«None, если вершин меньше трёх» в спецификации -> 3; не сказано - None."""
    doc = ast.get_docstring(fn) or ""
    m = re.search(r"(?:меньше|менее)\s+(?:чем\s+)?(\w+)", doc)
    if m is None or "None" not in doc:
        return None
    return int(m.group(1)) if m.group(1).isdigit() else LESS_WORD.get(m.group(1).lower())
# ============================================================== неправильный вход -> None и тесты, которых требует лист (лабы 13-15)
KNOWN_TYPES = {"int": (int,), "float": (int, float), "str": (str,), "list": (list,), "dict": (dict,), "tuple": (tuple,)}
NOT_TYPE = {"int": "не целое число", "float": "не число", "str": "не текст", "list": "не список", "dict": "не словарь",
            "tuple": "не кортеж"}
KIND_ORDER = ("type", "none", "empty", "zero", "neg")


def literal_call(call):
    """Вызов со значениями, которые читаются как данные: список значений или None."""
    if not isinstance(call, ast.Call) or call.keywords:
        return None
    try:
        return [ast.literal_eval(a) for a in call.args]
    except (ValueError, SyntaxError, TypeError):
        return None


def test_answers(unit, fn):
    """Проверки fn в тестах ученика: [(текст вызова, значения, ожидаемое, строка)]."""
    out = []
    for t in test_functions(unit):
        for c in ast.walk(t):
            if not (isinstance(c, ast.Call) and call_name(c) in ASSERT_HELPERS and len(c.args) >= 2):
                continue
            call = assertion_call(unit, c)
            values = literal_call(call)
            if values is None or call_name(call) != fn.name:
                continue
            try:
                out.append((segment(unit, call), values, ast.literal_eval(c.args[1]), c.lineno))
            except (ValueError, SyntaxError, TypeError):
                continue
    return out


def sheet_answers(fn, task):
    """Вызовы fn с ответами по новому требованию листа: [(текст, значения, ответ, 0)]."""
    out = []
    for item in (task or {}).get("calls") or []:
        call = ast.parse(item["call"], mode="eval").body if item.get("rule") else None
        values = literal_call(call)
        if values is not None and call_name(call) == fn.name:
            out.append((item["call"], values, ast.literal_eval(item["want"]), 0))
    return out


def param_types(fn, cases):
    """Тип каждого параметра: из заголовка, а если его там нет - по значениям в вызовах, где ждут обычный ответ."""
    out = {}
    for k, a in enumerate(fn.args.args):
        name = annotation_text(a.annotation) if a.annotation is not None else None
        if name not in KNOWN_TYPES:
            seen = {type(v[k]).__name__ for _, v, want, _ in cases if want is not None and k < len(v)}
            name = seen.pop() if len(seen) == 1 else "float" if seen == {"int", "float"} else None
        out[a.arg] = name if name in KNOWN_TYPES else None
    return out


def type_guard(p, t):
    return f"(type({p}) != int and type({p}) != float)" if t == "float" else f"type({p}) != {t}"


def wrong_inputs(types, values):
    """Чем неправильны значения вызова: [(параметр, вид, условие для if)]."""
    out = []
    for (p, t), v in zip(types.items(), values):
        number = isinstance(v, (int, float)) and not isinstance(v, bool)
        if t is not None and type(v) not in KNOWN_TYPES[t]:
            out.append((p, "type", type_guard(p, t)))
        elif v is None:
            out.append((p, "none", f"{p} is None"))
        elif isinstance(v, (list, str, dict, tuple, set)) and len(v) == 0:
            out.append((p, "empty", f"len({p}) == 0"))
        elif number and v < 0:
            out.append((p, "neg", f"{p} < 0"))
        elif number and v == 0:
            out.append((p, "zero", f"{p} == 0"))
    return [x for x in out if x[1] != "zero"] or out


def body_start(fn):
    """Первый оператор функции после docstring."""
    body = bare_body(fn)
    return body[0] if body else None


def returns_plain_none(st):
    return isinstance(st, ast.Return) and (st.value is None or isinstance(st.value, ast.Constant) and st.value.value is None)


def none_guards(fn):
    """Особые случаи функции: все if (и elif) верхнего уровня, под которыми только return None."""
    out = []
    for st in fn.body:
        while isinstance(st, ast.If):
            if len(st.body) == 1 and returns_plain_none(st.body[0]):
                out.append(st)
            st = st.orelse[0] if len(st.orelse) == 1 else None
    return out


def asks_type(node):
    return any(isinstance(n, ast.Call) and call_name(n) in ("type", "isinstance") for n in ast.walk(node))


def or_parts(test):
    return list(test.values) if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or) else [test]


def fn_rows(unit, fn):
    return [source_line(unit.file, n) for n in range(fn.lineno, fn.end_lineno + 1)]


def fn_variant(unit, sandbox, fn, rows, cases):
    """Функция с другим текстом: какие из вызовов cases она выполняет верно ([] - текст не читается)."""
    try:
        node = ast.parse(textwrap.dedent("\n".join(rows))).body[0]
    except (SyntaxError, IndexError, ValueError):
        return []
    return cases_right(unit, sandbox, node, cases)


def cases_right(unit, sandbox, node, cases):
    ns, _ = fresh_namespace(unit, sandbox, node)
    if ns is None or node.name not in ns:
        return []
    out = []
    for _, values, want, _ in cases:
        r = run_code(lambda: ns[node.name](*copy.deepcopy(values)), ns, sandbox, files={unit.path}, limit=60000)
        out.append(not (r["error"] or r["limit"] or r["waiting"]) and same_answer(r["value"], want))
    return out


def guard_steps(unit, fn, conds, kind):
    """Возможные правки функции для вида ошибки kind: [(строки функции, номер строки, шаги, было, стало)] - от точной к общей."""
    rows, first = fn_rows(unit, fn), body_start(fn)
    if first is None:
        return
    base, pad = fn.lineno, " " * first.col_offset
    guards = none_guards(fn)
    whole = " or ".join(conds)
    whole = whole[1:-1] if len(conds) == 1 and whole.startswith("(") else whole

    def swap(line_no, new):
        return rows[:line_no - base] + [new] + rows[line_no - base + 1:]

    def edit(node, text):
        """Строка, где вместо узла node стоит text."""
        line = source_line(unit.file, node.lineno)
        return line[:char_col(line, node.col_offset)] + text + line[char_col(line, node.end_col_offset):]
    # проверки под return
    for i, st in enumerate(fn.body[:-1]):
        if isinstance(st, ast.Return) and any(isinstance(x, ast.If) for x in fn.body[i + 1:]) and st.lineno == st.end_lineno:
            line = rows[st.lineno - base]
            a, b = fn.body[i + 1].lineno, fn.body[-1].end_lineno
            yield (rows[:st.lineno - base] + rows[st.lineno - base + 1:] + [line], a,
                   [f"До строк {a}-{b} дело не доходит: return в строке {st.lineno} уже закончил функцию. Перенеси "
                    f"{clip_code(line)} в самый конец функции, под проверки."], None, None)
    # проверка типа есть, но стоит ниже сравнения
    late = next((g for g in fn.body if g in guards and asks_type(g.test)), None)
    if late is not None and late is not first:
        a, b = late.lineno - base, late.end_lineno - base + 1
        at = first.lineno - base
        yield (rows[:at] + rows[a:b] + rows[at:a] + rows[b:], first.lineno,
               [f"Проверка типа у тебя есть (строка {late.lineno}), но до неё дело не доходит: раньше, в строке {first.lineno}, "
                f"{'это значение уже сравнивают' if isinstance(first, ast.If) else 'с этим значением уже считают'}. Сначала тип, потом остальное: перенеси строки {late.lineno}-{late.end_lineno} выше "
                f"строки {first.lineno}."], None, None)
    for g in guards:
        if g.test.lineno != g.test.end_lineno:
            continue
        old = source_line(unit.file, g.lineno)
        parts = or_parts(g.test)
        kinds = [asks_type(p) for p in parts]
        if len(parts) > 1 and any(kinds) and kinds != sorted(kinds, reverse=True):
            order = [p for p, k in zip(parts, kinds) if k] + [p for p, k in zip(parts, kinds) if not k]
            new = edit(g.test, " or ".join(segment(unit, p) for p in order))
            yield (swap(g.lineno, new), g.lineno, ["Условия в строке проверяются слева направо, поэтому проверка типа идёт первой:"],
                   old.strip(), new.strip())
        for n in ast.walk(g.test):
            if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.And):
                new = edit(n, " or ".join(segment(unit, v) for v in n.values))
                yield (swap(g.lineno, new), g.lineno, ["С and условие верно, только когда неправильно сразу всё. Хватает и "
                                                       "одного неправильного значения, поэтому здесь or:"], old.strip(), new.strip())
        for n in ast.walk(g.test):
            if not (isinstance(n, ast.Compare) and len(n.ops) == 1):
                continue
            left, right = segment(unit, n.left), segment(unit, n.comparators[0])
            for sign, others in (("==", ["!="]), ("!=", ["=="]), ("<=", ["<"]), ("<", ["<=", ">"]), (">", ["<", ">="]),
                                 (">=", ["<", ">"]), ("is", ["!="]), ("is not", ["=="])):
                if sign != {ast.Eq: "==", ast.NotEq: "!=", ast.LtE: "<=", ast.Lt: "<", ast.Gt: ">", ast.GtE: ">=", ast.Is: "is",
                            ast.IsNot: "is not"}.get(type(n.ops[0])):
                    continue
                for other in others:
                    new = edit(n, f"{left} {other} {right}")
                    said = f"0 - правильное значение, а {left} {sign} {right} отсекает и его:" if right == "0" and sign == "<=" else \
                        f"Знак не тот: {left} {sign} {right} верно как раз тогда, когда не должно:"
                    yield swap(g.lineno, new), g.lineno, [said], old.strip(), new.strip()
    # условие есть, а под ним не return None
    for st in fn.body:
        if isinstance(st, ast.If) and not st.orelse and not isinstance(st.body[-1], ast.Return) and \
                st.body[-1].lineno == st.body[-1].end_lineno:
            last = source_line(unit.file, st.body[-1].lineno)
            new = last[:len(last) - len(last.lstrip())] + "return None"
            yield (swap(st.body[-1].lineno, new), st.body[-1].lineno,
                   [f"Условие в строке {st.lineno} верное, но функция на нём не заканчивается и считает дальше. Закончить её и отдать "
                    "None может только return:"], last.strip(), new.strip())
    # то же условие, написанное не так, и условие не для всех параметров
    for g in guards:
        if g.test.lineno != g.test.end_lineno:
            continue
        old = source_line(unit.file, g.lineno)
        have = segment(unit, g.test)
        lost = [c for c in conds if c not in have]
        if lost and len(lost) < len(conds):
            new = edit(g.test, have + " or " + " or ".join(lost))
            names = sorted({n.id for c in lost for n in ast.walk(ast.parse(c.strip("()"), mode="eval")) if isinstance(n, ast.Name) and
                            n.id in params_of(fn)}, key=params_of(fn).index)
            yield (swap(g.lineno, new), g.lineno, [f"Здесь проверяется не всё: неправильным бывает и {' и '.join(names)}."],
                   old.strip(), new.strip())
        new = edit(g.test, whole)
        said = "isdigit() есть только у текста. Тип значения проверяют через type(...):" if ".isdigit(" in old else \
            "Тип проверяют у каждого значения отдельно: type(имя), а рядом с != - слово int:" if kind == "type" else \
            "Условие написано не так. Нужно:"
        yield swap(g.lineno, new), g.lineno, [said], old.strip(), new.strip()
    # особого случая ещё нет
    after = [g for g in fn.body if g in guards and asks_type(g.test)] if kind != "type" else []
    at = after[-1].end_lineno - base + 1 if after else first.lineno - base
    piece = [f"{pad}if {whole}:", f"{pad}    return None"]
    where = f"Сразу под проверкой типа (строки {after[-1].lineno}-{after[-1].end_lineno}) напиши ещё один особый случай:" if after else \
        "Первыми строками функции, сразу после спецификации, проверь тип:" if kind == "type" else \
        "Первыми строками функции, сразу после спецификации, напиши особый случай:"
    yield rows[:at] + piece + rows[at:], base + at, [where] + ["    " + x for x in piece], None, None


def guard_advice(unit, sandbox, fn, cases):
    """Функция не выполняет «неправильный вход - None»: проверенная правка для первого неверного вида входов.
    {"line", "fix", "before", "after", "kind"} или None. Правка годится, только если с ней ни один вызов не стал хуже."""
    if not cases or body_start(fn) is None or fn.col_offset:
        return None
    types = param_types(fn, cases)
    now = cases_right(unit, sandbox, fn, cases)
    if len(now) != len(cases) or all(now):
        return None
    found = [wrong_inputs(types, v) if want is None else [] for _, v, want, _ in cases]
    kinds = {k for ok, f in zip(now, found) if not ok for _, k, _ in f}
    kind = next((k for k in KIND_ORDER if k in kinds), None)
    if kind is None:                            # с неправильным входом всё хорошо, а обычный отброшен: виновато условие
        kind = "type" if any(asks_type(g.test) for g in none_guards(fn)) else "neg"
    conds = list(dict.fromkeys(c for f in found for _, k, c in f if k == kind))
    if kind == "type":                          # тип проверяют у всех параметров, а не только у того, что в этом вызове
        bad = {types[p] for f in found for p, k, _ in f if k == "type"}
        conds = [type_guard(p, t) for p, t in types.items() if t in bad]
    if not conds:
        return None
    mine = [i for i, f in enumerate(found) if any(k == kind for _, k, _ in f)]
    best = None
    for rows, line, fix, before, after in guard_steps(unit, fn, conds, kind):
        got = fn_variant(unit, sandbox, fn, rows, cases)
        if len(got) != len(now) or any(a and not b for a, b in zip(now, got)) or sum(got) == sum(now):
            continue
        made = {"line": line, "fix": fix, "before": before, "after": after, "kind": kind}
        if all(got):
            return made
        if best is None and all(got[i] for i in mine) and mine:
            best = made
    return best


def in_note(unit, tests):
    """Записал ли ученик комментарием, что показал протокол: под запуском тестов или словами о результате."""
    a = min((n.lineno for n in unit.tree.body), default=1)
    calls = [st.lineno for st in unit.tree.body if not isinstance(st, (ast.FunctionDef, ast.ClassDef)) and
             any(isinstance(n, ast.Name) and n.id in tests for n in ast.walk(st))]
    last = max((first + len(rows) for first, rows in [(1, unit.source.split("\n"))]), default=a)
    for n in range(1, last):
        text = unit.source.split("\n")[n - 1].strip()
        if text.startswith("#") and not text.startswith("# %%") and (
                calls and n > calls[-1] and len(text) > 6 or
                re.search(r"упал|ошиб(?!ки None)|вернул|возвращ|прош[её]?л|получ|Error|протокол", text)):
            return True
    return False


def tests_wanted(unit, profile):
    """Задача листа, в которой тесты - часть задания (лабы 13-15), или None."""
    task = task_for(unit, profile) if profile is not None and unit.cell else None
    return task if task and task.get("tested") else None


def sheet_test_call(fn, task, none=False):
    """Пример вызова для первого теста: с листа, если он там есть."""
    return next(((t, v, w) for t, v, w, _ in sheet_answers(fn, task) if (w is None) == none and
                 (not none or any(isinstance(x, int) and x < 0 for x in v))), None)


def check_sheet_tests(unit, profile):
    """Лист лаб 13-15 требует тесты: чего ещё нет - самой тест-функции, её запуска, тестов на неправильный вход."""
    task = tests_wanted(unit, profile)
    if task is None:
        return
    tests = test_functions(unit)
    lo, hi = min((n.lineno for n in unit.tree.body), default=0), max((n.end_lineno for n in unit.tree.body), default=0)

    def mine(kind):
        return [f for f in FOUND if f["kind"] == kind and f["file"] == unit.file and lo <= f["line"] <= hi]
    funcs = [unit.funcs[n] for n in task["tested"] if n in unit.funcs]
    if not funcs:
        return
    if not tests:
        fn = funcs[0]
        name = next((n for n in task.get("testnames", []) if fn.name.strip("_") in n), f"test_{fn.name.lstrip('_')}")
        sample = sheet_test_call(fn, task)
        args = ", ".join("..." for _ in params_of(fn))
        rows = [f"    def {name}():"] + ([f"        check_equal({sample[0]}, {sample[2]!r}, \"обычный случай\")"] if sample else
                                         [f"        check_equal({fn.name}({args}), ..., \"обычный случай\")"])
        FOUND[:] = [f for f in FOUND if f not in mine("notests")]
        add(6, "✗", unit.file, fn.lineno, "тестов ещё нет, а по листу они нужны",
            ["Дальше - функция сравнения check_equal и тест-функция. Начало у неё такое:"] + rows +
            [f"Под ней - остальные тесты, а в самом конце ячейки запуск: {name}()"],
            "Функцию считают готовой, когда её проверили тесты.", kind="notests", key=f"notests:{unit.cell}",
            span=text_span(unit.file, fn.lineno, fn.name))
        return
    named = {n.id for st in unit.tree.body if not isinstance(st, (ast.FunctionDef, ast.ClassDef)) for n in ast.walk(st)
             if isinstance(n, ast.Name)}
    for f in mine("testnotcalled"):
        if f["key"].split(":", 1)[1] in named:  # запускают не строкой test_x(), а, например, в цикле по списку тестов
            FOUND.remove(f)
        else:
            f["sign"] = "✗"
    for f in mine("emptytest"):
        f["sign"] = "✗"
    for f in mine("untested"):
        if f["key"].split(":", 1)[1] in task["tested"]:
            f["sign"] = "✗"
    for fn in funcs:
        example = sheet_test_call(fn, task, none=True)
        if example is None or any(want is None for _, _, want, _ in test_answers(unit, fn)) or fn.name not in \
                {call_name(c) for t in tests for c in ast.walk(t) if isinstance(c, ast.Call)} or \
                re.search(r"(?:,|\bis|==)\s*None\b", "\n".join(segment(unit, t) for t in tests)):
            continue
        t = next(t for t in tests if fn.name in {call_name(c) for c in ast.walk(t) if isinstance(c, ast.Call)})
        rule = next(i["rule"] for i in task["calls"] if i.get("rule"))
        add(6, "✗", unit.file, t.lineno, "негативных тестов ещё нет: неправильный вход никто не проверяет",
            [rule + " Тест ждёт None так же, как ждёт число:",
             "    " + test_check_line(unit, example[0], "None", "неправильный возраст" if "возраст" in rule else "неправильный вход"),
             "И так - по тесту на каждый класс неправильных входов."],
            "Все тесты сейчас на правильные входы, поэтому они и проходят.", kind="negtest", key=f"negtest:{fn.name}",
            span=text_span(unit.file, t.lineno, t.name))


def check_sheet_note(unit, profile):
    """Лист велит записать комментарием, что показал протокол тестов, а комментария нет. Только когда остальное уже верно."""
    task = tests_wanted(unit, profile)
    if task is None or not task.get("note"):
        return
    tests = {t.name for t in test_functions(unit)} | ({"run_all_tests"} & set(unit.funcs))
    rows = [st for st in unit.tree.body if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and call_name(st.value) in tests]
    lo, hi = min((n.lineno for n in unit.tree.body), default=0), max((n.end_lineno for n in unit.tree.body), default=0)
    if not rows or in_note(unit, tests) or any(f["sign"] == "✗" and f["file"] == unit.file and lo <= f["line"] <= hi for f in FOUND):
        return
    add(7, "✗", unit.file, rows[-1].lineno, "не записано, что показал протокол тестов",
        ["Лист просит написать это комментарием под запуском: на каких входах был не тот ответ и что функция вернула." if task.get("bugs") else
         "Лист просит написать это комментарием под запуском: что показал протокол, когда ты запустил тесты в первый раз."],
        "Без этого пункт листа не засчитывают.", kind="note", key=f"note:{unit.cell}")


def rule_calls(unit, task):
    """Вызовы листа для проверки функций. Новое требование проверяем, только когда у ученика есть тест, который ждёт None:
    по листу сначала тесты, потом правка функции."""
    calls = task.get("calls") or []
    ready = {fn.name for fn in unit.funcs.values() if any(want is None for _, _, want, _ in test_answers(unit, fn))}
    return [c for c in calls if not (c.get("rule") and c.get("want") == "None" and
                                     call_name(ast.parse(c["call"], mode="eval").body) not in ready)]


def drop_symptoms(unit, fn):
    """Одна причина - одна находка: тесты функции не прошли или упали из-за ошибки, о которой сейчас скажем (или уже сказано)."""
    spans = [(t.lineno, t.end_lineno) for t in test_functions(unit) if fn.name in {call_name(c) for c in ast.walk(t) if
                                                                                 isinstance(c, ast.Call)}] + [(fn.lineno, fn.end_lineno)]
    FOUND[:] = [f for f in FOUND if not (f["kind"] in ("testfail", "testfloat", "testcrash", "cellrun", "dead", "specside") and
                                         f["file"] == unit.file and any(a <= f["line"] <= b for a, b in spans))]


def sheet_return(unit, sandbox, task, fn):
    """Ответ считается не так, как в функции с листа (взята функция из прошлой лабы): (строка, было, стало) или None."""
    origin = (task.get("start") or {}).get(fn.name)
    mine, right = (max((x for x in own_statements(f) if isinstance(x, ast.Return) and not returns_plain_none(x)),
                       key=lambda x: x.lineno, default=None) for f in (fn, ast.parse(origin or "def f(): pass").body[0]))
    if mine is None or right is None or mine.lineno != mine.end_lineno:
        return None
    cases = [c for c in sheet_answers(fn, task) if c[2] is not None]
    rows, new = fn_rows(unit, fn), "return " + unparse(right.value)
    old = rows[mine.lineno - fn.lineno]
    rows[mine.lineno - fn.lineno] = old[:len(old) - len(old.lstrip())] + new
    got = fn_variant(unit, sandbox, fn, rows, cases)
    return (mine.lineno, old.strip(), new) if got and all(got) else None


def explain_rule(unit, sandbox, task, fn, text, want, r):
    """Функция не выполняет новое требование листа: одна находка вместо упавших и не прошедших тестов. True - сказано."""
    if want != "None" and not r["error"] and r["value"] is not None:
        made = sheet_return(unit, sandbox, task, fn)
        if made:
            add(2, "✗", unit.file, made[0], f"{text}: по листу {want}, а у тебя {short_repr(r['value'], 40)}",
                ["На листе лабы ошибка коллеги уже исправлена. Возьми эту строку с листа:"], kind="sheetcall",
                key=f"sheetcall:{unit.cell}:{fn.name}", before=made[1], after=made[2])
        return bool(made)
    made = guard_advice(unit, sandbox, fn, sheet_answers(fn, task))
    if made is None:
        return False
    rule = next(i["rule"] for i in task["calls"] if i.get("rule"))
    got = "функция падает" if r["error"] else f"у тебя {short_repr(r['value'], 40)}"
    fix = list(made["fix"])
    tests = {t.name for t in test_functions(unit)}
    origin = (task.get("start") or {}).get(fn.name)
    if origin and not code_changes(bare_body(fn), bare_body(ast.parse(origin).body[0])):
        fix = (["Функция ещё такая, как на листе, - тесты и нашли, чего она не умеет."] if in_note(unit, tests) else
               ["Функция ещё такая, как на листе, - тесты и нашли, чего она не умеет. Сначала запиши комментарием под запуском, что "
                "показал протокол, потом меняй функцию."]) + fix
    line = made["line"] if made["line"] <= fn.end_lineno else fn.end_lineno
    why = rule + (f" Python пишет: {r['error'][0]}: {r['error'][1]}." if r["error"] else "")
    add(2, "✗", unit.file, line, f"{text}: по листу {want}, а {got}", fix, why, kind="sheetcall", key=f"sheetcall:{unit.cell}:{fn.name}",
        before=made["before"], after=made["after"])
    return True


def expectation_wrong(unit, task):
    """Все вызовы листа верны, а тест не проходит: не то ожидаемое в самом тесте."""
    for fn in [unit.funcs[n] for n in task.get("tested", []) if n in unit.funcs]:
        types = param_types(fn, sheet_answers(fn, task))
        have = {k for _, v, want, _ in test_answers(unit, fn) if want is None for _, k, _ in wrong_inputs(types, v)}
        need = [(k, t) for t, v, want, _ in sheet_answers(fn, task) if want is None for _, k, _ in wrong_inputs(types, v)]
        lost = next(((k, t) for k, t in need if k not in have), None)
        spot = next((t for t in test_functions(unit) if fn.name in {call_name(c) for c in ast.walk(t) if isinstance(c, ast.Call)}), None)
        if have and lost and spot is not None and not any(f["kind"] == "testfail" and f["file"] == unit.file for f in FOUND):
            word = {"type": "не целое число", "neg": "число меньше 0"}.get(lost[0], "неправильное значение")
            add(6, "✗", unit.file, spot.lineno, f"нет теста на вход «{word}»",
                ["По листу негативные тесты нужны на все классы неправильных входов. Добавь, например:",
                 "    " + test_check_line(unit, lost[1], "None", word)], next(i["rule"] for i in task["calls"] if i.get("rule")),
                kind="negtest", key=f"negtest:{fn.name}:{lost[0]}", span=text_span(unit.file, spot.lineno, spot.name))
        for text, values, want, line in test_answers(unit, fn):
            f = next((f for f in FOUND if f["kind"] == "testfail" and f["file"] == unit.file and f["line"] == line), None)
            if f is None:
                continue
            if any(x["kind"] == "nonetext" and x["file"] == unit.file and x["line"] == line for x in FOUND):
                FOUND.remove(f)
                continue
            f["sign"] = "✗"
            wrong = [x for x in wrong_inputs(types, values) if x[1] != "zero"]
            same = next((w for _, v, w, _ in sheet_answers(fn, task) if v == values), "?")
            row = source_line(unit.file, line)
            new = row.replace(f"{text}, {want!r},", f"{text}, {same!r},", 1) if same != "?" else row
            f.update(title=f"тест ждёт {want!r}, а по листу ответ {'None' if wrong else 'другой'}",
                     fix=["Функция отвечает как в листе, значит, ошибка в самом тесте: ожидаемый ответ берут из условия, а не из "
                          "запуска функции." if want is not None or not wrong else "Проверь ожидаемый ответ по условию."],
                     why=next(i["rule"] for i in task["calls"] if i.get("rule")) if wrong else "")
            if new != row:
                f.update(before=row.strip(), after=new.strip())


# ------------------------------------------------ type(x) != "int", x != int, return "None", None без return
def check_type_words(unit):
    """Слова int и None, написанные не так: тип в кавычках, само число против int, None текстом или без return."""
    shadow = set(unit.top) | {n.id for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    words = set(KNOWN_TYPES) - shadow
    holds_type = {t.id for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and
                  any(isinstance(n, ast.Name) and n.id in words | {"type"} for n in ast.walk(a.value)) for t in a.targets
                  if isinstance(t, ast.Name)} | {t.id for a in ast.walk(unit.tree) if isinstance(a, (ast.For, ast.comprehension))
                                                 for t in ast.walk(a.target) if isinstance(t, ast.Name) and
                                                 any(isinstance(n, ast.Name) and n.id in words for n in ast.walk(a.iter))}
    lines = {}
    for n in ast.walk(unit.tree):
        if not (isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.Eq, ast.NotEq, ast.Is, ast.IsNot)) and
                n.lineno == n.end_lineno):
            continue
        left, right = n.left, n.comparators[0]
        is_type = isinstance(left, ast.Call) and call_name(left) == "type"
        if is_type and isinstance(right, ast.Constant) and right.value in KNOWN_TYPES:
            lines.setdefault(n.lineno, []).append((right, right.value, "quoted", segment(unit, left)))
        elif not is_type and isinstance(right, ast.Name) and right.id in words and isinstance(left, (ast.Name, ast.Subscript)) and \
                not (isinstance(left, ast.Name) and (left.id in holds_type or left.id in KNOWN_TYPES)):
            lines.setdefault(n.lineno, []).append((left, f"type({segment(unit, left)})", "bare", right.id))
    for line_no, places in lines.items():
        line = new = source_line(unit.file, line_no)
        for node, text, _, _ in sorted(places, key=lambda x: -x[0].col_offset):
            new = new[:char_col(line, node.col_offset)] + text + new[char_col(line, node.end_col_offset):]
        node, text, how, word = min(places, key=lambda x: x[0].col_offset)
        if how == "quoted":
            title, fix = f"тип в кавычках: {word} никогда не равно тексту \"{text}\"", ["Название типа пишут без кавычек:"]
        else:
            title = f"{segment(unit, node)} сравнивается со словом {word}, а не проверяется его тип"
            fix = [f"Само значение никогда не равно {word}. Тип значения даёт type(...):"]
        add(2, "✗", unit.file, line_no, title, fix, "Из-за этого условие всегда выбирает одну и ту же ветку.", kind="typeword",
            key=f"typeword:{line_no}", node=node, before=line.strip(), after=new.strip())
    for n in ast.walk(unit.tree):
        spot = None
        if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value == "None":
            spot, title = n.value, "return \"None\" возвращает текст, а не None"
        elif isinstance(n, ast.Call) and call_name(n) in ASSERT_HELPERS and len(n.args) >= 2 and isinstance(n.args[1], ast.Constant) and \
                n.args[1].value == "None":
            spot, title = n.args[1], "тест ждёт текст \"None\", а функция возвращает None"
        if spot is not None and spot.lineno == spot.end_lineno:
            line = source_line(unit.file, spot.lineno)
            new = line[:char_col(line, spot.col_offset)] + "None" + line[char_col(line, spot.end_col_offset):]
            add(3, "✗", unit.file, spot.lineno, title, ["None - особое слово Python, его пишут без кавычек:"], kind="nonetext",
                key=f"nonetext:{spot.lineno}", node=spot, before=line.strip(), after=new.strip())
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and n.value.value is None and \
                inside(n, unit.parent, (ast.FunctionDef,)) is not None:
            line = source_line(unit.file, n.lineno)
            add(3, "✗", unit.file, n.lineno, "строка None сама по себе ничего не делает",
                ["Чтобы функция закончилась и отдала None, нужен return:"], kind="nonetext", key=f"nonetext:{n.lineno}", node=n,
                before=line.strip(), after=line.strip().replace("None", "return None", 1))


# ------------------------------------------------ спецификация и особые случаи
def cond_words(node, params):
    """Часть условия словами: (параметр, что с ним не так) или None."""
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And) and len(node.values) == 2:
        a, b = (cond_words(v, params) for v in node.values)
        return (a[0], "не число") if a and b and a[0] == b[0] and {a[1], b[1]} == {"не целое число", "не число"} else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        x = node.operand
        if isinstance(x, ast.Call) and call_name(x) == "isinstance" and len(x.args) == 2 and isinstance(x.args[0], ast.Name) and \
                isinstance(x.args[1], ast.Name) and x.args[1].id in NOT_TYPE:
            return x.args[0].id, NOT_TYPE[x.args[1].id]
        return None
    if not (isinstance(node, ast.Compare) and len(node.ops) == 1):
        return None
    left, op, right = node.left, type(node.ops[0]), node.comparators[0]
    if isinstance(left, ast.Call) and len(left.args) == 1 and isinstance(left.args[0], ast.Name) and left.args[0].id in params:
        p = left.args[0].id
        if call_name(left) == "type" and op in (ast.NotEq, ast.IsNot) and isinstance(right, ast.Name) and right.id in NOT_TYPE:
            return p, NOT_TYPE[right.id]
        if call_name(left) == "len" and op is ast.Eq and isinstance(right, ast.Constant) and right.value == 0:
            return p, "пустой"
        return None
    if isinstance(left, ast.Name) and left.id in params and op in (ast.Lt, ast.Gt, ast.Eq, ast.LtE, ast.GtE) and \
            re.fullmatch(r"-?\d+(\.\d+)?", unparse(right)):
        return left.id, {ast.Lt: "меньше ", ast.Gt: "больше ", ast.Eq: "равно ", ast.LtE: "не больше ", ast.GtE: "не меньше "}[op] + unparse(right)
    return None


def none_when(fn):
    """«age1 или age2 не целое число или меньше 0» - когда функция возвращает None, по её же проверкам. Не разобрать - ""."""
    said = {}
    guards = none_guards(fn)
    if len([r for r in own_statements(fn) if returns_plain_none(r)]) != len(guards):
        return ""
    for g in guards:
        for part in or_parts(g.test):
            got = cond_words(part, params_of(fn))
            if got is None:
                return ""
            said.setdefault(got[1], []).append(got[0])
    groups = {}
    for what, names in said.items():
        groups.setdefault(tuple(dict.fromkeys(names)), []).append(what)
    return ", или ".join(f"{' или '.join(names)} {' или '.join(whats)}" for names, whats in groups.items())


def stale_precondition(unit, fn, spec, label, doc_node):
    """Предусловие обещает то, что функция теперь проверяет сама: age1 >= 0, а в коде if age1 < 0: return None."""
    pre = spec.get("pre") or ""
    guarded = [(p, what) for g in none_guards(fn) for p, what in (cond_words(x, params_of(fn)) or ("", "") for x in or_parts(g.test)) if p]
    if not guarded or not pre:
        return
    against = {">=": "меньше ", ">": "не больше ", "<=": "больше ", "<": "не меньше ", "!=": "равно "}
    asked = re.findall(r"([A-Za-z_]\w*)\s*(>=|<=|!=|>|<)\s*(-?\d+(?:\.\d+)?)", pre)
    if not asked or any((p, against[op] + num) not in guarded for p, op, num in asked) or \
            re.sub(r"[A-Za-z_]\w*\s*(?:>=|<=|!=|>|<)\s*-?\d+(?:\.\d+)?|\bи\b|\band\b|[,;.\s]", "", pre):
        return                                  # в предусловии есть и то, чего функция не проверяет
    row = next((n for n in range(doc_node.lineno, doc_node.end_lineno + 1) if pre[:12] in source_line(unit.file, n)), doc_node.lineno)
    line = source_line(unit.file, row)
    add(6, "!", unit.file, row, f"«{label}» у {fn.name} больше не нужно: функция сама это проверяет",
        ["Предусловие - то, о чём должен позаботиться вызывающий. А функция на такой вход отвечает None, заботиться уже не о чем:"],
        kind="specpre", key=f"specpre:{fn.name}", span=text_span(unit.file, row, pre), before=line.strip(),
        after=line.strip().replace(pre, "нет", 1))
# ============================================================== какое значение ушло в функцию: вопрос вместо ответа, одно из нескольких
QUESTION = re.compile(r"[^\W\d_][\w ().,\-–—]*:\s*$")          # «Имя: », «Код города:» - текст вопроса для input


def sheet_values(task):
    """Значения, для которых программа по листу работает по очереди: «anna: 50», «qzxwvk: ...» -> ["anna", "qzxwvk"]. Только если
    ввода в примере нет. Иначе []."""
    for run in task.get("runs") or []:
        want = normalize_output(run["out"])
        labels = [m.group(1) for m in (re.match(r"^([\w-]+): \S", x) for x in want) if m]
        if not run["in"] and len(labels) >= 2 and len(labels) == len(want) and len(set(labels)) == len(labels):
            return labels
    return []


def shows_text(unit, fn, p):
    """Параметр p - сам текст для человека: функция печатает его, спрашивает им через input или склеивает с другим текстом."""
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and (call_name(n) in ("print", "input") or call_name(n) in unit.funcs) and any(
                isinstance(x, ast.Name) and x.id == p for a in n.args for x in ast.walk(a)):
            return True
        if isinstance(n, (ast.BinOp, ast.Return)) and any(isinstance(x, ast.Name) and x.id == p for x in ast.iter_child_nodes(n)):
            return True
    return False


def program_nodes(unit):
    """Узлы программы - всё, что вне функций и классов."""
    return [n for st in unit.tree.body if not isinstance(st, (ast.FunctionDef, ast.ClassDef)) for n in ast.walk(st)]


def set_above(unit, name, line_no):
    """Последнее присваивание переменной программы выше строки line_no или None."""
    return max((a for a in unit.tree.body if isinstance(a, ast.Assign) and a.lineno < line_no and len(a.targets) == 1 and
                isinstance(a.targets[0], ast.Name) and a.targets[0].id == name), key=lambda a: a.lineno, default=None)


def sent_text(unit, arg):
    """Какой готовый текст уходит в функцию: литерал или переменная, в которую его положили. Иначе None."""
    if isinstance(arg, ast.Name):
        a = set_above(unit, arg.id, arg.lineno)
        arg = a.value if a is not None else arg
    return arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None


def rename_in_line(unit, line_no, edits, old=None, new=None):
    """Строка файла с заменами узлов edits = [(узел, текст)] и, если задано, с переменной old, названной new."""
    line = source_line(unit.file, line_no)
    spots = [(char_col(line, n.col_offset), char_col(line, n.end_col_offset), text) for n, text in edits if n.lineno == line_no]
    for n in program_nodes(unit) if old else ():
        if getattr(n, "lineno", 0) != line_no or getattr(n, "end_lineno", 0) != line_no:
            continue
        a, b = char_col(line, n.col_offset), char_col(line, n.end_col_offset)
        if isinstance(n, ast.JoinedStr):        # внутри f-строки места узлов в 3.11 неточные - меняем {имя} в тексте
            spots.append((a, b, re.sub(rf"(?<!{{){{{re.escape(old)}(?=[}}:!.\[ ])", "{" + new, line[a:b])))
        elif isinstance(n, ast.Name) and n.id == old and inside(n, unit.parent, (ast.JoinedStr,)) is None:
            spots.append((a, b, new))
    done = []
    for a, b, text in sorted(spots, key=lambda x: (x[0], -x[1]), reverse=True):
        if any(a < d and c < b for c, d in done):
            continue
        line, done = line[:a] + text + line[b:], done + [(a, b)]
    return line


def value_loop(unit, call, k, values):
    """Программа для одного значения - та же программа внутри цикла по всем значениям листа: строки кода. Если программа
    устроена сложнее (вызов не на верхнем уровне), только заголовок цикла."""
    arg, top = call.args[k], unit.tree.body
    var = arg.id if isinstance(arg, ast.Name) else params_of(unit.funcs[call_name(call)])[k]
    head = f"for {var} in [{', '.join(json.dumps(v, ensure_ascii=False) for v in values)}]:"
    s = next((i for i, st in enumerate(top) if st.lineno <= call.lineno <= st.end_lineno), None)
    if s is None or isinstance(top[s], (ast.FunctionDef, ast.ClassDef, ast.For, ast.While)):
        return [head]
    moved, made = [top[s]], {n.id for n in ast.walk(top[s]) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    for st in top[s + 1:]:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef)) or not names_loaded(st) & made:
            break
        moved.append(st)
        made |= {n.id for n in ast.walk(st) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    if any(st.lineno != st.end_lineno and not isinstance(st, ast.If) for st in moved):
        return [head]
    new = answer_name(call_name(call), set(unit.top) | {var}) if var in made else None
    rows = []
    for st in moved:
        for n in range(st.lineno, st.end_lineno + 1):
            rows.append("    " + rename_in_line(unit, n, [(arg, var)], var if new else None, new).rstrip())
    return [head] + rows


def own_calls(unit, task):
    """Вызовы функций задачи в программе с готовым текстом внутри: [(вызов, номер аргумента, текст)]."""
    out = []
    for c in program_nodes(unit):
        if isinstance(c, ast.Call) and call_name(c) in unit.funcs and call_name(c) in task["funcs"] and c.lineno == c.end_lineno:
            for k, a in enumerate(c.args[:len(params_of(unit.funcs[call_name(c)]))]):
                text = sent_text(unit, a)
                if text is not None:
                    out.append((c, k, text))
    return sorted(out, key=lambda x: (x[0].lineno, -x[1]))


def loop_over_values(unit, node):
    """Имя, которое цикл по готовому списку вокруг узла кладёт на каждом круге: (цикл, имя) или (None, None)."""
    stmt = stmt_at(unit, node.lineno)
    loop = loop_block(unit, stmt)[0] if stmt is not None else None
    good = isinstance(loop, ast.For) and isinstance(loop.target, ast.Name) and literal_items(unit, loop.iter)
    return (loop, loop.target.id) if good else (None, None)


def check_question_text(unit, profile):
    """guess_age("Имя: "): input убрали, а текст вопроса остался и ушёл в функцию как имя (его РНО2, 25.12). Там же - имя переменной
    в кавычках: guess_age("name")."""
    for c in ast.walk(unit.tree):               # int("Число: ") - не бывает никогда, это верно для любого файла
        if isinstance(c, ast.Call) and call_name(c) in ("int", "float") and len(c.args) == 1 and isinstance(c.args[0], ast.Constant) and \
                isinstance(c.args[0].value, str) and QUESTION.fullmatch(c.args[0].value) and c.lineno == c.end_lineno:
            line, src = source_line(unit.file, c.lineno), segment(unit, c.args[0])
            add(2, "✗", unit.file, c.lineno, f"забыт input: {call_name(c)} получает сам текст вопроса",
                ["Вопрос человеку задаёт input(...), а его ответ уже превращают в число:"],
                f"{call_name(c)}({src}) пробует сделать число из слов и падает.", kind="noinput", key=f"noinput:{c.lineno}", node=c,
                before=line.strip(), after=put_in_line(unit, c.args[0], f"input({src})").strip())
    task = task_for(unit, profile) if profile is not None and unit.cell else None
    if task is None or not task.get("runs"):
        return
    values = sheet_values(task)
    asked = any(run["in"] for run in task["runs"])
    for c, k, text in own_calls(unit, task):
        fn, arg = unit.funcs[call_name(c)], c.args[k]
        p = params_of(fn)[k]
        question = bool(QUESTION.fullmatch(text)) and not shows_text(unit, fn, p)
        loop, v = loop_over_values(unit, c)
        quoted_name = not question and isinstance(arg, ast.Constant) and text.isidentifier() and text not in values and (
            text == v or values and text == p)
        if not question and not quoted_name or any(f["sign"] == "✗" and f["file"] == unit.file and f["line"] == c.lineno for f in FOUND):
            continue
        line, before, after = source_line(unit.file, c.lineno), None, None
        if question:
            title = f"в {fn.name} ушёл сам вопрос «{text.strip()}», а не ответ на него"
            why = f"Вопрос человеку задаёт только input(...). Без него {fn.name} получает эти буквы как обычные данные."
        else:
            title = f"\"{text}\" в кавычках - это само слово {text}, а не переменная"
            why = f"{fn.name} получает буквы «{text}», а не то, что лежит в переменной."
        if loop is not None and any(isinstance(n, ast.Name) and n.id == v for j, a in enumerate(c.args) if j != k for n in ast.walk(a)):
            fix = [f"{v} из цикла уже передаётся, а для {p} значение дано в условии - поставь его вместо текста в кавычках."]
        elif loop is not None:
            fix = [f"Цикл в строке {loop.lineno} сам кладёт в {v} каждое значение, его и передай:"]
            before, after = line.strip(), put_in_line(unit, arg, v).strip()
            target = stmt_at(unit, c.lineno)
            if isinstance(target, ast.Assign) and isinstance(target.targets[0], ast.Name) and target.targets[0].id == v:
                new = answer_name(fn.name, set(unit.top) | {v})
                x = target.targets[0]
                after = (line[:char_col(line, x.col_offset)] + new + put_in_line(unit, arg, v)[char_col(line, x.end_col_offset):]).strip()
                fix = [f"Цикл в строке {loop.lineno} сам кладёт в {v} каждое значение, его и передай. А ответ положи в {new}, дальше "
                       f"проверяй и печатай {new}:"]
        elif values:
            fix = [f"По листу спрашивать не нужно, значения уже даны: {word_list(values)}. Пройди по ним циклом, а всё, что для одного, "
                   "сдвинь внутрь. Должно получиться так:"] + ["    " + x for x in value_loop(unit, c, k, values)]
        elif question and asked and isinstance(arg, ast.Constant):
            kind = (declared_types(unit.file, fn)[0] + [None] * 9)[k]
            made = f"input({segment(unit, arg)})"
            fix = ["Спроси через input:"]
            before, after = line.strip(), put_in_line(unit, arg, f"{kind}({made})" if kind in ("int", "float") else made).strip()
        else:
            continue
        add(2, "✗", unit.file, c.lineno, title, fix, why, kind="sheetvalue", key=f"sheetvalue:{fn.name}:{c.lineno}", node=arg, before=before,
            after=after)
        return


def value_told(unit):
    """Про неверное значение в вызове функции уже сказано: вывод и падение - его следствие."""
    return any(f["kind"] in ("sheetvalue", "boolnone") and f["file"] == unit.file and cell_of(unit.file, f["line"]) == unit.cell for f in FOUND)


def one_value_only(unit, task, r, title, number):
    """Программа работает для одного значения, а по листу их несколько: guess_age("anna") без qzxwvk. Функция отвечает верно, не
    хватает цикла. Находка сделана - True."""
    if any(f["kind"] == "example" and f["file"] == unit.file and "программа работает только для" in f["title"] and
           cell_of(unit.file, f["line"]) == unit.cell for f in FOUND):
        return True                             # второй пример той же задачи: причина одна
    values = sheet_values(task)
    texts = {n.value for n in program_nodes(unit) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    lost = [v for v in values if v not in texts]
    if not lost or r["waiting"]:
        return False
    for c, k, text in own_calls(unit, task):
        past = [e for e in r.get("calls", []) if e["name"] == call_name(c) and e["done"] and not e["raised"]]
        ret = past[-1]["ret"].strip("'\"") if past else "None"
        line = next((w for run in task["runs"] if not run.get("offline") for w in normalize_output(run["out"]) if
                     re.search(rf"(?<!\w){re.escape(text)}(?!\w)", w)), "")
        if text not in values or loop_over_values(unit, c)[0] is not None or ret == "None" or ret not in line:
            continue
        add(3, "✗", unit.file, c.lineno, f"{title}: программа работает только для «{text}»",
            [f"{call_name(c)} отвечает верно, но по листу нужны все значения: {word_list(values)}. Пройди по ним циклом, а всё, что для "
             "одного, сдвинь внутрь. Должно получиться так:"] + ["    " + x for x in value_loop(unit, c, k, values)],
            f"В примере на каждое значение своя строка, а «{lost[0]}» в программе нет.", kind="example", key=f"example:{unit.cell}:{number}",
            node=c.args[k])
        return True
    return False


def whole_line(unit, r, i, want, line_no):
    """Напечатано не то и не в том порядке («50: » вместо «anna: 50»), а всё нужное лежит в переменных: какой должна быть строка
    с print. (предложение, было, стало) или None."""
    stmt = stmt_at(unit, line_no)
    call = stmt.value if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) else None
    if call is None or call_name(call) != "print" or not call.args or call.keywords or call.lineno != call.end_lineno:
        return None
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    e = max((e for e in r.get("calls", []) if e["done"] and not e["raised"] and e["name"] in unit.funcs and (
        upto is None or e["order"] < upto)), key=lambda e: e["order"], default=None)
    c = max((a for a in ast.walk(unit.tree) if isinstance(a, ast.Assign) and a.lineno < line_no and isinstance(a.targets[0], ast.Name) and
             isinstance(a.value, ast.Call) and e is not None and call_name(a.value) == e["name"]), key=lambda a: a.lineno, default=None)
    if c is None or function_of(stmt, unit.parent) != function_of(c, unit.parent):
        return None
    known = {c.targets[0].id: e["ret"].strip("'\"")}
    for a, v in zip(c.value.args, e.get("vals", [])):
        if isinstance(a, ast.Name) and a.id != c.targets[0].id:
            known[a.id] = v.strip("'\"")
    known = {n: v for n, v in known.items() if v and v != "None" and re.search(rf"(?<![\w.]){re.escape(v)}(?![\w.]*\w)", want)}
    shown = {n.id for a in call.args for n in ast.walk(a) if isinstance(n, ast.Name)} & (set(unit.top) | set(known))
    if len(known) < 2 or len(set(known.values())) != len(known) or not shown <= set(known) or re.search(r"[{}\"\\]", want):
        return None
    text = want
    for n, v in sorted(known.items(), key=lambda x: -len(x[1])):
        text = re.sub(rf"(?<![\w.{{]){re.escape(v)}(?![\w.]*[\w}}])", "{" + n + "}", text, count=1)
    if any("{" + n + "}" not in text for n in known):
        return None
    line = source_line(unit.file, line_no)
    new = (line[:char_col(line, call.args[0].col_offset)] + f'f"{text}"' + line[char_col(line, call.args[-1].end_col_offset):]).strip()
    parts = word_list([f"{v} (это {n})" for n, v in sorted(known.items(), key=lambda x: want.find(x[1]))])
    return (f"По листу в этой строке {parts} - в таком порядке:", line.strip(), new) if new != line.strip() else None


# ------------------------------------------------ функция по спецификации отвечает True или False (его РНО2, add_points)
def true_or_false(file, fn):
    """(когда True, когда False) словами из «Результат», если по спецификации функция отвечает только True или False. Иначе None."""
    result = parse_spec(ast.get_docstring(fn) or "").get("result") or ""
    if declared_types(file, fn)[1] != "bool" or "None" in result:
        return None
    yes, no = (re.search(rf"{w}\b\s*,?\s*(?:если|когда)\s+([^;.]*)", result) for w in ("True", "False"))
    return (" ".join(yes.group(1).split()), " ".join(no.group(1).split())) if yes and no else None


def looks_bool(node):
    return isinstance(node, (ast.Compare, ast.BoolOp, ast.Name)) or isinstance(node, ast.Constant) and isinstance(node.value, bool) or \
        isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) or isinstance(node, ast.Call)


def check_none_for_false(unit):
    """return None там, где спецификация обещает False: одна находка на функцию, со всеми такими строками."""
    for fn in unit.funcs.values():
        said = true_or_false(unit.file, fn)
        rows = sorted((r for r in own_statements(fn) if returns_plain_none(r)), key=lambda r: r.lineno) if said else []
        if not rows:
            continue
        line = source_line(unit.file, rows[-1].lineno)
        also = [str(r.lineno) for r in rows[:-1]]
        add(2, "✗", unit.file, rows[-1].lineno, f"{fn.name} возвращает None, а по спецификации здесь False",
            [f"В спецификации сказано: False, если {said[1]}. None - это не False" + (
                f". Поменяй так же и {plural(len(also), 'строку', 'строки', 'строки')} {', '.join(also)}:" if also else ":")],
            f"По спецификации {fn.name} отвечает только True или False.", kind="boolnone", key=f"boolnone:{fn.name}", node=rows[-1],
            before=line.strip(), after=line.strip().replace("return None", "return False") if "None" in line else "return False")
        FOUND[-1]["lines"] = [r.lineno for r in rows]


def bool_answer(unit, r, i, want):
    """По листу здесь True, а функция вернула число или текст: какую строку с return поменять. Находка сделана - True."""
    rets = r.get("out_rets") or []
    upto = rets[i] if i < len(rets) else None
    e = max((e for e in r.get("calls", []) if e["done"] and not e["raised"] and e["name"] in unit.funcs and (
        upto is None or e["order"] < upto)), key=lambda e: e["order"], default=None)
    fn = unit.funcs[e["name"]] if e is not None else None
    said = true_or_false(unit.file, fn) if fn is not None and want in ("True", "False") else None
    st = next((s for s in own_statements(fn) if isinstance(s, ast.Return) and s.lineno == e["line"]), None) if said else None
    if st is None or st.value is None or looks_bool(st.value) or e["ret"] in ("True", "False", "None"):
        return False
    line = source_line(unit.file, st.lineno)
    add(2, "✗", unit.file, st.lineno, f"{fn.name} возвращает {e['ret']}, а по спецификации здесь {want}",
        [f"По спецификации: True, если {said[0]}; False, если {said[1]}. Само значение возвращать не нужно:"],
        f"Это ответ на вызов {e['call']}.", kind="boolanswer", key=f"boolanswer:{fn.name}", node=st, before=line.strip(), after=f"return {want}")
    return True


# ============================================================== примеры из листов (собраны из эталонов)
# Ключ - файл (lab11 ... lab15, rno2). Для каждой задачи: часть (1 - на занятии, 2 - дома), номер, название,
# функции эталона, примеры - ввод и вывод программы (без строк протокола тестов), "named" - функции, названные в самом
# условии, "calls" - вызовы и ответы по листу (их выполняет check_sheet_calls).
PROFILES = {
    'lab11': {'tasks': [{'part': 1, 'n': 1, 'title': 'Сумма цифр', 'funcs': ['digit_sum'], 'runs': [{'in': ['1234'], 'out': 'Число: 1234\nСумма цифр: 10'}], 'named': ['digit_sum'], 'calls': [{'call': 'digit_sum(1234)', 'want': '10'}, {'call': 'digit_sum(0)', 'want': '0'}]}, {'part': 1, 'n': 2, 'title': 'Середина слова', 'funcs': ['middle'], 'runs': [{'in': ['программа'], 'out': 'Слово: программа\nСередина: р'}, {'in': ['Python'], 'out': 'Слово: Python\nСередина: th'}], 'named': ['middle'], 'calls': [{'call': 'middle("кот")', 'want': "'о'"}, {'call': 'middle("мама")', 'want': "'ам'"}, {'call': 'middle("я")', 'want': "'я'"}]}, {'part': 1, 'n': 3, 'title': 'Дыры в спецификации', 'funcs': ['grade_text'], 'runs': [], 'named': ['grade_text'], 'given': {'grade_text': 'def grade_text(points):\n    """\n    Переводит баллы в оценку.\n    Параметр points: баллы за экзамен\n    Результат: "отлично", "хорошо", "удовлетворительно"\n        или "неудовлетворительно"\n    """\n    if points >= 90:\n        return "отлично"\n    if points >= 75:\n        return "хорошо"\n    if points >= 50:\n        return "удовлетворительно"\n    return "неудовлетворительно"'}, 'explore': {'codes': [], 'what': 'что подал, чего ждал и что функция вернула на самом деле (или какая ошибка случилась)', 'sample': "grade_text(60) -> 'удовлетворительно'"}}, {'part': 2, 'n': 1, 'title': 'Реализуй по спецификации', 'funcs': ['count_long_words', 'raise_prices'], 'runs': [], 'named': ['count_long_words', 'raise_prices'], 'calls': [{'call': 'count_long_words("Мама мыла раму", 4)', 'want': '3'}, {'call': 'count_long_words("Я иду домой, а ты?", 6)', 'want': '1'}, {'do': 'prices = {"хлеб": 2.5, "сыр": 9.5, "кофе": 12.0}'}, {'call': 'raise_prices(prices, 10)', 'want': '1'}, {'call': 'prices', 'want': "{'хлеб': 2.75, 'сыр': 10.45, 'кофе': 13.2}"}]}, {'part': 2, 'n': 2, 'title': 'Книжная полка', 'funcs': ['parse_book', 'books_of', 'add_book'], 'runs': [{'in': ['Мастер и Маргарита; Булгаков; 1967', 'Собачье сердце; Булгаков; 1925', 'мастер и маргарита; Булгаков; 1967', 'Война и мир; Толстой; 1869', '', 'булгаков'], 'out': 'Книга: Мастер и Маргарита; Булгаков; 1967\nКнига: Собачье сердце; Булгаков; 1925\nКнига: мастер и маргарита; Булгаков; 1967\nТакая книга уже есть\nКнига: Война и мир; Толстой; 1869\nКнига: \nАвтор: булгаков\nМастер и Маргарита\nСобачье сердце'}], 'named': ['parse_book', 'books_of', 'add_book'], 'calls': [{'call': 'parse_book("Мастер и Маргарита; Булгаков; 1967")', 'want': "('Мастер и Маргарита', 'Булгаков', 1967)"}, {'do': 'books = [("Мастер и Маргарита", "Булгаков", 1967), ("Собачье сердце", "Булгаков", 1925)]'}, {'call': 'books_of(books, "булгаков")', 'want': "['Мастер и Маргарита', 'Собачье сердце']"}, {'call': 'add_book(books, ("мастер и маргарита", "Булгаков", 1967))', 'want': 'False'}, {'call': 'add_book(books, ("Война и мир", "Толстой", 1869))', 'want': 'True'}, {'call': 'len(books)', 'want': '3'}]}]},
    'lab12': {'tasks': [{'part': 1, 'n': 1, 'title': 'Медиана', 'funcs': ['median'], 'runs': [{'in': ['5 1 3'], 'out': 'Числа через пробел: 5 1 3\nМедиана: 3.0'}, {'in': ['4 1 3 2'], 'out': 'Числа через пробел: 4 1 3 2\nМедиана: 2.5'}, {'in': [''], 'out': 'Числа через пробел: \nЧисел нет'}], 'named': ['median'], 'calls': [{'call': 'median([5, 1, 3])', 'want': '3'}, {'call': 'median([4, 1, 3, 2])', 'want': '2.5'}, {'do': 'data = [5, 1, 3]'}, {'call': 'median(data)', 'want': '3'}, {'call': 'data', 'want': '[5, 1, 3]'}]}, {'part': 1, 'n': 2, 'title': 'Большие буквы', 'funcs': ['uppercase'], 'runs': [{'in': ['мама МЫЛА Раму'], 'out': 'Слова через пробел: мама МЫЛА Раму\nСлова: МАМА МЫЛА РАМУ\nИзменилось: 2'}, {'in': ['кот, пёс!'], 'out': 'Слова через пробел: кот, пёс!\nСлова: КОТ, ПЁС!\nИзменилось: 2'}], 'named': ['uppercase'], 'calls': [{'do': 'words = ["мама", "МЫЛА", "Раму"]'}, {'call': 'uppercase(words)', 'want': '2'}, {'call': 'words', 'want': "['МАМА', 'МЫЛА', 'РАМУ']"}]}, {'part': 1, 'n': 3, 'title': 'Чужой код: heron', 'funcs': ['heron'], 'runs': [], 'named': ['heron'], 'given': {'heron': 'def heron(x, s):\n    if type(x) != float and type(x) != int:\n        return -1\n    if x < 0:\n        return -2\n    if s < 0:\n        return -3\n    y = 1\n    x1 = x\n    while abs(y - x) > 10**-s:\n        x = (y + x) / 2\n        y = x1 / x\n    return round(x, s)'}, 'explore': {'codes': ['-1', '-2', '-3'], 'what': 'что подал, что функция вернула (или что случилось) и что ты понял', 'sample': 'heron(9, 2) -> 3.0'}}, {'part': 2, 'n': 1, 'title': 'Объём коробки по спецификациям', 'funcs': ['is_vector', 'dot_product', 'cross_product', 'triple_product', 'box_volume'], 'runs': [], 'named': ['is_vector', 'dot_product', 'cross_product', 'triple_product', 'box_volume'], 'calls': [{'call': 'is_vector((1, 2, 3))', 'want': 'True'}, {'call': 'is_vector([1, 2, 3])', 'want': 'False'}, {'call': 'dot_product((1, 2, 3), (4, 5, 6))', 'want': '32'}, {'call': 'cross_product((1, 2, 3), (4, 5, 6))', 'want': '(-3, 6, -3)'}, {'call': 'triple_product((1, 2, 3), (4, 5, 6), (7, 8, 10))', 'want': '-3'}, {'call': 'box_volume((1, 2, 3), (4, 5, 6), (7, 8, 10))', 'want': '3'}, {'call': 'box_volume((1, 2, 3), (4, 5), (7, 8, 10))', 'want': 'None'}, {'call': 'is_vector((1, "2", 3))', 'want': 'False', 'spec': True}, {'call': 'dot_product((1, 2), (4, 5, 6))', 'want': 'None', 'spec': True}, {'call': 'cross_product((1, 2, 3), [4, 5, 6])', 'want': 'None', 'spec': True}, {'call': 'triple_product((1, 2, 3), (4, 5, 6), [7, 8, 10])', 'want': 'None', 'spec': True}, {'call': 'box_volume((2, 0, 0), (0, 3, 0), (0, 0, -4))', 'want': '24', 'spec': True}]}, {'part': 2, 'n': 2, 'title': 'Периметр многоугольника', 'funcs': ['parse_point', 'distance', 'perimeter'], 'runs': [{'in': ['0 0', '4 0', '4 3', '0 3', ''], 'out': 'Вершина (x y): 0 0\nВершина (x y): 4 0\nВершина (x y): 4 3\nВершина (x y): 0 3\nВершина (x y): \nПериметр: 14.00'}, {'in': ['1 1', '2 2', ''], 'out': 'Вершина (x y): 1 1\nВершина (x y): 2 2\nВершина (x y): \nЭто не многоугольник: нужно хотя бы три вершины'}], 'named': ['parse_point', 'distance', 'perimeter'], 'calls': [{'call': 'parse_point("3 4")', 'want': '(3.0, 4.0)'}, {'call': 'distance((0, 0), (3, 4))', 'want': '5.0'}, {'call': 'perimeter([(0, 0), (4, 0), (4, 3), (0, 3)])', 'want': '14.0'}]}]},
    'lab13': {'tasks': [{'part': 1, 'n': 1, 'title': 'Разница в возрасте', 'funcs': ['age_difference'], 'runs': [], 'named': ['age_difference'], 'given': {'age_difference': 'def age_difference(age1: int, age2: int) -> int:\n    """\n    Разница в возрасте двух людей.\n\n    Сигнатура: age_difference: int, int -> int\n    Параметр age1: возраст первого человека\n    Параметр age2: возраст второго человека\n    Результат: на сколько лет старший человек старше младшего;\n        0, если они одного возраста\n    Предусловие: age1 >= 0 и age2 >= 0\n    Побочные эффекты: нет\n    """\n    return age1 - age2'}, 'bugs': 3, 'tested': ['age_difference'], 'testnames': ['test_age_difference'], 'note': True}, {'part': 1, 'n': 2, 'title': 'Сначала тесты', 'funcs': ['average'], 'runs': [], 'named': ['average'], 'bugs': 0, 'tested': ['average'], 'testnames': ['test_average'], 'negative': ['average'], 'note': True, 'start': {'average': 'def average(numbers: list) -> float:\n    """\n    Среднее арифметическое чисел списка.\n\n    Сигнатура: average: list -> float\n    Параметр numbers: список чисел (int или float)\n    Результат: сумма чисел, делённая на их количество;\n        None, если список пустой\n    Предусловие: в списке только числа\n    Побочные эффекты: нет\n    """\n    pass'}}, {'part': 1, 'n': 3, 'title': 'Сделай тестируемой', 'funcs': ['ticket_price'], 'runs': [], 'named': ['ticket_price'], 'bugs': 0, 'tested': ['ticket_price'], 'testnames': ['test_ticket_price'], 'start': {}}, {'part': 2, 'n': 1, 'title': 'Тест-драйвер для мероприятий', 'funcs': ['free_places', 'event_line', 'next_number'], 'runs': [], 'named': ['free_places', 'event_line', 'next_number'], 'given': {'free_places': 'def free_places(events: dict, room: str) -> int:\n    """\n    Сколько всего свободных мест в мероприятиях одного зала.\n\n    Сигнатура: free_places: dict, str -> int\n    Параметр events: словарь мероприятий: номер -> словарь\n        с ключами "title", "room", "max", "count"\n    Параметр room: название зала, например "A12"\n    Результат: сумма max - count по всем мероприятиям, у которых\n        "room" равно room; 0, если в зале нет мероприятий\n    Предусловие: у каждого мероприятия count <= max\n    Побочные эффекты: нет\n    """\n    free = 0\n    for number in events:\n        event = events[number]\n        if event["room"] == room:\n            free += event["max"] - event["count"]\n    return free', 'event_line': 'def event_line(number: int, event: dict) -> str:\n    """\n    Строка о мероприятии для списка.\n\n    Сигнатура: event_line: int, dict -> str\n    Параметр number: номер мероприятия\n    Параметр event: словарь с ключами "title", "room", "max", "count"\n    Результат: строка вида "101 Основы Python: 2 из 3"; если\n        свободных мест нет (count равно max), в конце строки\n        добавлено ", мест нет"\n    Предусловие: count <= max\n    Побочные эффекты: нет\n    """\n    line = f"{number} {event[\'title\']}: {event[\'count\']} из {event[\'max\']}"\n    if event["count"] > event["max"]:\n        line += ", мест нет"\n    return line', 'next_number': 'def next_number(events: dict) -> int:\n    """\n    Номер для нового мероприятия.\n\n    Сигнатура: next_number: dict -> int\n    Параметр events: словарь мероприятий, ключи: номера мероприятий\n    Результат: номер на 1 больше самого большого номера в events;\n        101, если events пустой\n    Предусловие: нет\n    Побочные эффекты: нет\n    """\n    return 101 + len(events)'}, 'bugs': 3, 'tested': ['free_places', 'event_line', 'next_number'], 'testnames': [], 'note': True}]},
    'lab14': {'tasks': [{'part': 1, 'n': 1, 'title': 'Разница в возрасте: негативные тесты', 'funcs': ['age_difference'], 'runs': [], 'named': ['age_difference'], 'calls': [{'call': 'age_difference(20, 15)', 'want': '5', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(15, 20)', 'want': '5', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(30, 30)', 'want': '0', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(0, 40)', 'want': '40', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(40, 0)', 'want': '40', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference("20", 15)', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(15, "20")', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(2.5, 5)', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(5, 2.5)', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(-1, 20)', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}, {'call': 'age_difference(20, -1)', 'want': 'None', 'rule': 'Новое требование листа: если хотя бы один возраст меньше 0 или не целое число, функция возвращает None.'}], 'bugs': 0, 'tested': ['age_difference'], 'testnames': ['test_age_difference'], 'negative': ['age_difference'], 'note': True, 'start': {'age_difference': 'def age_difference(age1: int, age2: int) -> int:\n    """\n    Разница в возрасте двух людей.\n\n    Сигнатура: age_difference: int, int -> int\n    Параметр age1: возраст первого человека\n    Параметр age2: возраст второго человека\n    Результат: на сколько лет старший человек старше младшего;\n        0, если они одного возраста\n    Предусловие: age1 >= 0 и age2 >= 0\n    Побочные эффекты: нет\n    """\n    return abs(age1 - age2)'}}, {'part': 1, 'n': 2, 'title': 'Оценка по баллам', 'funcs': ['grade'], 'runs': [], 'named': ['grade'], 'given': {'grade': 'def grade(points: int) -> int:\n    """\n    Оценка за экзамен по числу баллов, как в немецком вузе.\n\n    Сигнатура: grade: int -> int\n    Параметр points: число баллов\n    Результат: 1, если баллов от 90 до 100; 2, если от 75 до 89;\n        3, если от 60 до 74; 4, если от 50 до 59; 5, если от 0\n        до 49; None, если points не целое число, меньше 0\n        или больше 100\n    Предусловие: нет\n    Побочные эффекты: нет\n    """\n    if type(points) != int or points < 0:\n        return None\n    if points > 90:\n        return 1\n    if points >= 75:\n        return 2\n    if points >= 60:\n        return 3\n    if points > 50:\n        return 4\n    return 5'}, 'bugs': 4, 'tested': ['grade'], 'testnames': [], 'negative': ['grade'], 'note': True}, {'part': 1, 'n': 3, 'title': 'Побочные эффекты', 'funcs': ['remove_negatives', 'count_positive'], 'runs': [], 'named': ['remove_negatives', 'count_positive'], 'bugs': 0, 'tested': ['remove_negatives', 'count_positive'], 'testnames': [], 'negative': ['remove_negatives']}, {'part': 1, 'n': 4, 'title': 'Код от ИИ: сохранение в JSON', 'funcs': ['save_students', 'load_students'], 'runs': [], 'named': ['save_students', 'load_students'], 'bugs': 0, 'tested': ['save_students', 'load_students'], 'testnames': ['test_save_load'], 'note': True, 'start': {'save_students': 'def save_students(students: dict, filename: str) -> None:\n    """\n    Сохраняет учёт студентов в файл в формате JSON.\n\n    Сигнатура: save_students: dict, str -> None\n    Параметр students: словарь: номер студента -> его запись\n    Параметр filename: имя файла\n    Результат: нет (None)\n    Предусловие: нет\n    Побочные эффекты: файл filename записан заново\n    """\n    with open(filename, "w", encoding="utf-8") as f:\n        json.dump(students, f)', 'load_students': 'def load_students(filename: str) -> dict:\n    """\n    Загружает учёт студентов из файла, который записала save_students.\n\n    Сигнатура: load_students: str -> dict\n    Параметр filename: имя файла\n    Результат: тот же словарь, который сохранила save_students;\n        пустой словарь, если файла нет, он пустой или в нём не JSON\n    Предусловие: нет\n    Побочные эффекты: нет\n    """\n    try:\n        with open(filename, "r", encoding="utf-8") as f:\n            return json.load(f)\n    except FileNotFoundError:\n        return {}'}}, {'part': 2, 'n': 1, 'title': 'Тесты для двоичного поиска', 'funcs': ['binary_search'], 'runs': [], 'named': ['binary_search'], 'given': {'binary_search': 'def binary_search(items: list, target: int) -> int:\n    """\n    Ищет число в отсортированном списке делением пополам.\n\n    Сигнатура: binary_search: list, int -> int\n    Параметр items: список целых чисел по возрастанию, без повторов\n    Параметр target: число, которое ищем\n    Результат: индекс target в items; -1, если target в items нет\n    Предусловие: items отсортирован по возрастанию, без повторов\n    Побочные эффекты: нет\n    """\n    left = 0\n    right = len(items) - 1\n    while left < right:\n        middle = (left + right) // 2\n        if items[middle] == target:\n            return middle\n        if items[middle] < target:\n            left = middle + 1\n        else:\n            right = middle - 1\n    return -1'}, 'bugs': 5, 'tested': ['binary_search'], 'testnames': [], 'note': True}, {'part': 2, 'n': 2, 'title': 'Парковка', 'funcs': ['parking_fee', 'parse_time'], 'runs': [{'in': ['2:15'], 'out': 'Время стоянки (часы:минуты): 2:15\nК оплате: 6 евро'}, {'in': ['0:20'], 'out': 'Время стоянки (часы:минуты): 0:20\nК оплате: 0 евро'}, {'in': ['abc'], 'out': 'Время стоянки (часы:минуты): abc\nНеверное время'}], 'named': ['parking_fee', 'parse_time'], 'calls': [{'call': 'parse_time("2:15")', 'want': '135'}, {'call': 'parse_time("abc")', 'want': 'None'}, {'call': 'parking_fee(135)', 'want': '6'}, {'call': 'parking_fee(20)', 'want': '0'}], 'bugs': 0, 'tested': ['parking_fee', 'parse_time'], 'testnames': [], 'negative': ['parking_fee', 'parse_time']}]},
    'lab15': {'tasks': [{'part': 1, 'n': 1, 'title': 'Сокращённое имя', 'funcs': ['short_name'], 'runs': [], 'named': ['short_name'], 'bugs': 0, 'tested': ['short_name'], 'testnames': [], 'negative': ['short_name']}, {'part': 1, 'n': 2, 'title': 'От тестов к коду', 'funcs': ['bonus_points'], 'runs': [], 'named': ['bonus_points'], 'bugs': 0, 'tested': ['bonus_points'], 'testnames': ['test_bonus_points'], 'negative': ['bonus_points'], 'start': {}}, {'part': 1, 'n': 3, 'title': 'От кода к спецификации', 'funcs': ['judge_score'], 'runs': [], 'named': ['judge_score'], 'given': {'judge_score': 'def judge_score(scores: list) -> float:\n    if len(scores) < 3:\n        return None\n    total = sum(scores) - min(scores) - max(scores)\n    return total / (len(scores) - 2)'}, 'bugs': 0, 'tested': ['judge_score'], 'testnames': [], 'negative': ['judge_score']}, {'part': 1, 'n': 4, 'title': 'Файл от лектора: дроби', 'funcs': ['ggt', 'kuerzen', 'addieren'], 'runs': [], 'named': ['ggt', 'kuerzen', 'addieren'], 'bugs': 0, 'tested': ['ggt', 'kuerzen', 'addieren'], 'testnames': ['test__ggt', 'test_addieren', 'test_kuerzen'], 'start': {'ggt': 'def ggt(a: int, b: int) -> int:\n    """\n    Наибольший общий делитель двух целых чисел.\n\n    Signatur: ggt: int int -> int\n    Parameter a: целое число\n    Parameter b: целое число\n    Rückgabewert: наибольшее g > 0, на которое делятся и a, и b;\n        0, если a и b оба равны 0\n    Vorbedingung: Keine\n    Seiteneffekte: Keine\n    """\n    while b != 0:\n        r = a % b\n        a = b\n        b = r\n    return a', 'kuerzen': 'def kuerzen(z: int, n: int) -> tuple:\n    """\n    Сокращает дробь z/n.\n\n    Signatur: kuerzen: int int -> (int, int)\n    Parameter z: числитель\n    Parameter n: знаменатель\n    Rückgabewert: два целых числа x и y, такие что z/n = x/y,\n        у x и y нет общих делителей больше 1 и y > 0 (знак дроби\n        у числителя); None, если n равно 0\n    Vorbedingung: Keine\n    Seiteneffekte: Keine\n    """\n    pass', 'addieren': 'def addieren(z1: int, n1: int, z2: int, n2: int) -> tuple:\n    if n1 == 0 or n2 == 0:\n        return None\n    return kuerzen(z1 * n2 + z2 * n1, n1 * n2)'}}, {'part': 2, 'n': 1, 'title': 'Сделай тестируемой: счёт за свет', 'funcs': ['used_energy', 'energy_price'], 'runs': [{'in': ['1200', '1350', '1350', '1500'], 'out': 'Прошлые показания: 1200\nНовые показания: 1350\nРасход: 150 кВтч, к оплате: 52.50 евро\nВсего по всем счетам: 52.50 евро\nПрошлые показания: 1350\nНовые показания: 1500\nРасход: 150 кВтч, к оплате: 52.50 евро\nВсего по всем счетам: 105.00 евро'}], 'named': [], 'bugs': 0, 'tested': ['used_energy', 'energy_price'], 'testnames': [], 'negative': ['used_energy', 'energy_price'], 'start': {}}, {'part': 2, 'n': 2, 'title': 'Треугольник', 'funcs': ['parse_sides', 'triangle_kind'], 'runs': [{'in': ['3 4 5'], 'out': 'Стороны через пробел: 3 4 5\nТреугольник: разносторонний'}, {'in': ['1 2 3'], 'out': 'Стороны через пробел: 1 2 3\nИз таких отрезков треугольник не сложить'}, {'in': ['3 4'], 'out': 'Стороны через пробел: 3 4\nНужно три числа через пробел'}], 'named': ['parse_sides', 'triangle_kind'], 'bugs': 0, 'tested': ['parse_sides', 'triangle_kind'], 'testnames': [], 'negative': ['parse_sides', 'triangle_kind']}]},
    'lab16': {'tasks': [{'part': 1, 'n': 1, 'title': 'Знакомство', 'funcs': [], 'runs': [{'in': [], 'out': 'Привет, меня зовут Курт. Мой возраст: 20.\nПривет, меня зовут Анна. Мой возраст: 19.\nПривет, меня зовут Курт. Мой возраст: 21.\nПривет, меня зовут Анна. Мой возраст: 19.', 'uses': {'introduce': 1, 'birthday': 2}}], 'named': [], 'classes': {'Person': {'init': ['name', 'age'], 'attrs': {'name': 'name', 'age': 'age'}, 'methods': {'introduce': {'params': [], 'returns': False, 'bool': False, 'changes': []}, 'birthday': {'params': [], 'returns': False, 'bool': False, 'changes': ['age']}}, 'str': False, 'sample': 'Person("Курт", 20)', 'about': {'name': 'имя', 'age': 'возраст', 'introduce': 'печатает приветствие: Привет, меня зовут Курт. Мой возраст: 20.', 'birthday': 'день рождения: возраст становится больше на 1'}, 'used': ['birthday', 'introduce']}}, 'objects': [{'do': 'person = Person("Лев", 30)', 'cls': 'Person'}, {'ask': 'person.name', 'why': 'Имя из скобок должно лежать в атрибуте name.', 'cls': 'Person', 'want': "'Лев'"}, {'ask': 'person.age', 'why': 'Возраст из скобок должен лежать в атрибуте age.', 'cls': 'Person', 'want': '30'}, {'shows': 'person.introduce()', 'why': 'Приветствие - как в листе, с именем и возрастом этого человека.', 'cls': 'Person', 'want': 'Привет, меня зовут Лев. Мой возраст: 30.'}, {'do': 'person.birthday()', 'move': 1, 'cls': 'Person'}, {'ask': 'person.age', 'why': 'После дня рождения возраст больше на 1. Новое число нужно записать в объект.', 'cls': 'Person', 'want': '31'}, {'shows': 'person.introduce()', 'why': 'После дня рождения приветствие показывает новый возраст.', 'cls': 'Person', 'want': 'Привет, меня зовут Лев. Мой возраст: 31.'}]}, {'part': 1, 'n': 2, 'title': 'Мероприятие', 'funcs': [], 'runs': [{'in': [], 'out': 'Концерт: свободно 5 из 5\nTrue\nКонцерт: свободно 2 из 5\nFalse\n2', 'uses': {'free_places': 0, 'book': 1}}], 'named': [], 'classes': {'Event': {'init': ['title', 'places'], 'attrs': {'title': 'title', 'places': 'places', 'booked': '0'}, 'methods': {'free_places': {'params': [], 'returns': True, 'bool': False, 'changes': []}, 'book': {'params': ['count'], 'returns': True, 'bool': True, 'changes': ['booked']}}, 'str': True, 'sample': 'Event("Концерт", 5)', 'about': {'title': 'название', 'places': 'сколько мест всего', 'booked': 'сколько мест занято', 'free_places': 'возвращает, сколько мест свободно', 'book': 'бронирует count мест и возвращает True. Если столько свободных мест нет, ничего не меняет и возвращает False', '__str__': 'печатает строку вида Концерт: свободно 5 из 5'}, 'used': ['book', 'free_places']}}, 'objects': [{'do': 'party = Event("Вечеринка", 5)', 'cls': 'Event'}, {'ask': 'party.free_places()', 'why': 'У нового мероприятия свободны все места: свободно = всего минус занято.', 'cls': 'Event', 'want': '5'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Из 5 мест просят 2 - бронь должна пройти, ответ True.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.booked', 'why': 'Бронь прошла: в booked лежит, сколько мест занято, - 2.', 'cls': 'Event', 'want': '2'}, {'ask': 'party.free_places()', 'why': 'Бронь прошла: 2 места из 5 заняты, свободно должно стать 3.', 'cls': 'Event', 'want': '3'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Свободно 3 места, просят 2 - бронь должна пройти.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.free_places()', 'why': 'Две брони по 2 места - занято 4. Новая бронь прибавляется к старой, а не заменяет её.', 'cls': 'Event', 'want': '1'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Осталось 1 место, просят 2 - бронь не проходит, ответ False.', 'cls': 'Event', 'want': 'False'}, {'ask': 'party.free_places()', 'why': 'Бронь не прошла - значит, и мест занято столько же. Сначала проверка, потом изменение.', 'cls': 'Event', 'want': '1'}, {'ask': 'party.book(1)', 'move': 1, 'why': 'Осталось 1 место и просят 1 - это ещё можно: отказ, только когда просят больше, чем есть.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.free_places()', 'why': 'Последнее место занято, свободно 0.', 'cls': 'Event', 'want': '0'}, {'shows': 'print(party)', 'why': 'Строку для print возвращает __str__. Сверь её с листом буква в букву.', 'cls': 'Event', 'want': 'Вечеринка: свободно 0 из 5'}]}, {'part': 1, 'n': 3, 'title': 'Касса', 'funcs': [], 'runs': [{'in': ['1', '4', '1', '2', '7', '0'], 'out': '1 Концерт: свободно 5 из 5\n2 Театр: свободно 3 из 3\n3 Кино: свободно 10 из 10\nНомер (0 - конец): 1\nСколько билетов: 4\nБилеты проданы.\nНомер (0 - конец): 1\nСколько билетов: 2\nСтолько мест нет.\nНомер (0 - конец): 7\nТакого мероприятия нет.\nНомер (0 - конец): 0\n1 Концерт: свободно 1 из 5\n2 Театр: свободно 3 из 3\n3 Кино: свободно 10 из 10', 'asks': [3, 4, 6, 7, 9, 11], 'uses': {'book': 5}}], 'named': [], 'classes': {'Event': {'init': ['title', 'places'], 'attrs': {'title': 'title', 'places': 'places', 'booked': '0'}, 'methods': {'free_places': {'params': [], 'returns': True, 'bool': False, 'changes': []}, 'book': {'params': ['count'], 'returns': True, 'bool': True, 'changes': ['booked']}}, 'str': True, 'sample': 'Event("Концерт", 5)', 'about': {'title': 'название', 'places': 'сколько мест всего', 'booked': 'сколько мест занято', 'free_places': 'возвращает, сколько мест свободно', 'book': 'бронирует count мест и возвращает True. Если столько свободных мест нет, ничего не меняет и возвращает False', '__str__': 'печатает строку вида Концерт: свободно 5 из 5'}, 'used': ['book']}}, 'objects': [{'do': 'party = Event("Вечеринка", 5)', 'cls': 'Event'}, {'ask': 'party.free_places()', 'why': 'У нового мероприятия свободны все места: свободно = всего минус занято.', 'cls': 'Event', 'want': '5'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Из 5 мест просят 2 - бронь должна пройти, ответ True.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.booked', 'why': 'Бронь прошла: в booked лежит, сколько мест занято, - 2.', 'cls': 'Event', 'want': '2'}, {'ask': 'party.free_places()', 'why': 'Бронь прошла: 2 места из 5 заняты, свободно должно стать 3.', 'cls': 'Event', 'want': '3'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Свободно 3 места, просят 2 - бронь должна пройти.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.free_places()', 'why': 'Две брони по 2 места - занято 4. Новая бронь прибавляется к старой, а не заменяет её.', 'cls': 'Event', 'want': '1'}, {'ask': 'party.book(2)', 'move': 1, 'why': 'Осталось 1 место, просят 2 - бронь не проходит, ответ False.', 'cls': 'Event', 'want': 'False'}, {'ask': 'party.free_places()', 'why': 'Бронь не прошла - значит, и мест занято столько же. Сначала проверка, потом изменение.', 'cls': 'Event', 'want': '1'}, {'ask': 'party.book(1)', 'move': 1, 'why': 'Осталось 1 место и просят 1 - это ещё можно: отказ, только когда просят больше, чем есть.', 'cls': 'Event', 'want': 'True'}, {'ask': 'party.free_places()', 'why': 'Последнее место занято, свободно 0.', 'cls': 'Event', 'want': '0'}, {'shows': 'print(party)', 'why': 'Строку для print возвращает __str__. Сверь её с листом буква в букву.', 'cls': 'Event', 'want': 'Вечеринка: свободно 0 из 5'}], 'copied': True, 'whole_input': True}, {'part': 2, 'n': 1, 'title': 'Карты столовой', 'funcs': [], 'runs': [{'in': ['1', '3', '102', '5', '2', '102', '10', '3', '102', '5', '1', '0'], 'out': '1 - все карты, 2 - пополнить, 3 - оплатить, 0 - выход\nКоманда: 1\n101 Анна: 12 евро\n102 Борис: 3 евро\n103 Вера: 20 евро\nКоманда: 3\nНомер карты: 102\nСумма: 5\nНе хватает денег.\nКоманда: 2\nНомер карты: 102\nСумма: 10\nКарта пополнена.\nКоманда: 3\nНомер карты: 102\nСумма: 5\nОплачено.\nКоманда: 1\n101 Анна: 12 евро\n102 Борис: 8 евро\n103 Вера: 20 евро\nКоманда: 0', 'asks': [1, 5, 6, 7, 9, 10, 11, 13, 14, 15, 17, 21], 'uses': {'pay': 8, 'top_up': 12}}, {'in': ['3', '105', '0'], 'out': '1 - все карты, 2 - пополнить, 3 - оплатить, 0 - выход\nКоманда: 3\nНомер карты: 105\nТакой карты нет.\nКоманда: 0', 'asks': [1, 2, 4]}], 'named': [], 'classes': {'Card': {'init': ['owner', 'balance'], 'attrs': {'owner': 'owner', 'balance': 'balance'}, 'methods': {'top_up': {'params': ['amount'], 'returns': False, 'bool': False, 'changes': ['balance']}, 'pay': {'params': ['price'], 'returns': True, 'bool': True, 'changes': ['balance']}}, 'str': True, 'sample': 'Card("Анна", 12)', 'about': {'owner': 'имя владельца', 'balance': 'сколько евро на карте', 'top_up': 'пополняет карту на amount евро', 'pay': 'оплачивает покупку и возвращает True. Если денег на карте не хватает, ничего не меняет и возвращает False', '__str__': 'печатает строку вида Анна: 12 евро'}, 'used': ['pay', 'top_up']}}, 'objects': [{'do': 'card = Card("Лев", 10)', 'cls': 'Card'}, {'ask': 'card.balance', 'why': 'Сумма из скобок должна лежать в атрибуте balance.', 'cls': 'Card', 'want': '10'}, {'do': 'card.top_up(5)', 'move': 1, 'cls': 'Card'}, {'ask': 'card.balance', 'why': 'Было 10 евро, пополнили на 5 - стало 15. Новая сумма прибавляется к старой.', 'cls': 'Card', 'want': '15'}, {'ask': 'card.pay(4)', 'move': 1, 'why': 'На карте 15 евро, покупка за 4 проходит, ответ True.', 'cls': 'Card', 'want': 'True'}, {'ask': 'card.balance', 'why': 'Покупка прошла: 15 минус 4.', 'cls': 'Card', 'want': '11'}, {'ask': 'card.pay(20)', 'move': 1, 'why': 'На карте 11 евро, покупка за 20 не проходит, ответ False.', 'cls': 'Card', 'want': 'False'}, {'ask': 'card.balance', 'why': 'Покупка не прошла - деньги остались на карте. Сначала проверка, потом изменение.', 'cls': 'Card', 'want': '11'}, {'ask': 'card.pay(11)', 'move': 1, 'why': 'На карте 11 евро и покупка за 11 - денег ровно хватает, отказа быть не должно.', 'cls': 'Card', 'want': 'True'}, {'ask': 'card.balance', 'why': 'Потратили всё, на карте 0.', 'cls': 'Card', 'want': '0'}, {'shows': 'print(card)', 'why': 'Строку для print возвращает __str__. Сверь её с листом буква в букву.', 'cls': 'Card', 'want': 'Лев: 0 евро'}], 'whole_input': True}]},
    'rno2': {'tasks': [{'part': 1, 'n': 2, 'title': 'Новый прайс', 'funcs': ['discounted'], 'runs': [{'in': [], 'out': 'Новые цены: [75.0, 30.0, 1]\nСтарые цены: [100, 40, 1.2]'}], 'named': ['discounted']}, {'part': 1, 'n': 3, 'title': 'Зачисление из PL3', 'funcs': ['next_number', 'enroll'], 'runs': [{'in': [], 'out': "1001\n1002\nNone\n{1001: {'name': 'Анна Вебер', 'gender': 'female'}, 1002: {'name': 'Борис Клейн', 'gender': 'male'}}"}], 'named': ['next_number', 'enroll']}, {'part': 1, 'n': 4, 'title': 'Возраст по имени', 'funcs': ['guess_age'], 'runs': [{'in': [], 'out': 'anna: 50\nqzxwvk: возраст неизвестен'}], 'named': ['guess_age']}, {'part': 2, 'n': 5, 'title': 'Удали лишнее', 'funcs': ['read_int', 'free_copies', 'menu_give'], 'runs': [{'in': ['1', '7', '1', '7', '1', '7', '2', '0'], 'out': '1 - выдать | 0 - выход\nВыбор: 1\nНомер книги: 7\nВыдано, осталось: 1\n1 - выдать | 0 - выход\nВыбор: 1\nНомер книги: 7\nВыдано, осталось: 0\n1 - выдать | 0 - выход\nВыбор: 1\nНомер книги: 7\nВсе экземпляры выданы\n1 - выдать | 0 - выход\nВыбор: 2\nНет такого пункта\n1 - выдать | 0 - выход\nВыбор: 0\nДо свидания'}], 'named': ['read_int', 'free_copies', 'menu_give']}, {'part': 2, 'n': 6, 'title': 'Оценка от 1.0 до 5.0', 'funcs': ['add_grade'], 'runs': [{'in': [], 'out': "False\nTrue\nTrue\nFalse\n{'Физика': 1.0, 'Химия': 5.0}"}], 'named': ['add_grade']}, {'part': 2, 'n': 7, 'title': 'Город по индексу', 'funcs': ['city'], 'runs': [{'in': [], 'out': '10115: Berlin\n04109: Leipzig'}], 'named': ['city']}, {'part': 2, 'n': 8, 'title': 'Курс без падений', 'funcs': ['convert'], 'runs': [{'in': [], 'out': '20 EUR = 21.014 USD\nXYZ: курс не получен'}, {'in': [], 'out': 'USD: курс не получен\nXYZ: курс не получен', 'offline': True}], 'named': ['convert']}, {'part': 3, 'n': 9, 'title': 'Студент по номеру', 'funcs': ['full_name'], 'runs': [{'in': [], 'out': 'Борис Клейн\nNone'}], 'named': ['full_name']}, {'part': 3, 'n': 10, 'title': 'Добавить баллы', 'funcs': ['add_points'], 'runs': [{'in': [], 'out': 'True\nFalse\n53'}], 'named': ['add_points']}, {'part': 3, 'n': 11, 'title': 'Зачислить', 'funcs': ['add_student'], 'runs': [{'in': [], 'out': "1005\n{'first': 'Дана', 'last': 'Фогель', 'points': 0}\nВера\n1001\n{1001: {'first': 'Егор', 'last': 'Ланг', 'points': 0}}"}], 'named': ['add_student']}, {'part': 3, 'n': 12, 'title': 'Кому не хватает', 'funcs': ['below_limit'], 'runs': [{'in': [], 'out': '[1002, 1004]\n[1004]\n[]'}], 'named': ['below_limit']}, {'part': 3, 'n': 13, 'title': 'Номера из ответа сайта', 'funcs': ['keys_to_int'], 'runs': [{'in': [], 'out': "Борис\n[1001, 1002]\n['1001', '1002']"}], 'named': ['keys_to_int']}], 'oral': ['def add(x):\n    x + 10\n\nprint(add(5))', 'def first(numbers):\n    for n in numbers:\n        return n\n\nprint(first([3, 4, 5]))', 'def double(x):\n    print(x * 2)\n\ny = double(4)\nprint(y)', 'def show():\n    print(genders)\n\ndef main():\n    genders = {"male", "female"}\n    show()\n\nmain()', 'def menu(choice):\n    if choice == "1":\n        print("Выдано")\n    elif choice == "2":\n        search()\n\nmenu("1")\nmenu("2")', 'grade = 6.0\nprint(grade > 5.0 and grade < 1.0)']},
    'sr2_2': {'tasks': [{'part': 1, 'n': 1, 'title': 'Тревога по пульсу', 'funcs': ['alarm'], 'runs': [{'in': [], 'out': 'True False False True False'}], 'named': ['alarm']}, {'part': 1, 'n': 2, 'title': 'Сдал экзамен', 'funcs': ['passed'], 'runs': [{'in': [], 'out': 'Сдали: [1.3, 2.0, 4.0]\nВсе оценки: [1.3, 4.7, 2.0, 5.0, 4.0]'}], 'named': ['passed']}, {'part': 1, 'n': 3, 'title': 'Счёт в кафе', 'funcs': ['total'], 'runs': [{'in': [], 'out': 'Итого: 25.5'}], 'named': ['total']}, {'part': 1, 'n': 4, 'title': 'Курсы на день', 'funcs': ['show_day'], 'runs': [{'in': [], 'out': '101 Йога: свободно 7\n102 Бокс: свободно 0\nКурсов: 2\nВ этот день курсов нет'}], 'named': ['show_day']}]},
    'sr2_3': {'tasks': [{'part': 1, 'n': 1, 'title': 'Давление в шинах', 'funcs': ['need_pump'], 'runs': [{'in': [], 'out': 'True False False True False'}], 'named': ['need_pump']}, {'part': 1, 'n': 2, 'title': 'Дорогие покупки', 'funcs': ['expensive'], 'runs': [{'in': [], 'out': 'Дорогие: [12.5, 40.0, 15.0]\nВсе цены: [12.5, 3.0, 10.0, 40.0, 7.5, 15.0]'}], 'named': ['expensive']}, {'part': 1, 'n': 3, 'title': 'Свободные комнаты', 'funcs': ['free_rooms'], 'runs': [{'in': [], 'out': '102: свободно 2\n103: свободно 1\nКомнат: 2\nСвободных комнат нет'}], 'named': ['free_rooms']}], 'starter': '# Самостоятельная СР2-3. Таймер - 20 минут.\n# 1. Запусти таймер и сразу нажми F5 в check.py - он запишет старт.\n# 2. Задачи по порядку. Сделал задачу - F5 в check.py и номер задачи:\n#    ✓ - дальше, иначе исправь то, что под «ГЛАВНОЕ».\n# 3. 3 минуты ничего не выходит - оставь pass и переходи к следующей.\n#    Файл всегда должен запускаться.\n# 4. На 15-й минуте - стоп: F5 в check.py и просто Enter (все задачи),\n#    исправь главное и вставь строку «Итог» в самый конец этого файла.\n#    На 20-й минуте отправь sr2_3.py и check_журнал.txt.\n\n# %% Задача 1 «Давление в шинах»\n# need_pump: float -> bool\ndef need_pump(pressure):\n    pass\n\n\nprint(need_pump(1.9), need_pump(2.0), need_pump(2.5),\n      need_pump(2.6), need_pump(2.2))\n\n# %% Задача 2 «Дорогие покупки»\n# expensive: list float -> list\ndef expensive(prices, limit):\n    pass\n\n\nprices = [12.5, 3.0, 10.0, 40.0, 7.5, 15.0]\nbig = expensive(prices, 10)\nprint("Дорогие:", big)\nprint("Все цены:", prices)\n\n# %% Задача 3 «Свободные комнаты»\n# free_rooms: dict -> None\ndef free_rooms(rooms):\n    for number in rooms:\n        room = rooms[number]       # запись этой комнаты: всё о ней бери из room\n        pass\n\n\nrooms = {\n    101: {"places": 2, "taken": 2},\n    102: {"places": 3, "taken": 1},\n    103: {"places": 1, "taken": 0},\n}\nfull = {201: {"places": 2, "taken": 2}}\nfree_rooms(rooms)\nfree_rooms(full)\n'},
    'sr2_4': {'tasks': [{'part': 1, 'n': 1, 'title': 'Холодильник', 'funcs': ['need_repair'], 'runs': [{'in': [], 'out': 'False True False False True'}], 'named': ['need_repair']}, {'part': 1, 'n': 2, 'title': 'Короткие треки', 'funcs': ['short_tracks'], 'runs': [{'in': [], 'out': 'Короткие: [3.5, 2.75, 1.5]\nВсе треки: [3.5, 4.0, 2.75, 6.25, 4.0, 1.5]'}], 'named': ['short_tracks']}, {'part': 1, 'n': 3, 'title': 'Не хватает до зачёта', 'funcs': ['need_points'], 'runs': [{'in': [], 'out': '1002 Анна: не хватает 5\n1003 Вера: не хватает 12\nСтудентов: 2\nВсе сдали'}], 'named': ['need_points']}], 'starter': '# Самостоятельная СР2-4. Таймер - на 15 минут.\n# 1. Запусти таймер и сразу нажми F5 в check.py - он запишет старт.\n# 2. Задачи по порядку. Сделал задачу - F5 в check.py и номер задачи:\n#    ✓ - дальше, иначе исправь то, что под «ГЛАВНОЕ».\n# 3. 3 минуты ничего не выходит - оставь pass и переходи к следующей.\n#    Файл всегда должен запускаться.\n# 4. Таймер зазвенел - финиш: F5 в check.py и сделай то, что под «ФИНИШ».\n#    Потом отправь sr2_4.py и check_журнал.txt.\n\n# %% Задача 1 «Холодильник»\n# need_repair: float -> bool\ndef need_repair(temp):\n    pass\n\n\nprint(need_repair(4.0), need_repair(1.5), need_repair(6.0),\n      need_repair(2.0), need_repair(7.0))\n\n# %% Задача 2 «Короткие треки»\n# short_tracks: list float -> list\ndef short_tracks(durations, limit):\n    pass\n\n\ndurations = [3.5, 4.0, 2.75, 6.25, 4.0, 1.5]\nshort = short_tracks(durations, 4.0)\nprint("Короткие:", short)\nprint("Все треки:", durations)\n\n# %% Задача 3 «Не хватает до зачёта»\n# need_points: dict -> None\ndef need_points(students):\n    pass\n\n\nstudents = {\n    1001: {"name": "Борис", "points": 72},\n    1002: {"name": "Анна", "points": 45},\n    1003: {"name": "Вера", "points": 38},\n}\nstrong = {\n    2001: {"name": "Дана", "points": 50},\n    2002: {"name": "Егор", "points": 91},\n}\nneed_points(students)\nneed_points(strong)\n'},
    'sr2_5': {'tasks': [{'part': 1, 'n': 1, 'title': 'Счёт в кафе', 'funcs': ['order_sum', 'tip', 'bill'], 'runs': [{'in': [], 'out': '7.5\n11.0\n26.95\n0'}], 'named': ['order_sum', 'tip', 'bill']}, {'part': 1, 'n': 2, 'title': 'Библиотека', 'funcs': ['give', 'free_report'], 'runs': [{'in': [], 'out': 'Нет такой книги\nВсе экземпляры выданы\nВыдано, осталось 0\n102 Война и мир: свободно 2\nВсего книг: 1\nСвободных книг нет'}], 'named': ['give', 'free_report']}], 'starter': '# Самостоятельная СР2-5. Таймер - на 15 минут.\n# 1. Запусти таймер и сразу нажми F5 в check.py - он запишет старт.\n# 2. Задачи по порядку. Сделал задачу - F5 в check.py и номер задачи:\n#    ✓ - дальше, иначе исправь то, что под «ГЛАВНОЕ».\n# 3. 3 минуты ничего не выходит - оставь pass и переходи к следующей.\n#    Файл всегда должен запускаться.\n# 4. Обе задачи ✓ или таймер зазвенел - финиш: F5 в check.py и просто\n#    Enter, сделай то, что он скажет. Потом отправь sr2_5.py и\n#    check_журнал.txt.\n\n# %% Задача 1 «Счёт в кафе»\n# order_sum: list -> float\ndef order_sum(prices):\n    pass\n\n\n# tip: float -> float\ndef tip(total):\n    pass\n\n\n# bill: list -> float\ndef bill(prices):\n    pass\n\n\nprint(bill([4.5, 3.0]))\nprint(bill([6.0, 4.0]))\nprint(bill([12.0, 8.5, 4.0]))\nprint(bill([]))\n\n# %% Задача 2 «Библиотека»\n# give: dict int -> str\ndef give(books, number):\n    pass\n\n\n# free_report: dict -> None\ndef free_report(books):\n    pass\n\n\nbooks = {\n    101: {"title": "Мастер и Маргарита", "copies": 2, "given": 2},\n    102: {"title": "Война и мир", "copies": 3, "given": 1},\n    104: {"title": "Идиот", "copies": 1, "given": 0},\n}\nprint(give(books, 103))\nprint(give(books, 101))\nprint(give(books, 104))\nfree_report(books)\nfree_report({7: {"title": "Тест", "copies": 1, "given": 1}})\n'},
    'sr2_6': {'tasks': [{'part': 1, 'n': 1, 'title': 'Скидка в магазине', 'funcs': ['basket_sum', 'discount', 'to_pay'], 'runs': [{'in': [], 'out': '75.5\n95.0\n152.0\n0'}], 'named': ['basket_sum', 'discount', 'to_pay']}, {'part': 1, 'n': 2, 'title': 'Кинотеатр', 'funcs': ['sell', 'free_shows'], 'runs': [{'in': [], 'out': 'Нет такого сеанса\nМест нет\nПродано, осталось 0\n12 Сталкер: свободно 3\nВсего сеансов: 1\nСвободных мест нет'}], 'named': ['sell', 'free_shows']}], 'starter': '# Самостоятельная СР2-6. Таймер - на 15 минут.\n# 1. Запусти таймер и сразу нажми F5 в check.py - он запишет старт.\n# 2. Задачи по порядку. После каждой правки - F5 в check.py и номер\n#    задачи: ✓ - дальше, иначе исправь то, что под «ГЛАВНОЕ».\n# 3. 3 минуты ничего не выходит - замени тело этой функции на pass и\n#    переходи к следующей задаче. Файл всегда должен запускаться.\n# 4. Обе задачи ✓ или таймер зазвенел - финиш: F5 в check.py и просто\n#    Enter, сделай то, что он скажет. Потом отправь sr2_6.py и\n#    check_журнал.txt.\n\n# %% Задача 1 «Скидка в магазине»\n# basket_sum: list -> float\ndef basket_sum(prices):\n    pass\n\n\n# discount: float -> float\ndef discount(total):\n    pass\n\n\n# to_pay: list -> float\ndef to_pay(prices):\n    pass\n\n\nprint(to_pay([30.0, 45.5]))\nprint(to_pay([60.0, 40.0]))\nprint(to_pay([120.0, 30.0, 10.0]))\nprint(to_pay([]))\n\n# %% Задача 2 «Кинотеатр»\n# sell: dict int -> str\ndef sell(shows, number):\n    pass\n\n\n# free_shows: dict -> None\ndef free_shows(shows):\n    pass\n\n\nshows = {\n    11: {"title": "Солярис", "seats": 2, "sold": 2},\n    12: {"title": "Сталкер", "seats": 4, "sold": 1},\n    14: {"title": "Зеркало", "seats": 1, "sold": 0},\n}\nprint(sell(shows, 13))\nprint(sell(shows, 11))\nprint(sell(shows, 14))\nfree_shows(shows)\nfree_shows({5: {"title": "Тест", "seats": 1, "sold": 1}})\n'},
    'sr2_7': {'tasks': [{'part': 1, 'n': 1, 'title': 'Зарплата за неделю', 'funcs': ['week_sum', 'tax', 'net_pay'], 'runs': [{'in': [], 'out': '270.0\n440.0\n528.44\n0'}], 'named': ['week_sum', 'tax', 'net_pay']}, {'part': 1, 'n': 2, 'title': 'Спортзал', 'funcs': ['book', 'free_trainings'], 'runs': [{'in': [], 'out': 'Нет такой тренировки\nМест нет\nЗаписано, осталось 0\n22 Бокс: свободно 2\nВсего тренировок: 1\nСвободных мест нет'}], 'named': ['book', 'free_trainings']}], 'starter': '# Самостоятельная СР2-7. Таймер - на 15 минут.\n# 1. Запусти таймер и сразу нажми F5 в check.py - он запишет старт.\n# 2. Задачи по порядку. После каждой правки - F5 в check.py и номер\n#    задачи: ✓ - дальше, иначе исправь то, что под «ГЛАВНОЕ».\n# 3. 3 минуты ничего не выходит - переходи к следующей задаче. Если\n#    файл из-за неё не запускается, замени тело этой функции на pass.\n# 4. Обе задачи ✓ или таймер зазвенел - финиш: F5 в check.py и просто\n#    Enter, сделай то, что он скажет. Потом отправь sr2_7.py и\n#    check_журнал.txt.\n\n# %% Задача 1 «Зарплата за неделю»\n# week_sum: list -> float\ndef week_sum(pays):\n    pass\n\n\n# tax: float -> float\ndef tax(total):\n    pass\n\n\n# net_pay: list -> float\ndef net_pay(pays):\n    pass\n\n\nprint(net_pay([120.0, 150.0]))\nprint(net_pay([300.0, 200.0]))\nprint(net_pay([250.0, 250.0, 100.5]))\nprint(net_pay([]))\n\n# %% Задача 2 «Спортзал»\n# book: dict int -> str\ndef book(trainings, number):\n    pass\n\n\n# free_trainings: dict -> None\ndef free_trainings(trainings):\n    pass\n\n\ntrainings = {\n    21: {"title": "Йога", "places": 2, "booked": 2},\n    22: {"title": "Бокс", "places": 5, "booked": 3},\n    24: {"title": "Пилатес", "places": 1, "booked": 0},\n}\nprint(book(trainings, 23))\nprint(book(trainings, 21))\nprint(book(trainings, 24))\nfree_trainings(trainings)\nfree_trainings({7: {"title": "Тест", "places": 1, "booked": 1}})\n'},
}


# ============================================================== задачи из листов: какой пример у какой ячейки
def lab_profile(file, units):
    """Профиль листа по имени файла: lab11.py, Lab12.py, лаба13.py, rno2.py, sr2_2.py. По именам функций не угадываем:
    похожие функции есть в разных лабах, и тогда сравнение шло бы с чужими примерами."""
    m = re.match(r"(lab|лаба|rno|рно|sr|ср)\s*_?\s*(\d+)(?:_(\d+))?", file.lower())
    if m:
        kind = {"лаба": "lab", "рно": "rno", "ср": "sr"}.get(m.group(1), m.group(1))
        key = kind + m.group(2) + ("_" + m.group(3) if m.group(3) else "")
        return PROFILES.get(key) or PROFILES.get(kind + m.group(2))
    return profile_by_funcs(units)


def profile_label(key):
    m = re.match(r"(lab|rno|sr)(\d+)(?:_(\d+))?$", key)
    if not m:
        return key
    return {"lab": "лаба ", "rno": "РНО", "sr": "СР"}[m.group(1)] + m.group(2) + ("-" + m.group(3) if m.group(3) else "")


def profile_by_funcs(units):
    """Файл назван не по листу (repeat_2_Modul.py, СР_Модуль_2.py): лист узнаём по функциям задач, но только наверняка -
    у одного листа есть ВСЕ функции хотя бы двух его задач, а у любого другого листа таких задач хотя бы на две меньше.
    Иначе не угадываем (похожие функции есть в разных лабах) - тогда без сверки с примерами, как раньше."""
    have, classes = set(), set()
    for u in units:
        have |= set(u.funcs)
        classes |= set(u.classes)
    scores = sorted(((sum(1 for t in prof["tasks"] if t["funcs"] and set(t["funcs"]) <= have or
                          t.get("classes") and set(t["classes"]) <= classes), key)
                     for key, prof in PROFILES.items()), reverse=True)
    if not scores or scores[0][0] < 2 or (len(scores) > 1 and scores[1][0] > scores[0][0] - 2):
        return None
    key = scores[0][1]
    NOTES.append(f"Файл назван не как в листе, но задачи - из листа {profile_label(key)}: вывод сверяю с его "
                 "примерами.")
    return PROFILES[key]


def task_for(unit, profile):
    title = (unit.cell or "").lower()
    part = 2 if "дома" in title else 1 if "заняти" in title else None
    m = re.search(r"задач\w*\s*(\d+)", title)
    n = int(m.group(1)) if m else None
    if n is not None:
        cands = [t for t in profile["tasks"] if t["n"] == n and (part is None or t["part"] == part)]
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            byname = [t for t in cands if set(t["funcs"]) & set(unit.funcs)]
            if len(byname) == 1:
                return byname[0]
    same = [t for t in profile["tasks"] if set(t.get("classes") or {}) & set(unit.classes)]
    if same:                                    # один класс в двух задачах (сам класс и программа с ним): различает input
        asks = any(is_input_call(c) for c in ast.walk(unit.tree))
        return next((t for t in same if any(r["in"] for r in t["runs"]) == asks), same[0])
    best = max(profile["tasks"], key=lambda t: len(set(t["funcs"]) & set(unit.funcs)), default=None)
    if best is not None and set(best["funcs"]) & set(unit.funcs):
        return best
    near = [t for t in profile["tasks"] if any(sheet_twin(n, unit, t) for n in t.get("named", []))]
    return near[0] if len(near) == 1 else None      # единственная функция ячейки названа с опечаткой


def quote_sheet_words(unit, profile):
    """for name in [anna, qzxwvk]: - слова из примера листа без кавычек Python ищет как переменные. Совет «задай anna = ...»
    здесь неверный: это текст."""
    task = task_for(unit, profile) if unit.cell else None
    if task is None:
        return
    words = set()
    for run in task["runs"]:
        shown = "\n".join([str(x) for x in run["in"]] + normalize_output(run["out"]))
        words |= set(re.findall(r"[^\W\d]\w*(?!\w*['\"]\s*:)", shown))       # ключи напечатанного словаря - не слова из данных
    words -= {x for f in unit.funcs.values() for x in params_of(f) + sorted(assigned_names(f))} | set(unit.top)

    def data_place(n):
        """Место, где стоит значение: элемент списка, аргумент своей функции, сравнение. print(anna) сюда не входит."""
        up = unit.parent.get(n)
        return isinstance(up, (ast.List, ast.Tuple, ast.Set, ast.Compare)) or \
            isinstance(up, ast.Call) and n in up.args and call_name(up) in unit.funcs
    lost = {}                                   # имя -> находка «имя нигде не задано»
    for f in FOUND:
        m = re.match(r"(?:имя|переменной) (\w+) ", f["title"]) if f["kind"] == "name" and f["file"] == unit.file else None
        if m and m.group(1) in words and unit.tree.body and f.get("after") is None:
            lost[m.group(1)] = f
    for line_no in sorted({f["line"] for f in lost.values()}):
        nodes = sorted((n for n in ast.walk(unit.tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and
                        n.id in lost and n.lineno == line_no and data_place(n)), key=lambda n: n.col_offset)
        if not nodes:
            continue
        line = fixed = source_line(unit.file, line_no)
        for n in reversed(nodes):
            fixed = fixed[:char_col(line, n.col_offset)] + f'"{n.id}"' + fixed[char_col(line, n.end_col_offset):]
        names = list(dict.fromkeys(n.id for n in nodes))
        main = lost[names[0]]
        many = len(names) > 1
        main.update(title=f"{names[0]} без кавычек: Python ищет переменную с таким именем", before=line.strip(),
                    after=fixed.strip(),
                    fix=[f"{' и '.join(names)} - это текст из задания, а не {'переменные' if many else 'переменная'}. "
                         "Текст пишут в кавычках:"])
        FOUND[:] = [f for f in FOUND if f is main or f not in [lost[x] for x in names]]


def check_examples(unit, sandbox, profile):
    task = task_for(unit, profile)
    if task is None:
        return
    check_sheet_names(unit, task)
    right = check_sheet_calls(unit, sandbox, task)
    if right and any(c.get("rule") for c in task.get("calls") or []):
        expectation_wrong(unit, task)
    if right:
        right = not check_raw_argument(unit, task)
        check_sheet_types(unit, task)
    if not right or not task["runs"]:
        return                                  # функция отвечает неверно - вывод программы сверять рано
    ok = 0
    for i, run in enumerate(task["runs"], 1):
        if compare_example(unit, sandbox, task, run, i):
            ok += 1
    if ok == len(task["runs"]):
        PASSED.append(f"{quoted(task['title'])}: вывод совпадает с примером из задания "
                      f"({ok} {plural(ok, 'пример', 'примера', 'примеров')})")
        CELL_FACTS.setdefault(unit.cell, []).append(
            "вывод как в примере" + (f" ({ok} {plural(ok, 'пример', 'примера', 'примеров')})" if ok > 1 else ""))


# ============================================================== главная
STRICT = False                  # True - внутренние ошибки проверок не глотаются (для тестов самой проверки)
BROKEN = []                     # проверки, которые сами упали на этом файле


def safely(fn, *args):
    try:
        return fn(*args)
    except Exception as exc:
        if STRICT:
            raise
        BROKEN.append(f"{fn.__name__}: {type(exc).__name__}: {exc}")
        return None


def static_checks(unit, ctx):
    program = looks_like_program(unit)
    safely(check_class_code, unit)
    safely(check_class_use, unit)
    safely(check_compare_statement, unit)
    safely(check_no_brackets, unit)
    safely(check_type_words, unit)
    safely(check_none_for_false, unit)
    if unit.cell:
        safely(check_class_sheet, unit)
    safely(check_calls_style, unit, ctx)
    if not (unit is ctx["prog"] and (ctx["missing"] or any(m.tree is None for m in ctx["mods"].values()))):
        safely(check_names, unit, ctx)
    safely(check_calls, unit, ctx)
    safely(check_returns, unit, ctx)
    safely(check_inputs, unit, ctx)
    safely(check_files, unit)
    safely(check_misc, unit, ctx)
    safely(check_loop_shadows_param, unit)
    safely(check_signature_args, unit)
    safely(check_unfinished, unit)
    safely(check_return_in_loop, unit)
    safely(check_lost_update, unit)
    safely(check_len_numbering, unit)
    safely(check_len_number_function, unit)
    safely(check_total_in_loop, unit)
    safely(check_reset_in_loop, unit)
    safely(check_empty_loop_list, unit)
    safely(check_none_contract, unit, ctx)
    safely(check_dead_code, unit)
    safely(check_unbound_self_ref, unit)
    safely(check_chained_compare, unit)
    safely(check_ranges, unit)
    safely(check_tuple_parens, unit)
    safely(check_latin, unit)
    safely(check_stale, unit)
    safely(check_counters, unit)
    safely(check_branch_vars, unit)
    safely(check_lost_result, unit, ctx)
    safely(check_loopvar_return, unit)
    safely(check_function_overwritten, unit)
    safely(check_function_printed, unit)
    safely(check_shadow, unit)
    safely(check_missing_f, unit)
    safely(check_missing_f_url, unit)
    safely(check_print_return, unit)
    safely(check_number_vs_text, unit)
    safely(check_load_returns, unit)
    safely(check_text_fields, unit)
    safely(check_key_as_record, unit)
    safely(check_dict_unpack, unit)
    safely(check_json_keys, unit, ctx)
    safely(check_request_ignores_params, unit)
    safely(check_unused_params, unit)
    safely(check_guard_and, unit)
    safely(check_eq_contradiction, unit)
    safely(check_aug_without_init, unit)
    safely(check_global_from_own_result, unit)
    safely(check_compare_before_init, unit)
    safely(check_and_or_mix, unit)
    if unit.kind != "module":
        safely(check_keys, ctx)
    if unit.kind == "module":
        return
    if unit.cell:
        safely(check_call_before_def, unit)
    if spec_mode(unit):
        safely(check_specs, unit)
        safely(check_test_structure, unit)
    elif program and not unit.cell:
        safely(check_signatures, unit)
    if program:
        if not unit.cell:
            safely(check_structure, ctx)
        safely(check_menu, ctx)
        safely(check_data_names, ctx)
        safely(check_save_load, ctx)
        safely(check_unused, ctx)
        if (any("pickle" in call_name(n) for n in ast.walk(unit.tree) if isinstance(n, ast.Call)) or
                any(m.tree is not None and "pickle" in m.source for m in ctx["mods"].values())) and \
                not uses_requests([unit] + list(ctx["mods"].values())):
            safely(check_justification, ctx)      # PL3 (часть b - сайт): обоснования c) в задании не было


def drop_echoes():
    """Одна причина - одна находка: «нет return в конце» не нужен, если return уже стоит в цикле этой функции."""
    loops = {(f["file"], f["key"].split(":", 1)[1]) for f in FOUND if f.get("kind") in ("retloop", "shadow")}
    FOUND[:] = [f for f in FOUND if not (f.get("kind") in ("noreturn-end", "specnone", "unfinished") and
                                         (f["file"], f["key"].split(":", 1)[1]) in loops)]
    silent = {(f["file"], f["key"].split(":", 1)[1]) for f in FOUND if f.get("kind") == "noreturn" and f["sign"] == "✗"}
    FOUND[:] = [f for f in FOUND if not (f.get("kind") == "sigret" and "ничего не возвращает" in f["title"] and
                                         (f["file"], f["key"].split(":", 1)[1]) in silent)]
    whole = [(f["file"], int(f["key"].split(":")[1]), int(f["key"].split(":")[2])) for f in FOUND
             if f.get("key", "").startswith("emptyiter-full:")]
    FOUND[:] = [f for f in FOUND if not (f.get("kind") in ("retloop", "emptyset", "noreturn-end", "specnone") and
                                         any(f["file"] == w[0] and w[1] <= f["line"] <= w[2] for w in whole))]
    asking = [f["key"].split(":", 1)[1] for f in FOUND if f.get("kind") == "testinput"]
    FOUND[:] = [f for f in FOUND if not (f.get("kind") == "testwait" and
                                         any(name in f["key"] for name in asking))]
    crashes = {(f["file"], f["line"]) for f in FOUND if f.get("kind") == "testcrash"}
    FOUND[:] = [f for f in FOUND if not (f.get("kind") == "cellrun" and (f["file"], f["line"]) in crashes)]


def code_rows(src):
    return [l.strip() for l in src.split("\n") if l.strip() and not l.strip().startswith("#")]


def oral_only(src):
    """В ячейке только кусочки устного блица из листа (РНО2: «скажи вслух, что будет, и выполни») - они нарочно с
    ошибками, проверять и «исправлять» их не нужно. Кусочки - в профилях листов ("oral"), сверка строк кода подряд."""
    snippets = [code_rows(s) for prof in PROFILES.values() for s in prof.get("oral", [])]
    have = code_rows(src)
    if len(have) < 2 or not snippets:
        return False
    covered = [False] * len(have)
    for snip in snippets:
        for i in range(len(have) - len(snip) + 1):
            if snip and have[i:i + len(snip)] == snip:
                covered[i:i + len(snip)] = [True] * len(snip)
                break
    return all(covered)


def has_level1(unit):
    first = min((n.lineno for n in ast.walk(unit.tree) if hasattr(n, "lineno")), default=1) if unit.tree else 0
    last = max((getattr(n, "end_lineno", 0) or 0 for n in ast.walk(unit.tree)), default=10 ** 9) if unit.tree else 0
    return any(f["level"] == 1 and f["file"] == unit.file and (unit.tree is None or first <= f["line"] <= last or
                                                              not f["line"]) for f in FOUND)


def check_file(path, selected=None):
    """Проверка файла; selected - заголовок одной ячейки (остальные только читаются: что в них задано)."""
    folder = os.path.dirname(os.path.abspath(path))
    file = os.path.basename(path)
    text = read_text(path)
    SOURCES[file] = text.split("\n")
    PROGRAM_NAME[0] = file
    ORDER[file] = 0
    cells = split_cells(text)
    CELLS[file] = cells
    units = []
    if cells:
        for first, last, title in cells:
            src = cell_source(text, first, last)
            body = [l for l in src.split("\n") if l.strip() and not l.strip().startswith("#")]
            if not body:
                continue
            if oral_only(src):
                ORAL_CELLS.add(title)
                continue
            units.append(Unit(file, path, src, cell=title))
        tops = {}
        for u in units:
            if u.tree is not None:
                for name in u.top:
                    tops.setdefault(name, u.cell)
        for u in units:
            OTHER_CELLS[id(u)] = {n: c for n, c in tops.items() if c != u.cell and n not in u.top}
    else:
        units.append(Unit(file, path, text))
    CODE_CELLS.clear()
    CODE_CELLS.update(u.cell for u in units if u.cell)
    EVERY[:] = units
    if selected is not None:
        units = [u for u in units if u.cell == selected]
    compiled = [u for u in units if u.tree is not None]
    if all(u.compiled for u in units):
        PASSED.append(f"файл читается без SyntaxError (Python {sys.version.split()[0]})" +
                      (f", ячеек {len(units)}" if cells else ""))
    profile = lab_profile(file, compiled)       # лист - до проверок: они сверяют классы и имена с ним
    PROFILE[0] = profile
    contexts = []
    for u in compiled:
        ctx = build_context(u, folder)
        contexts.append((u, ctx))
        safely(check_imports, ctx)
        safely(static_checks, u, ctx)
    checked_mods = set()
    for u, ctx in contexts:
        for name, m in ctx["mods"].items():
            if name in checked_mods or m.tree is None:
                continue
            checked_mods.add(name)
            mctx = build_context(m, folder)
            safely(static_checks, m, mctx)
    safely(combine_twins)
    for u, ctx in contexts if profile is not None else ():
        safely(quote_sheet_words, u, profile)
        safely(check_given_code, u)
        safely(check_sheet_tests, u, profile)
    for u in compiled:
        safely(check_question_text, u, profile)
    sandbox = Sandbox(folder)
    if uses_requests(compiled):
        net_on()
    try:
        for u, ctx in contexts:
            if not u.compiled or has_level1(u) or ctx["missing"] or any(not m.compiled for m in ctx["mods"].values()):
                continue
            if profile is not None and u.cell:
                safely(check_class_run, u, sandbox, profile)
            if looks_like_program(u) and not u.cell:
                safely(runtime_checks, ctx)
            else:
                safely(check_cell_alone, u, sandbox)
            safely(check_tests_runtime, u, sandbox)
            if profile is not None and u.cell:
                safely(check_examples, u, sandbox, profile)
            safely(check_start_data, ctx, sandbox)
            if profile is not None and u.cell:
                safely(check_sheet_note, u, profile)
        if profile is not None:
            safely(check_protocol, sandbox, profile)
    finally:
        sandbox.close()
        net_off()
    if profile is not None:
        safely(spec_is_task, profile)
    safely(drop_echoes)
    if selected is not None:                # только эта ячейка и её модули
        span = next(((a, b) for a, b, t in cells if t == selected), (0, 0))
        FOUND[:] = [f for f in FOUND if f["file"] != file or (f["line"] and span[0] <= f["line"] <= span[1])]


def module_names_imported(folder, files):
    used = set()
    for name in files:
        try:
            tree = ast.parse(read_text(os.path.join(folder, name)))
        except (SyntaxError, ValueError, OSError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                used |= {a.name + ".py" for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                used.add(node.module + ".py")
    return used


def find_target(here):
    """Самый свежий .py в папке; модуль, который импортирует другой файл, - только если других нет."""
    files = [n for n in os.listdir(here) if n.endswith(".py") and n not in SELF_NAMES and not n.startswith("_")
             and not is_checker(os.path.join(here, n))]
    if not files:
        print("Рядом нет файла .py. Положи check.py в папку со своим файлом и нажми F5.")
        return None
    modules = module_names_imported(here, files)
    main = [f for f in files if f not in modules] or files
    newest = max(main, key=lambda f: os.path.getmtime(os.path.join(here, f)))
    others = [f for f in main if f != newest]
    if others:
        TOP_NOTES.append(f"Проверяю самый свежий файл. Нужен другой - впиши вверху check.py: FILE = \"имя.py\"")
    return os.path.join(here, newest)


def is_checker(path):
    """Сам check.py (и его копия под другим именем, например NEW_check.py) - не проверяем."""
    if os.path.basename(path) == os.path.basename(globals().get("__file__", "") or "?"):
        return True
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(200).startswith("# check.py - САМОПРОВЕРКА")
    except OSError:
        return False


def cell_keys(cells):
    """[(ключ для ввода, заголовок)]: номер из названия ячейки («Задача 3», «3»), если он не повторяется, иначе
    первый свободный; код до первой # %% - 0."""
    nums = []
    for _, _, title in cells:
        m = re.match(r"\s*(?:задача|задание|aufgabe|task|упражнение)?\s*(\d+)\b", title, re.I)
        nums.append(m.group(1) if m and title != "начало файла" else None)
    used = {n for n in nums if n is not None and nums.count(n) == 1}
    keys, free = [], 1
    for (_, _, title), n in zip(cells, nums):
        if title == "начало файла":
            keys.append(("0", title))
            continue
        if n is not None and n in used:
            keys.append((n, title))
            used.discard(n)
            continue
        while str(free) in used or any(k == str(free) for k, _ in keys) or str(free) in nums:
            free += 1
        keys.append((str(free), title))
        free += 1
    return keys


def match_cell(answer, cells):
    """Заголовок ячейки по ответу (номер из списка или слово из названия); None - все; "" - такой нет."""
    answer = str(answer).strip().strip("«»\"'")
    if answer == "" or answer.lower() in ("все", "всё", "all", "alle", "*"):
        return None
    keys = cell_keys(cells)
    for key, title in keys:
        if answer == key:
            return title
    low = answer.lower()
    for key, title in keys:
        if low in title.lower():
            return title
    return ""


def pick_cell(name, cells, ask):
    """Какую ячейку проверять: CELL сверху, вопрос в консоли (если F5 в Spyder) или все."""
    if len([c for c in cells if c[2] != "начало файла"]) < 2 and not any(c[2] == "начало файла" for c in cells):
        return None
    if str(CELL).strip() != "":
        chosen = match_cell(CELL, cells)
        if chosen == "":
            TOP_NOTES.append(f"Ячейки CELL = {CELL!r} в файле нет - проверяю все.")
            return None
        return chosen
    try:
        interactive = ask and (in_spyder() or sys.stdin.isatty())
    except Exception:
        interactive = False
    if not interactive:
        return None
    print(paint(f"В файле {name} ячеек: {len(cells)}", "head"))
    for key, title in cell_keys(cells):
        print(f"  {paint(key.rjust(3), 'bold')}  {cell_name(title)}")
    print()
    while True:
        try:
            answer = input("Какую ячейку проверить? Номер и Enter, просто Enter - все: ")
        except (EOFError, KeyboardInterrupt):
            return None
        chosen = match_cell(answer, cells)
        if chosen != "":
            return chosen
        print(paint("Такой ячейки нет - введи номер из списка или просто нажми Enter.", "warn"))


def safe_console():
    """Консоль Windows (cp1251) не печатает ✓ ✗ ^: переключаем вывод на UTF-8, а если нельзя - заменяем знаки."""
    out = sys.stdout
    try:
        "✓✗→«»━═─│▸·".encode(out.encoding or "ascii")
        return
    except (UnicodeEncodeError, LookupError):
        pass
    try:
        out.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        try:
            out.reconfigure(errors="replace")
        except Exception:
            pass


def print_header(path):
    if CLEAR and in_spyder() and COLOR_ON[0]:
        sys.stdout.write("\f")              # консоль Spyder: новый ответ с чистого экрана
    bar("═", "dim")
    print(" " + paint(f"check.py {VERSION}", "bold") + paint(" · ", "dim") + f"проверка {os.path.basename(path)}" +
          paint(f" · Python {sys.version.split()[0]}", "dim"))
    bar("═", "dim")
    for note in TOP_NOTES:
        say(note, " ", "dim")
    print()


# ============================================================== журнал самостоятельной (СР): время каждой проверки
JOURNAL_FILE = "check_журнал.txt"


def journal_file(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), JOURNAL_FILE)


def starter_key(text):
    """Нетронутая заготовка самостоятельной: код (без комментариев) как в заготовке листа -> ключ профиля, иначе None."""
    try:
        mine = ast.dump(ast.parse(text))
    except (SyntaxError, ValueError):
        return None
    for key, prof in PROFILES.items():
        if prof.get("starter"):
            try:
                if ast.dump(ast.parse(prof["starter"])) == mine:
                    return key
            except (SyntaxError, ValueError):
                continue
    return None


def is_drill(path):
    """Вести ли журнал: JOURNAL вверху (True - всегда, False - никогда); None - только самостоятельная на время:
    файл srN_M.py (срN_M.py), лист узнан как СР по функциям или журнал уже начат."""
    if JOURNAL is True or JOURNAL is False:
        return JOURNAL
    if re.match(r"(sr|ср)\s*_?\s*\d", os.path.basename(path).lower()):
        return True
    if any(prof is PROFILE[0] and key.startswith("sr") for key, prof in PROFILES.items()):
        return True
    return os.path.exists(journal_file(path))


def journal_add(path, what):
    line = f"{time.strftime('%d.%m.%Y %H:%M:%S')} · {os.path.basename(path)} · {what}"
    try:
        with open(journal_file(path), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def journal_lines(path):
    try:
        with open(journal_file(path), encoding="utf-8") as f:
            return f.read().splitlines()
    except OSError:
        return []


def journal_time(text):
    try:
        return time.mktime(time.strptime(text, "%d.%m.%Y %H:%M:%S"))
    except ValueError:
        return None


def start_time(path):
    """Время последнего «старт» этого файла в журнале (секунды), если старт был не раньше 6 часов назад; иначе None."""
    name = os.path.basename(path)
    for line in reversed(journal_lines(path)):
        parts = line.split(" · ")
        if len(parts) >= 3 and parts[1] == name and parts[2] == "старт":
            t = journal_time(parts[0])
            return t if t is not None and 0 <= time.time() - t <= 6 * 3600 else None
    return None


def clock_text(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def since_start(path):
    """«+6:35» - сколько прошло от последнего «старт» этого файла в журнале (если старт был не раньше 6 часов назад)."""
    t = start_time(path)
    return "+" + clock_text(time.time() - t) if t is not None else ""


def journal_after_start(path):
    """Проверки этого файла после последнего «старт»: [(время, {задача: ✓/✗/!})]."""
    name, out = os.path.basename(path), []
    for line in journal_lines(path):
        parts = line.split(" · ")
        if len(parts) < 3 or parts[1] != name:
            continue
        if parts[2] == "старт":
            out = []
            continue
        t = journal_time(parts[0])
        if t is None:
            continue
        states = {}
        for p in parts[2:]:
            if re.fullmatch(r"\w+ [✓✗!](, \w+ [✓✗!])*", p):
                states = dict(re.findall(r"(\w+) ([✓✗!])", p))
        out.append((t, states))
    return out


def cell_states(selected):
    """[(ключ, заголовок, ✓/✗/!)] по ячейкам с кодом (проверенным в этот раз), как в журнале."""
    found = merge(FOUND)
    prog = PROGRAM_NAME[0]
    cells = CELLS.get(prog, [])
    keys = {title: key for key, title in cell_keys(cells)}
    states = []
    for first, last, title in cells:
        if (selected is not None and title != selected) or title in ORAL_CELLS or title not in CODE_CELLS:
            continue
        own = [f for f in found if f["file"] == prog and f["line"] and first <= f["line"] <= last]
        sign = "✗" if any(f["sign"] == "✗" for f in own) else "!" if own else "✓"
        states.append((keys.get(title, "?"), title, sign))
    return states


def journal_result(path, selected):
    """Строка журнала после проверки: время от старта, что проверено, ✓/✗/! по задачам и «Итог», как в ответе."""
    found = merge(FOUND)
    errors = sum(1 for f in found if f["sign"] == "✗")
    warnings = len(found) - errors
    keys = {title: key for key, title in cell_keys(CELLS.get(PROGRAM_NAME[0], []))}
    states = [f"{key} {sign}" for key, _, sign in cell_states(selected)]
    total = (f"Итог: ✗ {errors} {plural(errors, 'ошибка', 'ошибки', 'ошибок')}, "
             f"! {warnings} {plural(warnings, 'совет', 'совета', 'советов')}")
    what = [since_start(path), f"задача {keys.get(selected, '?')}" if selected is not None else "все задачи",
            ", ".join(states), total]
    journal_add(path, " · ".join(w for w in what if w))


# ---------------------------------------------------------------- часы самостоятельной: стоп, «3 минуты», финиш
DRILL_STOP = 15 * 60        # с этой секунды от старта - ФИНИШ: задачи закончены
DRILL_END = 20 * 60         # время вышло: отправить как есть
DRILL_STUCK = 3 * 60        # столько задача подряд с ✗ - правило «3 минуты: оставь pass и дальше»
DRILL_OFF = 30 * 60         # через полчаса после старта часы выключаются: исправлять после отзыва - с обычными
                            # подсказками («ГЛАВНОЕ»), журнал по-прежнему пишется


def drill_clock(path, selected):
    """Часы самостоятельной (журнал ведётся и старт был): сколько прошло, фаза (задачи / финиш / время вышло) и задача,
    на которой он застрял дольше 3 минут. Иначе None."""
    if not is_drill(path):
        return None
    t0 = start_time(path)
    if t0 is None or time.time() - t0 >= DRILL_OFF:
        return None
    now = time.time()
    states = cell_states(selected)
    history = journal_after_start(path)
    stuck = None
    for key, title, sign in states:
        if sign != "✗":
            continue
        since = now
        for t, st in reversed(history):
            s = st.get(key)
            if s is None:
                continue
            if s != "✗":
                break
            since = t
        if now - since >= DRILL_STUCK and (stuck is None or since < stuck[2]):
            stuck = (key, title, since)
    cells = CELLS.get(PROGRAM_NAME[0], [])
    tasks = [key for key, title in cell_keys(cells) if title in CODE_CELLS and title not in ORAL_CELLS]
    sec = now - t0
    latest = {}                       # последнее состояние каждой задачи: из журнала, а проверенной сейчас - отсюда
    for _, st in history:
        latest.update(st)
    latest.update({key: sign for key, _, sign in states})
    all_ok = bool(tasks) and all(latest.get(key) == "✓" for key in tasks)
    return {"sec": sec, "phase": "over" if sec >= DRILL_END else "finish" if sec >= DRILL_STOP else "tasks",
            "states": states, "stuck": stuck, "last": tasks[-1] if tasks else None, "file": os.path.basename(path),
            "all_ok": all_ok}


def starter_code(key):
    """Функции задачи key, как они стоят в заготовке листа (строки кода), или []."""
    prof = PROFILE[0]
    if not prof or not prof.get("starter") or not str(key).isdigit():
        return []
    task = next((t for t in prof.get("tasks", []) if t["n"] == int(key)), None)
    if task is None:
        return []
    text = prof["starter"]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    lines = text.splitlines()
    out = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in task["funcs"]:
            out += lines[node.lineno - 1:node.end_lineno]
    return out


def file_breakers(found, clock):
    """Задачи, из-за которых F5 по файлу не дойдёт до конца: ячейка падает сама или в ней SyntaxError.
    [(ключ, ошибка, строка)]."""
    out = []
    cells = CELLS.get(PROGRAM_NAME[0], [])
    for key, title, _ in clock["states"]:
        span = next(((a, b) for a, b, t in cells if t == title), None)
        broken = next((f for f in found if f["level"] == 1 and f["sign"] == "✗" and span and f["line"] and
                       span[0] <= f["line"] <= span[1]), None)
        if title in CELL_CRASH:
            out.append((key,) + CELL_CRASH[title])
        elif broken is not None:
            out.append((key, "SyntaxError", broken["line"]))
    return out


def stuck_function(found, title):
    """Функция задачи (ячейки title), где первая ✗ - для правила «3 минуты»: её тело - на pass. Или None."""
    cells = CELLS.get(PROGRAM_NAME[0], [])
    span = next(((a, b) for a, b, t in cells if t == title), None)
    first = next((f for f in found if f["sign"] == "✗" and span and f.get("line") and
                  span[0] <= f["line"] <= span[1]), None)
    head = broken_def(first["line"]) if first else None
    return head[0] if head else None


def print_clock(clock, selected, found=()):
    """Внизу, над «Итог»: сколько прошло и правило «3 минуты» (пока идут задачи)."""
    sec = clock_text(clock["sec"])
    states = clock["states"]
    if selected is None and states and all(s == "✓" for _, _, s in states):
        say(f"Время: {sec}. Все задачи ✓ - отправь {clock['file']} и {JOURNAL_FILE}.", " ", "ok")
        return
    if selected is not None and clock.get("all_ok"):    # СР2-4: всё ✓ до 15-й минуты, а финиша он так и не сделал
        say(f"Время: {sec}. Все задачи уже ✓. Последний шаг - финиш: F5 здесь и просто Enter, без номера (проверка "
            f"всех задач). Потом отправь {clock['file']} и {JOURNAL_FILE}.", " ", "ok")
        return
    say(f"Время: {sec} из {DRILL_END // 60}. На {DRILL_STOP // 60}:00 - стоп и финиш, check.py напомнит.", " ", "dim")
    if clock["stuck"]:
        key, _, since = clock["stuck"]
        last = key == clock["last"]
        breaks = any(b[0] == key for b in file_breakers(found, clock))
        if not breaks:                  # СР2-6: файл запускается - стирать нечего, просто дальше
            say(f"Задача {key} не выходит уже {clock_text(time.time() - since)}. Правило «3 минуты»: " +
                ("это последняя задача - сразу к финишу: F5 здесь и просто Enter." if last else
                 "переходи к следующей задаче.") + " Файл запускается - ничего не стирай; вернёшься, если останется "
                "время.", " ", "warn")
            return
        more = (". Это последняя задача - значит, сразу к финишу: F5 здесь и просто Enter" if last else
                ", и переходи к следующей")
        func = stuck_function(found, clock["stuck"][1])
        what = (f"она ломает весь файл - замени тело функции {func} на pass, как в заготовке (остальное не трогай)"
                if func else "она ломает весь файл - верни в ней pass, как в заготовке")
        say(f"Задача {key} не выходит уже {clock_text(time.time() - since)}. Правило «3 минуты»: {what}{more}.",
            " ", "warn")


def say_step(n, text, style=None):
    """« 1. текст» - продолжение строк под текстом, а не под номером."""
    lines = wrapped(text, "    ")
    lines[0] = f" {n}. " + lines[0][4:]
    for line in lines:
        print(paint(line, style) if style else line)


def short_code(lines):
    """Строки кода для ответа: длинный комментарий в конце строки убрать, чтобы строка влезла в ширину."""
    out = []
    for line in lines:
        if len(line) + 7 > WIDTH and "  #" in line:
            line = line[:line.index("  #")].rstrip()
        out.append(line)
    return out


def starter_def(name):
    """Функция name, как она стоит в заготовке листа (строки), или []."""
    prof = PROFILE[0]
    if not prof or not prof.get("starter"):
        return []
    try:
        tree = ast.parse(prof["starter"])
    except SyntaxError:
        return []
    lines = prof["starter"].splitlines()
    node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), None)
    return lines[node.lineno - 1:node.end_lineno] if node is not None else []


def broken_def(line):
    """Функция, внутри которой стоит строка line его файла: (имя, строка def, отступ тела) или None (строка не в def).
    По тексту, а не по AST: при SyntaxError файл не разбирается."""
    lines = SOURCES.get(PROGRAM_NAME[0], [])
    if not line or line > len(lines):
        return None
    for k in range(line - 1, -1, -1):
        text = lines[k]
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        indent = len(text) - len(text.lstrip())
        m = re.match(r"def\s+(\w+)\s*\(", text.lstrip())
        if m and indent == 0:
            body = next((len(t) - len(t.lstrip()) for t in lines[k + 1:line] if t.strip() and
                         not t.lstrip().startswith("#")), 4)
            return m.group(1), text.rstrip(), max(body, 4)
        if indent == 0 and k != line - 1:
            return None                 # дошли до кода вне функций (проверочный код) - строка не в def
    return None


def print_finish(clock, found, selected):
    """С 15-й минуты вместо «ГЛАВНОЕ»: два шага финиша. С 20-й - «отправь как есть»."""
    over = clock["phase"] == "over"
    style = "err" if over else "warn"
    print()
    bar("━", style)
    print(paint(f" {'ВРЕМЯ ВЫШЛО' if over else 'ФИНИШ — задачи закончены'} · прошло {clock_text(clock['sec'])}", style))
    bar("━", style)
    print()
    file = clock["file"]
    if over:
        say(f"Отправь {file} и {JOURNAL_FILE} как есть - прямо сейчас.", " ")
        return
    step = 1
    breakers = file_breakers(found, clock)
    for key, etype, line in breakers:
        head = broken_def(line)
        if head is not None:            # СР2-5: стирать всю задачу он не стал - просим вернуть только одну функцию
            own = starter_def(head[0])
            if own and any(t.strip() not in ("pass", "") for t in own[1:]):
                say_step(step, f"Задача {key}: функция {head[0]} ломает весь файл (строка {line}, {etype}). Не "
                               "чини: верни только её, как в заготовке, - остальное в задаче не трогай, - и Ctrl+S:")
                code_lines(short_code(own), "     ")
            else:
                say_step(step, f"Задача {key}: функция {head[0]} ломает весь файл (строка {line}, {etype}). Не "
                               "чини: замени её тело на pass - остальное в задаче не трогай, - и Ctrl+S:")
                code_lines([head[1], " " * head[2] + "pass"], "     ")
            step += 1
            continue
        code = short_code(starter_code(key))
        say_step(step, f"Задача {key} ломает весь файл (строка {line}, {etype}). Не чини: верни её, как в заготовке" +
                 (", и Ctrl+S:" if code else " (в функции - только pass), и Ctrl+S."))
        if code:
            code_lines(code, "     ")
        step += 1
    if selected is None and not breakers:
        say_step(step, "Файл запускается целиком, все задачи проверены - больше ничего не меняй.", "ok")
        say_step(step + 1, f"Отправь {file} и {JOURNAL_FILE}.")
    else:
        say_step(step, f"F5 здесь и просто Enter - проверка всех задач. Это последний шаг: потом отправь {file} и "
                       f"{JOURNAL_FILE}.")


def drill_start(path):
    """F5 в check.py на нетронутой заготовке самостоятельной: записать старт - без «ошибок» в пустых функциях."""
    print_header(path)
    journal_add(path, "старт")
    bar("━", "ok")
    print(paint(f" СТАРТ ЗАПИСАН: {time.strftime('%H:%M')}", "ok"))
    bar("━", "ok")
    print()
    say(f"Таймер - на {DRILL_STOP // 60} минут. Решай задачи по порядку. Сделал задачу - снова F5 здесь и номер "
        "задачи.", " ")
    say(f"Застрял на одной задаче на 3 минуты - иди дальше (если файл из-за неё не запускается, замени тело этой "
        f"функции на pass). С {DRILL_STOP // 60}-й минуты "
        "check.py вместо «ГЛАВНОЕ» покажет «ФИНИШ» - сделай то, что там написано.", " ")
    say(f"Время каждой проверки check.py пишет в {JOURNAL_FILE} рядом с твоим файлом - отправь его вместе с файлом.",
        " ", "dim")


def run_checks(ask=False):
    safe_console()
    COLOR_ON[0] = colors_wanted()
    SPY_CACHE.clear()                       # тему Spyder читать заново: её могли сменить
    for store in (FOUND, PASSED, NOTES, BROKEN, TOP_NOTES):
        store.clear()
    for store in (SOURCES, CELLS, ORDER, MODULES, OTHER_CELLS, CRASH_AT, CELL_CRASH, CELL_FACTS, ORAL_CELLS, EXPLAINED,
                  CLASS_SPOTS):
        store.clear()
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    path = FILE
    if path == "":
        path = find_target(here)
        if path is None:
            return
    elif not os.path.exists(path):
        if os.path.exists(os.path.join(here, path)):
            path = os.path.join(here, path)
        else:
            print(f"Файл {FILE} не найден. Впиши в FILE имя файла из этой папки или полный путь, например:")
            print("    " + spy_paint('FILE = "lab12.py"')[0])
            return
    text = read_text(path)
    if JOURNAL is not False and starter_key(text) is not None:     # F5 на нетронутой заготовке - старт таймера
        drill_start(path)
        return
    cells = split_cells(text)
    selected = pick_cell(os.path.basename(path), cells, ask)
    print_header(path)
    check_file(path, selected)
    clock = safely(drill_clock, path, selected) if JOURNAL is not False else None
    show_results(selected, clock)
    if is_drill(path):
        safely(journal_result, path, selected)


if __name__ == "__main__":
    run_checks(ask=True)
