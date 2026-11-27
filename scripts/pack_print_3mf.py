#!/usr/bin/env python3
"""Place print-oriented binary STLs on one bed and package a local 3MF."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile


CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
RELATIONSHIPS = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL_REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
CONTENTS = "http://schemas.openxmlformats.org/package/2006/content-types"
ROOT_MODEL = "3D/3dmodel.model"


@dataclass
class Mesh:
    name: str
    vertices: list
    triangles: list
    minimum: tuple
    maximum: tuple


def read_stl(path):
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"Short binary STL: {path}")
    count, = struct.unpack_from("<I", data, 80)
    if count == 0 or len(data) != 84 + 50*count:
        raise ValueError(f"Expected a nonempty binary STL: {path}")
    vertices, triangles, indices = [], [], {}
    for facet in struct.iter_unpack("<12fH", memoryview(data)[84:]):
        triangle = []
        for start in (3, 6, 9):
            vertex = tuple(round(v, 6) for v in facet[start:start+3])
            if vertex not in indices:
                if not all(map(math.isfinite, vertex)):
                    raise ValueError(f"Nonfinite coordinate in {path}")
                indices[vertex] = len(vertices)
                vertices.append(vertex)
            triangle.append(indices[vertex])
        if len(set(triangle)) < 3:
            raise ValueError(f"Degenerate face in {path}")
        triangles.append(triangle)
    edges = Counter(edge for a, b, c in triangles for edge in ((a, b), (b, c), (c, a)))
    if any(count != 1 or edges[b, a] != 1 for (a, b), count in edges.items()):
        raise ValueError(f"Mesh must have closed, consistently oriented edges: {path}")
    axes = list(zip(*vertices))
    return Mesh(path.stem, vertices, triangles, tuple(map(min, axes)), tuple(map(max, axes)))


def arrange(meshes, bed, margin, gap):
    x = y = margin
    row_depth = 0.
    layout = []
    max_x = max_y = margin
    for mesh in meshes:
        width = mesh.maximum[0] - mesh.minimum[0]
        depth = mesh.maximum[1] - mesh.minimum[1]
        if x + width > bed[0] - margin:
            x, y, row_depth = margin, y+row_depth+gap, 0.
        if x + width > bed[0] - margin or y + depth > bed[1] - margin:
            raise ValueError(f"Layout exceeds bed near {mesh.name}")
        layout.append((x-mesh.minimum[0], y-mesh.minimum[1], -mesh.minimum[2]))
        max_x, max_y = max(max_x, x+width), max(max_y, y+depth)
        x += width+gap
        row_depth = max(row_depth, depth)
    center = [(limit-used-margin)/2 for limit, used in zip(bed, (max_x, max_y))]
    return [(x+center[0], y+center[1], z) for x, y, z in layout]


def read_template(path, bed, meshes, disable_support):
    with ZipFile(path) as archive:
        settings = json.loads(archive.read("Metadata/project_settings.config"))
        branding = ET.fromstring(archive.read("Metadata/creality.config"))
        template = ET.fromstring(archive.read(ROOT_MODEL))
    tags = {item.get("key"): item.get("value") for item in branding.findall("metadata")}
    metadata = {item.get("name"): item.text for item in template.findall("{*}metadata")}
    if tags.get("Application") != "Creality_Print" or metadata.get("BambuStudio:3mfVersion") != "1":
        raise ValueError("Use a known-good Creality Print project with project format version 1")
    if len(settings.get("filament_type", [])) != 1 or settings.get("print_sequence") != "by layer":
        raise ValueError("The template must have one material and print by layer")
    if settings.get("bed_exclude_area") not in (None, [], ["0x0"]):
        raise ValueError("Use a template with a fully usable rectangular bed")
    actual_area = {tuple(map(float, point.split("x"))) for point in settings["printable_area"]}
    w, h = bed
    if actual_area != {(0., 0.), (w, 0.), (w, h), (0., h)}:
        raise ValueError("The supplied bed dimensions must match the template rectangle")
    if any(mesh.maximum[2] - mesh.minimum[2] > float(settings["printable_height"]) for mesh in meshes):
        raise ValueError("An object exceeds the template's printable height")
    if disable_support:
        settings["enable_support"] = "0"
    fresh_branding = ET.Element("config")
    for key in ("Company", "Application", "AppVersion", "AppStage", "FileVersion", "ProfileVersion"):
        if tags.get(key) is not None:
            add_metadata(fresh_branding, key, tags[key])
    add_metadata(fresh_branding, "FileType", "Undefined")
    return settings, metadata["Application"], fresh_branding


def add_metadata(parent, key, value):
    return ET.SubElement(parent, "metadata", key=key, value=value)


def xml(element):
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def create_model(creality=False):
    model = ET.Element("model", unit="millimeter", xmlns=CORE)
    if creality:
        model.attrib.update({"xmlns:p": PRODUCTION, "xmlns:BambuStudio": "http://schemas.bambulab.com/package/2021",
                             "requiredextensions": "p"})
    return model


def write_mesh(parent, mesh):
    shape = ET.SubElement(parent, "mesh")
    vertices = ET.SubElement(shape, "vertices")
    for x, y, z in mesh.vertices:
        ET.SubElement(vertices, "vertex", x=f"{x:.6f}", y=f"{y:.6f}", z=f"{z:.6f}")
    triangles = ET.SubElement(shape, "triangles")
    for a, b, c in mesh.triangles:
        ET.SubElement(triangles, "triangle", v1=str(a), v2=str(b), v3=str(c))


def relationships(targets):
    root = ET.Element("Relationships", xmlns=RELATIONSHIPS)
    for idx, target in enumerate(targets, 1):
        ET.SubElement(root, "Relationship", Target="/"+target, Id=f"rel-{idx}", Type=MODEL_REL)
    return xml(root)


def add_object_settings(config, plate, assemble, mesh, object_id, mesh_id, transform):
    identifier = str(object_id)
    obj = ET.SubElement(config, "object", id=identifier)
    add_metadata(obj, "name", mesh.name)
    add_metadata(obj, "extruder", "1")
    part = ET.SubElement(obj, "part", id=str(mesh_id), subtype="normal_part")
    add_metadata(part, "name", mesh.name)
    add_metadata(part, "matrix", "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1")
    instance = ET.SubElement(plate, "model_instance")
    add_metadata(instance, "object_id", identifier)
    add_metadata(instance, "instance_id", "0")
    add_metadata(instance, "identify_id", identifier)
    ET.SubElement(assemble, "assemble_item", object_id=identifier,
                  instance_id="0", transform=transform, offset="0 0 0")


def write_package(output, meshes, layout, template):
    model = create_model(bool(template))
    if template:
        settings, application, branding = template
        ET.SubElement(model, "metadata", name="Application").text = application
        ET.SubElement(model, "metadata", name="BambuStudio:3mfVersion").text = "1"
        config = ET.Element("config")
        plate = ET.Element("plate")
        add_metadata(plate, "plater_id", "1")
        add_metadata(plate, "locked", "false")
        assemble = ET.Element("assemble")
    resources = ET.SubElement(model, "resources")
    build = ET.SubElement(model, "build", {"p:UUID": str(uuid4())} if template else {})
    content_types = ET.Element("Types", xmlns=CONTENTS)
    ET.SubElement(content_types, "Default", Extension="rels",
                  ContentType="application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(content_types, "Default", Extension="model",
                  ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml")
    part_paths = []
    if template:
        ET.SubElement(content_types, "Default", Extension="config", ContentType="application/octet-stream")
    with ZipFile(output, "x", ZIP_DEFLATED) as archive:
        for idx, (mesh, position) in enumerate(zip(meshes, layout), 1):
            model_id = idx*2 if template else idx
            obj = ET.SubElement(resources, "object", id=str(model_id), type="model", name=mesh.name)
            transform = "1 0 0 0 1 0 0 0 1 " + " ".join(f"{value:.6f}" for value in position)
            item = ET.SubElement(build, "item", objectid=str(model_id), transform=transform)
            if template:
                mesh_id = model_id-1
                part_path = f"3D/Objects/object_{idx}.model"
                part_paths.append(part_path)
                part_model = create_model(True)
                ET.SubElement(part_model, "metadata", name="BambuStudio:3mfVersion").text = "1"
                part_resources = ET.SubElement(part_model, "resources")
                part = ET.SubElement(part_resources, "object",
                                     {"id": str(mesh_id), "type": "model", "p:UUID": str(uuid4())})
                write_mesh(part, mesh)
                ET.SubElement(part_model, "build")
                archive.writestr(part_path, xml(part_model))
                obj.set("p:UUID", str(uuid4()))
                item.set("p:UUID", str(uuid4()))
                components = ET.SubElement(obj, "components")
                ET.SubElement(components, "component",
                              {"p:path": "/"+part_path, "p:UUID": str(uuid4()), "objectid": str(mesh_id)})
                add_object_settings(config, plate, assemble, mesh, model_id, mesh_id, transform)
            else:
                write_mesh(obj, mesh)
        archive.writestr(ROOT_MODEL, xml(model))
        archive.writestr("_rels/.rels", relationships([ROOT_MODEL]))
        archive.writestr("[Content_Types].xml", xml(content_types))
        if template:
            config.extend([plate, assemble])
            archive.writestr("Metadata/project_settings.config", json.dumps(settings, indent=2))
            archive.writestr("Metadata/creality.config", xml(branding))
            archive.writestr("Metadata/model_settings.config", xml(config))
            archive.writestr("3D/_rels/3dmodel.model.rels", relationships(part_paths))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stls", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--bed", required=True, nargs=2, type=float, metavar=("WIDTH", "DEPTH"))
    parser.add_argument("--gap", type=float, default=8.)
    parser.add_argument("--margin", type=float, default=8.)
    parser.add_argument("--creality-template", type=Path)
    parser.add_argument("--disable-support", action="store_true")
    args = parser.parse_args()
    if not all(math.isfinite(x) and x > 0 for x in (*args.bed, args.gap, args.margin)):
        parser.error("Bed dimensions, gap and margin must be finite and positive")
    if args.out.suffix.lower() != ".3mf":
        parser.error("Use a .3mf output path")
    if args.disable_support and not args.creality_template:
        parser.error("A geometry-only 3MF has no support settings")
    try:
        meshes = [read_stl(path) for path in args.stls]
        layout = arrange(meshes, args.bed, args.margin, args.gap)
        template = read_template(args.creality_template, args.bed, meshes, args.disable_support) if args.creality_template else None
        write_package(args.out, meshes, layout, template)
    except (BadZipFile, OSError, ValueError, KeyError, ET.ParseError) as exc:
        parser.error(str(exc))
    print(f"{len(meshes)} placed objects in {args.out}")


if __name__ == "__main__":
    main()
