"""Gmsh linear tetrahedral generation; no flow solver or physical predictions."""

import json
import math
import time
from pathlib import Path
from typing import Any

import gmsh

from polyhouse.core.models.geometry import GeometryCase
from polyhouse.geometry.generators.session import gmsh_session
from polyhouse.geometry.vents.layout import build_case_geometry


class MeshingError(RuntimeError):
    """CAD/meshing failure; logs remain available at the requested output path."""


def generate(
    case: GeometryCase, output: Path, config: dict[str, Any], *, volume_mesh: bool = True
) -> dict[str, Any]:
    """Generate SI BREP and tagged mesh; raise ValueError/config or MeshingError/OCC."""
    for key in ["global_size_m", "local_size_m", "distance_min_m", "distance_max_m"]:
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    if (
        config["local_size_m"] > config["global_size_m"]
        or config["distance_min_m"] >= config["distance_max_m"]
    ):
        raise ValueError("local size must not exceed global; refinement distances must increase")
    output.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    with gmsh_session():
        gmsh.logger.start()
        try:
            geometry = build_case_geometry(case)
            groups = {}
            for dim, source in [(2, geometry["groups"]), (3, geometry["volume_groups"])]:
                for name, entities in sorted(source.items()):
                    if not entities:
                        continue
                    tag = gmsh.model.addPhysicalGroup(dim, entities)
                    gmsh.model.setPhysicalName(dim, tag, name)
                    groups[name] = {"dimension": dim, "physical_id": tag, "entities": entities}
            gmsh.write(str(output / "geometry.brep"))
            gmsh.option.setNumber("Mesh.MeshSizeMax", config["global_size_m"])
            gmsh.option.setNumber("Mesh.MeshSizeMin", config["local_size_m"])
            gmsh.option.setNumber("Mesh.Algorithm3D", config["algorithm_3d"])
            gmsh.option.setNumber("Mesh.RandomSeed", config["random_seed"])
            gmsh.option.setNumber("Mesh.ElementOrder", 1)
            gmsh.option.setNumber("Mesh.MshFileVersion", 4.1)
            gmsh.model.mesh.setSize(gmsh.model.getEntities(0), config["global_size_m"])
            extra = set(config.get("refine_groups", []))
            unknown = extra - set(geometry["groups"])
            if unknown:
                raise ValueError(f"unknown refinement surfaces: {sorted(unknown)}")
            refined = sorted(
                n
                for n in geometry["groups"]
                if n.startswith("vent_") or n.endswith("_interface") or n in extra
            )
            surfaces = [t for n in refined for t in groups[n]["entities"]]
            gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
            if surfaces:
                distance = gmsh.model.mesh.field.add("Distance")
                gmsh.model.mesh.field.setNumbers(distance, "SurfacesList", surfaces)
                threshold = gmsh.model.mesh.field.add("Threshold")
                for key, value in [
                    ("InField", distance),
                    ("SizeMin", config["local_size_m"]),
                    ("SizeMax", config["global_size_m"]),
                    ("DistMin", config["distance_min_m"]),
                    ("DistMax", config["distance_max_m"]),
                ]:
                    gmsh.model.mesh.field.setNumber(threshold, key, value)
                gmsh.model.mesh.field.setAsBackgroundMesh(threshold)
            gmsh.model.mesh.generate(3 if volume_mesh else 2)
            if volume_mesh:
                gmsh.model.mesh.optimize("Netgen")
            gmsh.write(str(output / "mesh.msh"))
            _, tags, _ = gmsh.model.mesh.getElements(3)
            boundaries = []
            for name, g in groups.items():
                if g["dimension"] == 2:
                    count = sum(
                        sum(len(v) for v in gmsh.model.mesh.getElements(2, t)[1])
                        for t in g["entities"]
                    )
                    boundaries.append(
                        {
                            "boundary_id": name,
                            "patch_role": "canopy_interface"
                            if name.endswith("_interface")
                            else name,
                            "face_count": count,
                            "area_m2": geometry["areas_m2"][name],
                        }
                    )
            data = {
                "refined_groups": refined,
                "geometry": geometry,
                "groups": groups,
                "boundaries": boundaries,
                "node_count": len(gmsh.model.mesh.getNodes()[0]),
                "cell_count": sum(len(t) for t in tags),
                "runtime_s": time.perf_counter() - start,
            }
            (output / "groups.json").write_text(json.dumps(groups, indent=2) + "\n")
            (output / "generation.json").write_text(json.dumps(data, indent=2) + "\n")
            return data
        except ValueError:
            raise
        except Exception as exc:
            raise MeshingError(str(exc)) from exc
        finally:
            (output / "gmsh.log").write_text("\n".join(gmsh.logger.get()) + "\n")
            gmsh.logger.stop()
