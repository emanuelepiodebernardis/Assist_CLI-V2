"""Programma eseguito DENTRO la sandbox: solo libreria standard.

Legge `_assist_cases.json`, chiama le funzioni del modulo indicato e
scrive un esito JSON per riga. Non importa nulla da `assist`.

Un audit hook blocca scritture su disco, processi e rete: evita
incidenti con input casuali (es. una funzione che cancella un file),
ma NON e' una barriera contro codice ostile.
"""

import ast
import contextlib
import datetime
import decimal
import functools
import importlib
import inspect
import io
import json
import math
import os
import pathlib
import random
import re
import sys
import threading
import time

CASES_FILE = "_assist_cases.json"
RESULTS_FILE = "_assist_results.jsonl"
TIMEOUT_EXIT_CODE = 97

MAX_ITEMS = 200
MAX_DEPTH = 6
MAX_TEXT = 4000

_ADDRESS = re.compile(r"0x[0-9a-fA-F]{6,}")

_BLOCKED_PREFIXES = (
    "subprocess.",
    "shutil.",
    "socket.",
    "ftplib.",
    "smtplib.",
    "urllib.",
    "http.",
    "sqlite3.",
    "winreg.",
    "webbrowser.",
)
_BLOCKED_EVENTS = {
    "os.system",
    "os.exec",
    "os.posix_spawn",
    "os.spawn",
    "os.startfile",
    "os.fork",
    "os.kill",
    "os.killpg",
    "os.remove",
    "os.rename",
    "os.rmdir",
    "os.mkdir",
    "os.link",
    "os.symlink",
    "os.truncate",
    "os.chmod",
    "os.chown",
    "os.utime",
    "tempfile.mkstemp",
    "tempfile.mkdtemp",
}


class BlockedEffect(BaseException):
    """Il codice ha tentato un effetto esterno. Deriva da BaseException
    per non essere inghiottita da un `except Exception`."""


_guard = threading.local()


def _audit(event, args):
    if not getattr(_guard, "on", False):
        return

    if event == "open":
        if isinstance(args[0], int):
            # Un numero a caso puo' essere un file gia' aperto da noi.
            raise BlockedEffect("apertura di un descrittore numerico")

        mode, flags = args[1], args[2]
        writes = isinstance(mode, str) and set(mode) & set("wax+")
        write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC

        if writes or (isinstance(flags, int) and flags & write_flags):
            raise BlockedEffect("scrittura su file")
        return

    if event in _BLOCKED_EVENTS or event.startswith(_BLOCKED_PREFIXES):
        raise BlockedEffect(event)


@contextlib.contextmanager
def guarded():
    _guard.on = True
    try:
        yield
    finally:
        _guard.on = False


def canonical(value, depth=0):
    """Testo stabile che descrive un valore, confrontabile tra processi."""

    if depth > MAX_DEPTH:
        return "..."

    if value is None or isinstance(value, (bool, int, str, bytes, complex)):
        return _typed(value, repr(value))

    if isinstance(value, float):
        return _typed(value, "nan" if math.isnan(value) else repr(value))

    nested = depth + 1

    if isinstance(value, dict):
        items = [
            f"{canonical(k, nested)}: {canonical(v, nested)}"
            for k, v in list(value.items())[:MAX_ITEMS]
        ]
        return _typed(value, "{" + ", ".join(items) + "}")

    if isinstance(value, (set, frozenset)):
        items = sorted(canonical(v, nested) for v in value)[:MAX_ITEMS]
        return _typed(value, "{" + ", ".join(items) + "}")

    if isinstance(value, (list, tuple)):
        items = [canonical(v, nested) for v in value[:MAX_ITEMS]]
        body = ", ".join(items)

        if len(value) > MAX_ITEMS:
            body += f", ... ({len(value)} elementi)"
        return _typed(value, f"[{body}]")

    if inspect.isgenerator(value) or hasattr(value, "__next__"):
        items = []

        for item in value:
            items.append(canonical(item, nested))
            if len(items) >= MAX_ITEMS:
                break
        return f"iteratore[{', '.join(items)}]"

    if isinstance(value, type) or callable(value):
        return f"<{getattr(value, '__qualname__', type(value).__name__)}>"

    return f"{type(value).__name__}({object_state(value, nested)})"


def _typed(value, text):
    """Distingue 1 da True e list da tuple, e le sottoclassi."""

    kind = type(value)

    if kind in (int, float, str, bytes, type(None), bool, dict, list, set):
        return text
    return f"{kind.__name__}:{text}"


def object_state(value, depth=0):
    state = getattr(value, "__dict__", None)

    if state:
        return ", ".join(
            f"{name}={canonical(item, depth)}"
            for name, item in sorted(state.items(), key=lambda i: str(i[0]))
        )

    if hasattr(value, "__dict__") and type(value).__repr__ is object.__repr__:
        return ""

    return _ADDRESS.sub("0x...", repr(value))


def is_literal(value):
    """True se repr(value) si puo' riscrivere tale e quale in un test."""

    try:
        return ast.literal_eval(repr(value)) == value
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False


def clip(text):
    return text if len(text) <= MAX_TEXT else (
        f"{text[:MAX_TEXT]}... ({len(text)} caratteri, #{_checksum(text)})"
    )


def _checksum(text):
    import zlib

    return zlib.crc32(text.encode("utf-8", "replace"))


@functools.lru_cache(maxsize=4096)
def compiled(text):
    return compile(text, "<input>", "eval")


def evaluate(texts, scope):
    """Valuta espressioni scritte dal nostro generatore di input."""

    return [eval(compiled(text), scope) for text in texts]


def evaluate_kwargs(texts, scope):
    return {name: eval(compiled(text), scope) for name, text in texts.items()}


def make_scope(module):
    return {
        **vars(module),
        "_dt": datetime,
        "_dec": decimal,
        "_path": pathlib,
    }


def build_instance(module, case, scope):
    if not case["class_name"]:
        return None

    return getattr(module, case["class_name"])(
        *evaluate(case["ctor_args"], scope),
        **evaluate_kwargs(case["ctor_kwargs"], scope),
    )


def call(module, instance, case, args, kwargs):
    name = case["qualname"].rsplit(".", 1)[-1]

    if name == "__init__":
        return None

    owner = module if instance is None else instance
    return getattr(owner, name)(*args, **kwargs)


def run_case(module, case):
    captured = io.StringIO()
    outcome = {"kind": "value", "value": "", "literal": False}
    scope = make_scope(module)
    args, kwargs, originals = [], {}, ""
    instance = None
    random.seed(0)
    # Vuoto e nuovo a ogni caso: la funzione puo' leggerlo o chiuderlo.
    sys.stdin = io.StringIO()

    try:
        with (
            contextlib.redirect_stdout(captured),
            contextlib.redirect_stderr(io.StringIO()),
            guarded(),
        ):
            args = evaluate(case["args"], scope)
            kwargs = evaluate_kwargs(case["kwargs"], scope)
            originals = canonical([args, kwargs])
            instance = build_instance(module, case, scope)

            for step in case["steps"]:
                getattr(instance, step["method"])(
                    *evaluate(step["args"], scope),
                    **evaluate_kwargs(step["kwargs"], scope),
                )

            result = call(module, instance, case, args, kwargs)
            outcome["value"] = clip(canonical(result))

        if is_literal(result):
            outcome["literal"] = len(repr(result)) <= MAX_TEXT
            outcome["message"] = repr(result) if outcome["literal"] else ""
    except BlockedEffect as exc:
        return {"kind": "blocked", "value": str(exc)}
    except KeyboardInterrupt:
        raise
    except BaseException as exc:  # anche SystemExit e' un comportamento
        outcome["kind"] = "raise"
        outcome["value"] = type(exc).__name__
        outcome["message"] = clip(_ADDRESS.sub("0x...", str(exc)))[:300]

    state = []

    final_args = canonical([args, kwargs])

    if originals and final_args != originals:
        state.append(f"argomenti -> {final_args}")

    if instance is not None:
        state.append(f"oggetto -> {object_state(instance)}")

    outcome["state"] = clip("; ".join(state))
    outcome["stdout"] = clip(captured.getvalue())
    return outcome


def main():
    with open(CASES_FILE, encoding="utf-8") as handle:
        job = json.load(handle)

    sys.dont_write_bytecode = True
    results = open(RESULTS_FILE, "a", encoding="utf-8")
    sys.path.insert(0, os.path.abspath(job["root"]))
    sys.addaudithook(_audit)

    def emit(index, outcome):
        results.write(json.dumps({"index": index, **outcome}) + "\n")
        results.flush()

    # Un solo thread di guardia: crearne uno per caso costa millisecondi.
    watched = {"index": -1, "deadline": None}

    def watch():
        while True:
            time.sleep(0.05)
            deadline = watched["deadline"]

            if deadline is not None and time.monotonic() > deadline:
                emit(
                    watched["index"],
                    {"kind": "timeout", "value": "tempo scaduto"},
                )
                os._exit(TIMEOUT_EXIT_CODE)

    threading.Thread(target=watch, daemon=True).start()

    def with_deadline(index, seconds, action):
        watched["index"] = index
        watched["deadline"] = time.monotonic() + seconds
        try:
            return action()
        finally:
            watched["deadline"] = None

    def observe(case):
        try:
            return run_case(module, case)
        except Exception as exc:
            # Il caso ha rotto l'osservazione stessa (es. ha chiuso
            # l'output): non vale, ma gli altri devono proseguire.
            return {"kind": "error", "value": type(exc).__name__}

    def load():
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
            guarded(),
        ):
            return importlib.import_module(job["module"])

    try:
        module = with_deadline(-1, job["import_timeout"], load)
    except BaseException as exc:
        emit(-1, {"kind": "error", "value": f"{type(exc).__name__}: {exc}"})
        return 1

    for index in range(job["start"], len(job["cases"])):
        case = job["cases"][index]
        outcome = with_deadline(
            index,
            job["case_timeout"],
            lambda case=case: observe(case),
        )
        emit(index, outcome)

    return 0


if __name__ == "__main__":
    sys.exit(main())
