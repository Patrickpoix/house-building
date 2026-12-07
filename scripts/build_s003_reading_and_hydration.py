"""制作可单独使用的矫正眼镜及随身保温水瓶。"""

import argparse
from math import copysign, cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_entry_bench import BENCH, SEAT
from build_s003_home_essentials import top_of
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_kitchen_utensil_rail import collection_space
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts
import texture_a019_study as textures


GLASSES, BOTTLE = 'A264', 'A265'
BOTTLE_BODY = '水瓶_渐收肩保温外胆与连续内胆'
BOTTLE_FOOT = '水瓶_内缩止滑底圈'
BOTTLE_LID = '水瓶_薄裙内腔旋盖'
BOTTLE_HANDLE = '水瓶_双足磨圆提环'
BOTTLE_AXIS = '水瓶_旋盖装配轴心'
BOTTLE_HANDLE_ANGLE = 1.05


def eyeglasses():
    acetate = room_material('眼镜_暖烟褐抛光板材', (0.115, 0.061, 0.036), 0.27)
    temple_tips = room_material('眼镜_内侧柔触脚套', (0.078, 0.043, 0.027), 0.52)
    steel = room_material('眼镜_铰链拉丝钢', (0.47, 0.43, 0.36), 0.33, 0.86)
    lenses = room_material('眼镜_薄型带减反光膜光学树脂', (0.955, 0.979, 0.980), 0.083)
    shader = lenses.node_tree.nodes['Principled BSDF']
    shader.inputs['Transmission Weight'].default_value = 1
    shader.inputs['IOR'].default_value = 1.47
    angles = tuple(tau * i / 96 for i in range(96))

    def frame_section(side, rx, rz, depth):
        points = []
        for a in angles:
            c, s = cos(a), sin(a)
            x = side * 0.0345 + rx * copysign(abs(c) ** 0.80, c)
            z = 0.023 - rz * copysign(abs(s) ** 0.86, s) + side * (x - side * 0.0345) * 0.10
            points.append((x, depth + 0.007 * (x / 0.065) ** 2, z))
        return points

    parts = []
    for side in (-1, 1):
        rim = ((0.0267, 0.0181, -0.0032), (0.0296, 0.0212, -0.0032), (0.0306, 0.0222, -0.0021),
               (0.0307, 0.02225, 0.0003), (0.0301, 0.0217, 0.0024), (0.0288, 0.0203, 0.0030),
               (0.0264, 0.0180, 0.0027), (0.0260, 0.0175, 0.0017), (0.0260, 0.0175, -0.0021))
        lens = ((0.005, 0.0035, -0.0052), (0.015, 0.0100, -0.0045), (0.025, 0.0168, -0.0021),
                (0.02625, 0.0178, -0.0011), (0.02625, 0.0178, 0.0015), (0.023, 0.0155, 0.0011),
                (0.013, 0.0089, -0.00075), (0.004, 0.0029, -0.00145))
        parts.extend((ring_surface('眼镜_带镜片槽的连续框圈', [frame_section(side, *row) for row in rim],
                                   [acetate], closed_rows=True),
                      ring_surface('眼镜_前凸后凹独立镜片', [frame_section(side, *row) for row in lens],
                                   [lenses], caps=(True, True)),
                      rounded_box('眼镜_框角板材铰座', (side * 0.064, 0.0087, 0.0318),
                                  (0.0092, 0.011, 0.0080), 0.0018, acetate),
                      rounded_box('眼镜_内侧鼻托', (side * 0.008, 0.0052, 0.0244),
                                  (0.006, 0.0047, 0.0100), 0.0022, acetate)))
        pivot_x, pivot_y = side * 0.066, 0.014
        parts.extend((cylinder('眼镜_铰座中节', (pivot_x, pivot_y, 0.032), 0.0021, 0.0020, steel, vertices=36),
                      rounded_box('眼镜_沉入框角的固定铰片', (pivot_x, 0.010, 0.032),
                                  (0.0030, 0.007, 0.0040), 0.0008, steel)))
        path = ((0.066, 0.015, 0.032, 0.0032, 0.0035), (0.068, 0.023, 0.033, 0.0031, 0.0034),
                (0.070, 0.040, 0.033, 0.0026, 0.0026), (0.071, 0.064, 0.032, 0.0022, 0.0022),
                (0.072, 0.084, 0.031, 0.0021, 0.0021), (0.0718, 0.097, 0.029, 0.0023, 0.0023),
                (0.071, 0.108, 0.025, 0.0027, 0.0024), (0.0700, 0.120, 0.019, 0.0029, 0.0026),
                (0.0680, 0.132, 0.010, 0.0028, 0.0027), (0.066, 0.140, 0.004, 0.0024, 0.0026),
                (0.0648, 0.142, 0.0031, 0.00145, 0.0018))
        temple = ring_surface('眼镜_弯脚镜腿与软脚套',
                              [[(side * x + rx * cos(a), y, z - rz * sin(a)) for a in angles]
                               for x, y, z, rx, rz in path], [acetate, temple_tips], caps=(True, True))
        for face in temple.data.polygons[6 * len(angles):]:
            face.material_index = 1
        moving = [temple]
        for z in (0.0303, 0.0337):
            moving.append(cylinder('眼镜_活动铰耳', (pivot_x, pivot_y, z), 0.0021, 0.0014,
                                   steel, vertices=36))
        moving.append(cylinder('眼镜_露顶铰链销', (pivot_x, pivot_y, 0.03465), 0.0010, 0.00065,
                               steel, vertices=36))
        hinge = bpy.data.objects.new('眼镜_左腿轴心' if side < 0 else '眼镜_右腿轴心', None)
        bpy.context.scene.collection.objects.link(hinge)
        hinge.location = (pivot_x, pivot_y, 0.032)
        parts.extend((parent_parts(hinge, moving), *moving))
    bridge = [(-0.010, 0.0004, 0.031), (-0.0075, -0.0010, 0.034), (-0.0045, -0.0013, 0.036),
              (0, -0.0015, 0.0367), (0.0045, -0.0013, 0.036), (0.0075, -0.0010, 0.034),
              (0.010, 0.0004, 0.031)]
    parts.append(tube('眼镜_拱形鼻梁连桥', bridge, 0.00225, acetate, 20))
    return parts


def insulated_bottle(folder=None):
    textures.OUTPUT = folder or LIBRARY / BOTTLE
    color = (.53, .47, .355)
    coat = room_material('水瓶_砂岩米粉末涂层', color, .57)
    maps = textures.create_maps('powder-coat', color, 0, .57, .064, 265)
    for image in maps.values():
        image.filepath = str(textures.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
    textures.connect_maps(coat, maps)
    stainless = room_material('水瓶_口沿及内胆不锈钢', (0.54, 0.535, 0.51), 0.27, 0.83)
    cap = room_material('水瓶_浅褐灰注塑盖', (.32, .296, .229), .52)
    gasket = room_material('水瓶_暖石墨缓冲硅胶', (.120, .103, .078), .73)
    profile = ((.025, .003), (.032, .003), (.0340, .0036), (.0350, .0047), (.0357, .0069),
               (.0362, .010), (.03635, .017), (.03622, .075), (.03595, .140), (.03562, .172),
               (.03533, .182), (.0347, .190), (.0334, .197), (.0316, .2025),
               (.0289, .2070), (.0268, .2095),
               (0.0257, 0.212), (0.0257, 0.225), (0.0250, 0.228), (0.0231, 0.228),
               (0.0226, 0.225), (0.0226, 0.212), (0.0255, 0.204), (0.0306, 0.195),
               (0.0322, 0.180), (0.0322, 0.030), (0.031, 0.021), (0.027, 0.017), (0.016, 0.016))
    vessel = lathe(BOTTLE_BODY, coat, profile, .003, .016)
    vessel.data.materials.append(stainless)
    columns = (len(vessel.data.vertices) - 2) // len(profile)
    for face in vessel.data.polygons[17 * columns:]:
        face.material_index = 2
    foot = lathe(BOTTLE_FOOT, gasket,
                 ((.026, .0018), (.0300, .0006), (.0317, 0), (.0335, 0),
                  (.0344, .0007), (.0347, .0020), (.0345, .0046), (.0337, .0050),
                  (.030, .0043)), .0018, .0043)
    neck_thread = [(0.0254 * cos(tau * i / 64), 0.0254 * sin(tau * i / 64),
                    0.214 + 0.0040 * i / 64) for i in range(161)]
    parts = [vessel, foot, tube('水瓶_绕颈的真实旋扣螺纹', neck_thread, 0.0009, stainless, 12)]
    lid_sections = ((.004, .2313), (.0215, .2313), (.0257, .2307), (.02725, .2289),
                    (.02745, .214), (.0278, .2124), (.0284, .2119), (.0301, .2119),
                    (.03125, .2126), (.03165, .2136), (.03175, .217), (.03130, .2295),
                    (.03045, .2340), (.0293, .2361), (.0275, .23725), (.0250, .2379),
                    (.0205, .2382), (.004, .2382))
    angles = tuple(tau * i / 128 for i in range(128))
    rings = [[(r * cos(a), r * sin(a), z) for a in angles] for r, z in lid_sections]
    lid = ring_surface(BOTTLE_LID, rings, [cap], caps=(True, True))
    seal = lathe('水瓶_旋盖下方密封圈', gasket,
                 ((0.019, 0.228), (0.0215, 0.2277), (0.0231, 0.228),
                  (0.0234, 0.232), (0.020, 0.232)), 0.229, 0.2315)
    # 两个宽根沿盖顶出模，扁截面沿提握方向连续，扩大放手指的开口。
    span = Vector((cos(BOTTLE_HANDLE_ANGLE), sin(BOTTLE_HANDLE_ANGLE), 0))
    depth = Vector((-span.y, span.x, 0))
    controls = ((-.021, .2365), (-.0215, .251), (-.0175, .263), (0, .263),
                (.0175, .263), (.0215, .251), (.021, .2365))
    guides = [x * span + Vector((0, 0, z)) for x, z in controls]
    path = interpolate_bezier(*guides[:4], 30)[:-1] + interpolate_bezier(*guides[3:], 30)
    grip_rings = []
    for index, point in enumerate(path):
        tangent = (path[min(index + 1, len(path) - 1)] - path[max(0, index - 1)]).normalized()
        across = depth.cross(tangent).normalized()
        thick = .0031 + .0008 * abs(2 * index / (len(path) - 1) - 1)**4
        grip_rings.append([point + thick * cos(a) * across + .0049 * sin(a) * depth for a in angles[::4]])
    grip = ring_surface(BOTTLE_HANDLE, grip_rings, [cap], caps=(True, True))
    moving = [lid, seal, grip]
    closing = bpy.data.objects.new(BOTTLE_AXIS, None)
    bpy.context.scene.collection.objects.link(closing)
    closing.location.z = 0.217
    parts.extend((parent_parts(closing, moving), *moving))
    return parts


def settle_bottle(bench, bottle):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    seat = bench.instance_collection.objects[SEAT].evaluated_get(depsgraph)
    seat_space = collection_space(bench) @ seat.matrix_world
    bottle_space = collection_space(bottle)
    low = None
    for part in bottle.instance_collection.all_objects:
        if part.type == 'MESH':
            evaluated = part.evaluated_get(depsgraph)
            pose = bottle_space @ evaluated.matrix_world
            point = min((pose @ vertex.co for vertex in evaluated.data.vertices), key=lambda vertex: vertex.z)
            if low is None or point.z < low.z:
                low = point
    if low is None:
        raise ValueError('保温瓶缺少可计算的底部')
    down = Vector((0., 0., -1.))
    inverse = seat_space.inverted()
    found, hit, *_ = seat.ray_cast(inverse @ (low - .012*down), inverse.to_3x3() @ down, distance=.024)
    if not found:
        raise ValueError('保温瓶底部下方未找到凳面')
    world = bottle.matrix_world.copy()
    world.translation.z += (seat_space @ hit).z - low.z
    bottle.matrix_world = world


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'desk-and-tabletop/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'reading-and-hydration/house.blend')
    parser.add_argument('--settle-bottle', action='store_true', help='把已有 A265 对准正式换鞋凳承托面')
    parser.add_argument('--bottle-candidate', type=Path, help='仅生成库外 A265 候选包')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.bottle_candidate:
        folder = args.bottle_candidate.resolve()
        if folder.name != BOTTLE or folder.is_relative_to(LIBRARY):
            parser.error('请指定正式资产库之外的 A265 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        parts = insulated_bottle(folder)
        write_asset_package(own_collection(BOTTLE, parts, Vector((0, 0, 0))), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    bench = scene.objects[BENCH]
    if args.settle_bottle:
        settle_bottle(bench, scene.objects[BOTTLE])
        output.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
        return
    desk = scene.objects['A183']
    desk_z, bench_z = (max(top_of(item, part) for part in item.instance_collection.all_objects
                          if part.type == 'MESH') for item in (desk, bench))
    place_new(GLASSES, eyeglasses(), (5.648, 9.401, desk_z), 0.15)
    scene_camera(scene, 'dining-reading-glasses', (5.65, 9.10, 1.08), (5.66, 9.46, desk_z + 0.022), 64)
    place_new(BOTTLE, insulated_bottle(), (7.325, 2.645, bench_z), 0.24)
    settle_bottle(bench, scene.objects[BOTTLE])
    scene_camera(scene, 'entry-insulated-bottle', (7.94, 2.61, 0.90), (7.325, 2.645, bench_z + 0.12), 50)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == '__main__':
    main()
