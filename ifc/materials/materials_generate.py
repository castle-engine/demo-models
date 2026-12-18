#!/usr/bin/env python3
"""
Generate materials.ifc: a small IFC4 model testing colors, transparency
and textures (IFC "styles"), defined in all the ways that BonsaiBIM and FreeCAD
use. See README.md for the description of each case (A..I).

Uses the IfcOpenShell API (ifcopenshell.api.style, ifcopenshell.api.material),
which is what BonsaiBIM uses underneath, so the styles are defined
exactly like BonsaiBIM defines them.

Requires ifcopenshell ("pip install ifcopenshell").
Afterwards convert to IFC JSON encoding using
https://github.com/michaliskambi/ifcJSON :

  python ifcJSON/file_converters/ifc2json.py -i materials.ifc -o materials.ifcjson

Claude generated, reviewed by Michalis.
"""

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.style
import ifcopenshell.api.type
import ifcopenshell.api.unit

f = ifcopenshell.api.project.create_file(version="IFC4")

project = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="Materials Test")
# metric units, lengths in meters (default of assign_unit would be millimeters)
ifcopenshell.api.unit.assign_unit(f, length={"is_metric": True, "raw": "METERS"})

model_context = ifcopenshell.api.context.add_context(f, context_type="Model")
body_context = ifcopenshell.api.context.add_context(
    f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model_context
)
annotation_context = ifcopenshell.api.context.add_context(
    f, context_type="Model", context_identifier="Annotation", target_view="MODEL_VIEW", parent=model_context
)

site = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSite", name="Site")
building = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuilding", name="Building")
storey = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuildingStorey", name="Storey")
ifcopenshell.api.aggregate.assign_object(f, products=[site], relating_object=project)
ifcopenshell.api.aggregate.assign_object(f, products=[building], relating_object=site)
ifcopenshell.api.aggregate.assign_object(f, products=[storey], relating_object=building)
for spatial_element in (site, building, storey):
    ifcopenshell.api.geometry.edit_object_placement(f, product=spatial_element)

# --- styles -------------------------------------------------------------------


def color(rgb):
    return {"Name": None, "Red": rgb[0], "Green": rgb[1], "Blue": rgb[2]}


def shading_style(name, rgb, transparency=0.0):
    """Simplest style: IfcSurfaceStyleShading. This is what BonsaiBIM writes by default."""
    style = ifcopenshell.api.style.add_style(f, name=name)
    ifcopenshell.api.style.add_surface_style(
        f,
        style=style,
        ifc_class="IfcSurfaceStyleShading",
        attributes={"SurfaceColour": color(rgb), "Transparency": transparency},
    )
    return style


def freecad_style(name, rgb, transparency=0.0):
    """Style like FreeCAD writes: IfcSurfaceStyleRendering with only
    SurfaceColour, Transparency and ReflectanceMethod = FLAT."""
    style = ifcopenshell.api.style.add_style(f, name=name)
    ifcopenshell.api.style.add_surface_style(
        f,
        style=style,
        ifc_class="IfcSurfaceStyleRendering",
        attributes={
            "SurfaceColour": color(rgb),
            "Transparency": transparency,
            "ReflectanceMethod": "FLAT",
        },
    )
    return style


def textured_style(name, rgb, texture_url, transparency=0.0):
    """Style with a texture (IfcSurfaceStyleWithTextures with IfcImageTexture),
    like BonsaiBIM writes it: together with IfcSurfaceStyleRendering
    with ReflectanceMethod = NOTDEFINED. BonsaiBIM uses textures only
    with IfcSurfaceStyleRendering (its UI asks to add the "Render" element first).
    The color is for applications that don't support textures.
    Texture URL is relative to the IFC file."""
    style = ifcopenshell.api.style.add_style(f, name=name)
    ifcopenshell.api.style.add_surface_style(
        f,
        style=style,
        ifc_class="IfcSurfaceStyleRendering",
        attributes={
            "SurfaceColour": color(rgb),
            "DiffuseColour": color(rgb),
            "Transparency": transparency,
            "ReflectanceMethod": "NOTDEFINED",
        },
    )
    textures = ifcopenshell.api.style.add_surface_textures(
        f,
        textures=[
            {
                "RepeatS": True,
                "RepeatT": True,
                "Mode": "DIFFUSE",
                "URLReference": texture_url,
                # IfcTextureCoordinateGenerator with Mode = COORD,
                # which is how BonsaiBIM saves "Generated" texture coordinates.
                "uv_mode": "Generated",
            }
        ],
    )
    ifcopenshell.api.style.add_surface_style(
        f, style=style, ifc_class="IfcSurfaceStyleWithTextures", attributes={"Textures": textures}
    )
    return style


# Red for wood, blue for glass.
WOOD_RGB = (0.8, 0.2, 0.1)
GLASS_RGB = (0.3, 0.5, 0.9)
GLASS_TRANSPARENCY = 0.6

wood_style = shading_style("Wood", WOOD_RGB)
glass_style = shading_style("Glass", GLASS_RGB, GLASS_TRANSPARENCY)
freecad_green_style = freecad_style("FreeCAD Green", (0.2, 0.7, 0.2), 0.3)
textured_wood_style = textured_style("Wood Textured", (0.6, 0.4, 0.2), "../../textures/bois5.png")
textured_transparent_wood_style = textured_style(
    "Wood Textured Transparent", (0.6, 0.4, 0.2), "../../textures/bois5.png", GLASS_TRANSPARENCY
)

# --- materials, with styles assigned like BonsaiBIM does ----------------------


def material(name, category, style):
    m = ifcopenshell.api.material.add_material(f, name=name, category=category)
    # Creates IfcMaterialDefinitionRepresentation -> IfcStyledRepresentation
    # -> IfcStyledItem (without Item) -> style.
    ifcopenshell.api.style.assign_material_style(f, material=m, style=style, context=body_context)
    return m


wood_material = material("Wood", "wood", wood_style)
glass_material = material("Glass", "glass", glass_style)
textured_wood_material = material("Wood Textured", "wood", textured_wood_style)
textured_transparent_wood_material = material("Wood Textured Transparent", "wood", textured_transparent_wood_style)

# --- geometry -----------------------------------------------------------------


def point(coords):
    return f.create_entity("IfcCartesianPoint", Coordinates=[float(c) for c in coords])


def direction(coords):
    return f.create_entity("IfcDirection", DirectionRatios=[float(c) for c in coords])


def box(min_corner, max_corner):
    """Axis-aligned box, as IfcExtrudedAreaSolid with IfcRectangleProfileDef."""
    size = np.array(max_corner, dtype=float) - np.array(min_corner, dtype=float)
    center = (np.array(max_corner, dtype=float) + np.array(min_corner, dtype=float)) / 2
    profile = f.create_entity(
        "IfcRectangleProfileDef", ProfileType="AREA", XDim=float(size[0]), YDim=float(size[1])
    )
    return f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=profile,
        Position=f.create_entity(
            "IfcAxis2Placement3D", Location=point((center[0], center[1], min_corner[2]))
        ),
        ExtrudedDirection=direction((0, 0, 1)),
        Depth=float(size[2]),
    )


def body_representation(items):
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_context,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=items,
    )


def placement_matrix(location):
    matrix = np.eye(4)
    matrix[0:3, 3] = location
    return matrix


def product(ifc_class, name, location, items):
    """Create a product at given location, with body made of given items.
    Returns (product, shape representation)."""
    p = ifcopenshell.api.root.create_entity(f, ifc_class=ifc_class, name=name)
    ifcopenshell.api.spatial.assign_container(f, products=[p], relating_structure=storey)
    ifcopenshell.api.geometry.edit_object_placement(f, product=p, matrix=placement_matrix(location))
    representation = body_representation(items)
    ifcopenshell.api.geometry.assign_representation(f, product=p, representation=representation)
    return p, representation


def label(text, location):
    """Text below a test case. Only Castle Game Engine displays it,
    see ../text_literal/README.md."""
    literal = f.create_entity(
        "IfcTextLiteral",
        Literal=text,
        Placement=f.create_entity(
            "IfcAxis2Placement3D",
            Location=point((0, 0, 0)),
            # text in the XZ plane, facing -Y (towards the default viewpoint)
            Axis=direction((0, -1, 0)),
            RefDirection=direction((1, 0, 0)),
        ),
        Path="RIGHT",
    )
    font = f.create_entity(
        "IfcTextStyleFontModel",
        Name="Label",
        FontFamily=["sans-serif"],
        FontSize=f.create_entity("IfcPositiveLengthMeasure", 0.12),
    )
    text_style = f.create_entity("IfcTextStyle", Name="Label", TextFontStyle=font, ModelOrDraughting=True)
    f.create_entity("IfcStyledItem", Item=literal, Styles=[text_style])

    annotation = ifcopenshell.api.root.create_entity(f, ifc_class="IfcAnnotation", name="Label " + text)
    annotation.ObjectType = "TEXT"
    ifcopenshell.api.spatial.assign_container(f, products=[annotation], relating_structure=storey)
    ifcopenshell.api.geometry.edit_object_placement(f, product=annotation, matrix=placement_matrix(location))
    representation = f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=annotation_context,
        RepresentationIdentifier="Annotation",
        RepresentationType="Annotation2D",
        Items=[literal],
    )
    ifcopenshell.api.geometry.assign_representation(f, product=annotation, representation=representation)


# Test cases, in rows along X, each a 1 x 0.2 x 1 box (standing upright,
# facing -Y).
SPACING = 2.0
ROW_SPACING = 1.8
CASES_IN_ROW = 5
BOX = ((0, 0, 0), (1, 0.2, 1))
case_index = 0


def next_case(text):
    global case_index
    column = case_index % CASES_IN_ROW
    row = case_index // CASES_IN_ROW
    location = (column * SPACING, 0.0, -row * ROW_SPACING)
    label(text, (location[0], -0.01, location[2] - 0.25))
    case_index += 1
    return location


# Light bar behind each row of test cases, visible only through
# the transparent ones. Uses item style.
backdrop_style = shading_style("Backdrop", (0.9, 0.9, 0.9))
for row in range(2):
    z = -row * ROW_SPACING
    p, representation = product(
        "IfcBuildingElementProxy",
        "Backdrop %d" % row,
        (0.0, 0.0, 0.0),
        [box((-0.5, 0.5, z + 0.4), ((CASES_IN_ROW - 1) * SPACING + 1.5, 0.6, z + 0.6))],
    )
    ifcopenshell.api.style.assign_representation_styles(
        f, shape_representation=representation, styles=[backdrop_style]
    )


# A: material style only (BonsaiBIM: material assigned to the element)
p, _ = product("IfcBuildingElementProxy", "A material", next_case("A: material"), [box(*BOX)])
ifcopenshell.api.material.assign_material(f, products=[p], material=wood_material)

# B: item style only (style assigned to the geometry, no material)
p, representation = product("IfcBuildingElementProxy", "B item", next_case("B: item"), [box(*BOX)])
ifcopenshell.api.style.assign_representation_styles(
    f, shape_representation=representation, styles=[glass_style]
)

# C: both; item style takes precedence (that's what BonsaiBIM does)
p, representation = product(
    "IfcBuildingElementProxy", "C item over material", next_case("C: item > material"), [box(*BOX)]
)
ifcopenshell.api.material.assign_material(f, products=[p], material=wood_material)
ifcopenshell.api.style.assign_representation_styles(
    f, shape_representation=representation, styles=[glass_style]
)

# D: material assigned to the element type, not to the element
element_type = ifcopenshell.api.root.create_entity(
    f, ifc_class="IfcBuildingElementProxyType", name="Wooden Type"
)
ifcopenshell.api.material.assign_material(f, products=[element_type], material=wood_material)
p, _ = product("IfcBuildingElementProxy", "D type material", next_case("D: type material"), [box(*BOX)])
ifcopenshell.api.type.assign_type(f, related_objects=[p], relating_type=element_type, should_map_representations=False)

# E: material layer set (like BonsaiBIM walls and slabs), first layer glass
layer_set = ifcopenshell.api.material.add_material_set(f, name="Glass and Wood", set_type="IfcMaterialLayerSet")
layer = ifcopenshell.api.material.add_layer(f, layer_set=layer_set, material=glass_material)
layer.LayerThickness = 0.1
layer = ifcopenshell.api.material.add_layer(f, layer_set=layer_set, material=wood_material)
layer.LayerThickness = 0.1
p, _ = product("IfcBuildingElementProxy", "E layer set", next_case("E: layer set"), [box(*BOX)])
ifcopenshell.api.material.assign_material(f, products=[p], type="IfcMaterialLayerSet", material=layer_set)

# F: style as FreeCAD writes (IfcSurfaceStyleRendering, FLAT)
p, representation = product("IfcBuildingElementProxy", "F FreeCAD", next_case("F: FreeCAD style"), [box(*BOX)])
ifcopenshell.api.style.assign_representation_styles(
    f, shape_representation=representation, styles=[freecad_green_style]
)

# G: texture
p, _ = product("IfcBuildingElementProxy", "G texture", next_case("G: texture"), [box(*BOX)])
ifcopenshell.api.material.assign_material(f, products=[p], material=textured_wood_material)

# H: texture and transparency
p, _ = product(
    "IfcBuildingElementProxy", "H texture transparent", next_case("H: texture + transp."), [box(*BOX)]
)
ifcopenshell.api.material.assign_material(f, products=[p], material=textured_transparent_wood_material)

# I: window: frame (wood) and glass in one IfcWindow,
# styled per item (frame pieces wood, glass pane glass),
# with a material constituent set like BonsaiBIM windows.
frame = 0.1
items_frame = [
    box((0, 0, 0), (1, 0.2, frame)),  # bottom
    box((0, 0, 1 - frame), (1, 0.2, 1)),  # top
    box((0, 0, frame), (frame, 0.2, 1 - frame)),  # left
    box((1 - frame, 0, frame), (1, 0.2, 1 - frame)),  # right
]
item_glass = box((frame, 0.09, frame), (1 - frame, 0.11, 1 - frame))
p, representation = product("IfcWindow", "I window", next_case("I: window"), items_frame + [item_glass])
p.OverallWidth = 1.0
p.OverallHeight = 1.0
constituent_set = ifcopenshell.api.material.add_material_set(
    f, name="Window", set_type="IfcMaterialConstituentSet"
)
ifcopenshell.api.material.add_constituent(f, constituent_set=constituent_set, material=wood_material).Name = "Framing"
ifcopenshell.api.material.add_constituent(f, constituent_set=constituent_set, material=glass_material).Name = "Glazing"
ifcopenshell.api.material.assign_material(f, products=[p], material=constituent_set)
for item in items_frame:
    ifcopenshell.api.style.assign_item_style(f, item=item, style=wood_style)
ifcopenshell.api.style.assign_item_style(f, item=item_glass, style=glass_style)

f.write("materials.ifc")
print("Written materials.ifc")
