"""Export an isolated apple in meters. No scene lighting or turntable in the GLB."""

from pathlib import Path
import bpy as b

SURFACES = [
    ("Fuji", "Orchard", 0.33, (1, 1, 1)),
    ("Stem  |  bark", "Bark", 0.56, (1, 1, 1)),
    ("Stem  |  cut", None, 0.62, (0.295, 0.14, 0.037)),
    ("Leaf  |  petiole", None, 0.52, (0.132, 0.092, 0.016)),
    ("Leaf  |  blade", "Blade", 0.5, (1, 1, 1)),
    ("Calyx", None, 0.7, (0.045, 0.018, 0.006)),
]


def export_glb(lite):
    suffix = "-lite" if lite else ""
    b.ops.object.select_all(action="DESELECT")
    for obj in b.context.scene.objects:
        if obj.type == "MESH" and obj.parent:
            obj.select_set(True)
            obj.parent = None
            obj.scale = (0.04,) * 3
    for label, albedo, roughness, tint in SURFACES:
        mat = next(m for m in b.data.materials if m.name.startswith(label))
        tree = mat.node_tree
        tree.nodes.clear()
        create = tree.nodes.new
        link = tree.links.new
        bs = create("ShaderNodeBsdfPrincipled")
        output = create("ShaderNodeOutputMaterial")
        link(bs.outputs[0], output.inputs[0])
        bs.inputs[0].default_value = (*tint, 1)
        bs.inputs["Roughness"].default_value = roughness

        def image(stem, linear=False):
            node = create("ShaderNodeTexImage")
            node.image = b.data.images.load(str(Path(stem + suffix + ".jpg").resolve()))
            if linear:
                node.image.colorspace_settings.name = "Non-Color"
            return node.outputs[0]

        if albedo:
            link(image(albedo), bs.inputs[0])
            normal = create("ShaderNodeNormalMap")
            link(image(albedo + "N", True), normal.inputs["Color"])
            link(normal.outputs[0], bs.inputs["Normal"])
        if label == "Fuji":
            separate = create("ShaderNodeSeparateColor")
            link(image("ORM", True), separate.inputs[0])
            link(separate.outputs[1], bs.inputs["Roughness"])
            link(separate.outputs[2], bs.inputs["Metallic"])
    dest = Path("../models/fuji" + suffix + ".glb").resolve()
    b.ops.export_scene.gltf(
        filepath=str(dest),
        use_selection=True,
        export_format="GLB",
        export_animations=False,
        export_apply=True,
        export_yup=True,
    )
