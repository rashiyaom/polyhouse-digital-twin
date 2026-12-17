"""OpenCFD v2606 adapter; see docs/decisions/phase_00_airflow_solver.md."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import meshio
import numpy as np

from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.solvers.adapters.openfoam_topology import verify_topology
from polyhouse.solvers.adapters.process import execute
from polyhouse.solvers.base import CommandResult, SolverExecutionError


def foam_header(name: str, field_class: str = "dictionary") -> str:
    """Return an ASCII OpenFOAM file header (no physical quantities)."""
    return f"FoamFile\n{{\nversion 2.0;\nformat ascii;\nclass {field_class};\nobject {name};\n}}\n"


def _blocks(path: Path) -> list[tuple[str, str]]:
    text = path.read_text()
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.DOTALL)
    if re.search(r"format\s+binary\s*;", text):
        raise ValueError(f"expected ASCII OpenFOAM file: {path}")
    blocks = []
    position = 0
    opening = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\{")
    while match := opening.search(text, position):
        depth = 1
        end = match.end()
        while end < len(text) and depth:
            if text[end] == "{":
                depth += 1
            elif text[end] == "}":
                depth -= 1
            end += 1
        if depth:
            raise ValueError(f"unterminated OpenFOAM dictionary: {path}")
        blocks.append((match[1], text[match.end() : end - 1]))
        position = end
    return blocks


def read_boundary(path: Path) -> dict[str, tuple[str, int, int]]:
    """Read patch type, face count and starting face; reject malformed ASCII files."""
    result = {}
    for name, body in _blocks(path):
        if name == "FoamFile":
            continue
        kind = re.search(r"\btype\s+(\w+)\s*;", body)
        count = re.search(r"\bnFaces\s+(\d+)\s*;", body)
        start = re.search(r"\bstartFace\s+(\d+)\s*;", body)
        if not kind or not count or not start or name in result:
            raise ValueError(f"invalid or duplicate boundary: {name}")
        result[name] = (kind[1], int(count[1]), int(start[1]))
    if not result:
        raise ValueError("no boundary patches parsed")
    return result


def read_zones(path: Path, labels: str) -> dict[str, list[int]]:
    """Read explicit ASCII cell/face-zone label lists; raise ValueError on mismatch."""
    if labels not in ("cellLabels", "faceLabels"):
        raise ValueError("expected cellLabels or faceLabels")
    result = {}
    for name, body in _blocks(path):
        if name == "FoamFile":
            continue
        match = re.search(rf"\b{labels}\s+(?:List<label>\s*)?(\d+)\s*\(([^()]*)\)", body)
        if not match or name in result:
            raise ValueError(f"invalid or duplicate zone: {name}")
        values = [int(value) for value in match[2].split()]
        if len(values) != int(match[1]) or len(set(values)) != len(values):
            raise ValueError(f"zone list length or uniqueness mismatch: {name}")
        result[name] = values
    return result


@dataclass(frozen=True)
class OpenFOAMAdapter:
    """Invoke an activated v2606 environment or an explicit OpenFOAM launcher.

    Timeout is in seconds. A launcher is an executable that accepts the command
    and its arguments directly, e.g. OpenFOAM.app's etc/openfoam. No shell text
    is accepted. Version mismatch and command failures raise SolverExecutionError.
    """

    launcher: Path | None
    timeout_s: float

    @property
    def name(self) -> str:
        """Return the supported distribution identifier."""
        return "OpenCFD OpenFOAM v2606"

    def solve(self, run: Path, settings: AirflowSettings) -> dict[str, Any]:
        """Solve an isolated SI mesh. Propagate runtime and validation errors."""
        from polyhouse.solvers.adapters.openfoam_airflow import solve_airflow

        return solve_airflow(
            OpenFOAMAdapter(self.launcher, settings.timeout_s),
            run / "mesh/mesh.msh",
            run / "solver_workspace",
            run,
            settings,
        )

    def command(self, name: str, args: list[str], cwd: Path, log: Path) -> CommandResult:
        """Run a native utility and retain output; timeout/runtime are in s."""
        prefix = [str(self.launcher.resolve())] if self.launcher else []
        return execute(prefix + [name] + args, cwd, log, self.timeout_s)

    def probe(self, workspace: Path, log: Path) -> str:
        """Verify the actual simpleFoam banner; reject unsupported distributions."""
        self.command("simpleFoam", ["-help"], workspace, log)
        banner = log.read_text()
        if "Using: OpenFOAM-v2606 (2606)" not in banner or "www.openfoam.com" not in banner:
            raise SolverExecutionError("adapter requires OpenCFD OpenFOAM v2606")
        return banner

    def import_mesh(self, source: Path, workspace: Path, logs: Path) -> dict[str, Any]:
        """Convert SI tetrahedra, run checkMesh and audit groups; failures propagate.

        Workspace must be new. Internal interfaces remain face zones, and all
        physical volumes must partition the imported fluid cells exactly once.
        This verifies mesh import, not a flow solution or physical accuracy.
        """
        from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

        workspace.mkdir(parents=True, exist_ok=False)
        logs.mkdir(parents=True, exist_ok=True)
        self.probe(workspace, logs / "version.log")
        (workspace / "system").mkdir()
        (workspace / "constant").mkdir()
        (workspace / "system/controlDict").write_text(
            foam_header("controlDict")
            + "application simpleFoam;\nstartFrom startTime;\nstartTime 0;\n"
            + "stopAt endTime;\nendTime 1;\ndeltaT 1;\nwriteControl timeStep;\n"
            + "writeInterval 1;\nwriteFormat ascii;\nwritePrecision 16;\n"
        )
        # checkMesh constructs fvMesh and requires these dictionaries even
        # though this stage performs no discretized flow solve.
        (workspace / "system/fvSchemes").write_text(
            foam_header("fvSchemes")
            + "ddtSchemes { default steadyState; }\n"
            + "gradSchemes { default Gauss linear; }\n"
            + "divSchemes { default none; }\n"
            + "laplacianSchemes { default Gauss linear corrected; }\n"
            + "interpolationSchemes { default linear; }\n"
            + "snGradSchemes { default corrected; }\n"
        )
        (workspace / "system/fvSolution").write_text(foam_header("fvSolution") + "solvers {}\n")
        export_gmsh22(source, workspace / "input.msh")
        self.command("gmshToFoam", ["input.msh"], workspace, logs / "gmshToFoam.log")
        self.command(
            "checkMesh", ["-allTopology", "-allGeometry"], workspace, logs / "checkMesh.log"
        )
        mesh_log = (logs / "checkMesh.log").read_text()
        if "Mesh OK." not in mesh_log or re.search(r"Failed\s+\d+\s+mesh checks", mesh_log):
            raise SolverExecutionError(f"native mesh check failed; see {logs / 'checkMesh.log'}")
        report = audit_mesh(source, workspace / "constant/polyMesh")
        report["native_mesh_check"] = "passed"
        return report


def audit_mesh(source: Path, poly_mesh: Path) -> dict[str, Any]:
    """Check external triangle counts and exact fluid-zone coverage against Gmsh."""
    mesh = meshio.read(source)
    boundary = read_boundary(poly_mesh / "boundary")
    zones = read_zones(poly_mesh / "cellZones", "cellLabels")
    face_zones = (
        read_zones(poly_mesh / "faceZones", "faceLabels")
        if (poly_mesh / "faceZones").exists()
        else {}
    )
    physical = mesh.cell_data_dict["gmsh:physical"]
    groups = {name: (int(pair[0]), int(pair[1])) for name, pair in mesh.field_data.items()}
    expected_boundary: dict[str, int] = {}
    expected_cells: dict[str, int] = {}
    expected_internal: dict[str, int] = {}
    for name, (tag, dimension) in groups.items():
        count = int(np.count_nonzero(physical["tetra" if dimension == 3 else "triangle"] == tag))
        if dimension == 3:
            expected_cells[name] = count
        elif name.endswith("_interface"):
            expected_internal[name] = count
        else:
            expected_boundary[name] = count
    nonempty = {name: item[1] for name, item in boundary.items() if item[1]}
    if nonempty != expected_boundary:
        raise ValueError("native exterior patch coverage differs from Gmsh")
    if {name: len(values) for name, values in zones.items()} != expected_cells:
        raise ValueError("native fluid cell zones differ from Gmsh")
    all_cells = [cell for values in zones.values() for cell in values]
    cell_count = len(mesh.cells_dict["tetra"])
    if sorted(all_cells) != list(range(cell_count)):
        raise ValueError("native fluid cell zones do not partition all cells")
    internal_face_count = min(item[2] for item in boundary.values())
    for name, count in expected_internal.items():
        values = face_zones.get(name, [])
        if len(values) != count or any(face < 0 or face >= internal_face_count for face in values):
            raise ValueError(f"canopy interface is not a complete internal face zone: {name}")
    verify_topology(source, poly_mesh, boundary, zones, face_zones)
    return {
        "cell_count": cell_count,
        "external_patches": expected_boundary,
        "fluid_cell_zones": expected_cells,
        "internal_face_zones": expected_internal,
        "group_count_audit": "passed",
        "topology_preservation": "passed",
    }
