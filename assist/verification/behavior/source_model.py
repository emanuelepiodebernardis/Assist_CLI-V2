"""Legge un modulo Python senza eseguirlo: cosa contiene, cosa e'
cambiato tra due versioni e quali funzioni si possono confrontare."""

import ast

from pydantic import BaseModel, Field

from assist.verification.behavior.models import FunctionSpec, ParamSpec

_FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
_ENUM_BASES = {"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"}
_RECORD_BASES = {"BaseModel", "NamedTuple"}
_PLAIN_DECORATORS = {"staticmethod", "classmethod"}


class ClassInfo(BaseModel):
    """Come costruire un'istanza di una classe del modulo."""

    name: str
    ctor_params: list[ParamSpec] = Field(default_factory=list)
    enum_members: list[str] = Field(default_factory=list)
    unsupported: str = ""
    # Campi dichiarati (dataclass, BaseModel): le sottoclassi li ereditano.
    is_record: bool = False


class SourceModel(BaseModel):
    """Vista statica di un modulo."""

    functions: dict[str, FunctionSpec] = Field(default_factory=dict)
    classes: dict[str, ClassInfo] = Field(default_factory=dict)
    # Impronta di ogni definizione di primo livello e i nomi che usa.
    fingerprints: dict[str, str] = Field(default_factory=dict)
    references: dict[str, set[str]] = Field(default_factory=dict)
    constants: dict[str, list[str]] = Field(default_factory=dict)
    keys: dict[str, list[str]] = Field(default_factory=dict)

    @classmethod
    def parse(cls, source: str) -> "SourceModel":
        model = cls()

        for node in ast.parse(source).body:
            model._add_top_level(node)

        return model

    def _add_top_level(self, node: ast.stmt) -> None:
        if isinstance(node, _FunctionNode):
            self._add_function(node, "")
            self._register(node.name, node)
        elif isinstance(node, ast.ClassDef):
            self._add_class(node)
        elif not _is_inert(node):
            for name in _bound_names(node) or [f"<riga {ast.dump(node)}>"]:
                self._register(name, node)

    def _add_class(self, node: ast.ClassDef) -> None:
        info = _class_info(node, self.classes)
        self.classes[node.name] = info
        shell = ast.ClassDef(
            name=node.name,
            bases=node.bases,
            keywords=node.keywords,
            body=[
                item
                for item in node.body
                if not isinstance(item, _FunctionNode)
                or item.name == "__init__"
            ]
            or [ast.Pass()],
            decorator_list=node.decorator_list,
        )
        self._register(node.name, shell)

        for item in node.body:
            if isinstance(item, _FunctionNode):
                self._add_function(item, node.name)
                qualname = f"{node.name}.{item.name}"
                self._register(qualname, item)
                self.references[qualname].add(node.name)

    def _add_function(self, node: _FunctionNode, class_name: str) -> None:
        qualname = f"{class_name}.{node.name}" if class_name else node.name
        info = self.classes.get(class_name)
        self.functions[qualname] = FunctionSpec(
            qualname=qualname,
            lineno=node.lineno,
            end_lineno=node.end_lineno or node.lineno,
            params=_params(node, is_method=bool(class_name)),
            class_name=class_name,
            ctor_params=info.ctor_params if info else [],
            unsupported=_unsupported(node, info),
        )

    def _register(self, name: str, node: ast.AST) -> None:
        # Due definizioni con lo stesso nome (es. if/else): si sommano.
        self.fingerprints[name] = self.fingerprints.get(
            name, ""
        ) + _fingerprint(node)
        self.references.setdefault(name, set()).update(_used_names(node))
        self.constants.setdefault(name, []).extend(_constants(node))
        self.keys.setdefault(name, []).extend(_dict_keys(node))


def affected_functions(before: SourceModel, after: SourceModel) -> set[str]:
    """Funzioni il cui comportamento puo' essere cambiato: modificate,
    oppure che usano (anche indirettamente) qualcosa di modificato."""

    names = set(before.fingerprints) | set(after.fingerprints)
    changed = {
        name
        for name in names
        if before.fingerprints.get(name) != after.fingerprints.get(name)
    }

    if any(name.startswith("<riga ") for name in changed):
        # Codice eseguito all'import: puo' influire su tutto.
        changed |= names

    # Un metodo si richiama per nome semplice: `self.total` -> `total`.
    while True:
        short_names = {name.rsplit(".", 1)[-1] for name in changed}
        reached = {
            name
            for name in names - changed
            if (
                before.references.get(name, set())
                | after.references.get(name, set())
            )
            & short_names
        }

        if not reached:
            return changed & (set(before.functions) | set(after.functions))

        changed |= reached


def _is_inert(node: ast.stmt) -> bool:
    """Docstring del modulo e blocco `if __name__ == "__main__"`:
    non cambiano cio' che il modulo fa quando viene importato."""

    if isinstance(node, ast.Expr):
        return isinstance(node.value, ast.Constant)

    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and _last_segment(node.test.left) == "__name__"
    )


def _last_segment(node: ast.expr) -> str:
    return node.id if isinstance(node, ast.Name) else ""


def _fingerprint(node: ast.AST) -> str:
    """Struttura del codice senza docstring, commenti e formattazione."""

    clone = ast.parse(ast.unparse(node))

    for item in ast.walk(clone):
        body = getattr(item, "body", None)

        if (
            isinstance(item, (_FunctionNode, ast.ClassDef))
            and isinstance(body, list)
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            item.body = body[1:] or [ast.Pass()]

    return ast.dump(clone)


def _bound_names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return [
            (alias.asname or alias.name).split(".")[0]
            for alias in node.names
        ]

    return sorted(
        {
            item.id
            for item in ast.walk(node)
            if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)
        }
    )


def _used_names(node: ast.AST) -> set[str]:
    names: set[str] = set()

    for item in ast.walk(node):
        if isinstance(item, ast.Name):
            names.add(item.id)
        elif isinstance(item, ast.Attribute):
            names.add(item.attr)

    return names


def _constants(node: ast.AST) -> list[str]:
    return [
        repr(item.value)
        for item in ast.walk(node)
        if isinstance(item, ast.Constant)
        and isinstance(item.value, (int, float, str))
        and not isinstance(item.value, bool)
        and len(repr(item.value)) <= 80
    ]


def _dict_keys(node: ast.AST) -> list[str]:
    """Chiavi lette con `x["chiave"]`, `x.get("chiave")` o `"k" in x`."""

    keys: list[str] = []

    for item in ast.walk(node):
        candidate: ast.expr | None = None

        if isinstance(item, ast.Subscript):
            candidate = item.slice
        elif (
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Attribute)
            and item.func.attr in ("get", "pop", "setdefault")
            and item.args
        ):
            candidate = item.args[0]

        if isinstance(candidate, ast.Constant) and isinstance(
            candidate.value, str
        ):
            keys.append(candidate.value)

    return list(dict.fromkeys(keys))


def _params(node: _FunctionNode, is_method: bool) -> list[ParamSpec]:
    positional = [*node.args.posonlyargs, *node.args.args]
    first_default = len(positional) - len(node.args.defaults)
    decorators = {_name_of(d) for d in node.decorator_list}
    params = [
        ParamSpec(
            name=arg.arg,
            types=_types(arg.annotation),
            has_default=index >= first_default,
        )
        for index, arg in enumerate(positional)
    ]

    if is_method and "staticmethod" not in decorators:
        params = params[1:]

    return params + [
        ParamSpec(
            name=arg.arg,
            types=_types(arg.annotation),
            keyword_only=True,
            has_default=default is not None,
        )
        for arg, default in zip(
            node.args.kwonlyargs, node.args.kw_defaults, strict=True
        )
    ]


def _types(annotation: ast.expr | None) -> list[str]:
    if annotation is None:
        return []

    if isinstance(annotation, ast.Constant) and isinstance(
        annotation.value, str
    ):
        return [annotation.value]

    return [ast.unparse(annotation)]


def _class_info(
    node: ast.ClassDef,
    known: dict[str, ClassInfo],
) -> ClassInfo:
    bases = {_name_of(base) for base in node.bases} - {"object"}
    init = next(
        (
            item
            for item in node.body
            if isinstance(item, ast.FunctionDef) and item.name == "__init__"
        ),
        None,
    )

    if bases & _ENUM_BASES:
        members = [
            name
            for item in node.body
            if isinstance(item, ast.Assign)
            for name in _bound_names(item)
            if not name.startswith("_")
        ]
        return ClassInfo(
            name=node.name,
            enum_members=members,
            unsupported="metodo di un Enum",
        )

    if init is not None:
        return ClassInfo(name=node.name, ctor_params=_params(init, True))

    decorators = {_name_of(d) for d in node.decorator_list}

    parents = [known[base] for base in sorted(bases) if base in known]
    record_parent = any(parent.is_record for parent in parents)

    if "dataclass" in decorators or bases & _RECORD_BASES or record_parent:
        inherited = [p for parent in parents for p in parent.ctor_params]
        keyword_only = "BaseModel" in bases or any(
            param.keyword_only for param in inherited
        )
        return ClassInfo(
            name=node.name,
            ctor_params=[*inherited, *_record_fields(node, keyword_only)],
            is_record=True,
        )

    if len(bases) == 1 and parents:
        return parents[0].model_copy(update={"name": node.name})

    if bases and not all(base.endswith(("Error", "Exception")) for base in bases):
        return ClassInfo(
            name=node.name,
            unsupported=(
                "classe con costruttore ereditato da "
                f"{', '.join(sorted(bases))}"
            ),
        )

    return ClassInfo(name=node.name)


def _record_fields(node: ast.ClassDef, keyword_only: bool) -> list[ParamSpec]:
    fields = []

    for item in node.body:
        if not isinstance(item, ast.AnnAssign) or not isinstance(
            item.target, ast.Name
        ):
            continue

        types = _types(item.annotation)

        if types[0].startswith(("ClassVar", "typing.ClassVar")):
            continue

        fields.append(
            ParamSpec(
                name=item.target.id,
                types=types,
                has_default=item.value is not None,
                keyword_only=keyword_only,
            )
        )

    return fields


def _unsupported(node: _FunctionNode, info: ClassInfo | None) -> str:
    """Perche' la funzione non si puo' confrontare, o stringa vuota."""

    if isinstance(node, ast.AsyncFunctionDef):
        return "funzione asincrona"

    if info is not None and info.unsupported:
        return info.unsupported

    decorators = [_name_of(d) for d in node.decorator_list]

    if info is not None and (
        "property" in decorators
        or {"setter", "getter", "cached_property"} & set(decorators)
    ):
        return "property (coperta solo tramite gli altri metodi)"

    if "abstractmethod" in decorators or "fixture" in decorators:
        return f"decorata con @{decorators[0]}"

    return ""


def _name_of(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        return _name_of(node.func)

    if isinstance(node, ast.Subscript):
        return _name_of(node.value)

    if isinstance(node, ast.Attribute):
        return node.attr

    return node.id if isinstance(node, ast.Name) else ""
