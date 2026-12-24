"""Ambiente minimale condiviso dai sottoprocessi della sandbox.

Solo variabili in lista: le chiavi API e gli altri segreti
dell'utente non arrivano mai al codice sotto verifica.
"""

import os
import site
from pathlib import Path

# Senza SYSTEMROOT, su Windows, Python non inizializza i socket e
# pytest non parte nemmeno (WinError 10106).
_PASSTHROUGH = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "SYSTEMDRIVE",
    "WINDIR",
    "COMSPEC",
    "LANG",
    "LC_ALL",
)

_PRIVATE_DIR = ".assist_home"


def sandbox_env(workdir: Path) -> dict[str, str]:
    """Costruisce l'ambiente per un processo eseguito in `workdir`.

    Home e file temporanei puntano dentro la sandbox, cosi' spariscono
    con lei. PYTHONUSERBASE resta quello reale: serve a trovare pytest
    quando e' installato con `pip install --user`.
    """

    private = workdir / _PRIVATE_DIR
    private.mkdir(parents=True, exist_ok=True)

    env = {
        name: os.environ[name]
        for name in _PASSTHROUGH
        if name in os.environ
    }

    for name in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR"):
        env[name] = str(private)

    env["PYTHONUSERBASE"] = site.getuserbase()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONHASHSEED"] = "0"

    return env
