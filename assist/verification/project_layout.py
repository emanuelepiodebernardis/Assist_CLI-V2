"""Ricostruisce in sandbox la struttura reale del progetto.

Un modulo dentro un package (`pkg/sub/mod.py`) va copiato con lo
stesso percorso e con il resto del package, altrimenti gli import
(`from pkg.sub.mod import x`, `from . import y`) non risolvono e un
codice corretto risulterebbe rotto.
"""

from pathlib import Path

from pydantic import BaseModel, Field

from assist.utils.safe_text import safe_read_text
from assist.verification.dependency_collector import DependencyCollector

MAX_PACKAGE_FILES = 1500
MAX_FILE_BYTES = 1_000_000

_PROJECT_MARKERS = ("pyproject.toml", "setup.py", "setup.cfg", ".git")
_SKIPPED_DIRS = {"__pycache__", "node_modules", ".git", ".venv", "venv"}


class ProjectLayout(BaseModel):
    """Dove vanno, in sandbox, il modulo, i test e le dipendenze."""

    module_path: str
    import_name: str
    test_path: str = ""
    extra_files: dict[str, str] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

    @property
    def module_key(self) -> str:
        """`module_path` senza `.py` (`pkg/mod`)."""
        return self.module_path.removesuffix(".py")


def resolve_layout(
    target_file: str | Path,
    tests_path: str | Path | None = None,
) -> ProjectLayout:
    """Calcola il layout di sandbox per `target_file`."""

    target = Path(target_file).resolve()
    import_root = _import_root(target)
    module_path = target.relative_to(import_root).as_posix()

    layout = ProjectLayout(
        module_path=module_path,
        import_name=_import_name(module_path),
    )

    if import_root == target.parent:
        layout.extra_files.update(
            DependencyCollector().collect(str(target))
        )
    else:
        package = import_root / Path(module_path).parts[0]
        files, truncated = _package_files(package, import_root)
        layout.extra_files.update(files)

        if truncated:
            layout.notes.append(
                f"Package '{package.name}' copiato solo in parte "
                f"(oltre {MAX_PACKAGE_FILES} file)."
            )

    if tests_path is not None:
        _add_tests(layout, Path(tests_path).resolve(), import_root)

    layout.extra_files.pop(module_path, None)
    layout.extra_files.pop(layout.test_path, None)

    return layout


def _import_root(target: Path) -> Path:
    """La directory che deve stare in sys.path per importare il target."""

    root = target.parent

    while (root / "__init__.py").is_file() and root.parent != root:
        root = root.parent

    return root


def _import_name(module_path: str) -> str:
    dotted = module_path.removesuffix(".py").replace("/", ".")
    return dotted.removesuffix(".__init__")


def _package_files(
    package: Path,
    import_root: Path,
) -> tuple[dict[str, str], bool]:
    files: dict[str, str] = {}

    for path in sorted(package.rglob("*")):
        if _SKIPPED_DIRS.intersection(path.parts):
            continue

        if len(files) >= MAX_PACKAGE_FILES:
            return files, True

        content = _read(path)

        if content is not None:
            files[path.relative_to(import_root).as_posix()] = content

    return files, False


def _add_tests(
    layout: ProjectLayout,
    test_file: Path,
    import_root: Path,
) -> None:
    """Posiziona il test come nel progetto, con conftest e helper."""

    if test_file.is_relative_to(import_root):
        base = import_root
    else:
        base = _project_root(test_file)

    layout.test_path = test_file.relative_to(base).as_posix()

    for path in _test_support_files(test_file, base):
        content = _read(path)

        if content is not None:
            key = path.relative_to(base).as_posix()
            layout.extra_files.setdefault(key, content)


def _project_root(start: Path) -> Path:
    for candidate in start.parents:
        if any((candidate / m).exists() for m in _PROJECT_MARKERS):
            return candidate

    return start.parent


def _test_support_files(test_file: Path, base: Path) -> list[Path]:
    """conftest/__init__ fino alla radice, piu' gli helper accanto al
    test (esclusi gli altri file di test)."""

    support: list[Path] = []

    for directory in test_file.parents:
        if directory != base and not directory.is_relative_to(base):
            break

        support += [directory / "conftest.py", directory / "__init__.py"]

    if test_file.parent != base:
        support += [
            path
            for path in sorted(test_file.parent.glob("*.py"))
            if not path.name.startswith("test_")
            and not path.name.endswith("_test.py")
        ]

    return [p for p in support if p.is_file() and p != test_file]


def _read(path: Path) -> str | None:
    """Testo del file, o None se non e' copiabile come testo."""

    try:
        if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return None

        return safe_read_text(path)
    except (OSError, ValueError):
        return None
