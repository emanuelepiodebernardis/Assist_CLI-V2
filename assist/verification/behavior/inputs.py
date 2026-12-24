"""Genera input deterministici: stesso codice, stessi input.

I valori sono scelti dove i comportamenti cambiano: casi limite del
tipo e costanti lette nei due sorgenti (soglia, soglia-1, soglia+1).
"""

import ast
import random

from assist.verification.behavior.models import (
    Case,
    FunctionSpec,
    ParamSpec,
    Step,
)
from assist.verification.behavior.source_model import ClassInfo

MAX_POOL = 60
MAX_NESTING = 2
MAX_STEPS = 3

# Tipi provati quando un parametro non ha annotazioni.
GUESSED_TYPES = (
    "int",
    "str",
    "float",
    "list[int]",
    "dict",
    "list[dict]",
    "list[str]",
    "bool",
    "None",
)

_INTS = ["0", "1", "-1", "2", "3", "7", "10", "100", "-5", "1000"]
_FLOATS = ["0.0", "1.0", "-1.0", "0.5", "2.5", "99.99", "1000.0", "-0.01"]
_STRINGS = [
    "''",
    "'a'",
    "'abc'",
    "' '",
    "'Hello World'",
    "' spazi '",
    "'12'",
    "'-3.5'",
    "'a,b,,c'",
    "'aa'",
    "'\u00e0\u00c9\u00df'",
    "'riga1\\nriga2'",
    "'user@example.com'",
]
_SEQUENCES = {"list", "Sequence", "Iterable", "Collection", "List"}
_SETS = {"set", "frozenset", "Set", "FrozenSet", "AbstractSet"}
_DICTS = {"dict", "Mapping", "Dict", "MutableMapping"}
_ANY = {"Any", "object", "TypeVar"}


class UnsupportedType(Exception):
    """Non sappiamo costruire valori di questo tipo."""


class InputGenerator:
    """Costruisce i casi di prova per una funzione."""

    def __init__(
        self,
        constants: list[str],
        dict_keys: list[str],
        classes: dict[str, ClassInfo],
        seed: int = 0,
    ) -> None:
        self.random = random.Random(seed)
        self.classes = classes
        self.dict_keys = dict_keys
        self._cache: dict[tuple[str, int], list[str]] = {}
        self.ints, self.floats, self.strings = _mine(constants)

    def cases(
        self,
        spec: FunctionSpec,
        count: int,
        siblings: list[FunctionSpec] | None = None,
    ) -> list[Case]:
        """Al massimo `count` casi distinti per `spec`.

        `siblings` sono gli altri metodi della classe: meta' dei casi li
        chiama prima, per osservare l'oggetto anche non appena creato.
        """

        pools = {
            param.name: self._pool_for(param)
            for param in [*spec.ctor_params, *spec.params]
        }
        unique: dict[str, Case] = {}

        for case in self._sweep(spec, pools, count // 2):
            unique.setdefault(case.render(), case)

        attempts = 0
        setup = self._setup_pools(siblings or [])

        while len(unique) < count and attempts < count * 4:
            attempts += 1
            case = self._random_case(spec, pools)

            if setup and attempts % 2:
                case.steps = self._steps(setup)

            unique.setdefault(case.render(), case)

        return list(unique.values())

    def pool(self, type_text: str, depth: int = 0) -> list[str]:
        """Valori (come testo Python) per un'espressione di tipo."""

        key = (type_text, depth)

        if key not in self._cache:
            self._cache[key] = self._build_pool(type_text, depth)

        return self._cache[key]

    def _build_pool(self, type_text: str, depth: int) -> list[str]:
        try:
            node = ast.parse(type_text, mode="eval").body
        except SyntaxError as exc:
            raise UnsupportedType(type_text) from exc

        return list(dict.fromkeys(self._pool(node, depth)))[:MAX_POOL]

    def _setup_pools(
        self,
        siblings: list[FunctionSpec],
    ) -> list[tuple[FunctionSpec, dict[str, list[str]]]]:
        usable = []

        for spec in siblings:
            try:
                pools = {p.name: self._pool_for(p) for p in spec.params}
            except UnsupportedType:
                continue
            usable.append((spec, pools))

        return usable

    def _steps(
        self,
        setup: list[tuple[FunctionSpec, dict[str, list[str]]]],
    ) -> list[Step]:
        steps = []

        for _ in range(self.random.randint(1, MAX_STEPS)):
            spec, pools = self.random.choice(setup)
            method = spec.model_copy(update={"ctor_params": []})
            call = self._random_case(method, pools)
            steps.append(
                Step(
                    method=spec.qualname.rsplit(".", 1)[-1],
                    args=call.args,
                    kwargs=call.kwargs,
                )
            )

        return steps

    def _pool_for(self, param: ParamSpec) -> list[str]:
        values: list[str] = []
        types = param.types or list(GUESSED_TYPES)

        for type_text in types:
            try:
                values += self.pool(type_text)
            except UnsupportedType:
                if not param.has_default:
                    raise

        return list(dict.fromkeys(values))

    def _sweep(
        self,
        spec: FunctionSpec,
        pools: dict[str, list[str]],
        limit: int,
    ) -> list[Case]:
        """Varia un parametro per volta tenendo fermi gli altri."""

        params = [*spec.ctor_params, *spec.params]
        cases = [self._assemble(spec, {}, pools)]

        for index in range(MAX_POOL):
            for param in params:
                pool = pools[param.name]

                if index < len(pool):
                    chosen = {param.name: pool[index]}
                    cases.append(self._assemble(spec, chosen, pools))

                if len(cases) >= limit:
                    return cases

        return cases

    def _assemble(
        self,
        spec: FunctionSpec,
        chosen: dict[str, str],
        pools: dict[str, list[str]],
    ) -> Case:
        values = {
            name: chosen.get(name) or self.random.choice(pool)
            for name, pool in pools.items()
            if pool
        }
        return _build_case(spec, values)

    def _random_case(
        self,
        spec: FunctionSpec,
        pools: dict[str, list[str]],
    ) -> Case:
        values: dict[str, str] = {}
        # Senza annotazioni, meta' delle volte tutti i parametri ignoti
        # hanno lo stesso tipo: e' il caso piu' comune nel codice reale.
        shared: list[str] = []

        if self.random.random() < 0.5:
            shared = self.pool(self.random.choice(GUESSED_TYPES))

        for param in [*spec.ctor_params, *spec.params]:
            pool = pools[param.name]

            if shared and pool and not param.types:
                pool = shared

            skip = param.has_default and self.random.random() < 0.3

            if not pool or skip:
                continue

            # Ogni tanto due parametri uguali: `a == b` e' un confine.
            repeated = [v for v in values.values() if v in pool]

            if repeated and self.random.random() < 0.15:
                values[param.name] = self.random.choice(repeated)
            else:
                values[param.name] = self.random.choice(pool)

        return _build_case(spec, values)

    def _pool(self, node: ast.expr, depth: int) -> list[str]:
        if isinstance(node, ast.Constant):
            if node.value is None:
                return ["None"]
            if isinstance(node.value, str):
                return self.pool(node.value, depth)

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            return _interleave(
                [self._pool(node.left, depth), self._pool(node.right, depth)]
            )

        if isinstance(node, ast.Subscript):
            return self._generic_pool(node, depth)

        name = _last_name(node)

        if name in _SEQUENCES | _SETS | _DICTS | {"tuple", "Tuple"}:
            return self._container(name, [], depth)

        return self._simple_pool(name, depth)

    def _simple_pool(self, name: str, depth: int) -> list[str]:
        simple = {
            "int": self.ints,
            "float": self.floats + self.ints[:4],
            "complex": ["0j", "(1+2j)"],
            "bool": ["True", "False"],
            "str": self.strings,
            "bytes": ["b''", "b'abc'", "b'\\x00\\xff'"],
            "None": ["None"],
            "date": [
                "_dt.date(2024, 2, 29)",
                "_dt.date(2023, 12, 31)",
                "_dt.date(2024, 1, 1)",
            ],
            "datetime": [
                "_dt.datetime(2024, 2, 29, 12, 30)",
                "_dt.datetime(2023, 12, 31, 23, 59, 59)",
                "_dt.datetime(2024, 1, 1)",
            ],
            "timedelta": [
                "_dt.timedelta(0)",
                "_dt.timedelta(days=1)",
                "_dt.timedelta(seconds=-90)",
            ],
            "Decimal": [f"_dec.Decimal({v!r})" for v in self.floats],
            "Path": ["_path.Path('a/b.txt')", "_path.Path('.')"],
        }

        if name in simple:
            return simple[name]

        if name in _ANY:
            return _interleave([self.pool(t, depth) for t in GUESSED_TYPES])

        return self._class_pool(name, depth)

    def _class_pool(self, name: str, depth: int) -> list[str]:
        info = self.classes.get(name)

        if info is None or depth >= MAX_NESTING:
            raise UnsupportedType(name)

        if info.enum_members:
            return [f"{name}.{member}" for member in info.enum_members]

        if info.unsupported:
            raise UnsupportedType(name)

        pools = {
            p.name: self._nested_pool(p, depth + 1) for p in info.ctor_params
        }
        pools = {param: pool for param, pool in pools.items() if pool}
        values = []

        for index in range(MAX_POOL if pools else 1):
            # A turno un campo scorre tutti i suoi valori, gli altri a caso.
            swept = list(pools)[index % len(pools)] if pools else ""
            args = [
                f"{param}={pool[index // len(pools) % len(pool)]}"
                if param == swept
                else f"{param}={self.random.choice(pool)}"
                for param, pool in pools.items()
            ]
            values.append(f"{name}({', '.join(args)})")

        return values

    def _nested_pool(self, param: ParamSpec, depth: int) -> list[str]:
        try:
            return [
                value
                for type_text in param.types or ["int", "str"]
                for value in self.pool(type_text, depth)
            ]
        except UnsupportedType:
            if param.has_default:
                return []
            raise

    def _generic_pool(self, node: ast.Subscript, depth: int) -> list[str]:
        name = _last_name(node.value)
        inner = (
            list(node.slice.elts)
            if isinstance(node.slice, ast.Tuple)
            else [node.slice]
        )

        if name == "Optional":
            return ["None", *self._pool(inner[0], depth)]

        if name == "Union":
            return _interleave([self._pool(item, depth) for item in inner])

        if name == "Literal":
            return [ast.unparse(item) for item in inner]

        if name == "Annotated":
            return self._pool(inner[0], depth)

        return self._container(name, inner, depth)

    def _container(
        self,
        name: str,
        inner: list[ast.expr],
        depth: int,
    ) -> list[str]:
        if name in _DICTS:
            return self._dicts(inner, depth)

        if name not in _SEQUENCES | _SETS | {"tuple", "Tuple"}:
            raise UnsupportedType(name)

        if name in ("tuple", "Tuple") and _is_fixed_tuple(inner):
            pools = [self._pool(item, depth + 1) for item in inner]
            return [
                f"({', '.join(self.random.choice(p) for p in pools)},)"
                for _ in range(20)
            ]

        items = self._pool(inner[0], depth + 1) if inner else self.ints
        lists = self._lists(items)

        if name in _SETS:
            wrapper = "frozenset" if name.lower() == "frozenset" else "set"
            return [f"{wrapper}({value})" for value in lists]

        if name in ("tuple", "Tuple"):
            return [f"tuple({value})" for value in lists]

        return lists

    def _lists(self, items: list[str]) -> list[str]:
        first = items[1] if len(items) > 1 else items[0]
        lists = ["[]", f"[{first}]", f"[{first}, {first}]"]

        for length in (1, 2, 2, 3, 3, 3, 4, 5, 5, 8, 12) * 3:
            chosen = [self.random.choice(items) for _ in range(length)]
            lists.append(f"[{', '.join(chosen)}]")

        return lists

    def _dicts(self, inner: list[ast.expr], depth: int) -> list[str]:
        if inner:
            keys = self._pool(inner[0], depth + 1)
        else:
            keys = []

        if self.dict_keys and (not inner or _last_name(inner[0]) == "str"):
            keys = [repr(key) for key in self.dict_keys]

        keys = keys or self.strings[1:6]
        values = (
            self._pool(inner[1], depth + 1)
            if len(inner) > 1
            else _interleave([self.ints, self.floats, self.strings])
        )
        dicts = ["{}"]

        # Meta' con tutte le chiavi (percorso normale), meta' con alcune.
        for index in range(30):
            size = len(keys) if index % 2 else self.random.randint(1, 3)
            chosen = self.random.sample(keys, min(size, len(keys), 8))
            body = ", ".join(
                f"{key}: {self.random.choice(values)}" for key in chosen
            )
            dicts.append(f"{{{body}}}")

        return dicts


def _build_case(spec: FunctionSpec, values: dict[str, str]) -> Case:
    ctor_args, ctor_kwargs = _split(spec.ctor_params, values)
    is_init = spec.qualname.endswith(".__init__")
    args, kwargs = _split([] if is_init else spec.params, values)

    return Case(
        qualname=spec.qualname,
        class_name=spec.class_name,
        args=args,
        kwargs=kwargs,
        ctor_args=ctor_args,
        ctor_kwargs=ctor_kwargs,
    )


def _split(
    params: list[ParamSpec],
    values: dict[str, str],
) -> tuple[list[str], dict[str, str]]:
    """Posizionali finche' possibile: saltato un default, si continua
    per nome."""

    args: list[str] = []
    kwargs: dict[str, str] = {}
    gap = False

    for param in params:
        if param.name not in values:
            gap = True
        elif gap or param.keyword_only:
            kwargs[param.name] = values[param.name]
        else:
            args.append(values[param.name])

    return args, kwargs


def _mine(constants: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Aggiunge ai valori di base le costanti del codice e i vicini."""

    ints: list[str] = []
    floats: list[str] = []
    strings: list[str] = []

    for text in dict.fromkeys(constants):
        value = ast.literal_eval(text)

        if isinstance(value, str):
            strings += [
                repr(value),
                repr(value.upper()),
                repr(f"x{value}y"),
                repr(f"{value}{value}"),
            ]
        elif isinstance(value, int):
            ints += [repr(value), repr(value + 1), repr(value - 1)]
            floats += [repr(float(value)), repr(value + 0.5)]
        else:
            floats += [repr(value), repr(value + 0.01), repr(value - 0.01)]
            ints += [repr(int(value)), repr(int(value) + 1)]

    # Le liste miste restano corte: meta' costanti, meta' valori base.
    return (
        _merge(_INTS, ints),
        _merge(_FLOATS, floats),
        _merge(_STRINGS, strings),
    )


def _merge(base: list[str], mined: list[str]) -> list[str]:
    return list(dict.fromkeys(_interleave([base, mined])))[:MAX_POOL]


def _interleave(pools: list[list[str]]) -> list[str]:
    longest = max(map(len, pools), default=0)
    return [
        pool[index]
        for index in range(longest)
        for pool in pools
        if index < len(pool)
    ]


def _is_fixed_tuple(inner: list[ast.expr]) -> bool:
    return bool(inner) and not (
        len(inner) == 2
        and isinstance(inner[1], ast.Constant)
        and inner[1].value is Ellipsis
    )


def _last_name(node: ast.expr) -> str:
    if isinstance(node, ast.Attribute):
        return node.attr

    return node.id if isinstance(node, ast.Name) else ast.unparse(node)
