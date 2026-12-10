"""把已验收的现代独立款装进住宅副本，保留原住宅和各旧款。"""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_s003_bath_mat import MAT, RIBBED_MAT
from build_s003_bathroom_daily import SHELF, SHOWER_TRAY, seat_shampoo
import build_s003_bathroom_mirror as mirror
from build_s003_bathroom_vanity import ASSET as VANITY, CONTEMPORARY as MODERN_VANITY, contemporary_bathroom_lighting
import build_s003_bedroom_linen_set as linen
import build_s003_bedroom_low_nightstand as nightstand
import build_s003_bedroom_upholstered_frame as bed
from build_s003_bedroom_lighting import contemporary_daylight
from build_s003_cooking_station import HOOD, SLIM_HOOD
import build_s003_dining_arc_chair as chairs
import build_s003_dining_linear_pendant as pendant
import build_s003_dining_mineral_table as dining
from build_s003_entry_bench import BENCH, SLIM_BENCH
from build_s003_entry_details import HOOKS, SLIM_HOOKS, contemporary_drop_zone, seat_hanging_objects
import build_s003_linear_reading_lamp as reading
import build_s003_open_living_bookcase as bookcase
import build_s003_quartz_coffee_table as coffee
from build_s003_brewing_and_care import WOVEN_CABLE
from build_s003_grooming_and_ventilation import (
    CLIPPER, COMB, PUMP_BOTTLE, SHAMPOO, SLIM_CLIPPER, WIDE_COMB, position_wide_comb,
)
from build_s003_household_climate import COMPACT_DRYER, DRYER
from build_s003_household_essentials import HANGER, SCULPTED_HANGER
from build_s003_kitchen_wall_cabinet import ASSET as KITCHEN_WALL_CABINET, PROFILE_CABINET
from build_s003_living import LIBRARY
from build_s003_small_daily_fixtures import CONTEMPORARY_SCALE, SCALE
from check_s003_woven_charge_cable import check_room as fit_cable
from refine_living_sofa_upholstery import ASSET as SOFA, MODERN as MODERN_SOFA


def package(asset):
    return LIBRARY / asset / f"{asset}.blend"


def link_at(scene, object_name, asset):
    with bpy.data.libraries.load(str(package(asset)), link=True) as (_, target):
        target.collections = [asset]
    scene.objects[object_name].instance_collection = target.collections[0]


def assemble(scene):
    link_at(scene, SOFA, MODERN_SOFA)
    link_at(scene, DRYER, COMPACT_DRYER)
    link_at(scene, BENCH, SLIM_BENCH)
    link_at(scene, HOOKS, SLIM_HOOKS)
    link_at(scene, HANGER, SCULPTED_HANGER)
    bpy.context.view_layer.update()
    seat_hanging_objects(scene)
    # 弧肩款的弯钩比原件更厚，按实际挂点补偿 0.30 mm。
    scene.objects[HANGER].location.z += .0003
    contemporary_drop_zone(scene)
    coffee.trial(package(coffee.ASSET))
    reading.trial(package(reading.ASSET), False)
    dining.trial(package(dining.ASSET), package(chairs.ASSET), package(pendant.ASSET))
    link_at(scene, HOOD, SLIM_HOOD)
    link_at(scene, KITCHEN_WALL_CABINET, PROFILE_CABINET)
    bed.trial(package(bed.ASSET), package(linen.ASSET), package(nightstand.ASSET))
    fit_cable(package(WOVEN_CABLE))
    link_at(scene, VANITY, MODERN_VANITY)
    link_at(scene, SCALE, CONTEMPORARY_SCALE)
    link_at(scene, MAT, RIBBED_MAT)
    link_at(scene, SHELF, SHOWER_TRAY)
    link_at(scene, SHAMPOO, PUMP_BOTTLE)
    seat_shampoo(scene.objects[SHELF], scene.objects[SHAMPOO])
    mirror.install(scene, package(mirror.ASSET))
    link_at(scene, COMB, WIDE_COMB)
    position_wide_comb(scene)
    link_at(scene, CLIPPER, SLIM_CLIPPER)
    bookcase.trial(package(bookcase.ASSET))
    contemporary_daylight(scene)
    contemporary_bathroom_lighting(scene)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    if output.suffix.lower() != ".blend" or output.name == "house.blend":
        parser.error("请为当代住宅副本指定独立的 BLEND 文件名")
    assemble(bpy.context.scene)
    output.parent.mkdir(parents=True, exist_ok=True)
    for library in bpy.data.libraries:
        library.filepath = bpy.path.relpath(library.filepath)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=True, compress=True)


if __name__ == "__main__":
    main()
