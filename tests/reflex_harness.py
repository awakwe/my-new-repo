# Written by Reflex Build and replaced whenever it updates, so edits here are
# lost. Put fixtures in tests/conftest.py and helpers in tests/__init__.py.

"""Lets a script or a test build Reflex states and run their event handlers.

Reflex states normally live in a server session. ``install()`` patches
``reflex.state`` so that constructing a state gives one from a session tree
held here, with any keyword arguments set as its starting values:

- The first construction of a class is the session's instance, so it keeps
  what handlers wrote to it through ``get_state``.
- A later construction starts fresh and takes its place in the tree, where
  ``get_state`` and other states' computed vars find it.
- Keyword arguments set fields. An inherited field lands on the parent state
  that owns it. An unknown name, a computed var or a positional argument
  raises ``TypeError``.

``reset()`` starts a new session. ``run_event`` runs any kind of handler.

The agent's ``run_python`` scripts and generated apps' ``tests/`` both run
this file, on the app's own interpreter and reflex.
"""

from __future__ import annotations

import functools
import inspect
import sys
from collections.abc import AsyncGenerator, Callable, Generator
from contextlib import contextmanager
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from importlib.machinery import ModuleSpec

    from reflex.state import BaseState


class _Session:
    root: BaseState | None = None
    constructed: frozenset[type[BaseState]] = frozenset()


_session = _Session()
_instantiating = [False]


def reset() -> None:
    """Start a new session: the next construction of every class is its first."""
    _session.root = None
    _session.constructed = frozenset()


async def run_event(
    handler: Callable[..., object], *args: object, **kwargs: object
) -> object:
    """Call an event handler of any kind and return its last result."""
    result = handler(*args, **kwargs)
    if inspect.iscoroutine(result):
        return await result
    if isinstance(result, AsyncGenerator):
        last = None
        async for chunk in result:
            last = chunk
        return last
    if isinstance(result, Generator):
        last = None
        for chunk in result:
            last = chunk
        return last
    return result


@contextmanager
def _instantiate_state() -> Generator[None]:
    old_value = _instantiating[0]
    _instantiating[0] = True
    try:
        yield
    finally:
        _instantiating[0] = old_value


def _tree_of(state: BaseState) -> Generator[BaseState]:
    pending = [state]
    while pending:
        state = pending.pop()
        yield state
        pending.extend(getattr(state, "substates", {}).values())


@contextmanager
def _starting_values(state: BaseState) -> Generator[None]:
    # Writes made inside are starting values, not a mutation: the dirty and
    # touched marks they leave anywhere in the tree (parents, and states whose
    # computed vars read the fields) are put back.
    top = state
    while (parent := getattr(top, "parent_state", None)) is not None:
        top = parent
    marks = [
        (
            each,
            set(getattr(each, "dirty_vars", ())),
            set(getattr(each, "dirty_substates", ())),
            getattr(each, "_was_touched", False),
        )
        for each in _tree_of(top)
    ]
    try:
        yield
    finally:
        for each, dirty_vars, dirty_substates, touched in marks:
            if hasattr(each, "dirty_vars"):
                object.__setattr__(each, "dirty_vars", dirty_vars)
            if hasattr(each, "dirty_substates"):
                object.__setattr__(each, "dirty_substates", dirty_substates)
            if hasattr(each, "_was_touched"):
                object.__setattr__(each, "_was_touched", touched)


def _patch(reflex_state: ModuleType) -> None:
    def get_state_from_cache(state_cls: type[BaseState]) -> BaseState:
        if _session.root is None:
            with _instantiate_state():
                _session.root = reflex_state.State()
        root = _session.root
        if state_cls is reflex_state.State:
            return root
        if parent_state_cls := state_cls.get_parent_state():
            parent_instance = get_state_from_cache(parent_state_cls)
            state_name = state_cls.get_name()
            if state_name in parent_instance.substates:
                return parent_instance.substates[state_name]
            with _instantiate_state():
                new_instance = state_cls(parent_state=parent_instance)
            parent_instance.substates[state_name] = new_instance
            return new_instance
        raise ValueError(f"State {state_cls.get_full_name()} not found in cache")

    reflex_state.BaseState._get_state_from_cache = lambda _self, state_cls: (
        get_state_from_cache(state_cls)
    )

    def no_chain_background_task(
        state: BaseState | type[BaseState], _fn_name: str, fn: Callable[..., object]
    ) -> functools.partial[object]:
        if isinstance(state, type):
            return functools.partial(fn, get_state_from_cache(state))
        return functools.partial(fn, state)

    vars(reflex_state)["_no_chain_background_task"] = no_chain_background_task
    # Reflex 0.10 moved the guard into reflex_base.event and dropped the name
    # argument. That module swaps itself out of sys.modules for a namespace
    # class, so only the globals EventHandler.__get__ reads reach the guard.
    # The reflex.state copy above stays for apps pinned below 0.10.
    handler_globals = getattr(
        getattr(reflex_state.EventHandler, "__get__", None), "__globals__", {}
    )
    if "_no_chain_background_task" in handler_globals:
        handler_globals["_no_chain_background_task"] = lambda state, fn: (
            functools.partial(fn, state)
        )

    async def aenter(self: BaseState) -> BaseState:
        return self

    reflex_state.BaseState.__aenter__ = aenter

    base_new = reflex_state.BaseState.__new__

    def new(cls: type[BaseState], *_args: object, **_kwargs: object) -> BaseState:
        new_instance = base_new(cls)
        if _instantiating[0]:
            return new_instance
        parent_cls = cls.get_parent_state()
        if cls in _session.constructed and parent_cls is not None:
            parent_instance = get_state_from_cache(parent_cls)
            with _instantiate_state():
                fresh = cls(parent_state=parent_instance)
            parent_instance.substates[cls.get_name()] = fresh
            # Every field of the new subtree changed from the replaced one's,
            # so computed vars elsewhere that read them drop their caches.
            with _starting_values(fresh):
                for state in _tree_of(fresh):
                    names = getattr(type(state), "__fields__", None) or getattr(
                        type(state), "vars", {}
                    )
                    state.dirty_vars.update(names)
                    state._mark_dirty()
            return fresh
        _session.constructed |= {cls}
        return get_state_from_cache(cls)

    reflex_state.BaseState.__new__ = new

    base_init = reflex_state.BaseState.__init__

    def init(self: BaseState, *args: object, **kwargs: object) -> None:
        if getattr(self, "parent_state", None) is None and self is not _session.root:
            kwargs["_reflex_internal_init"] = True
            base_init(self, *args, **kwargs)
            return
        cls = type(self)
        if args:
            raise TypeError(
                f"{cls.__name__}() takes keyword arguments only, one per field to set"
            )
        for name in kwargs:
            if name in getattr(cls, "computed_vars", {}):
                raise TypeError(
                    f"{cls.__name__}.{name} is a computed var and cannot be set; "
                    "set the fields it reads instead"
                )
            if not hasattr(cls, name) and name not in getattr(cls, "backend_vars", {}):
                raise TypeError(f"{cls.__name__} has no field {name!r}")
        if not kwargs:
            return
        with _starting_values(self):
            for name, value in kwargs.items():
                setattr(self, name, value)

    reflex_state.BaseState.__init__ = init


class _PatchOnImport:
    # Importing reflex costs over a second and many scripts never touch it, so
    # the patch waits on a one-shot import hook: it lands the moment
    # reflex.state finishes importing (directly or via an app module), before
    # any user code can see the module. Retired only when the module actually
    # executes, not when a spec is merely queried: a bare
    # find_spec('reflex.state') must not consume the hook, or the later real
    # import would land unpatched.
    patched = False

    def find_spec(
        self, fullname: str, path: object = None, target: object = None
    ) -> ModuleSpec | None:
        if fullname != "reflex.state":
            return None
        import importlib.util

        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec(fullname)
        finally:
            sys.meta_path.insert(0, self)
        if (
            spec is None
            or spec.loader is None
            or not hasattr(spec.loader, "exec_module")
        ):
            return spec
        wrapped = spec.loader.exec_module

        def exec_module(module: ModuleType) -> None:
            wrapped(module)
            if not self.patched:
                self.patched = True
                if self in sys.meta_path:
                    sys.meta_path.remove(self)
                # import_module, not the module handed in: we are still inside
                # reflex.state's own import, and reflex's lazy loader raises
                # for `reflex.state` until the machinery binds it.
                _patch(importlib.import_module("reflex.state"))

        spec.loader.exec_module = exec_module
        return spec


_installed = [False]


def install() -> None:
    """Patch reflex.state now if it is imported, else the moment it is."""
    if _installed[0]:
        return
    _installed[0] = True
    if "reflex.state" in sys.modules:
        _patch(sys.modules["reflex.state"])
    else:
        sys.meta_path.insert(0, _PatchOnImport())


install()
