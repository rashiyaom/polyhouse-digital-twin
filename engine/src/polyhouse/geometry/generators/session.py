"""Exclusive Gmsh lifecycle; no process-global session may be silently reused."""

from collections.abc import Iterator
from contextlib import contextmanager

import gmsh


@contextmanager
def gmsh_session() -> Iterator[None]:
    """Own one Gmsh session; raise RuntimeError on nested/concurrent ownership."""
    if gmsh.isInitialized():
        raise RuntimeError("Gmsh already initialized; use a separate process per run")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.model.add("polyhouse")
        yield
    finally:
        gmsh.finalize()
