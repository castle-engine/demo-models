# Materials in IFC: colors, transparency, textures

Test of IFC *styles*, which is how IFC defines how things look. `materials.ifc` / `materials.ifcjson` contains 9 test cases, A..I, each a 1 x 0.2 x 1 m box in front of a light bar (the bar is visible only through transparent cases).

`materials.x3dv` is only a wrapper around the IFC model, to add a good `Viewpoint` for the screenshot:

![materials screenshot](materials.x3dv_screenshot.png)

This was initially researched by Claude, but then reviewed, expanded and corrected by Michalis (after interactive testing in BonsaiBIM and FreeCAD, see screenshots below).

Naming notes: IFC names use _"colour"_, while CGE (and most other 3D standards) use _"color"_ in our API and docs. Below, we stick to _"color"_, except when explicitly referring to IFC attributes.

## Confirmation by code

- The claims about IfcOpenShell were checked by running `ifcopenshell.geom` on `materials.ifc`.
- The claims about BonsaiBIM and FreeCAD were checked by reading their source code (linked below).

## Interactive view and editing in BonsaiBIM

Running Blender (BonsaiBIM), it indeed displays the materials as defined in the IFC file, with some caveats:

- _F (FreeCAD style)_ does not have proper green color (in "Material Preview" or "Rendered"; it happens to be OK in Blender "Solid" mode). That's the IFC FLAT behavior: Bonsai's unlit shader takes its color only from IFC `DiffuseColour`, which FreeCAD doesn't write.

- _H (texture + transparency)_ looks opaque in Bonsai, while it is partially transparent in CGE. When a style has Transparency, Bonsai takes alpha only from the texture, and `bois5.png` has no alpha channel. A texture with alpha would make H see-through in Bonsai.

  This is inherently different from CGE (and X3D and glTF). CGE multiplies transparency by the texture's alpha.

  Also, in Blender, this transparency makes rendering of H show artifacts. It seems that's because of blending -- triangles are not sorted within the object. Turning on "Backface Culling" in the Blender material settings hides them. Note that CGE rendering would also have similar issues, we sort objects but not triangles within (see https://castle-engine.io/blending ), and using backface culling ("solid" in X3D) mitigates them (on convex shapes).

![Blender (BonsaiBIM) screenshot](blender_bonsaibim.png)

Editing styles (like colors, textures) in BonsaiBIM is possible. Remember to _not_ use the Blender's UI for materials, edits there are not written to IFC. You have to use BonsaiBIM's style editor (the "Styles" panel): select a style, then edit its elements under "Surface Style Element" ("Shade", "Render", "Texture"...).

![Blender (BonsaiBIM) edit screenshot](blender_bonsaibim_edit.png)

## Interactive view and editing in FreeCAD

Running FreeCAD, it displays the colors as defined in the IFC file, with some caveats:

- No textures: _G_ and _H_ show only their fallback (brown) color.
- No transparency: the light bar is not visible through _B_, _C_, _F_ and the glass of _I_.
- _E (layer set)_ has no color (light gray). This matches IfcOpenShell (which FreeCAD uses to read IFC): by default, it doesn't use the styles of material layer sets.

![FreeCAD screenshot](freecad.png)

## How IFC defines it

The look is an [IfcSurfaceStyle](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcSurfaceStyle.htm). Its `Styles` contain:

- `IfcSurfaceStyleShading`: `SurfaceColour` (`IfcColourRgb`) and `Transparency` (0 = opaque, 1 = invisible). This is the default class of a new style in BonsaiBIM 0.9.0, and BonsaiBIM 0.8.0 wrote only this in `../open-source-for-architects/model.ifc`.
- `IfcSurfaceStyleRendering` (a descendant of the shading style): adds `DiffuseColour`, `SpecularColour`, `SpecularHighlight` and `ReflectanceMethod`. FreeCAD writes this, with only `SurfaceColour`, `Transparency` and `ReflectanceMethod = FLAT`.
- `IfcSurfaceStyleWithTextures`: a list of `IfcImageTexture` (`URLReference`, `Mode` like `DIFFUSE`, `RepeatS`, `RepeatT`). Texture coordinates come from `IfcTextureCoordinateGenerator` or from `IfcIndexedTriangleTextureMap` (for tessellated geometry).

The style is connected to the geometry in one of 2 ways:

1. **Item style**: `IfcStyledItem` with `Item` = the geometry (`IfcRepresentationItem`), `Styles` = the surface style. From the geometry this is the inverse attribute `StyledByItem`.

2. **Material style**: the product is associated with a material (`IfcRelAssociatesMaterial`, on the product or on its type, `IfcRelDefinesByType`), and the material has a style: `IfcMaterial.HasRepresentation` → `IfcMaterialDefinitionRepresentation` → `IfcStyledRepresentation` → `IfcStyledItem` (with *no* `Item`) → the surface style. The material may also be a set: a layer set (walls and slabs in BonsaiBIM), a profile set (beams, columns) or a constituent set (windows and doors), or their *usages*.

The item style takes precedence over the material style (case C). IfcOpenShell does this, and BonsaiBIM imports geometry through IfcOpenShell.

BonsaiBIM writes **both** when you assign a material with a style: the material style, and the same style as item style on the geometry. See `../open-source-for-architects/model.ifc` (made in Bonsai 0.8.0): 4 materials with `IfcSurfaceStyleShading`, 9 `IfcStyledItem`.

## What FreeCAD and BonsaiBIM do

**FreeCAD** (export: `createIfcSurfaceStyleRendering` in [exportIFCHelper.py](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/BIM/importers/exportIFCHelper.py), and [exportIFC.py](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/BIM/importers/exportIFC.py)):

- Always `IfcSurfaceStyleRendering(SurfaceColour, Transparency, $, $, $, $, $, $, .FLAT.)` in an `IfcSurfaceStyle` with `Side = BOTH`. For IFC2X3, wrapped in `IfcPresentationStyleAssignment`.
- The color of an object becomes an item style (`IfcStyledItem` on the geometry). The color of a material becomes a material style (`IfcMaterialDefinitionRepresentation`).
- `Transparency` is the FreeCAD tr.pngansparency / 100. Quirk: a fully transparent object (1.0) is written as opaque (0.0).

**BonsaiBIM** (import: `switch_shading` in [bonsai/tool/style.py](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/tool/style.py), which calls `create_surface_style_shading`, `create_surface_style_rendering`, `create_surface_style_with_textures` in [bonsai/tool/loader.py](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/tool/loader.py), version 0.9.0):

- `IfcSurfaceStyleShading` sets the color of the Blender material in the viewport (`SurfaceColour`, alpha = 1 - `Transparency`), and a minimal Principled BSDF with the same Base Color and Alpha.
- `IfcSurfaceStyleRendering` with `ReflectanceMethod` `PHYSICAL` or `NOTDEFINED` is a PBR material (Principled BSDF):
    - Base Color = `DiffuseColour` (a color, or a factor multiplying `SurfaceColour`). Without `DiffuseColour`, Base Color remains the Blender default (light gray), and `SurfaceColour` is only the viewport color.
    - Metallic = `SpecularColour`, only when it is a factor (`IfcNormalisedRatioMeasure`),
    - Roughness = `SpecularHighlight`, only when it is `IfcSpecularRoughness`,
    - Alpha = 1 - `Transparency`.

    BonsaiBIM also writes PBR materials this way, with `ReflectanceMethod = NOTDEFINED` (`PHYSICAL` in IFC4X3); see `get_surface_rendering_attributes` in [bonsai/tool/style.py](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/tool/style.py).
- `FLAT` is unlit (shader nodes: Light Path mixing Transparent and an RGB color): the color comes only from `DiffuseColour`. FreeCAD doesn't write `DiffuseColour`, so for FreeCAD files the shader nodes don't get the FreeCAD color; only the viewport color of the material does (from `SurfaceColour`).
- Textures are used only when the style has `IfcSurfaceStyleRendering`. A style with only `IfcSurfaceStyleShading` and `IfcSurfaceStyleWithTextures` shows no texture, and the BonsaiBIM UI doesn't allow to add a texture ("Texture" element) before the "Render" element.
- A `DIFFUSE` texture is connected to Base Color: it *replaces* the color, it is not multiplied by it. When the style has `Transparency`, the alpha comes from the texture alpha channel instead, `Transparency` only enables blending. So a texture without an alpha channel makes it opaque. With `FLAT`, only `EMISSIVE` textures are supported.
- A relative `URLReference` is resolved relative to the IFC file. `IfcTextureCoordinateGenerator` with `Mode = COORD` becomes Blender "Generated" texture coordinates.
- Textures (and the shader nodes in general) are visible in the *Material Preview* and *Rendered* viewport shading modes. The default *Solid* mode shows only the viewport color (`SurfaceColour`).

## Test cases

- A: material style only, the material is assigned to the element.
- B: item style only, no material.
- C: both; the item style (blue glass) wins over the material style (red wood).
- D: material assigned to the element type, not to the element.
- E: material layer set (glass, then wood), the body is not split into layers.
- F: style like FreeCAD writes (`IfcSurfaceStyleRendering`, `FLAT`, transparency 0.3).
- G: texture (`IfcSurfaceStyleWithTextures`, mode `DIFFUSE`, coordinates by `IfcTextureCoordinateGenerator` `COORD`, which is how BonsaiBIM saves "Generated" coordinates), with `IfcSurfaceStyleRendering` (`NOTDEFINED`), like BonsaiBIM writes textured styles. The style also has a color, for applications without textures. The texture is `../../textures/bois5.png` (see `demo-models/textures/AUTHORS.txt`).
- H: texture and transparency 0.6 (see the BonsaiBIM notes above).
- I: a window (`IfcWindow`): 4 frame pieces with item style wood, a glass pane with item style glass, and a material constituent set (Framing = wood, Glazing = glass), like BonsaiBIM windows.

The colors are red for wood, blue for glass.

## ifcJSON converter

[Our fork of the ifcJSON scripts](https://github.com/michaliskambi/ifcJSON) handles this. `ifc2json` writes `StyledByItem` (of any `IfcRepresentationItem`) and `HasRepresentation` (of `IfcMaterial`), nested. `json2ifc` recreates them. See `NESTED_INVERSES` in `file_converters/ifcjson/common.py`.

## Regenerating

```
python3 materials_generate.py
python3 ifcJSON/file_converters/ifc2json.py -i materials.ifc -o materials.ifcjson
```

`materials_generate.py` uses the [IfcOpenShell](https://ifcopenshell.org/) API (`ifcopenshell.api.style`, `ifcopenshell.api.material`), which is what BonsaiBIM uses underneath, so the styles are written like BonsaiBIM writes them.

Note: The generator makes new GUIDs on every run, so the resulting IFC files will differ even if nothing meaningful has changed.
