"""制作日常焖炖、食品袋封口及窗边办公首款。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_a103_bowl_study import ceramic_vessel
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_home_essentials import top_of
from build_s003_kitchen_props import rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, write_asset_package
from build_s003_reusable_openings import parent_parts
import texture_a019_study as textures


BRAISER, BAG_CLIP, LAPTOP = 'A250', 'A251', 'A252'
BRAISER_BODY = '炖锅_圆肩铸铁锅身'
BRAISER_LID = '炖锅_独立低弧锅盖'
BRAISER_KNOB = '炖锅_短柄暖银盖钮'
BRAISER_BASE = '炖锅_平磨导热底'
BRAISER_LIFT = '炖锅_揭盖控制'
BRAISER_SEAT_RADIUS = 0.116
BRAISER_FOOT_RADIUS = 0.094
EAR_CENTER = 0.126


def braiser_ears(enamel):
    # 外缘向握持端收窄，内孔向两侧张开，给隔热手套留出抓握宽度。
    section = ((.035, .049, .071), (.037, .051, .073), (.037, .051, .076),
               (.035, .049, .079), (.031, .044, .0805), (.024, .036, .0805),
               (.021, .032, .079), (.020, .030, .077), (.020, .030, .0735),
               (.022, .032, .0715), (.026, .037, .070), (.033, .046, .070))
    ears = []
    angles = [tau * i / 96 for i in range(96)]
    for side in (-1, 1):
        rings = []
        for radius, span, z in section:
            ring = []
            for angle in angles:
                radial = cos(angle)
                across = span * sin(angle) * (1 - .23 * radial)
                reach = EAR_CENTER + radius * radial - .015 * sin(angle)**2
                ring.append((side * reach, across, z - .0035 * radial))
            rings.append(ring if side > 0 else list(reversed(ring)))
        ears.append(ring_surface('炖锅_宽弧握耳', rings, [enamel], closed_rows=True))
    return ears


def cast_ears(pot, enamel):
    # 耳根在锅壁厚度内截断，合成连续铸件，锅内仍保留完整搪瓷表面。
    bpy.context.view_layer.objects.active = pot
    smoothing = pot.modifiers[0]
    smoothing.levels = 1
    bpy.ops.object.modifier_apply(modifier=smoothing.name)
    bpy.ops.mesh.primitive_cylinder_add(vertices=192, radius=.116, depth=.034, location=(0, 0, .075))
    core = bpy.context.object
    core.data.materials.append(enamel)
    for ear in braiser_ears(enamel):
        bpy.context.view_layer.objects.active = ear
        rounded = ear.modifiers.new('握耳圆滑过渡', 'SUBSURF')
        rounded.levels = 2
        bpy.ops.object.modifier_apply(modifier=rounded.name)
        inner = ear.modifiers.new('耳根止于锅壁', 'BOOLEAN')
        inner.operation, inner.object = 'DIFFERENCE', core
        bpy.ops.object.modifier_apply(modifier=inner.name)
        bpy.context.view_layer.objects.active = pot
        joint = pot.modifiers.new('同体铸造成形', 'BOOLEAN')
        joint.operation, joint.object = 'UNION', ear
        bpy.ops.object.modifier_apply(modifier=joint.name)
        bpy.data.objects.remove(ear, do_unlink=True)
    bpy.data.objects.remove(core, do_unlink=True)
    for face in pot.data.polygons:
        face.use_smooth = True
    fillet = pot.modifiers.new('铸耳根部圆角', 'BEVEL')
    fillet.width, fillet.segments = .0012, 3
    fillet.angle_limit = .40


def braiser(folder=None):
    textures.OUTPUT = folder or LIBRARY / BRAISER
    green = (.155, .200, .154)
    enamel = room_material('炖锅_灰苔绿玻璃质搪瓷', green, .28)
    maps = textures.create_maps('moss-enamel', green, 0, .28, .012, int(BRAISER[1:]))
    textures.connect_maps(enamel, maps)
    for image in maps.values():
        image.filepath = str(textures.OUTPUT / 'textures' / bpy.path.basename(image.filepath))
        image.pack()
        image.filepath = f'//textures/{bpy.path.basename(image.filepath)}'
    shader = enamel.node_tree.nodes.get('Principled BSDF')
    shader.inputs['IOR'].default_value = 1.50
    shader.inputs['Coat Weight'].default_value = .14
    shader.inputs['Coat Roughness'].default_value = .23
    dark = room_material('炖锅_石墨哑釉内壁', (.035, .038, .034), .47)
    iron = room_material('炖锅_深灰平磨铸铁', (.046, .046, .041), .55, .32)
    steel = room_material('炖锅_缎面暖银不锈钢', (.48, .42, .34), .35, .93)

    outside = ((.072, .0054), (.092, .0054), (.096, .0058), (.100, .0074),
               (.105, .0114), (.110, .0178), (.114, .027), (.117, .038),
               (.119, .050), (.120, .063), (.120, .077), (.120, .084),
               (.1198, .0865), (.119, .088), (.1182, .088), (.1146, .088))
    inside = ((.1138, .088), (.1132, .0872), (.1129, .085), (.1129, .079),
              (.1135, .064), (.1123, .050), (.1095, .036), (.1057, .026),
              (.1004, .019), (.0945, .015), (.086, .013), (.073, .0126), (.051, .0126))
    pot = ceramic_vessel(enamel, dark, (*outside, *inside), name=BRAISER_BODY,
                         underside_z=.0054, inner_floor_z=.0126, foot_height=0,
                         planar_inner_row=len(outside) + 9, uv_size=(.25, .24), uv_repeats=3,
                         round_section=True)
    sides = (len(pot.data.vertices) - 2) // (len(outside) + len(inside))
    for face in pot.data.polygons[(len(outside) + 1) * sides:]:
        face.material_index = 1
    cast_ears(pot, enamel)

    # 内扣负责定位，平边在锅口上承托。低盖从外沿缓升至短柄钮座。
    lid_section = ((.018, .096), (.050, .095), (.081, .092), (.099, .0885),
                   (.108, .0855), (.110, .0848), (.111, .0848), (.112, .0853),
                   (.112, .0873), (.1127, .08822), (.114, .08822), (.1184, .08822),
                   (.1194, .08822), (.1204, .0887), (.1210, .0897), (.1210, .0907),
                   (.1205, .0917), (.1195, .0925), (.117, .0932), (.113, .094),
                   (.106, .096), (.093, .0987), (.075, .1013), (.054, .1033),
                   (.033, .1043), (.018, .1046), (.009, .1046))
    lid = ceramic_vessel(enamel, dark, lid_section, name=BRAISER_LID, underside_z=.096,
                         inner_floor_z=.1046, foot_height=0, planar_inner_row=15,
                         uv_size=(.25, .24), uv_repeats=3, round_section=True)
    knob_section = ((.009, .1043), (.011, .1043), (.0116, .1052), (.0116, .109),
                    (.0127, .111), (.0153, .1126), (.0188, .114), (.022, .1162),
                    (.0234, .1186), (.0237, .1214), (.0228, .1234), (.0204, .1247),
                    (.0175, .1249), (.008, .1249))
    knob = ceramic_vessel(steel, steel, knob_section, name=BRAISER_KNOB, underside_z=.1043,
                          inner_floor_z=.1249, foot_height=0, planar_inner_row=10,
                          uv_size=(.05, .06), uv_repeats=1, round_section=True)
    lift = bpy.data.objects.new(BRAISER_LIFT, None)
    bpy.context.scene.collection.objects.link(lift)
    lift.location.z = .088
    base = cylinder(BRAISER_BASE, (0, 0, .0029), BRAISER_FOOT_RADIUS, .0058, iron, vertices=128)
    return [pot, base, parent_parts(lift, [lid, knob]), lid, knob]


def bag_clip():
    body = room_material('封口夹_麦黄聚丙烯', (0.49, 0.326, 0.121), 0.48)
    grip = room_material('封口夹_同色包胶按片', (0.37, 0.237, 0.086), 0.64)
    pin = room_material('封口夹_不锈钢活动销', (0.40, 0.431, 0.390), 0.37, 0.84)
    parts = [rounded_box('封口夹_带扣边下壳', (0, 0, 0.0034), (0.118, 0.023, 0.0068), 0.0026, body),
             rounded_box('封口夹_独立上压片', (0.001, 0, 0.0116), (0.113, 0.020, 0.007), 0.0030, body),
             rounded_box('封口夹_上片防滑拇指舌', (0.052, 0, 0.0147), (0.028, 0.025, 0.0045), 0.0020, grip),
             rounded_box('封口夹_卡扣凸点', (0.055, 0, 0.0070), (0.007, 0.011, 0.0055), 0.0019, body),
             rod('封口夹_直通横销', (-0.054, -0.0124, 0.0075), (-0.054, 0.0124, 0.0075), 0.00225, pin)]
    for y in (-0.0062, 0.0062):
        parts.append(rounded_box('封口夹_压紧袋口的长筋', (0.004, y, 0.0073),
                                 (0.087, 0.0022, 0.0032), 0.0010, body))
    for y in (-0.008, 0, 0.008):
        parts.append(rod('封口夹_交错塑料铰节', (-0.054, y - 0.0035, 0.0075),
                         (-0.054, y + 0.0035, 0.0075), 0.0038, body))
    return parts


def laptop():
    alloy = room_material('笔记本电脑_暖灰阳极氧化合金', (0.315, 0.330, 0.300), 0.41, 0.58)
    bezel = room_material('笔记本电脑_黑色显示内框', (0.025, 0.032, 0.027), 0.47)
    panel = room_material('笔记本电脑_关机防眩面板', (0.024, 0.033, 0.033), 0.23, 0.15)
    key = room_material('笔记本电脑_细砂键帽', (0.047, 0.059, 0.052), 0.69)
    ink = room_material('笔记本电脑_暖白键帽字符', (0.65, 0.685, 0.61), 0.59)
    pad = room_material('笔记本电脑_触控板磨砂玻璃', (0.26, 0.28, 0.248), 0.48)
    rubber = room_material('笔记本电脑_底部止滑', (0.039, 0.047, 0.042), 0.75)
    lower = rounded_box('笔记本电脑_下盖与削边机身', (0, 0, 0.0082), (0.315, 0.217, 0.013), 0.0056, alloy)
    parts = [lower, rounded_box('笔记本电脑_沉入式键盘架', (0, 0.024, 0.01465),
                                (0.287, 0.134, 0.0011), 0.00053, bezel),
             rounded_box('笔记本电脑_独立触控板', (0, -0.065, 0.01475),
                         (0.119, 0.061, 0.0013), 0.00062, pad),
             rod('笔记本电脑_屏轴外露的中部护套', (-0.112, 0.097, 0.0225),
                 (0.112, 0.097, 0.0225), 0.0042, bezel)]
    for x in (-0.120, 0.120):
        parts.append(rounded_box('笔记本电脑_固定在下壳的转轴座', (x, 0.097, 0.017),
                                 (0.023, 0.013, 0.014), 0.0048, alloy))
    for x in (-0.121, 0.121):
        for y in (-0.083, 0.078):
            parts.append(cylinder('笔记本电脑_四点接地静音脚', (x, y, 0.0010), 0.0095, 0.002, rubber, vertices=48))
    for y in (-0.016, 0.006):
        cutter = rounded_box('接口切体', (-0.1575, y, 0.0088), (0.013, 0.0107, 0.0042), 0.0016, bezel)
        bpy.context.view_layer.objects.active = lower
        bore = lower.modifiers.new('接口贯通至内侧', 'BOOLEAN')
        bore.operation, bore.object = 'DIFFERENCE', cutter
        bpy.ops.object.modifier_apply(modifier=bore.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        parts.append(rounded_box('笔记本电脑_接口内独立胶舌', (-0.154, y, 0.0088),
                                 (0.007, 0.0064, 0.0011), 0.0004, key))
    rows = ('1234567890-=', 'QWERTYUIOP[]', "ASDFGHJKL;'", 'ZXCVBNM,./')
    for row, labels in enumerate(rows):
        y = 0.067 - 0.019 * row
        for i, label in enumerate(labels):
            x = -0.116 + 0.019 * i + row * 0.0029
            parts.extend((rounded_box('笔记本电脑_独立键帽', (x, y, 0.0164),
                                      (0.0165, 0.0168, 0.0031), 0.00145, key),
                          print_mark('笔记本电脑_键帽丝印', label, (x, y + 0.002, 0.01798), 0.0045, ink)))
        parts.append(rounded_box('笔记本电脑_右侧长功能键', (0.124, y, 0.0164),
                                 (0.028, 0.0168, 0.0031), 0.00145, key))
        parts.append(rounded_box('笔记本电脑_左缘功能键', (-0.135, y, 0.0164),
                                 (0.014, 0.0168, 0.0031), 0.00145, key))
    for index in range(12):
        parts.append(rounded_box('笔记本电脑_顶排快捷键', ((index - 5.5) * 0.021, 0.085, 0.0158),
                                 (0.016, 0.010, 0.0026), 0.0011, key))
    for x, width in ((-0.103, 0.064), (0, 0.130), (0.104, 0.067)):
        parts.append(rounded_box('笔记本电脑_底排按键', (x, -0.013, 0.0164),
                                 (width, 0.017, 0.0031), 0.00145, key))
    axis = bpy.data.objects.new('笔记本电脑_独立屏幕开合轴', None)
    bpy.context.scene.collection.objects.link(axis)
    axis.location = (0, 0.097, 0.0225)
    axis.rotation_euler.x = -pi / 10
    panel_parts = (
        rounded_box('笔记本电脑_屏后合金薄壳', (0, 0.0034, 0.102), (0.315, 0.0086, 0.202), 0.004, alloy),
        rounded_box('笔记本电脑_暗色窄边框', (0, -0.0007, 0.102), (0.305, 0.0036, 0.193), 0.0017, bezel),
        rounded_box('笔记本电脑_有厚度的液晶盖板', (0, -0.0025, 0.101), (0.294, 0.0014, 0.181), 0.00065, panel),
        rod('笔记本电脑_摄像舱防尘镜片', (0, -0.0021, 0.197), (0, -0.0030, 0.197), 0.0020, panel),
    )
    bpy.context.view_layer.update()
    for piece in panel_parts:
        local = piece.matrix_world.copy()
        piece.parent = axis
        piece.matrix_basis = local
    return [*parts, axis, *panel_parts]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'small-daily-fixtures/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'pantry-and-window-desk/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--braiser-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.braiser_candidate:
        directory = args.braiser_candidate.resolve()
        if directory.name != BRAISER or directory.is_relative_to(LIBRARY):
            parser.error(f'请在正式资产库之外指定 {BRAISER} 输出目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(BRAISER, braiser(directory), (0, 0, 0)), directory)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    worktop, desk = (scene.objects[name] for name in ('A186', 'A183'))
    worktop_z, desk_z = (max(top_of(obj, part) for part in obj.instance_collection.all_objects if part.type == 'MESH')
                         for obj in (worktop, desk))
    positions = (
        (BRAISER, braiser, (7.393, 9.426, worktop_z), 0.03,
         'kitchen-enamel-braiser', (7.13, 8.94, 1.38), (7.39, 9.42, 1.00), 50),
        (BAG_CLIP, bag_clip, (8.88, 9.221, worktop_z), -0.18,
         'kitchen-food-bag-clip', (8.70, 8.89, 1.16), (8.88, 9.22, 0.95), 76),
        (LAPTOP, laptop, (5.916, 9.552, desk_z), -0.03,
         'dining-window-laptop', (5.69, 8.88, 1.40), (5.92, 9.57, 1.01), 44),
    )
    for asset, build, center, rotation, camera, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, camera, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
