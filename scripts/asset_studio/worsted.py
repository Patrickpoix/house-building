"""Repeatable broken twill: two yarn systems sharing a height field. Metric UV units."""
from math import pi
import numpy as np

import bpy
from texture_a019_study import RESOLUTION, save_image

THREADS, PITCH = 128, .00105
TILE = THREADS * PITCH


def plain(name, color, roughness, sheen=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    inputs = mat.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value = (*color, 1)
    inputs["Roughness"].default_value = roughness
    inputs["Sheen Weight"].default_value = sheen
    inputs["Metallic"].default_value = 0
    return mat


def herringbone(destination):
    # Reverse each 16 ends, breaking by two picks at each pointed return.
    position = np.arange(RESOLUTION, dtype=np.float32) * (THREADS / RESOLUTION)
    strand = np.floor(position + .5).astype(np.int32)
    offset = position - strand
    crest = np.sqrt(np.maximum(0, 1 - (offset / .516)**2)).astype(np.float32)
    phase = np.where((strand//16) % 2, 1-strand, strand) % 4
    warp_lift = np.clip(1.35*np.cos((position[:, None]-phase[None, :]-.5)*pi/2), -1, 1)
    weft_lift = np.clip(1.35*np.cos((strand[:, None]-phase[None, :]-.5)*pi/2), -1, 1)
    # Oscillations run *along* yarn; two directions of ply keep oblique light legible.
    a = 2*pi*(2*offset[None, :] - .75*position[:, None])
    b = 2*pi*(2*offset[:, None] + .75*position[None, :])
    warp = crest[None, :]*(.000143 + .000050*warp_lift + .000009*np.sin(a))
    weft = crest[:, None]*(.000143 - .000050*weft_lift + .000009*np.sin(b))
    height = np.maximum(warp, weft).astype(np.float32)
    visible = warp > weft
    del warp, weft, warp_lift, weft_lift
    step = 2*TILE/RESOLUTION
    slopes = [(np.roll(height, 1, axis=k)-np.roll(height, -1, axis=k))/step for k in (1, 0)]
    normal = np.stack((*slopes, np.ones_like(height)), -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    rng = np.random.default_rng(91)
    dye = rng.normal(1, .049, (2, THREADS)).astype(np.float32)
    yarn = np.where(visible, dye[0, strand % THREADS][None, :], dye[1, strand % THREADS][:, None])
    color = np.where(visible[..., None], np.array([.787, .718, .604], np.float32),
                     np.array([.585, .512, .420], np.float32))
    luminance = .78 + .22*height/.000202 + .023*np.where(visible, np.sin(a), np.sin(b))
    color *= (yarn*luminance)[..., None]
    roughness = np.clip(.94 - .17*height/.000202 + np.where(visible, .018, -.018), .69, .96)
    mat = plain("01 / Barley - merino broken twill", (.39, .316, .215), .82, .215)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    for row, (socket, data) in enumerate((("Base Color", color), ("Roughness", roughness),
                                           ("Normal", normal*.5+.5))):
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-825, 460-345*row)
        tex.image = save_image("Barley_"+socket.replace(" ", ""), data,
                               socket != "Base Color", output=destination, pack=True)
        result = tex.outputs["Color"]
        if socket == "Normal":
            bump = nodes.new("ShaderNodeNormalMap")
            bump.location = (-430, -245)
            bump.inputs["Strength"].default_value = .74
            links.new(result, bump.inputs["Color"])
            result = bump.outputs["Normal"]
        links.new(result, shader.inputs[socket])
    return mat
