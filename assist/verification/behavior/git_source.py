"""Recupera la versione di un file salvata in git."""

import subprocess
from pathlib import Path


class GitSourceError(RuntimeError):
    """La versione richiesta non si puo' leggere da git."""


def read_from_git(path: Path, ref: str) -> str:
    """Contenuto di `path` al commit `ref`."""

    if ref.startswith("-"):
        raise GitSourceError(f"riferimento git non valido: '{ref}'")

    absolute = path.resolve()

    try:
        result = subprocess.run(
            ["git", "show", f"{ref}:./{absolute.name}"],
            cwd=absolute.parent,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitSourceError("git non e' installato") from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitSourceError(
            f"'{path}' non trovato in '{ref}' "
            f"({detail or 'errore git'}). Usa --old per indicare un file."
        )

    text = result.stdout.decode("utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n")
