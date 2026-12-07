"""制作住宅常用温控、热水及落地照明资产。"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_a019_study import rounded_box
from build_s001_whitebox import WALLS
from build_s003_bedroom import OPEN_AREA_FLOOR, STAGES
from build_s003_cooktop import scene_camera
from build_s003_dining import rounded_rectangle
from build_s003_kitchen_everyday import tube
from build_s003_kitchen_props import lathe, rod
from build_s003_kitchen_storage import print_mark
from build_s003_laundry_and_desk import bore
from build_s003_lived_in import ring_surface
from build_s003_living import LIBRARY, RENDERS, cylinder, own_collection, place_new, room_material, textile, write_asset_package
from build_s003_utility import FLOOR_TOP


SPLIT, HEATER, LAMP, DRYER = ('A243', 'A244', 'A245', 'A246')
COMPACT_DRYER = 'A298'
DRYER_TANK_AXIS = '除湿机_水箱抽拉轴'
DRYER_WHEEL = '除湿机_短轴万向轮胎'
DRYER_TANK = '除湿机_独立注塑水箱'


def split_unit():
    shell = room_material('空调内机_石灰白细砂壳', (0.71, 0.713, 0.657), 0.46)
    end = room_material('空调内机_淡暖灰侧壳', (0.61, 0.633, 0.568), 0.43)
    vent = room_material('空调内机_低反射导风件', (0.077, 0.098, 0.087), 0.68)
    metal = room_material('空调内机_镀锌墙板', (0.41, 0.45, 0.43), 0.49, 0.69)
    display = room_material('空调内机_冰绿状态显示', (0.31, 0.48, 0.38), 0.40)
    outline = ((-0.208, -0.049), (-0.219, -0.033), (-0.228, 0.026), (-0.220, 0.076),
               (-0.201, 0.104), (-0.178, 0.116), (-0.126, 0.127), (-0.065, 0.129),
               (-0.041, 0.119), (-0.035, 0.106), (-0.070, 0.103), (-0.125, 0.104),
               (-0.174, 0.095), (-0.192, 0.083), (-0.202, 0.054), (-0.207, 0.017),
               (-0.203, -0.020), (-0.191, -0.042))
    sections = ((-0.388, 0.89), (-0.384, 0.96), (-0.375, 0.995),
                (-0.345, 1.0), (0.345, 1.0), (0.375, 0.995), (0.384, 0.96), (0.388, 0.89))
    canopy = ring_surface('空调内机_连续弧面前壳',
                         [[(x, -0.082 + (y + 0.082) * shrink, z * shrink) for y, z in reversed(outline)]
                          for x, shrink in sections], [shell], caps=(True, True))
    parts = [canopy, rounded_box('空调内机_后壳与隔墙板', (0, -0.049, -0.011), (0.759, 0.086, 0.255), 0.031, end),
             rounded_box('空调内机_挂墙卡扣板', (0, -0.004, 0.006), (0.662, 0.008, 0.207), 0.0035, metal),
             rounded_box('空调内机_贯通导风槽内衬', (0, -0.124, -0.067), (0.696, 0.069, 0.061), 0.012, vent),
             rounded_box('空调内机_底唇与集水槽外壳', (0, -0.137, -0.121), (0.746, 0.130, 0.032), 0.014, end),
             rounded_box('空调内机_机顶回气片框', (0, -0.048, 0.115), (0.704, 0.073, 0.009), 0.004, vent)]
    for x in (-0.366, 0.366):
        parts.append(rounded_box('空调内机_独立支轴侧盖', (x, -0.128, -0.070), (0.034, 0.185, 0.125), 0.015, end))
    louver = rounded_box('空调内机_打开角度的横向导风叶', (0, -0.194, -0.105), (0.687, 0.067, 0.0065), 0.0027, shell)
    louver.rotation_euler.x = -0.47
    parts.append(louver)
    for x in (-0.322, -0.262, -0.202, -0.142, -0.082, -0.022, 0.038, 0.098, 0.158, 0.218, 0.278, 0.322):
        guide = rounded_box('空调内机_出风槽分向叶', (x, -0.171, -0.077), (0.0031, 0.041, 0.037), 0.0013, vent)
        guide.rotation_euler.z = 0.16
        parts.append(guide)
    for y in (-0.075, -0.066, -0.057, -0.048, -0.039, -0.030, -0.021):
        parts.append(rounded_box('空调内机_顶面回气条', (0, y, 0.121), (0.682, 0.0045, 0.0044), 0.0017, shell))
    readout = print_mark('空调内机_状态显示字符', '23°', (0.256, -0.227, 0.037), 0.025, display)
    readout.rotation_euler.x = pi / 2
    parts.append(readout)
    return parts


def water_heater():
    body = room_material('热水器_象牙色搪瓷外壳', (0.67, 0.689, 0.638), 0.31)
    end = room_material('热水器_暖灰防溅端罩', (0.47, 0.50, 0.448), 0.50)
    dark = room_material('热水器_温控窗暗边', (0.052, 0.070, 0.063), 0.40)
    chrome = room_material('热水器_拉丝不锈接管', (0.48, 0.490, 0.46), 0.36, 0.84)
    cold = room_material('热水器_进水青色标识', (0.08, 0.22, 0.33), 0.45)
    hot = room_material('热水器_出水赭红标识', (0.35, 0.079, 0.066), 0.46)
    contour = ((0.160, 0.004), (0.188, 0.008), (0.208, 0.021), (0.220, 0.041),
               (0.225, 0.068), (0.225, 0.449), (0.223, 0.477), (0.215, 0.505),
               (0.185, 0.524), (0.141, 0.530), (0.082, 0.531))
    tank = lathe('热水器_竖式加厚圆腹箱体', body, contour, 0.004, 0.531)
    tank.location.y = -0.252
    parts = [tank, cylinder('热水器_底端独立保温保护罩', (0, -0.252, 0.020), 0.196, 0.039, end, vertices=96),
             rounded_box('热水器_面板衬框', (0, -0.458, 0.097), (0.121, 0.026, 0.072), 0.013, end),
             rounded_box('热水器_独立温控深窗', (0, -0.474, 0.102), (0.091, 0.012, 0.041), 0.009, dark),
             rounded_box('热水器_高位挂墙镀锌背架', (0, -0.016, 0.378), (0.270, 0.032, 0.084), 0.006, chrome),
             rounded_box('热水器_低位抗摇定位臂', (0, -0.016, 0.147), (0.218, 0.031, 0.068), 0.007, chrome)]
    for x, material in ((-0.080, hot), (0.080, cold)):
        parts.append(cylinder('热水器_冷热水管色标防扭圈', (x, -0.289, 0.002), 0.017, 0.015, material, vertices=56))
        parts.append(cylinder('热水器_六角活接', (x, -0.289, -0.016), 0.014, 0.022, chrome, vertices=6))
        path = [(x, -0.289, -0.025), (x, -0.289, -0.067), (x, -0.276, -0.087),
                (x, -0.251, -0.096), (x, -0.015, -0.096)]
        parts.extend((tube('热水器_向墙内收拢的连接管', path, 0.008, chrome, 20),
                      rod('热水器_穿墙圆法兰', (x, -0.016, -0.096), (x, 0, -0.096), 0.023, end)))
    digits = print_mark('热水器_温控显示字形', '52°', (0, -0.481, 0.109), 0.020, body)
    digits.rotation_euler.x = pi / 2
    parts.append(digits)
    return parts


def floor_lamp():
    bronze = room_material('落地灯_拉丝暗黄铜', (0.28, 0.18, 0.088), 0.34, 0.74)
    stone = room_material('落地灯_浅烧釉石质底座', (0.45, 0.39, 0.283), 0.48)
    fabric = textile('落地灯_燕麦色亚麻罩布', (0.66, 0.536, 0.366))
    pad = room_material('落地灯_炭灰毡垫与编织线', (0.049, 0.062, 0.050), 0.76)
    diffuser = room_material('落地灯_毛白光源扩散罩', (0.87, 0.75, 0.61), 0.38)
    nickel = room_material('落地灯_插头镀镍触片', (0.46, 0.47, 0.42), 0.38, 0.86)
    center = -0.247
    base = ((0.090, 0.003), (0.138, 0.003), (0.153, 0.008), (0.159, 0.018),
            (0.156, 0.032), (0.148, 0.048), (0.133, 0.060), (0.096, 0.065), (0.061, 0.067), (0.027, 0.069))
    shade = ((0.171, 1.257), (0.172, 1.259), (0.090, 1.505), (0.088, 1.508),
             (0.085, 1.507), (0.088, 1.503), (0.169, 1.260), (0.168, 1.257))
    parts = [lathe('落地灯_重心压低的釉石底座', stone, base, 0.003, 0.069),
             cylinder('落地灯_防滑毡底', (0, 0, 0.0015), 0.106, 0.003, pad, vertices=96),
             tube('落地灯_立管和弯颈', [(0, 0, 0.061), (0, 0, 1.386), (-0.013, 0, 1.445),
                                        (-0.039, 0, 1.483), (-0.086, 0, 1.515), (-0.150, 0, 1.528),
                                        (center, 0, 1.528), (center, 0, 1.397)], 0.0101, bronze, 24),
             ring_surface('落地灯_薄壁锥形亚麻罩',
                          [[(center + r * cos(tau * i / 112), r * sin(tau * i / 112), z)
                            for i in range(112)] for r, z in shade], [fabric], closed_rows=True),
             cylinder('落地灯_灯泡陶瓷接口座', (center, 0, 1.397), 0.018, 0.032, bronze, vertices=50),
             cylinder('落地灯_独立透光圆罩', (center, 0, 1.318), 0.038, 0.119, diffuser, narrow=0.026, vertices=72)]
    for index in range(3):
        a = tau * index / 3
        parts.append(rod('落地灯_三根灯罩辐条', (center, 0, 1.483),
                         (center + 0.086 * cos(a), 0.086 * sin(a), 1.502), 0.0012, bronze))
    cord = [(0, 0.143, 0.012), (0, 0.164, 0.003), (0.027, 0.198, 0.0022)]
    for i in range(113):
        t = i / 112
        a = pi / 2 + 2.9 * tau * t
        r = 0.053 - 0.020 * t
        cord.append((0.061 + r * cos(a), 0.154 + r * sin(a), 0.0022))
    cord.append((0.062, 0.160, 0.005))
    parts.extend((tube('落地灯_落地的编织电源线', cord, 0.0022, pad, 12),
                  rounded_box('落地灯_插头外壳', (0.062, 0.160, 0.006), (0.030, 0.020, 0.012), 0.004, pad)))
    for x in (-0.006, 0.006):
        parts.append(rounded_box('落地灯_露出的插头镀镍片', (0.062 + x, 0.160, 0.017), (0.0015, 0.0057, 0.011), 0.0005, nickel))
    return parts


def dehumidifier():
    shell = room_material('除湿机_暖白再生ABS', (0.61, 0.632, 0.579), 0.49)
    dark = room_material('除湿机_灰绿进排风内壳', (0.069, 0.109, 0.093), 0.64)
    tank = room_material('除湿机_烟灰半透水箱', (0.140, 0.247, 0.221), 0.37)
    tank.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.28
    rubber = room_material('除湿机_黑胶脚轮', (0.042, 0.06, 0.051), 0.71)
    housing = rounded_box('除湿机_主机圆角双壳', (0, 0, 0.302), (0.332, 0.205, 0.381), 0.028, shell)
    vents = (((0, 0.028, 0.492), (0.269, 0.109, 0.053), 0.010),
             ((0, 0.102, 0.321), (0.273, 0.060, 0.234), 0.012))
    for center, size, radius in vents:
        opening = rounded_box('风道切体', center, size, radius, shell)
        bpy.context.view_layer.objects.active = housing
        bore = housing.modifiers.new('风道内凹开口', 'BOOLEAN')
        bore.operation, bore.object = 'DIFFERENCE', opening
        bpy.ops.object.modifier_apply(modifier=bore.name)
        bpy.data.objects.remove(opening, do_unlink=True)
    parts = [housing,
             rounded_box('除湿机_底托', (0, 0, 0.039), (0.315, 0.195, 0.054), 0.012, dark),
             rounded_box('除湿机_分体抽拉桶外壳', (0, -0.009, 0.097), (0.313, 0.201, 0.116), 0.018, tank),
             rounded_box('除湿机_抽拉桶内凹手扣', (0, -0.111, 0.133), (0.102, 0.010, 0.020), 0.0045, dark),
             rounded_box('除湿机_水位观察窗', (0.092, -0.111, 0.094), (0.012, 0.004, 0.046), 0.002, dark),
             rounded_box('除湿机_顶部送气腔内壁', (0, 0.028, 0.468), (0.259, 0.100, 0.008), 0.004, dark),
             rounded_box('除湿机_顶部控制板', (0, -0.063, 0.490), (0.215, 0.047, 0.0098), 0.0045, dark),
             rounded_box('除湿机_内退的可洗滤网', (0, 0.083, 0.321), (0.267, 0.018, 0.225), 0.008, dark)]
    for side in (-1, 1):
        parts.extend((rounded_box('除湿机_送气叶片纵向支座', (0, 0.028 + side * 0.048, 0.488),
                                  (0.265, 0.009, 0.011), 0.003, dark),
                      rounded_box('除湿机_后格栅固定边', (side * 0.132, 0.102, 0.321),
                                  (0.011, 0.022, 0.225), 0.004, dark)))
    for i in range(17):
        louver = rounded_box('除湿机_顶部开放风道叶片', (0.0145 * (i - 8), 0.028, 0.493), (0.005, 0.097, 0.009), 0.0024, shell)
        louver.rotation_euler.y = 0.34
        parts.append(louver)
    for i in range(14):
        parts.append(rounded_box('除湿机_后滤网平行肋', (0, 0.108, 0.224 + 0.0146 * i), (0.258, 0.009, 0.0041), 0.0018, shell))
    for i in range(4):
        parts.append(rounded_box('除湿机_顶控防水按键', (-0.057 + 0.038 * i, -0.061, 0.495), (0.017, 0.014, 0.004), 0.0018, shell))
    for x in (-0.117, 0.117):
        for y in (-0.064, 0.064):
            parts.append(rod('除湿机_短轴万向轮胎', (x - 0.009, y, 0.017), (x + 0.009, y, 0.017), 0.017, rubber))
    return parts


def dryer_loft(name, profile, material, *, y=0):
    rings = [[(x, depth + y, z) for x, depth, z in rounded_rectangle(width, length, height, radius, 18)]
             for height, width, length, radius in profile]
    return ring_surface(name, rings, [material], caps=(True, True))


def cut_dryer_loft(part, cutters):
    # 在原有截面上插值外壳法线，保留新切出的孔壁自身法线。
    mesh = part.data
    mesh.calc_loop_triangles()
    coords = [vertex.co.copy() for vertex in mesh.vertices]
    triangles = [tuple(tri.vertices) for tri in mesh.loop_triangles]
    sampled = [tuple(mesh.corner_normals[i].vector.copy() for i in tri.loops) for tri in mesh.loop_triangles]
    surface = BVHTree.FromPolygons(coords, triangles, all_triangles=True)
    for cutter in cutters:
        bore(part, cutter)
    mesh = part.data
    normals = [(0, 0, 0)] * len(mesh.loops)
    for face in mesh.polygons:
        if not face.use_smooth:
            continue
        for index in face.loop_indices:
            vertex = mesh.vertices[mesh.loops[index].vertex_index]
            point, triangle_normal, triangle, _ = surface.find_nearest(vertex.co, .00001)
            if point is not None and triangle_normal.dot(face.normal) > .985:
                corners = [coords[i] for i in triangles[triangle]]
                normals[index] = barycentric_transform(point, *corners, *sampled[triangle]).normalized()
    mesh.normals_split_custom_set(normals)


def dryer_reservoir(fascia, smoke):
    # 上口与内壁沿同一截面收分，抽出后可见完整容器。
    tank = dryer_loft(DRYER_TANK, (
        (.061, .291, .137, .027), (.063, .306, .148, .032), (.070, .318, .158, .036),
        (.087, .324, .161, .037), (.173, .324, .161, .037), (.176, .321, .158, .037),
        (.181, .317, .154, .036), (.181, .310, .147, .033), (.178, .309, .146, .032),
        (.074, .302, .143, .030), (.066, .285, .129, .025),
    ), fascia, y=-.0285)
    window_xyz = (.097, -.109, .114)
    cut_dryer_loft(tank, (
        rounded_box('水位窗通口切体', window_xyz, (.015, .026, .048), .0065, fascia),
        rounded_box('抽箱握槽切体', (0, -.111, .163), (.104, .035, .021), .010, fascia),
    ))
    window = rounded_box('除湿机_内嵌烟灰水位窗', (.097, -.107, .114), (.0147, .005, .0477), .0063, smoke)
    pocket = rounded_box('除湿机_封闭握槽背杯', (0, -.091, .164), (.110, .010, .028), .004, fascia)
    pivot = bpy.data.objects.new(DRYER_TANK_AXIS, None)
    bpy.context.scene.collection.objects.link(pivot)
    for part in (tank, window, pocket):
        part.parent = pivot
    return [pivot, tank, window, pocket]


def compact_dehumidifier():
    shell = room_material('除湿机_暖石白缎面注塑', (.70, .680, .616), .35)
    fascia = room_material('除湿机_同色水箱壳', (.650, .628, .561), .39)
    graphite = room_material('除湿机_暖石墨色风道', (.102, .097, .081), .42)
    dark = room_material('除湿机_内退风腔', (.032, .033, .029), .67)
    smoke = room_material('除湿机_中性烟灰水位窗', (.101, .101, .100), .23)
    smoke.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .38
    rubber = room_material('除湿机_轮面软胶', (.040, .039, .033), .67)
    ink = room_material('除湿机_灰白面板印刷', (.69, .70, .63), .38)

    # 肩线逐段收窄。外圈翻入顶盖承口，让低位顶盖与主壳共用柔和的剪影。
    housing = dryer_loft('除湿机_连续收肩主壳', (
        (.185, .319, .204, .039), (.188, .324, .210, .041), (.204, .330, .214, .045),
        (.278, .332, .216, .047), (.400, .328, .212, .048), (.444, .320, .202, .047),
        (.467, .312, .189, .044), (.481, .303, .180, .041), (.490, .296, .172, .039),
        (.494, .289, .165, .036), (.494, .279, .155, .032), (.491, .274, .150, .031),
        (.475, .270, .146, .029),
    ), shell)
    cut_dryer_loft(housing, (
        rounded_box('背面进气腔切体', (0, .104, .320), (.245, .052, .177), .019, shell),
        rounded_box('顶提握深槽切体', (-.067, -.043, .483), (.094, .029, .032), .011, graphite),
        rounded_box('出风支腔切体', (0, .029, .478), (.216, .066, .033), .012, graphite),
    ))

    # 用与主壳承口一致的平面圆角，使顶盖在横截面上保持均匀缝隙。
    deck = dryer_loft('除湿机_内沉窄边顶盖', (
        (.476, .267, .143, .029), (.480, .269, .145, .030), (.490, .272, .148, .031),
        (.492, .270, .146, .030),
    ), graphite)
    bore(deck, rounded_box('出风长口切体', (0, .029, .489), (.216, .066, .030), .012, graphite))
    bore(deck, rounded_box('顶盖手指窝切体', (-.067, -.043, .493), (.093, .028, .036), .012, graphite))
    grip = rounded_box('除湿机_封闭提握内杯', (-.067, -.043, .471), (.095, .031, .007), .003, dark)

    parts = [housing, deck, grip,
             rounded_box('除湿机_后壳下段承座', (0, .0765, .119), (.307, .047, .153), .020, shell),
             rounded_box('除湿机_内缩暖灰底座', (0, 0, .042), (.302, .186, .024), .010, fascia),
             rounded_box('除湿机_后滤芯暗衬', (0, .080, .320), (.239, .006, .170), .003, dark)]
    parts.extend(dryer_reservoir(fascia, smoke))
    for x in (-.104, .104):
        parts.append(rounded_box('除湿机_抽箱滑托', (x, -.020, .056), (.020, .146, .010), .003, dark))
    for index, width in enumerate((.197, .207, .211, .207, .197)):
        blade = rounded_box('除湿机_后掠送风薄叶', (0, .007 + .011 * index, .485),
                            (width, .0053, .009), .002, graphite)
        blade.rotation_euler.x = -.27
        parts.append(blade)
    for x in (-.086, .086):
        parts.append(rounded_box('除湿机_风叶内侧托片', (x, .029, .476), (.008, .059, .012), .002, dark))
    for index in range(15):
        z = .245 + .0107 * index
        parts.append(rounded_box('除湿机_后滤盖细肋', (0, .096, z), (.233, .021, .0038), .0017, graphite))
    for x in (-.114, .114):
        parts.append(rounded_box('除湿机_后滤盖端框', (x, .091, .320), (.014, .021, .169), .005, graphite))
    parts.extend((
        rounded_box('除湿机_齐平烟灰读数窗', (.027, -.043, .4915), (.047, .023, .0016), .0007, dark),
        print_mark('除湿机_湿度读数印记', '55%', (.027, -.043, .4924), .011, ink),
        print_mark('除湿机_模式印记', 'MODE', (.093, -.043, .4922), .0077, ink),
        cylinder('除湿机_齐平开关键', (.065, -.043, .4922), .006, .0013, fascia, vertices=48),
    ))
    for x in (-0.117, 0.117):
        for y in (-0.064, 0.064):
            parts.append(rod(DRYER_WHEEL, (x - .009, y, .017), (x + .009, y, .017), .017, rubber))
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=STAGES / 'grooming-and-ventilation/house.blend')
    parser.add_argument('--output', type=Path, default=STAGES / 'household-climate/house.blend')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--compact-dryer-candidate', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if args.compact_dryer_candidate:
        folder = args.compact_dryer_candidate.resolve()
        if folder.name != COMPACT_DRYER or folder.is_relative_to(LIBRARY):
            parser.error(f'请指定正式库外的 {COMPACT_DRYER} 候选目录')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        write_asset_package(own_collection(COMPACT_DRYER, compact_dehumidifier(), (0, 0, 0)), folder)
        return
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error('输出工程需与输入工程分开')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    east = next(row for row in WALLS if row[0] == 'bedroom_east')
    bath = next(row for row in WALLS if row[0] == 'bath_east')
    wall, bath_wall = east[2] - east[5] / 2, bath[2] - bath[5] / 2
    floor = scene.objects[OPEN_AREA_FLOOR]
    floor_top = max((floor.matrix_world @ Vector(corner)).z for corner in floor.bound_box)
    positions = (
        (SPLIT, split_unit, (wall, 2.80, 2.50), -pi / 2,
         'bedroom-wall-ac', (2.35, 2.46, 1.66), (3.80, 2.8, 2.49), 49),
        (HEATER, water_heater, (bath_wall, 2.008, 1.91), -pi / 2,
         'bathroom-water-heater', (5.63, 1.51, 1.77), (6.68, 2.008, 2.12), 40),
        (LAMP, floor_lamp, (2.59, 9.45, floor_top), -0.35,
         'living-floor-lamp', (3.0, 7.72, 1.13), (2.52, 9.47, 0.79), 29),
        (DRYER, dehumidifier, (6.10, 3.786, FLOOR_TOP), 0,
         'utility-dehumidifier', (5.31, 3.44, 0.86), (6.10, 3.78, 0.255), 38),
    )
    for asset, build, center, rotation, name, eye, aim, lens in positions:
        place_new(asset, build(), center, rotation)
        scene_camera(scene, name, eye, aim, lens)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)
    if not args.build_only:
        for _, _, _, _, name, _, _, _ in positions:
            scene.camera = scene.objects[name]
            scene.render.filepath = str(RENDERS / f'{name}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
