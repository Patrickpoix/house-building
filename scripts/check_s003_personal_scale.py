"""在重开的当代住宅内复验体重秤四脚和玻璃厚度。"""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_small_daily_fixtures import CONTEMPORARY_SCALE, SCALE, SCALE_FOOT, SCALE_GLASS
from check_s003_counter_stool import room_parts


def main():
    scene = bpy.context.scene
    scale = scene.objects[SCALE]
    if scale.instance_collection.name != CONTEMPORARY_SCALE:
        raise ValueError(f'原秤位未链接 {CONTEMPORARY_SCALE}')

    graph = bpy.context.evaluated_depsgraph_get()
    parts = room_parts(scale, graph)
    tiles = [obj.evaluated_get(graph) for obj in scene.objects if obj.name.startswith('卫浴_砂岩地砖')]
    down = Vector((0, 0, -1))
    feet = []
    for name, geometry, pose in parts:
        if name.startswith(SCALE_FOOT):
            points = [pose @ point for point in geometry[0]]
            center = sum(points, Vector()) / len(points)
            center.z = min(point.z for point in points)
            feet.append(center)
    if len(feet) != 4:
        raise ValueError('体重秤应有四只独立脚垫')

    errors = []
    for foot in feet:
        hits = []
        for tile in tiles:
            inverse = tile.matrix_world.inverted()
            hit, point, _, _ = tile.ray_cast(inverse @ (foot - .003 * down), inverse.to_3x3() @ down,
                                             distance=.006)
            if hit:
                hits.append((tile.matrix_world @ point).z)
        if not hits:
            raise ValueError(f'脚垫中心未踩到地砖 {tuple(foot)}')
        errors.append(abs(foot.z - max(hits)))
    if max(errors) > .00025:
        raise ValueError(f'脚垫未贴地 {errors}')

    (glass, matrix), = ((data, pose) for name, data, pose in parts if name == SCALE_GLASS)
    heights = [(matrix @ point).z for point in glass[0]]
    thickness = max(heights) - min(heights)
    if abs(thickness - .0075) > .0001:
        raise ValueError(f'钢化玻璃厚度 {thickness * 1000:.3f} mm')
    print(f'7.50 mm 钢化玻璃，四脚均落在砖面，最大贴合误差 {max(errors) * 1000:.3f} mm。', flush=True)


if __name__ == '__main__':
    main()
