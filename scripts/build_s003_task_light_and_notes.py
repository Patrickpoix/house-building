"""按视频中的工作灯和桌面方纸补齐两类住宅资产。"""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bathroom_vanity import area_light
from build_s003_bedroom import STAGES
from build_s003_brewing_and_care import countertop_z
from build_s003_cooktop import scene_camera
from build_s003_kitchen_everyday import tube
from build_s003_living import LIBRARY, cylinder, mesh_object, place_new, room_material
import texture_a019_study as pbr


LIGHT, NOTES = 'A275', 'A276'


def task_light():
    aluminum = room_material('层板灯_暖银喷砂铝', (0.38, 0.37, 0.34), 0.40, 0.72)
    opaque = room_material('层板灯_干燥白端盖', (0.71, 0.69, 0.64), 0.49)
    wire = room_material('层板灯_软白电源护线', (0.55, 0.56, 0.52), 0.61)
    diffuser = room_material('层板灯_磨砂暖白扩散罩', (0.90, 0.87, 0.80), 0.44)
    bsdf = diffuser.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.86, 0.63, 1)
    bsdf.inputs['Emission Strength'].default_value = 2.5
    parts = [rounded_box('层板灯_铝挤压承重脊', (0, 0, -0.006), (0.600, 0.024, 0.010), 0.0014, aluminum),
             rounded_box('层板灯_灯带扩散罩', (0, 0, -0.0130), (0.589, 0.018, 0.0052), 0.0024, diffuser)]
    for side in (-1, 1):
        parts.extend((rounded_box('层板灯_嵌合端盖', (side * 0.3025, 0, -0.0087), (0.008, 0.024, 0.0146), 0.0019, opaque),
                      rounded_box('层板灯_层板夹片', (side * 0.235, 0, -0.0030), (0.022, 0.026, 0.006), 0.001, aluminum),
                      cylinder('层板灯_埋头定位螺钉', (side * 0.235, 0.010, -0.0056), 0.0023, 0.0017, aluminum, vertices=32)))
    parts.extend((rounded_box('层板灯_快插接头', (0.283, 0.0143, -0.0068), (0.022, 0.012, 0.0095), 0.0016, opaque),
                  tube('层板灯_朝背板收拢的出线', [(0.284, y, -0.0048 - 0.0023 * ((0.157 - y) / 0.140)**2)
                       for y in np.linspace(0.017, 0.157, 42)], 0.00185, wire, 12)))
    return parts


def memo_pad():
    paper = room_material('便签_浅杏无涂布纸', (0.82, 0.69, 0.37), 0.79)
    spine = room_material('便签_可反复粘贴胶边', (0.70, 0.555, 0.256), 0.65)
    pbr.OUTPUT = LIBRARY / NOTES
    maps = pbr.create_maps('memo-paper', (0.82, 0.69, 0.37), 0.0, 0.79, 0.085, int(NOTES[1:]))
    pbr.connect_maps(paper, maps)
    for image in maps.values():
        image.filepath = str(pbr.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    parts = [rounded_box('便签_贴合叠纸核心', (0, 0, 0.0041), (0.0748, 0.0749, 0.0082), 0.00028, paper),
             rounded_box('便签_可揭胶边背脊', (0, 0.0361, 0.00405), (0.0757, 0.0037, 0.0081), 0.00045, spine)]
    rng = np.random.default_rng(int(NOTES[1:]))
    for height in np.linspace(0.00016, 0.00805, 48):
        x, y = rng.uniform(-0.00019, 0.00019, 2)
        sheet = rounded_box('便签_切边独立纸层', (x, y, height), (0.076 + x / 2, 0.076 + y / 2, 0.00014),
                            0.000062, paper)
        parts.append(sheet)
    # 上层仍沿胶边固定，揭纸角的曲率集中在远离胶边的右下侧。
    coords = np.linspace(-1, 1, 23)
    verts = [(0.038 * u, 0.038 * v, 0.00828 + 0.0062 * max(0, (u - v - 0.60) / 1.40)**2.6)
             for v in coords for u in coords]
    width = len(coords)
    faces = [(row * width + col, row * width + col + 1,
              (row + 1) * width + col + 1, (row + 1) * width + col)
             for row in range(width - 1) for col in range(width - 1)]
    top = mesh_object('便签_单片翘起的顶纸', verts, faces, [paper])
    uv = top.data.uv_layers.new(name='纸纤维方向')
    for loop in top.data.loops:
        x, y, _ = verts[loop.vertex_index]
        uv.data[loop.index].uv = (0.5 + x / 0.076, 0.5 + y / 0.076)
    top.modifiers.new('纸张实际厚度', 'SOLIDIFY').thickness = 0.00010
    return [*parts, top]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'brewing-and-care/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'task-light-and-notes/house.blend')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    shelf = scene.objects['A187']
    plank = next(p for p in shelf.instance_collection.all_objects if p.name.startswith('壁挂层架_实木层板'))
    shelf_bottom = min((shelf.matrix_world @ plank.matrix_world @ Vector(c)).z for c in plank.bound_box)
    mount = (shelf.location.x, shelf.location.y - 0.157, shelf_bottom)
    place_new(LIGHT, task_light(), mount)
    lamp_name = '餐厨_层板灯带工作照明'
    light_loc = (mount[0], mount[1], mount[2] - 0.017)
    area_light(lamp_name, light_loc, (mount[0], mount[1], 0.94), 14.0, 0.584, (1.0, 0.87, 0.71))
    lamp = bpy.data.lights[lamp_name]
    lamp.shape, lamp.size_y = 'RECTANGLE', 0.017
    scene_camera(scene, 'kitchen-shelf-task-light', (8.17, 8.91, 1.415), (9.21, 9.647, 1.61), 33)

    xy = (6.234, 9.719)
    tabletop = countertop_z(scene.objects['A183'], *xy)
    place_new(NOTES, memo_pad(), (*xy, tabletop), 0.13)
    scene_camera(scene, 'dining-window-memo-pad', (6.1, 9.44, 1.12), (*xy, tabletop + 0.006), 72)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
