"""制作日常焖炖、食品袋封口及窗边办公首款。"""

import argparse
from math import pi
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_a103_bowl_study import material as enamel_material
from build_s003_bedroom import STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_home_essentials import top_of
from build_s003_kitchen_props import lathe, rod
from build_s003_kitchen_storage import print_mark
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, place_new, room_material
from build_s003_reusable_openings import parent_parts
import texture_a019_study as textures


BRAISER, BAG_CLIP, LAPTOP = 'A250', 'A251', 'A252'


def braiser():
    textures.OUTPUT = LIBRARY / BRAISER
    enamel = enamel_material('red-ochre-enamel', (0.33, 0.104, 0.058), 0.30, 250)
    for node in enamel.node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            node.image.filepath = str(textures.OUTPUT / 'textures' / bpy.path.basename(node.image.filepath))
            node.image.pack()
    dark = room_material('炖锅_石墨色搪瓷内层', (0.067, 0.057, 0.050), 0.55)
    iron = room_material('炖锅_露胎铸铁与接触底', (0.053, 0.049, 0.044), 0.61, 0.22)
    steel = room_material('炖锅_隔热旋钮拉丝钢', (0.45, 0.43, 0.38), 0.35, 0.83)
    outside = ((0.087, 0.005), (0.096, 0.005), (0.102, 0.009), (0.106, 0.017),
               (0.110, 0.033), (0.116, 0.059), (0.119, 0.084), (0.119, 0.091),
               (0.118, 0.094), (0.114, 0.094), (0.113, 0.091), (0.113, 0.084))
    inside = ((0.109, 0.059), (0.104, 0.032), (0.099, 0.023), (0.090, 0.018), (0.073, 0.018))
    profile = (*outside, *inside)
    pot = lathe('炖锅_连续厚壁铸铁锅身', enamel, profile, 0.005, 0.018)
    pot.data.materials.append(dark)
    ring_size = (len(pot.data.vertices) - 2) // len(profile)
    first_inside_face = len(outside) * ring_size
    for face in pot.data.polygons[first_inside_face:]:
        face.material_index = 2
    lid = ((0.015, 0.106), (0.044, 0.105), (0.077, 0.101), (0.106, 0.093),
           (0.109, 0.089), (0.112, 0.088), (0.114, 0.091), (0.119, 0.094),
           (0.120, 0.096), (0.118, 0.098), (0.112, 0.100), (0.081, 0.109),
           (0.048, 0.113), (0.019, 0.114))
    lid_parts = [lathe('炖锅_独立压合穹盖', enamel, lid, 0.106, 0.114),
                 cylinder('炖锅_铸钢盖钮隔热座', (0, 0, 0.119), 0.012, 0.011, iron, vertices=64),
                 lathe('炖锅_独立旋钮', steel,
                       ((0.014, 0.123), (0.016, 0.124), (0.019, 0.129),
                        (0.021, 0.137), (0.021, 0.140), (0.018, 0.142)), 0.123, 0.142)]
    handle = bpy.data.objects.new('炖锅_揭盖控制', None)
    bpy.context.scene.collection.objects.link(handle)
    handle.location.z = 0.095
    parts = [pot, cylinder('炖锅_平磨导热锅底', (0, 0, 0.003), 0.094, 0.006, iron, vertices=128),
             parent_parts(handle, lid_parts), *lid_parts]
    for side in (-1, 1):
        # 内外轮廓沿用同一截面拓扑，握孔贯通，耳柄两端嵌入锅壁。
        contour = ((0.051, 0.069, 0.079, 0.013), (0.052, 0.070, 0.083, 0.014),
                   (0.049, 0.067, 0.089, 0.013), (0.025, 0.043, 0.089, 0.008),
                   (0.024, 0.041, 0.085, 0.007), (0.026, 0.044, 0.079, 0.008))
        rows = [[(side * 0.130 + x, y, z) for x, y, z in rounded_rectangle(*row, 15)] for row in contour]
        parts.append(ring_surface('炖锅_带贯通握孔的铸耳', rows, [enamel], closed_rows=True))
    return parts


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
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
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
