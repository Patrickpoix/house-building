"""米制亚麻棉平织和二上二下斜纹的可复用 PBR。"""

from functools import partial
from math import pi

import numpy as np

from build_s003_living import room_material
from texture_a019_study import RESOLUTION, save_image


YARN_PITCH, THREADS = .00070, 48
TILE = YARN_PITCH * THREADS


def plain_weave_materials(output, asset, label, colorways, *, twill=False, map_label="亚麻棉"):
    pack = partial(save_image, output=output, pack=True)

    coordinate = np.arange(RESOLUTION, dtype=np.float32) * THREADS / RESOLUTION
    yarn = np.floor(coordinate + .5).astype(np.int32)
    across = (coordinate - yarn) / .493
    # 两向纱线每隔一个交点换层，圆截面和遮蔽都来自同一个平织表面。
    crest = np.sqrt(np.maximum(0, 1 - across**2))
    if twill:
        # 浮纱跨两个交点，每排错一根形成连续斜纹。
        warp_float = np.clip(1.415 * np.cos((pi / 2) * (coordinate[:, None] - yarn[None, :] - .5)), -1, 1)
        weft_float = np.clip(1.415 * np.cos((pi / 2) * (yarn[:, None] - coordinate[None, :] - .5)), -1, 1)
    else:
        parity = 1 - 2 * (yarn % 2)
        curve = np.cos(pi * coordinate)
        warp_float = parity[None, :] * curve[:, None]
        weft_float = parity[:, None] * curve[None, :]
    warp = crest[None, :] * (.000104 + .000044 * warp_float)
    weft = crest[:, None] * (.000104 - .000044 * weft_float)
    height = np.maximum(warp, weft).astype(np.float32)
    brightness = .63 + .38 * np.clip(height / .000148, 0, 1)
    step = 2 * TILE / RESOLUTION
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / step
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / step
    normal = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    maps = {
        "Roughness": pack(f"{asset}_{map_label}_Roughness", .77 + .10 * (1 - brightness), True),
        "Normal": pack(f"{asset}_{map_label}_Normal", .5 + .5 * normal, True),
    }
    result = []
    for name, warp_color, weft_color in colorways:
        mat = room_material(f"{label}_{name}", warp_color, .77)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        shader.inputs["Sheen Weight"].default_value = .16
        shader.inputs["Specular IOR Level"].default_value = .28
        dye = np.where((warp > weft)[:, :, None], np.asarray(warp_color, dtype=np.float32),
                       np.asarray(weft_color, dtype=np.float32))
        color = pack(f"{asset}_{name}_BaseColor", brightness[:, :, None] * dye, False)
        for socket, image in {"Base Color": color, **maps}.items():
            node = nodes.new("ShaderNodeTexImage")
            node.image = image
            value = node.outputs["Color"]
            if socket == "Normal":
                bump = nodes.new("ShaderNodeNormalMap")
                bump.inputs["Strength"].default_value = .72
                links.new(value, bump.inputs["Color"])
                value = bump.outputs["Normal"]
            links.new(value, shader.inputs[socket])
        result.append(mat)
    return result
