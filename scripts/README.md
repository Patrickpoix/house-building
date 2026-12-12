# 阶段脚本

A355 用 `build_s003_household_essentials.py -- --sponge-candidate <库外 A355 目录>` 生成。从 house-modern.blend 运行 `check_s003_sponge.py -- --trial assets/A355/A355.blend --render <库外目录>` 核对原位接触与前后实图。

A354 用 `build_s003_kitchen_modules.py -- --floating-shelf-candidate <库外 A354 目录>` 生成。用 `check_s003_floating_shelf.py -- --glb assets/A354/A354.glb` 验芯杆，再从 house-modern.blend 传 `-- --trial assets/A354/A354.blend --render <库外目录>` 复验挂座、灯夹与厨房视角。

A353 用 `build_s003_baking_and_serving.py -- --pin-candidate <库外 A353 目录>` 生成。下方 A352 住宅试装命令加 `--pin assets/A353/A353.blend` 可复验中层贴合与取放。

A352 用 `build_s003_kitchen_modules.py -- --fine-colander-candidate <库外 A352 目录>` 生成。用 `check_s003_kitchen_colander.py -- --glb assets/A352/A352.glb` 验孔，打开 house-modern.blend 后改传 `-- --trial assets/A352/A352.blend --render <库外目录>` 复验柜内取放。

这些脚本和结果尚未构成最终住宅交付。所有路径均相对 `house-building/`。

## Blender 阶段

### 当代搭配住宅

打开 `house.blend` 后运行 `build_s003_contemporary_house.py -- --output house-modern.blend`，生成链接正式资产的独立搭配工程。打开生成的工程，用 `check_s003_circulation.py -- --routes <采样输出.json>` 复验八个目标区。用 `render_s003_review.py` 分房间渲染，追加 `--dusk` 切换天空余光及主卧、卫浴的黄昏灯具。

### A311 薄缘圆角盥洗镜

用 `build_s003_bathroom_mirror.py -- --candidate <库外 A311 目录>` 导出。打开 `house-modern.blend` 后用同一脚本 `-- --check` 复验正式相对链接、三处贴墙及吹风机新挂位。在检查参数后追加 `bathroom-vanity bathroom-complete --output <目录>` 可复看房间原机位。

### A312 暖砂棉棱浴垫

用 `build_s003_bathroom_accessories.py -- --ribbed-mat-candidate <库外 A312 目录>` 导出。用 `check_s003_bath_mat.py -- --ribbed --glb <A312.glb>` 复验织层。打开 `house-modern.blend` 后运行同脚本 `-- --ribbed` 核对九点贴地，可加 `--render <目录>` 复看浴垫及织边近景。

### A313 温石墨淋浴托盘

用 `build_s003_bathroom_daily.py -- --tray-candidate <库外 A313 目录>` 导出。用 `check_s003_shower_tray.py -- --glb <A313.glb>` 核对通槽及托面厚度。打开 `house-modern.blend` 后运行同一检查脚本，核对两只壁垫和瓶底承托。追加 `-- bathroom-shampoo-bottle --output <目录>` 可复看同机位。

### A314 烟褐宽齿梳

用 `build_s003_grooming_and_ventilation.py -- --comb-candidate <库外 A314 目录>` 导出。打开 `house-modern.blend` 后用 `check_s003_grooming_counter.py` 核对梳子、指甲剪的台面承托和相邻网格。追加 `-- bathroom-comb bathroom-complete --output <目录>` 可复看近景和卫浴全图。

### A315 薄型弧刃指甲剪

用 `build_s003_grooming_and_ventilation.py -- --clipper-candidate <库外 A315 目录>` 导出。用 `check_s003_grooming_counter.py -- --glb <A315.glb>` 测量回导内弧和张口。打开 `house-modern.blend` 后运行同一检查脚本核对台盆承托与相邻网格，追加 `-- bathroom-nail-clipper --output <目录>` 可复看原机位。

### A316 烟琥珀按压洗护瓶

用 `build_s003_grooming_and_ventilation.py -- --bottle-candidate <库外 A316 目录>` 导出。用 `check_s003_shower_tray.py -- --bottle-glb <A316.glb>` 复验壁厚、出液口、液体体积及印字。打开 `house-modern.blend` 后运行同一检查脚本核对瓶底承托，传 `--bottle-candidate <A316.blend>` 可在原位预装候选。追加 `bathroom-shampoo-bottle --output <目录>` 可复看同机位。

### A317 薄沿斜腿换鞋凳

用 `build_s003_entry_bench.py -- --candidate <库外 A317 目录>` 导出。用 `check_s003_entry_bench.py -- --glb <A317.glb>` 复验回导标高和框架接合。打开住宅后运行同一脚本复验原位。用 `render_s003_review.py -- entry-arrival-interior --focus-zone 5.12 1.2 10.35 10.35 --texture-limit 1024` 复看带餐厨背景的原机位。

### A318 弧端暖锡挂钩与玄关随手格

用 `build_s003_entry_details.py -- --slim-hooks-candidate <库外 A318 目录>` 导出。用 `check_s003_entry_hooks.py -- --glb <A318.glb>` 复验回导五金，打开当代住宅运行同脚本复验贴墙和承托。随手格改位由当代装配脚本应用，用 `check_s003_entry_bench.py -- --drop-zone` 和 `check_s003_entry_cabinet.py` 复验坐面、随手格和柜门。实图复用入户、换鞋区和随手格三个机位。

### A319 弧肩白橡衣架

用 `build_s003_household_essentials.py -- --hanger-candidate <库外 A319 目录>` 导出。在当代住宅运行 `check_s003_entry_hooks.py` 复验挂钩承托，用 `entry-bench-and-hooks` 复看原机位。

### A320 温锡薄沿烟罩

用 `build_s003_cooking_station.py -- --slim-hood-candidate <库外 A320 目录>` 导出。用 `check_s003_extractor_hood.py -- --glb <A320.glb>` 复验滤盒，打开当代住宅运行同脚本核对墙装、邻柜和工作光。用 `render_s003_review.py -- kitchen-in-use --focus-zone 6.65 6.45 10.2 10.2 --texture-limit 1024` 复看厨房原机位。

### A321 暖灰内扣吊柜

用 `build_s003_kitchen_wall_cabinet.py -- --profile-candidate <库外 A321 目录>` 导出。用 `check_s003_kitchen_wall_cabinet.py -- --glb <A321.glb>` 核对内扣、暗铰和门扇净空。打开当代住宅后运行同一检查脚本，追加 `-- --render <目录>` 可复看吊柜及厨房。

### A310 石白低沿玻璃秤

用 `build_s003_small_daily_fixtures.py -- --scale-candidate <库外 A310 目录>` 导出。打开 `house-modern.blend` 后用 `check_s003_personal_scale.py` 复验四脚、轴心所在秤位和玻璃厚度，用 `render_s003_review.py -- bathroom-personal-scale` 复看原位。

### A309 低位开架双抽书柜

用 `build_s003_open_living_bookcase.py -- --candidate <库外 A309 目录>` 导出。用 `check_s003_open_living_bookcase.py -- --glb <A309.glb>` 核对双抽行程。打开 `house-modern.blend` 后运行同一检查脚本，复验墙侧固定点、四脚与四层陈列承托。

### A308 暖石灰壁挂浴室柜

用 `build_s003_bathroom_vanity.py -- --contemporary-candidate <库外 A308 目录>` 导出。打开 `house-modern.blend` 后用 `check_s003_vanity.py` 复验挂轨、抽屉和台面摆件。牙刷与皂座的实测接触点分别由 `check_s003_toothbrush.py`、`check_s003_soap_dish.py` 核对。库外试装可给浴室柜检查脚本传 `-- --trial <A308.blend> bathroom-complete --output <目录>`。

### A307 烟砂灰软包床架

用 `build_s003_bedroom_upholstered_frame.py -- --candidate <库外 A307 目录>` 生成双格式。打开 `house.blend` 后传 `-- --trial <A307.blend> --linen <A304.blend> --nightstand <A305.blend> bedroom-bed --output <目录>`，核对两套床品、床架承托与卧室同机位。试装保留原床架文件。

### A306 暖雾灰编织充电线

用 `build_s003_brewing_and_care.py -- --woven-cable-candidate <库外 A306 目录>` 生成。用 `check_s003_woven_charge_cable.py -- --glb <A306.glb>` 验证接头。打开 `house.blend` 后传 `-- --trial <A306.blend> bedroom-braided-cable --output <目录>` 核对承托、邻件和同机位实图。

### A305 暖石墨环架床头柜

用 `build_s003_bedroom_low_nightstand.py -- --candidate <库外 A305 目录>` 生成双格式。打开 `house.blend` 后传 `-- --trial <A305.blend> nightstand-detail --output <目录>`，核对抽屉、落地和床头物件。加 `--open` 可渲染开抽姿势，加 `--linen <A304.blend>` 并使用 `bedroom-bed` 可同看两款。试装只写渲染图。

### A304 浅砾亚麻床品

用 `build_s003_bedroom_linen_set.py -- --candidate <库外 A304 目录>` 求解裁片并生成双格式。打开 `house.blend` 后传 `-- --trial <A304.blend> bedroom-bed --device CUDA --width 1440 --samples 36 --focus-zone -6 -9 4 4.5 --output <目录>`，核对床架和薄被净空，重算热水袋支撑并渲染卧室。用 `render_s003_review.py` 传相同渲染参数可出原款对照。试装只写渲染图。

### A303 双翼矿物面餐桌

用 `build_s003_dining_mineral_table.py -- --candidate <库外 A303 目录>` 生成双格式，使用 `--glb <A303.glb>` 核对桌脚、肩座与台面接合。打开 `house.blend` 后传 `-- --trial <A303.blend> --chair <A302.blend> --pendant <A301.blend> dining-pendant-day --output <目录>` 核对餐桌与新款的原位搭配。省略 `--chair` 和 `--pendant` 可核对原餐椅及原照明下的配合。

### A302 暖砾灰薄弧餐椅

用 `build_s003_dining_arc_chair.py -- --candidate <库外 A302 目录>` 生成双格式，使用 `--glb <A302.glb>` 核对包套、钢架和内退背柱。打开 `house.blend` 后传 `-- --trial <A302.blend> --pendant <A301.blend> dining-pendant-day --output <目录>` 核对四席及同机位。省略 `--pendant` 可沿用原吊灯。

### A301 深砂锡横向餐吊灯

用 `build_s003_dining_linear_pendant.py -- --candidate <库外 A301 目录>` 生成双格式。打开 `house.blend` 后运行同一脚本，传 `-- --trial <A301.blend> dining-pendant-day --output <目录>` 核对贴顶、桌面净空和日光同机位。黄昏改用 `--dusk dining-pendant-dusk`，启用扩散片发光和 3000 K 长条配光。试装在内存中进行。

### A300 薄石英茶几

用 `build_s003_quartz_coffee_table.py -- --candidate <库外 A300 目录>` 生成双格式。打开 `house.blend` 后运行同一脚本，传 `-- --trial <A300.blend> living-editorial --output <目录>` 核对地毯和四件原有桌上物，再渲染同机位。保留原茶几及住宅场景。

### A299 炭灰定向阅读灯

用 `build_s003_linear_reading_lamp.py -- --candidate <库外 A299 目录>` 生成双格式。打开正式 `house.blend` 后运行同一脚本，传 `-- --trial <A299.blend> living-editorial --output <目录>` 验证落位及日光；传 `-- --trial <A299.blend> --lit living-floor-lamp --output <目录>` 验证 3000 K 配光。试装沿用原位插线，正式住宅链接保留。

### A297 暖灰低轮廓沙发与 A298 石白除湿机

用 `refine_living_sofa_upholstery.py -- --modern --output <库外 A297 目录>` 和 `build_s003_household_climate.py -- --compact-dryer-candidate <库外 A298 目录>` 生成独立双格式。用 `check_asset_library.py -- A297 A298` 复开正式包和 GLB。加载 `house.blend` 后运行 `render_s003_review.py`，对起居机位传 `--substitute living-sofa assets/A297/A297.blend`，对家政除湿机机位传 `--substitute A246 assets/A298/A298.blend`，保持原场景文件和已入库旧款。

### A230 白橡衣柜踏凳

用 `build_s003_storage_and_care.py -- --step-candidate <库外 A230 目录>` 生成双格式。用 `check_s003_step_stool.py -- --glb <A230.glb>` 核对提握通孔、止滑槽与承架。以 `-b house.blend` 打开住宅运行同一脚本，复验四脚和衣柜移门，附 `--render <目录>` 输出主卧同机位。

### A249 开敞单柱落地伞架

用 `build_s003_small_daily_fixtures.py -- --stand-candidate <库外 A249 目录>` 生成双格式。用 `check_s003_umbrella_stand.py -- --glb <A249.glb>` 核对接水盘承托和提取。以 `-b house.blend` 打开正式工程复验四脚和邻墙，附 `--render <目录>` 出玄关原位。另用 `check_s001_door_sweep.py -- --assets A249 A153 --step 1` 验证门扇行程。

### A265 砂岩米提环保温水瓶

用 `build_s003_reading_and_hydration.py -- --bottle-candidate <库外 A265 目录>` 生成双格式。用 `check_s003_insulated_bottle.py -- --glb <A265.glb>` 核对提环和旋盖。更换正式包后以原生成脚本运行 `--settle-bottle` 将止滑底圈对准凳面，再在 `-b house.blend` 下运行检查脚本，附 `--render <目录>` 出玄关同机位。

### A216 石油蓝三折伞

用 `build_s003_entry_utility_items.py -- --umbrella-candidate <库外 A216 目录>` 生成双格式。用 `check_s003_folded_umbrella.py -- --glb <A216.glb>` 检查束带和手环。在 `-b house.blend` 下运行同一脚本复验凳面承托，附 `--render <目录>` 出玄关同机位。

### A270 深苔灰桌面订书机

用 `build_s003_measuring_and_fastening.py -- --stapler-candidate <库外 A270 目录>` 生成双格式。用 `check_s003_desk_stapler.py -- --glb <A270.glb>` 核对纸口和压柄，打开 `-b house.blend` 后运行同一脚本核对止滑脚及窗桌承托，附 `--render <目录>` 出原位图。

### A271 暖白与青瓷手动榨汁器

用 `build_s003_measuring_and_fastening.py -- --juicer-candidate <库外 A271 目录>` 生成双格式。用 `check_s003_citrus_juicer.py -- --glb <A271.glb>` 核对通槽、承插与上提。打开 `-b house.blend` 后运行同一脚本核对台面承托，附 `--render <目录>` 出原位图。

### A269 矮身玻璃量杯

用 `build_s003_measuring_and_fastening.py -- --jug-candidate <库外 A269 目录>` 生成双格式。用 `check_s003_measuring_jug.py -- --glb <A269.glb>` 核对刻度、握把与杯壁。打开 `-b house.blend` 后运行同一脚本核对圈足和水槽净空，附 `--render <目录>` 出原位图。

### A267 白橡台式纸卷架

用 `build_s003_serving_and_stationery.py -- --paper-roll-candidate <库外 A267 目录>` 生成双格式。用 `check_s003_paper_roll.py -- --glb <A267.glb>` 核对换卷和纸尾，打开 `-b house.blend` 后运行同一脚本核对台面承托，附 `--render <目录>` 出原位图。

### A263 白橡隔热垫

用 `build_s003_desk_and_tabletop.py -- --trivet-candidate <库外 A263 目录>` 重跑。`check_s003_enamel_braiser.py -- --trivet-glb <A263.glb>` 核对四条铣槽、两轨和四只脚垫。打开 `-b house.blend` 后传 `--check-trivet` 或 `--trivet-candidate <候选 BLEND>`，同时检查台面与 A250 承托，附 `--render <目录>` 出同机位。

### A250 灰苔绿双耳搪瓷炖锅

用 `build_s003_pantry_and_window_desk.py -- --braiser-candidate <库外 A250 目录>` 重跑双格式。`check_s003_enamel_braiser.py -- --glb <A250.glb>` 复核盖口和双耳。住宅以 `-b house.blend` 打开，同一脚本可附 `--candidate <候选 BLEND>` 核对隔热垫承托和水槽净空，附 `--render <目录>` 出原机位。

### A280 烤盘与 A281 冷却架

用 `build_s003_baking_and_serving.py -- --sheet-candidate <库外 A280 目录>` 或 `--rack-candidate <库外 A281 目录>` 重跑双格式。`check_s003_baking_sheet_and_rack.py -- --glb <GLB>` 复验盘底或焊接。住宅复验以 `-b house.blend` 打开，按需传 `--sheet-candidate <BLEND>` 和 `--rack-candidate <BLEND>` 测候选，附 `--render <目录>` 出原位图。

### A190 灰米色双槽烤面包机

`build_s003_kitchen_small_appliances.py -- --toaster-candidate <库外 A190 目录>` 重跑双格式。`check_s003_two_slot_toaster.py -- --glb <A190.glb>` 核对槽口、拨柄与底座。以同一脚本打开 `-b house.blend` 确认脚垫、相邻物及微波炉门行程，附 `-- --render <目录>` 输出同机位及近景。

### A189 玄武灰台式微波炉

`build_s003_kitchen_small_appliances.py -- --microwave-candidate <库外 A189 目录>` 重跑双格式。`check_s003_counter_microwave.py -- --glb <A189.glb>` 核对独立门体、拉手和操作带。以同一脚本打开 `-b house.blend` 复验台面承托与原位开门行程，附 `-- --render <目录>` 输出正式开闭两图。

### A258 松烟灰手机

`build_s003_daily_carry_and_table.py -- --phone-candidate <库外 A258 目录>` 重跑双格式。`check_s003_bedside_phone.py -- --glb <A258.glb>` 核对薄框、镜片和接口。以同一脚本打开 `-b house.blend` 检查承托和相邻净空，附 `-- --render <目录>` 重出原位图。

### A228 石灰白温湿度计

`build_s003_storage_and_care.py -- --meter-candidate <库外 A228 目录>` 重跑双格式。`check_s003_humidity_meter.py -- --glb <A228.glb>` 核对内嵌液晶、背撑、电池盖和进气槽。以同一脚本打开 `-b house.blend` 验证三点柜面承托，附 `-- --render <目录>` 输出床头陈列和近景。

### A257 淤蓝硬壳登机箱

`build_s003_travel_storage.py -- --case-candidate <库外 A257 目录>` 打包双格式。`check_s003_carry_on.py -- --glb <A257.glb>` 校验提把、轮肩及同轴轮盖。以同一脚本打开 `-b house.blend` 校验八轮接地与相邻两件的净空，附 `-- --render <目录>` 出主卧原位图。

### A169 雾青床头钟

`build_s003_lived_in.py -- --clock-candidate <库外 A169 目录>` 重跑双格式。`check_s003_bedside_clock.py -- --glb <A169.glb>` 核对盘面、指针和后盖。用同一脚本打开 `-b house.blend` 复验床头柜承托，附 `-- --render <目录>` 出原位实图。

### A242 暖白五叶落地扇

`build_s003_grooming_and_ventilation.py -- --fan-candidate <库外 A242 目录>` 打包双格式。用 `check_s003_pedestal_fan.py -- --glb <A242.glb>` 检查前后护栅、叶轴和立柱接入。用同一检查脚本打开 `-b house.blend` 核对落地，附 `-- --render <目录>` 出原机位实图。门扇净空使用 `check_s001_door_sweep.py -- --assets A242 --step 1`。

### A236 暖石墨壁挂电视

`build_s003_preparation_and_maintenance.py -- --tv-candidate <库外 A236 目录>` 打包双格式及 2K 声学织布。用 `check_s003_wall_television.py -- --glb <A236.glb>` 验证内嵌面板、挂轨和向下接口。用同一检查脚本打开 `-b house.blend` 核对壁板贴墙，附 `-- --render <目录>` 出原机位实图。

### A273 暖灰扁平洗衣网袋

`build_s003_brewing_and_care.py -- --wash-bag-candidate <库外 A273 目录>` 重跑双格式及打包贴图。`check_s003_wash_bag.py -- --glb <A273.glb>` 验证双网包边和拉链。用同一脚本打开 `-b house.blend` 核对家政台，附 `-- --render <目录>` 出原位实图。

### A212 雾橄榄铝壳遥控器

`build_s003_kitchen_storage.py -- --remote-candidate <库外 A212 目录>` 重跑双格式。`check_s003_remote_control.py -- --glb <A212.glb>` 检查按键、丝印和两处嵌件。将同一脚本用于 `-b house.blend` 核对茶几承托及邻近物件，附 `-- --render <目录>` 出原位实图。

### A167 布封精装画册

`build_s003_lived_in.py -- --book-candidate <库外 A167 目录>` 重跑双格式。用 `check_s003_coffee_table_book.py -- --glb <A167.glb>` 核对装订、裁口和箔字。以 `-b house.blend` 打开住宅运行同一检查脚本可检查茶几承托与相邻资产，附 `-- --render <目录>` 出原位实图。

### 木柄植物纤维扫帚

`build_s003_table_and_cleaning.py -- --broom-candidate <库外 A180 目录>` 重跑带 2K 白橡贴图的双格式。用 `check_s003_broom.py -- --glb <A180.glb>` 核对刷丝与木座。以 `-b house.blend` 打开住宅运行该脚本可复验刷毛承托、柄端贴墙和拖把净空，附 `-- --render <目录>` 出家政整体及刷头近景。

### 墨蓝夹棉遮光眼罩

`build_s003_sleep_mask.py -- --candidate <库外 A288 目录>` 重跑正式构造。用 `check_s003_sleep_mask.py -- --glb <A288.glb>` 验证面缝、滚边和弹力带接合。以 `-b house.blend` 打开住宅运行该脚本检查罩片承托和弹力带净空，附 `-- --render <目录>` 出床头柜原位与织纹实图。

### 微纤除尘掸

`build_s003_entry_utility_items.py -- --duster-candidate <库外 A218 目录>` 重跑双格式。用 `check_s003_duster.py -- --glb <A218.glb>` 检查针织套和绒层覆盖。以 `-b house.blend` 打开住宅运行该脚本，核对握柄和绒束的台面承托，附 `-- --render <目录>` 出家政台正图与绒头近景。

### 夹棉隔热手套

`build_s003_entry_utility_items.py -- --mitt-candidate <库外 A219 目录>` 重跑双格式。用 `check_s003_oven_mitt.py -- --glb <A219.glb>` 复验袖口与锁线。以 `-b house.blend` 打开住宅运行该脚本可检查台面及相邻网格，附 `-- --render <目录>` 重跑备料台两幅实图。

### 棉毛圈浴垫

`build_s003_bathroom_accessories.py -- --mat-candidate <库外 A193 目录>` 重跑浴垫包。用 `check_s003_bath_mat.py -- --glb <A193.glb>` 核对织层与背衬。以 `-b house.blend` 打开住宅运行该脚本可复验落地，附 `-- --render <目录>` 出卫浴两张实图。

### 石英转角台面

`build_s003_kitchen_modules.py -- --source house.blend --surface-candidate <库外 A186 目录>` 精修台板、树脂拼缝和 2K 饰面。以 `-b house.blend` 打开正式工程运行 `check_s003_quartz_surface.py`，复验台板承托、钢盆、龙头及东柜和洗碗机。附 `-- --render <输出目录>` 重跑转角与钢盆场景，候选可另传 `--candidate <A186.blend>`。

### 白橡换鞋凳

`build_s003_living.py -- --bench-candidate <库外 entry-bench 目录>` 重跑。用 `check_s003_entry_bench.py -- --glb <entry-bench.glb>` 核对分件及凳面。更新正式包后以 `build_s003_reading_and_hydration.py -- --source house.blend --output <同目录候选 BLEND> --settle-bottle` 校准 A265。正式工程重开后用 `check_s003_entry_bench.py` 核对毡脚、凳上用品与藤篮，附 `-- --render <输出目录>` 渲染玄关和凳脚。

### 双门冷藏冷冻组合柜

`build_s003_major_daily_assets.py -- --fridge-candidate <库外 A171 目录>` 生成独立包。`check_s003_refrigerator.py -- --glb <A171.glb>` 核对门轴、凹握和内胆分件。以 `-b house.blend` 打开工程运行同一脚本，检查两门、四脚和磁夹吸附面，附 `-- --render <输出目录>` 出闭合图，同一命令再附 `--open` 出开启图。

### 家政柜布艺衣物箱

用 `build_s003_storage_and_care.py -- --linen-bin-candidate <库外 A227 目录>` 构建。`check_s003_linen_bin.py -- --glb <A227.glb>` 核对内衬、提带缝接和四侧盖座，以 `-b house.blend` 打开工程则检查家政柜承托和邻板，附 `-- --render <输出目录>` 出正式机位近景。

### 庭院溲疏与整屋通行

用 `build_s003_garden.py -- --shrub-candidate <库外 A132 目录>` 生成双格式，`--source house.blend --output <同目录临时工程> --refine-shrubs` 重排庭院组团，附 `--shrub-library <库外 A132.blend>` 可临时链接候选。用 `check_s003_garden_shrub.py -- --glb <A132.glb>` 核对独立回导，以 `-b house.blend` 打开工程运行同一脚本复核庭院撞检。使用 `render_s003_review.py` 串行出 `living`、`garden-northwest`、`garden-arrival`。

以 `-b house.blend` 打开工程后运行 `check_s003_circulation.py` 核对入口踏步标高和各房间水平净空，可附 `-- --routes <JSON 路径>` 保存采样路线与入口尺寸。另用 `check_s001_door_sweep.py -- --nearby --step 1` 复核实际门扇行程。

### 北窗工作位与低反射玻璃

用 `build_s003_counter_seating_and_doors.py -- --stool-candidate <库外 A182 目录>` 或 `-- --table-candidate <库外 A183 目录>` 分别构建。独立回导用 `check_s003_counter_stool.py -- --glb <A182.glb>` 和 `check_s003_window_table.py -- --glb <A183.glb>`。以 `-b house.blend` 打开后运行 `check_s003_window_table.py -- --render <输出目录>` 联合检查落地、桌面承托、250 mm 拉椅行程与正式相机。

用 `build_s003_garden.py -- --source house.blend --output <同目录临时文件> --clear-glazing` 更新正式窗玻璃的低反射节点。用 `render_s003_review.py` 串行复看 `dining-pendant-day`、`living` 与 `garden-northwest`。普通窗反射在 `coat_glazing()` 统一配置。

A221 以 `build_s003_home_essentials.py -- --watering-can-candidate <库外 A221 目录>` 打包。用 `check_s003_watering_can.py -- --glb <A221.glb>` 复核长嘴贯通、四处壁厚和两处握管接合。以 `-b house.blend` 打开正式工程后运行同一脚本，可补 `-- --render <输出目录>` 复看正式北窗位置。

### 起居资产写实升级

在独立候选目录构建，目视验收后用同名包更新正式资产。原住宅使用相对集合库引用。历史起居构建入口会另行导出旧造型，复跑历史阶段时先用独立工作目录。

```powershell
$blender = '.tools/blender-5.2.3-windows-x64/blender.exe'
$reviewDir = Join-Path $env:TEMP 'house-living-realism'
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_sofa_upholstery.py -- --output "$reviewDir/living-sofa"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_rug_weave.py -- --output "$reviewDir/living-rug"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_coffee_table.py -- --output "$reviewDir/living-coffee-table"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_reading_chair.py -- --output "$reviewDir/reading-chair"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_reading_chair.py -- --seat-in-house house.blend "$reviewDir/house-chair-fit.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_table_lamp.py -- --output "$reviewDir/living-table-lamp"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_table_lamp.py -- --fit-light-in-house house.blend "$reviewDir/house-lamp-fit.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend living-sofa living-rug living-coffee-table reading-chair living-table-lamp living-bookshelf A174 A184
& $blender -b house.blend --factory-startup --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --width 1560 --samples 52 living
& $blender -b house.blend --factory-startup --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --width 1320 --samples 42 living-table-lamp-review
```

台灯隔离开灯图沿用 `living-table-lamp-review`，待渲染副本中将世界 `Background` 强度设为 0.018，并只打开 `台灯_2700K`。正式工程保留原日光与其他灯具设置。

木边几的未加工资产和住宅来自 `b908713`。候选住宅放在工程根目录以保留相对引用。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_side_table.py -- --source "$reviewDir/previous/living-side-table.blend" --output "$reviewDir/living-side-table"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_side_table.py -- --fit-house house.blend house-side-table-candidate.blend
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- living-side-table-review --device CUDA --width 1440 --samples 36 --focus-zone -9 5.6 3.5 14
```

A245 以 `59cb55c` 中的原资产和住宅为输入。用 `--candidate` 可把房间临时指向另存的候选包。采用后将候选文件安装到正式同名目录，生成住宅时省略该选项以保留正式相对库引用。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_floor_lamp.py -- --source "$reviewDir/previous/A245.blend" --output "$reviewDir/A245"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_floor_lamp.py -- --fit-house house.blend house-floor-lamp-candidate.blend --candidate "$reviewDir/A245/A245.blend"
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- living-floor-lamp living-floor-lamp-power --device CUDA --width 1400 --samples 36 --focus-zone -8 5 4.4 14
```

A245 的隔离开灯图使用 `living-floor-lamp-fixture`，仅保留 `阅读落地灯_2700K`，预览世界强度设为 0.025。

### A191 乳白吸顶灯

从 `45cb1c0` 的住宅接续，以现有灯位为基准生成候选。采用后将候选文件安装到正式目录，装配命令省略 `--candidate`，生成含正式相对库引用的住宅副本。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_flush_ceiling_light.py -- --output "$reviewDir/A191"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_flush_ceiling_light.py -- --fit-house house.blend house-ceiling-light-candidate.blend --candidate "$reviewDir/A191/A191.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend A191
& $blender -b --factory-startup house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- entry-flush-light-review bathroom-flush-light-review --device CUDA --width 1320 --samples 40 --focus-zone 3.9 0.2 9.6 4.65
```

### 起居书架、门与建筑接缝

书架升级取 `30a31e5` 的未加工书架和住宅作为源。候选住宅应在工程根目录暂存，以保留各链接库的相对路径。门窗脚本可独立输出 A174、A184，不依赖历史房间阶段。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_bookshelf.py -- --source "$reviewDir/previous/living-bookshelf.blend" --output "$reviewDir/living-bookshelf"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_garden.py -- --source house.blend --output house-window-candidate.blend --clear-glazing
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_living_bookshelf.py -- --fit-house house-window-candidate.blend house-bookshelf-candidate.blend
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_counter_seating_and_doors.py -- --door-candidates "$reviewDir/doors"
& $blender -b --factory-startup house.blend --python-exit-code 1 --python scripts/check_s001_door_sweep.py -- --nearby --step 1
```

门组候选通过后同名更新正式包，根工程沿用既有相对链接。用 `check_asset_library.py -- --house house.blend A174 A184` 核对包文件，用 `render_s003_review.py` 重跑 `bedroom-hinged-door`、`entry-door-interior`、`entry-door-exterior` 三处正式机位。

已建住宅可单独修复山墙内面与西、东外墙的共面交叠，另存候选并重新打开检查相对资产链接。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_garden.py -- --source house.blend --output "$reviewDir/house-gable.blend" --repair-gable
```

从 `342dabd` 的住宅复跑南北檐底及吊顶退边。整屋外景可将本次加载改为 1K，保留全部资产实例和源文件内的原贴图。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_garden.py -- --source house.blend --output house-roof-soffit-candidate.blend --close-soffits
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- garden-arrival garden-northwest --device CUDA --texture-limit 1024 --width 1520 --samples 36
```

### A225 苔灰布面无线音箱

库外打包后检查网罩留缝和背板凹槽，再用书架原机位比较。换为 `--former` 可渲染旧正式包，采用后重开住宅并省略两项。

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P scripts/build_s003_home_essentials.py -- --speaker-candidate "$reviewDir/A225"
& $blender -b --factory-startup --python-exit-code 1 -P scripts/check_s003_wireless_speaker.py -- --glb "$reviewDir/A225/A225.glb"
& $blender -b house.blend --python-exit-code 1 -P scripts/check_s003_wireless_speaker.py -- --candidate "$reviewDir/A225/A225.blend" --render "$reviewDir/speaker-room"
```

### A262 深青灰窄口陶瓶

在库外输出 BLEND、GLB 与四张 2K 釉面图，先核对开口和内壁，再在已有住宅机位对照。以 `--former` 代替 `--candidate` 可渲染旧正式包，采用后重开住宅并省略两项。

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P scripts/build_s003_desk_and_tabletop.py -- --vase-candidate "$reviewDir/A262"
& $blender -b --factory-startup --python-exit-code 1 -P scripts/check_s003_stoneware_vase.py -- --glb "$reviewDir/A262/A262.glb"
& $blender -b house.blend --python-exit-code 1 -P scripts/check_s003_stoneware_vase.py -- --candidate "$reviewDir/A262/A262.blend" --render "$reviewDir/vase-room"
```

### A203 陶瓷抽纸盒

在库外生成并回导。对现有住宅试装需同时传候选包与另存路径。安装正式包后省略 `--candidate`，仍用另存路径写入书架位置，重开时保留相对库链接。

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P scripts/build_s003_fixture_details.py -- --tissue-candidate "$reviewDir/A203"
& $blender -b --factory-startup --python-exit-code 1 -P scripts/check_s003_tissue_box.py -- --glb "$reviewDir/A203/A203.glb"
& $blender -b house.blend --python-exit-code 1 -P scripts/check_s003_tissue_box.py -- --candidate "$reviewDir/A203/A203.blend" --arrange house-tissue-candidate.blend --render "$reviewDir/tissue-room"
```

### 起居座席与 A103 釉陶碗

从正式住宅应用座席位置和低机位，重开核对通行。陶碗在库外重打包，采用后由同名相对链接装入茶几。将下列最后一行的 `--candidate` 换为 `--former` 可对照已备份住宅中的旧包。

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P scripts/refine_reading_chair.py -- --compose-living house.blend house-living-candidate.blend
& $blender -b house-living-candidate.blend --python-exit-code 1 -P scripts/check_s003_circulation.py
& $blender -b house-living-candidate.blend --python-exit-code 1 -P scripts/render_s003_review.py -- living-editorial --device CUDA --texture-limit 1024 --width 1560 --samples 48 --focus-zone -0.5 4.35 5.90 10.3
& $blender -b --factory-startup --python-exit-code 1 -P scripts/build_a103_bowl_study.py -- --candidate "$reviewDir/A103"
& $blender -b --factory-startup --python-exit-code 1 -P scripts/check_s003_tea_bowl.py -- --glb "$reviewDir/A103/A103.glb"
& $blender -b house.blend --python-exit-code 1 -P scripts/check_s003_tea_bowl.py -- --candidate "$reviewDir/A103/A103.blend" --render "$reviewDir/living-bowl"
```

### A109 主卧床品

以当前正式住宅为装配输入。先在临时目录导出，候选工程采用 `--candidate` 引用。采用后安装正式包并省略该选项，保留根工程正式相对链接，同时按浅纵绗被面重新计算 A290 的位置。对照图以相同机位、曝光和采样渲染。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_bedding.py -- --output "$reviewDir/A109"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_bedding.py -- --fit-house house.blend house-bedding-candidate.blend --candidate "$reviewDir/A109/A109.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend A109
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- bedroom-bed bedroom-bedding-detail --device CUDA --texture-limit 1024 --width 1460 --samples 44
```

### A108 主卧床架

用 `0b4d90e` 的床架和住宅作为源。采用后将新包安装至正式目录，装配命令省略 `--candidate` 以保留正式相对引用。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_bed_frame.py -- --source "$reviewDir/previous/A108.blend" --output "$reviewDir/A108"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_bed_frame.py -- --fit-house house.blend house-bed-frame-candidate.blend --candidate "$reviewDir/A108/A108.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend A108
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- bedroom-bed bedroom-bed-frame-detail --device CUDA --width 1440 --samples 40 --focus-zone -3 -4 4.6 4.6
```

### A111 主卧暖灰双幅帘

以 `c05d342` 的正式 A111 为输入。保持原集合轴心和根工程相对链接，候选通过后同名更新资产包。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_curtains.py -- --source "$reviewDir/previous/A111.blend" --output "$reviewDir/A111"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_curtains.py -- --fit-house house.blend house-curtain-candidate.blend --candidate "$reviewDir/A111/A111.blend"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend A111
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- bedroom-bed curtain-detail --device CUDA --width 1440 --samples 40 --focus-zone -3 -4 4.6 4.6
```

### S003 房间组装

S003 起居装配及玄关、餐厨扩展。读取现有 S002/S003 研究文件，重建 `assets/README.md` 所列 12 个 BLEND/GLB 包、根目录 `house.blend` 和 `renders/S003/` 实景。房间需要保持与 `assets/` 的相对目录。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_living.py
```

S003 餐厨阶段从含餐桌和托盘的根目录工程接续。先安装 A105 双灶，再由双灶阶段工程安装餐椅。两个脚本分别另存阶段工程，重跑会更新对应的资产包和实景图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_cooktop.py --
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_dining_seating.py --
```

[餐椅阶段工程](../stages/S003/dining-seating/house.blend)依赖 `assets/` 的相对路径。两条命令可用 `--source` 和 `--output` 指定输入和输出工程。重放双灶阶段时，以历史提交 `8786a34` 中的根目录工程作为 `--source`。旧版 `build_s003_dining.py` 提供餐桌、托盘和餐椅的几何与装配，直接执行会将结果保存至根目录工程。

写实版餐椅用 `build_s003_dining.py -- --chair-candidate <库外 dining-chair 目录>` 打包，`--fit-chairs <输入工程> <输出工程>` 按木地板校正四椅标高。A107 用 `build_s003_table_setting.py -- --mat-candidate <库外 A107 目录>` 打包，`--source <输入工程> --output <输出工程> --fit-mat-cups` 将未完整落在餐垫上的杯按实际圈足校正。分别用 `check_s003_dining_chair.py`、`check_s003_placemat.py` 的 `-- --glb <文件>` 查回导接合，或在 `-b house.blend` 下传 `-- --render <目录>` 核对正式落位与出图。

白橡餐桌用 `build_s003_dining.py -- --table-candidate <库外 dining-table 目录>` 打包，`--fit-table <输入工程> <输出工程>` 将桌脚轴心贴木地板。用 `check_s003_dining_table.py -- --glb <文件>` 复验回导接合，打开住宅后传 `-- --candidate <候选 BLEND> --render <目录>` 核对落位、四席支承并出图。正式复验省略 `--candidate`。

A106 用 `build_s003_table_setting.py -- --mug-candidate <库外 A106 目录>` 重跑连续陶胎与釉面。A135 用 `build_s003_dining_lighting.py -- --pendant-candidate <库外 A135 目录>` 重跑搪瓷薄罩和扩散片。分别用 `check_s003_dining_mug.py`、`check_s003_dining_pendant.py` 的 `-- --glb <文件>` 复验结构，或在 `-b house.blend` 下传 `-- --render <目录>` 检查实际餐位。吊灯检查可用 `--phase day` 或 `--phase dusk` 单独渲染。

从餐椅阶段重跑 A106 马克杯、A107 餐垫和[餐桌陈设工程](../stages/S003/table-setting/house.blend)。脚本更新这两个资产库和餐桌对应视图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_table_setting.py --
```

从餐桌陈设阶段接续 A108 床架和 A109 床品，补齐主卧木地板并另存[主卧阶段工程](../stages/S003/bedroom-bed/house.blend)。脚本更新床架、床品资产库及两个房间镜头。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bedroom.py --
```

从主卧床架阶段重跑 [衣柜阶段工程](../stages/S003/bedroom-wardrobe/house.blend)。以下候选入口单独导出 A110，正式包沿用根工程现有相对集合引用。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_wardrobe.py --
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_wardrobe.py -- --wardrobe-candidate "$reviewDir/A110" --review-glb "$reviewDir/A110/A110.glb" --device CUDA --renders "$reviewDir/wardrobe"
& $blender -b --factory-startup house.blend --python-exit-code 1 --python scripts/check_s003_wardrobe.py
& $blender -b --factory-startup house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- bedroom-wardrobe wardrobe-detail --device CUDA --width 1480 --samples 40 --focus-zone -3 -4 4.6 4.6
```

从衣柜阶段重跑 A111 双幅帘、A112 床头柜、[主卧陈设工程](../stages/S003/bedroom-furnishings/house.blend)及两件资产的实景和 GLB 正反面检查图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bedroom_furnishings.py --
```

A112 精修以 `69d3f5c` 的未加工床头柜为输入。采用后原住宅继续通过同名相对集合引用读取。

```powershell
& $blender -b --factory-startup --python-exit-code 1 --python scripts/refine_bedroom_nightstand.py -- --source "$reviewDir/previous/A112.blend" --output "$reviewDir/A112"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- "$reviewDir/A112/A112.glb" "$reviewDir/A112-open.png" --preserve-materials --translate-y '床头柜_抽屉滑动轴' -0.205 --focus 0 -0.11 0.35 --ortho-scale 0.74 --size 1400 --samples 36
& $blender -b --factory-startup house.blend --python-exit-code 1 --python scripts/check_s003_nightstand.py -- --open-render "$reviewDir/nightstand"
```

从主卧陈设阶段重跑 A113 盥洗组、地砖、西墙釉砖和照明，另存[卫浴盥洗阶段](../stages/S003/bathroom-vanity/house.blend)及实景、近景、回导图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bathroom_vanity.py --
```

单独输出 A113 候选、核对独立文件，再从正式住宅检查上下抽屉行程与接触。

```powershell
$blender = '.tools/blender-5.2.3-windows-x64/blender.exe'
$reviewDir = Join-Path $env:TEMP 'house-vanity-review'
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bathroom_vanity.py -- --candidate "$reviewDir/A113"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --library $reviewDir A113
& $blender -b house.blend --python-exit-code 1 --python scripts/check_s003_vanity.py
```

从盥洗组继续构建 [A114 淋浴](../stages/S003/bathroom-shower/house.blend) 和 [A115 坐便区](../stages/S003/bathroom-toilet/house.blend)。脚本另存阶段工程及实景、GLB 回导视图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bathroom_shower.py --
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bathroom_toilet.py --
```

独立重跑 A114 时传入 `-- --candidate "$env:TEMP/house-shower-quality/A114"`，复用正式底盘 2K 贴图。用 `render_s003_review.py` 打开正式住宅，复看 `bathroom-shower` 与 `shower-base-detail`。

独立重跑 A115 时传入 `-- --candidate "$env:TEMP/house-toilet-quality/A115"`。用下列命令复验正式回导件的座盖行程与住宅落位。给第二条命令追加 `-- --render "$env:TEMP/house-toilet-quality/reopened"` 可同时生成闭盖和开盖实景。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/check_s003_toilet.py -- --glb assets/A115/A115.glb
& .tools/blender-5.2.3-windows-x64/blender.exe -b house.blend --python-exit-code 1 --python scripts/check_s003_toilet.py
```

沙发背部剖切负面试验（依赖原 GLB；覆盖独立试验目录，当前结果未采用）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_sofa_back_repair.py
```


起居沙发原始模型试放（依赖阅读椅房间试验和沙发 GLB；覆盖独立试验目录）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_sofa_in_room.py
```


阅读椅第二版材质的房间试放（依赖边几研究稿及 v2 椅工程；覆盖独立试验目录）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_chair_fabric_in_room.py
```


阅读椅布料遮罩与真实贴图试验（依赖原 GLB 和 Terlenka 2K，覆盖 `fabric-study/`）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_chair_fabric.py
```


起居木边几试验（依赖台灯电线试验稿；覆盖独立试验目录）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_living_side_table.py
```


台灯电线试验（依赖台灯试放工程；覆盖独立试验目录）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_lamp_power.py
```


起居台灯试放（依赖书架结构研究稿和台灯原始 GLB；覆盖独立试验目录）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/study_living_table_lamp.py
```


使用 Blender 5.2.3 LTS，以下命令从项目目录运行；`--python-exit-code 1` 确保 Python 异常产生非零退出码。

书架局部精修对照（先生成书架研究稿；分别覆盖各自研究目录）：

```powershell
# 保留原背板，只加入底座和托销；历史 --geometry-only 调用仍可用
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/refine_s003_bookshelf.py
# 背板改用较大图块并加入底座和托销；该背板视觉方案目前未采用
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/refine_s003_bookshelf.py -- --alternate-back
```

起居书架分板与材质研究（依赖 S003 日光试验和 `assets/materials/white_oak_veneer/` 三图，重跑覆盖该研究目录的同名输出）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_bookshelf_study.py
```

S003 封顶日光试验（需要先生成地板试验工程，输出会覆盖 `stages/S003/daylight-study/` 同名试验）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_daylight_study.py
```

该工程启用已有 3 m 天花和 Blender 5.2.3 的多重散射天空，输出起居、餐厨与地板近景；房间、家具、窗外和最终灯光仍须验收。

开放起居餐厨木地板材质试验（另存于 `stages/S003/floor-study/`，会覆盖该目录同名试验）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_floor_study.py
```

运行前需保留 `assets/materials/wood_floor/` 三张原图；来源和验收限制见该目录 README。脚本不覆盖 S003 基线。

阅读椅结构预检引导（非正式资产；输出在 `stages/S003/reading-chair-guide/`，重跑会覆盖该目录的同名工程与视图）：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_reading_chair_guide.py
```

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s001_whitebox.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S001/whitebox.blend --python-exit-code 1 --python scripts/check_s001_whitebox.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s001_openings.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S001/openings-study.blend --python-exit-code 1 --python scripts/check_s001_openings.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S001/openings-study.blend --python-exit-code 1 --python scripts/check_s001_door_sweep.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/study_furniture_layout.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_a019_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/texture_a019_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A019-study/study-textured.blend --python-exit-code 1 --python scripts/check_a019_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A019-study/study-textured.blend --python-exit-code 1 --python scripts/check_study_textures.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_a030_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A030-study/study.blend --python-exit-code 1 --python scripts/check_a030_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/texture_a030_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A030-study/study-textured.blend --python-exit-code 1 --python scripts/check_study_textures.py -- A030
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_a030_continuous_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A030-study/continuous-study.blend --python-exit-code 1 --python scripts/render_study_closeup.py -- A030 continuous-closeup.png
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_a103_bowl_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A103-study/study.blend --python-exit-code 1 --python scripts/check_a103_bowl_study.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S002/A103-study/study.blend --python-exit-code 1 --python scripts/render_a103_views.py
```

A019 和 A030 结构研究稿分别依赖 `stages/S002/experiments/A019-generated-shape.glb` 和 `A030-hunyuan-textured.glb`。连续袋身试验以 A030 的 `study-textured.blend` 为输入，单独保存，不覆盖原研究稿。纹理研究稿的图片路径为相对 `.blend` 文件的 `textures/`；移动时须一并保留。检查脚本只覆盖尺寸、指定槽口或贴图连接，不能代替视觉、碰撞及完整 PBR 验收。

### S003 家政与玄关

从卫浴阶段接续 A116 洗衣机、A117 折叠台及吊柜，再装配 A118 家政高柜、A119 玄关衣帽柜。各入口保存对应工程、实景和 GLB 回导图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_utility.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_storage.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b stages/S003/utility-and-entry-storage/house.blend --python-exit-code 1 --python scripts/check_s001_door_sweep.py -- --assets A116 A117 A118 A119 entry-bench
```

A116 独立重跑使用 `scripts/build_s003_utility.py -- --candidate "$env:TEMP/house-washer-quality/A116"`。复开正式住宅，用 `scripts/check_s003_washer.py` 核对冲孔、落位和开门行程，可用 `-- --render <输出目录>` 生成闭合及开启实景。调整现有工程的水桶落位使用 `scripts/build_s003_entry_utility_items.py -- --source house.blend --output <输出工程> --reposition-bucket`。

A117 独立重跑使用 `scripts/build_s003_utility.py -- --candidate "$env:TEMP/house-folding-cabinet-quality/A117"`。复开 `house.blend` 后执行 `scripts/check_s003_folding_cabinet.py`，以 `-- --render <输出目录>` 保存闭合、开抽和开门影像。用 `scripts/build_s003_home_devices.py -- --source house.blend --output <输出工程> --reposition-rack` 重施晾衣架的新落位。

A118 独立重跑使用 `scripts/build_s003_storage.py -- --candidate "$env:TEMP/house-utility-tall-cabinet-quality/A118"`。复开 `house.blend` 后用 `scripts/check_s003_tall_cabinet.py` 核对移门行程、轮轨贴合及落地，以 `-- --render <输出目录>` 生成三幅实景。用 `scripts/render_geometry_check.py` 的 `--translate-x <轴名> <米>` 在独立 GLB 上复现两门开启姿态。

A119 独立重跑使用 `scripts/build_s003_storage.py -- --candidate "$env:TEMP/house-entry-coat-cabinet-quality/A119"`。复开 `house.blend` 后用 `scripts/check_s003_entry_cabinet.py` 逐度核对四扇门，测量随手格物件底面和层板的贴合，并以 `-- --render <输出目录>` 生成三幅实景。

### S003 餐厨烹饪工位

从储物阶段重跑烟罩、烤箱和东侧分舱柜，输出房间实景及三件 GLB 的诊断视角。

A120 独立重跑使用 `scripts/build_s003_cooking_station.py -- --hood-candidate "$env:TEMP/house-extractor-hood-quality/A120"`。用 `scripts/check_s003_extractor_hood.py -- --glb assets/A120/A120.glb` 核对独立回导的两只滤盒；打开 `house.blend` 后运行同脚本，核对附近障碍和工作光，可用 `-- --render <输出目录>` 生成住宅实景。

A121 独立重跑使用 `scripts/build_s003_cooking_station.py -- --oven-candidate "$env:TEMP/house-oven-quality/A121"`。已安装工程可同脚本指定 `--source house.blend --output <输出工程> --center-installed-oven` 重施柜舱找中。用 `scripts/check_s003_oven.py -- --glb assets/A121/A121.glb` 核对独立门扇，或复开正式住宅执行同脚本，按需加 `-- --render <输出目录>`。

A122 使用 `scripts/refine_s003_east_cabinet.py -- --source <精修前的 A122.blend> --candidate <库外的 A122 目录>`。源文件可从精修前的提交 `b8307f7` 取回。用 `scripts/check_s003_east_cabinet.py -- --glb assets/A122/A122.glb` 检查独立包，重开 `house.blend` 运行同脚本可检查相邻障碍及洗碗机行程。附加 `-- --render <输出目录>` 可重跑厨房证据图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_cooking_station.py
```

### S003 餐厨洗涤工位

从烹饪工位重跑北侧开孔台面、连续钢盆和高弯龙头，另存独立阶段工程及两个实景镜头。

A123 可用 `scripts/build_s003_sink.py -- --basin-candidate <库外的 A123 目录>` 独立重跑正式结构。用 `scripts/check_s003_sink.py -- --glb assets/A123/A123.glb` 核对冲孔、尾管和提篮行程，重开 `house.blend` 执行同脚本可校验石英台面与四个压点，附加 `-- --render <输出目录>` 可重跑住宅实图。

A124 用 `scripts/build_s003_sink.py -- --tap-candidate <库外的 A124 目录>` 重跑。若从无孔的历史工程恢复，`scripts/build_s003_kitchen_modules.py -- --source <历史工程> --tap-hole-candidate <库外的 A186 目录>` 可从住宅链接的台面独立加工穿台孔。用 `scripts/check_s003_sink_tap.py -- --glb assets/A124/A124.glb` 校验蜂窝和双轴行程，在 `house.blend` 中运行该脚本可另查落水投影、台面孔及密封垫贴合。加 `-- --render <输出目录>` 重跑两幅正式厨房实图。

A125 用 `scripts/build_s003_kitchen_props.py -- --pot-candidate <库外的 A125 目录>` 重跑。`scripts/check_s003_kitchen_pot.py -- --glb assets/A125/A125.glb` 核对盖口、蒸汽通孔、鞍座和竖直取盖。由 `-b house.blend` 运行同一检查可核对左灶落位与室内障碍，附加 `-- --render <输出目录>` 生成闭合与取盖实图。

A126 和 A127 用 `scripts/build_s003_kitchen_props.py` 的 `--board-candidate <库外的 A126 目录>`、`--rack-candidate <库外的 A127 目录>` 分别重跑。复开 `house.blend` 执行 `scripts/check_s003_kitchen_board.py` 或 `scripts/check_s003_kitchen_rack.py`，附加 `-- --render <输出目录>` 可生成住宅实景。架体脚座、斜底接水与可提钢篮另可直接用 `scripts/check_s003_kitchen_rack.py -- --glb assets/A127/A127.glb` 检查回导。

A128 用 `scripts/build_s003_kitchen_props.py -- --soap-candidate <库外的 A128 目录>` 重跑。用 `scripts/check_s003_kitchen_soap.py -- --glb assets/A128/A128.glb` 复验出液孔和泵轴行程。复开 `house.blend` 运行同一脚本可核对北台接触及邻件，附加 `-- --render <输出目录>` 可生成住宅实景。

A141 用 `scripts/build_s003_kitchen_everyday.py -- --knife-candidate <库外的 A141 目录>` 重跑。执行 `scripts/check_s003_kitchen_board.py -- --knife-glb assets/A141/A141.glb` 核对独立通芯和铆接。打开 `house.blend` 运行同一脚本可复验砧板和厨刀接触，附加 `-- --render <输出目录>` 生成实景。更新正式厨刀后用 `-- --seat-knife --output house.blend` 重算两处支点。

A137 用 `scripts/build_s003_kitchen_everyday.py -- --rail-candidate <库外的 A137 目录>` 重跑。执行 `scripts/check_s003_kitchen_utensil_rail.py -- --glb assets/A137/A137.glb` 核对墙座接合、管壁及钩口。打开 `house.blend` 运行同一脚本可复验墙座和厨具承托，附加 `-- --render <输出目录>` 生成实景。替换正式挂杆后用 `-- --seat-utensils --output house.blend` 重算三个挂点。

A138 用 `scripts/build_s003_kitchen_everyday.py -- --ladle-candidate <库外的 A138 目录>` 重跑。执行 `scripts/check_s003_kitchen_utensil_rail.py -- --ladle-glb assets/A138/A138.glb` 核对挂孔、薄壁与柄脚。打开 `house.blend` 执行同一脚本，附加 `-- --ladle-candidate <候选 BLEND>` 检查候选悬挂，正式替换后用挂杆同一入口重算挂点并复开检查。

A139 用 `scripts/build_s003_kitchen_everyday.py -- --turner-candidate <库外的 A139 目录>` 重跑。用 `scripts/check_s003_kitchen_utensil_rail.py -- --turner-glb assets/A139/A139.glb` 核对三条排液槽和两只贯通铆钉。打开 `house.blend` 附加 `-- --turner-candidate <候选 BLEND>` 可检查新锅铲承托。

A140 用 `scripts/build_s003_kitchen_everyday.py -- --strainer-candidate <库外的 A140 目录>` 重跑。用 `scripts/check_s003_kitchen_utensil_rail.py -- --strainer-glb assets/A140/A140.glb` 核对网丝交织、两端压入和双杆接合。同一脚本打开住宅后附加 `-- --strainer-candidate <候选 BLEND>` 可检查悬挂关系。

A142 用 `scripts/build_s003_kitchen_everyday.py -- --linen-candidate <库外的 A142 目录>` 重跑裁片和经纬贴图。用 `scripts/check_s003_counter_linen.py -- --glb assets/A142/A142.glb` 核对回导厚度及缝线。以 `-b house.blend` 打开正式工程再运行该脚本，检查厨房承托，并可用 `-- --render <目录>` 输出实景。

A143 用 `scripts/build_s003_kitchen_everyday.py -- --cleaning-cloth-candidate <库外的 A143 目录>` 重跑。用 `scripts/check_s003_cleaning_cloth.py -- --glb assets/A143/A143.glb` 核对两层厚度和包缝。打开正式住宅后运行同一检查脚本，可附加 `-- --fit-output <住宅文件>` 更新家政台摆位，或附加 `-- --render <目录>` 输出实景。

A144 用 `scripts/build_s003_kitchen_everyday.py -- --spice-jar-candidate <库外的 A144 目录>` 重跑。用 `scripts/check_s003_spice_jar.py -- --glb assets/A144/A144.glb` 核对足圈、密封唇及提盖行程。同一检查脚本打开正式住宅后可附加 `-- --render <目录>` 生成闭合和提盖实景。

A145 用 `scripts/build_s003_kitchen_everyday.py -- --pepper-mill-candidate <库外的 A145 目录>` 重跑。用 `scripts/check_s003_pepper_mill.py -- --glb assets/A145/A145.glb` 核对磨齿间隙、旋转和提帽行程。以 `-b house.blend` 打开正式工程运行同一检查脚本，附加 `-- --render <目录>` 输出实景。

A146 用 `scripts/build_s003_breakfast.py -- --plate-candidate <库外的 A146 目录>` 重跑。用 `scripts/check_s003_breakfast_plate.py -- --glb assets/A146/A146.glb` 核对瓷胎和圈足。以 `-b house.blend` 打开工程运行同一脚本，附加 `-- --render <目录>` 核对四个正式餐位并输出实景。

A147 用 `scripts/build_s003_breakfast.py -- --glass-candidate <库外的 A147 目录>` 重跑。用 `scripts/check_s003_breakfast_glass.py -- --glb assets/A147/A147.glb` 核对杯壁、圆口、厚底和回导透光。以 `-b house.blend` 打开工程，运行同一脚本并附加 `-- --render <目录>` 可复验原位。

A148 用 `scripts/build_s003_breakfast.py -- --spoon-candidate <库外的 A148 目录>` 重跑。用 `scripts/check_s003_breakfast_spoon.py -- --glb assets/A148/A148.glb` 核对匙腔、握柄及连续厚度。以 `-b house.blend` 打开工程运行同一脚本可复验四个餐位，附加 `-- --render <目录>` 输出实景。

A104 用 `scripts/build_s003_breakfast.py -- --pitcher-candidate <库外的 A104 目录>` 重跑。用 `scripts/check_s003_breakfast_pitcher.py -- --glb assets/A104/A104.glb` 核对陶胎接合、厚度、壶腔及柄孔。以 `-b house.blend` 打开工程运行同一脚本可复验餐桌承托，附加 `-- --render <目录>` 输出实景。

A150 用 `scripts/build_s003_entry_details.py -- --hooks-candidate <库外的 A150 目录>` 重跑。用 `scripts/check_s003_entry_hooks.py -- --glb assets/A150/A150.glb` 核对铸铜钩、背面钥匙孔与凹腔。正式工程的衣架和鞋拔可用建模脚本的 `-- --source house.blend --output house.blend --reposition-hanging` 更新落位。以 `-b house.blend` 打开工程运行检查脚本，附加 `-- --render <目录>` 可复验玄关承托并输出实景。

A151 用 `scripts/build_s003_entry_details.py -- --memo-candidate <库外的 A151 目录>` 重跑。用 `scripts/check_s003_entry_memo.py -- --glb assets/A151/A151.glb` 核对钢盘厚度、独立拆卸轴和磁扣贴合。以 `-b house.blend` 打开工程运行检查脚本，可复验墙面接触，附加 `-- --render <目录>` 输出实景。

A152 用 `scripts/build_s003_entry_details.py -- --keyring-candidate <库外的 A152 目录>` 重跑。用 `scripts/check_s003_entry_keyring.py -- --glb assets/A152/A152.glb` 复验两个握眼的穿圈关系和独立编辑轴。以 `-b house.blend` 打开工程后用同一检查脚本复核原位层板承托，附加 `-- --render <目录>` 输出玄关图。

A153 用 `scripts/build_s003_entry_details.py -- --mat-candidate <库外的 A153 目录>` 重跑。以 `-b house.blend` 打开整屋并运行 `scripts/check_s003_entry_mat.py`，测九个贴地点并用实际入户门铰轴、门底和绒顶核对整段净空，附加 `-- --render <目录>` 可输出门内实景。

A154 用 `scripts/build_s003_entry_details.py -- --journal-candidate <库外的 A154 目录>` 重跑。以同一入口传 `--source house.blend --output house.blend --reposition-journal` 更新正式层板落位。用 `scripts/check_s003_entry_journal.py -- --glb assets/A154/A154.glb` 核对纸叶及闭合带，以 `-b house.blend` 打开正式工程运行同一检查脚本，复验层板承托与邻近物品净空。

A155 用 `scripts/build_s003_entry_details.py -- --mirror-candidate <库外的 A155 目录>` 重跑。用 `scripts/check_s003_entry_mirror.py -- --glb assets/A155/A155.glb` 检查玻璃、暗轨、盲榫和缓冲垫。以 `-b house.blend` 打开正式工程运行同一检查脚本并传 `-- --render <目录>`，核对贴墙并输出玄关反射图。

A156 和 A157 通过 `scripts/build_s003_bathroom_basics.py` 分别传 `-- --brush-candidate <库外的 A156 目录>`、`-- --soap-candidate <库外的 A157 目录>` 生成。相应检查入口为 `scripts/check_s003_toothbrush.py` 和 `scripts/check_s003_soap_dish.py`，以 `-- --glb <正式 GLB>` 回导。以 `-b house.blend` 打开正式工程并向相同脚本传 `-- --render <目录>` 可复验台盆承托和出图。

A158 通过 `scripts/build_s003_bathroom_basics.py -- --towel-candidate <库外的 A158 目录>` 生成。用 `scripts/check_s003_hand_towel.py -- --glb <正式 GLB>` 复验曲杆和裁片。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 复验浴室北墙原位并出图。

A159 通过 `scripts/build_s003_bathroom_basics.py -- --paper-candidate <库外的 A159 目录>` 生成。用 `scripts/check_s003_paper_holder.py -- --glb <正式 GLB>` 复验承托与取卷。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 复验浴室原位及周边净空。

A030 用 `scripts/build_s003_entry_tote.py -- --candidate <库外的 A030 目录>` 生成。用 `scripts/check_s003_entry_tote.py -- --glb assets/A030/A030.glb` 核对开口、织带端头和棉衬。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 复核换鞋凳承托与实景。

A031 用 `scripts/build_s003_apron.py -- --candidate <库外的 A031 目录>` 生成。用 `scripts/check_s003_apron.py -- --glb assets/A031/A031.glb` 核对裁片和缝接。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 验证颈带落钩、周边净空并出图。

A160 通过 `scripts/build_s003_bathroom_basics.py -- --hamper-candidate <库外的 A160 目录>` 生成。用 `scripts/check_s003_canvas_hamper.py -- --glb assets/A160/A160.glb` 复验四个提带端头和棉衬底。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 验证篓底与地砖、邻柜和家电并出图。

A166 通过 `scripts/build_s003_lived_in.py -- --slipper-candidate <库外的 A166 目录>` 生成。用 `scripts/check_s003_felt_slippers.py -- --glb assets/A166/A166.glb` 复验鞋口及橡胶外底相对鞋床的高度。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 核对玄关落地并出图。

A209 用 `scripts/build_s003_daypack.py -- --candidate <库外的 A209 目录>` 生成。用 `scripts/check_s003_daypack.py -- --glb assets/A209/A209.glb` 复验拉链、前袋、提手及肩带。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 可复验换鞋凳承托和玄关实图。

A260 用 `scripts/build_s003_woven_basket.py -- --candidate <库外的 A260 目录>` 生成。用 `scripts/check_s003_woven_basket.py -- --glb assets/A260/A260.glb` 检查围篾、底板、把脚和针脚。以 `-b house.blend` 打开正式工程，向同一脚本传 `-- --render <目录>` 复验凳下落位及出图。

A290 用 `scripts/build_s003_hot_water_bottle.py -- --candidate <库外的 A290 目录>` 生成。对已有住宅传 `-- --fit-existing --source <输入工程> --output <另存工程>`，以实际被面坡度和最低净空重算落位。可加 `--candidate <库外的 A290 目录>` 试装。用 `scripts/check_asset_library.py -- --house house.blend A290` 检查正式库与链接，以 `scripts/render_s003_review.py` 的 `bedroom-knit-hot-water-bottle` 机位出图。

A168 通过 `scripts/build_s003_lived_in.py -- --cushion-candidate <库外的 A168 目录>` 生成。打开住宅后用 `scripts/check_s003_linen_cushion.py -- --render <目录>` 复验坐面与靠背承托并出图。更换靠垫或沙发几何后可加 `--settle` 重求接触位置，需要保存时再加 `--write`。平织 2K 材质由 `scripts/texture_s003_plain_weave.py` 为 A142 与 A168 生成。

A192 通过 `scripts/build_s003_window_plant.py -- --plant-candidate <库外的 A192 目录>` 生成。用 `scripts/check_s003_window_plant.py -- --glb assets/A192/A192.glb` 复核叶柄连接及叶片之间的交叠。以 `-b house.blend` 开正式工程，向同一脚本传 `-- --render <目录>` 核对北窗桌承托及相邻浇水壶净空并出图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_sink.py
```

## S003 餐厨日用炊具

从洗涤工位装配奶锅、砧板、沥水架和泵头瓶，输出阶段工程与三个实景镜头。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_kitchen_props.py
```

## S003 主卧阅读角

从餐厨日用阶段装配主卧的臂式床头灯和西窗罗马帘，渲染日光、床头近景及黄昏。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --python-exit-code 1 --python scripts/build_s003_bedroom_lighting.py
```

独立重跑阅读灯和罗马帘时，将候选输出到临时目录。原 `house.blend` 按同名相对集合读取正式件。

```powershell
$blender = '.tools/blender-5.2.3-windows-x64/blender.exe'
$reviewDir = Join-Path $env:TEMP 'house-bedroom-light-and-shade'
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bedroom_lighting.py -- --lamp-candidate "$reviewDir/A129"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/build_s003_bedroom_lighting.py -- --shade-candidate "$reviewDir/A130"
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --library $reviewDir A129 A130
```

从主卧照明阶段生成庭院和双坡屋盖，再装配餐区吊灯和版画。庭院默认使用已归档的 A131/A132 集合，`--plant-source` 可指定含官方两组 glTF 子目录的源目录。餐区需要 A136 印画原图。

已有碎石铺面的庭院可用 `scripts/build_s003_garden.py -- --source <输入工程> --output <同目录候选工程> --lawn-edge` 建立低草过渡，随后以 `garden-arrival` 和 `garden-northwest` 同机位对照。当前正式住宅已包含该草带。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 10 --factory-startup --python-exit-code 1 --python scripts/build_s003_garden.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 10 --factory-startup --python-exit-code 1 --python scripts/build_s003_dining_lighting.py
```

在已有庭院及原日光的工程上重跑照片远景时，将候选保存在输入工程的同目录，以延续相对资产路径。此命令适用于升级前的工程，正式 `house.blend` 已包含远景。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_s003_garden.py -- --source house-before-meadow.blend --output house-meadow-candidate.blend --meadow-backdrop
& .tools/blender-5.2.3-windows-x64/blender.exe -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- garden-arrival garden-northwest --device CUDA --texture-limit 1024 --width 1520 --samples 42
```
地面使用 Poly Haven 的 CC0 2K 材质，三组目录名与资源名一致。颜色图使用 sRGB，粗糙度与 OpenGL 法线图使用非颜色数据。[草地](https://polyhaven.com/a/grass_ground)、[落叶碎石](https://polyhaven.com/a/leaf_scattered_gravel)、[磨面混凝土](https://polyhaven.com/a/concrete_floor_worn_001)。

从餐区照明阶段接续制作墙挂厨具、布巾及餐桌器皿。正式资产验收脚本追加同名 BLEND 集合并在另一干净场景回导 GLB，输出实际尺寸、UV、打包图和两种格式的边界差。可选 `--house` 检查同批资产在住宅里实际链接，外观与使用仍按 [B 级标准](../assets/资产质量基准.md)查看渲染实图。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 10 --factory-startup --python-exit-code 1 --python scripts/build_s003_kitchen_everyday.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 10 --factory-startup --python-exit-code 1 --python scripts/build_s003_breakfast.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/breakfast/house.blend A104 A146 A147 A148
```

玄关及书架六件从餐桌阶段生成。独立 PBR 预览可用现有几何渲染入口保留材质。

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 10 --factory-startup --python-exit-code 1 --python scripts/build_s003_entry_details.py
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A150/A150.glb renders/library/A150.png --preserve-materials
```

卫浴、清洁、室内小物、餐厨设施和首款门窗依次从玄关阶段接续。以下命令重建资产和各阶段的住宅工程，去掉 `--build-only` 同时重渲房间。冰箱和门窗可以从回导后的对应铰轴检查开合。

```powershell
$blender = '.tools/blender-5.2.3-windows-x64/blender.exe'
foreach ($step in 'bathroom_basics', 'household_essentials', 'lived_in', 'major_daily_assets', 'reusable_openings', 'table_and_cleaning', 'counter_seating_and_doors', 'kitchen_modules', 'kitchen_small_appliances') {
    & $blender -b -t 10 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$step.py" -- --build-only
    if ($LASTEXITCODE -ne 0) { throw "生成 $step 失败" }
}
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A171/A171.glb renders/library/A171-open.png --preserve-materials --rotate-z '冰箱_1号门左铰轴' -94 --rotate-z '冰箱_2号门左铰轴' -94
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A184/A184.glb renders/library/A184-open.png --preserve-materials --rotate-z '入户门_内开铰轴' 90
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A185/A185.glb renders/library/A185-closed.png --preserve-materials --rotate-z '湿区门_外开铰轴' 90
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A189/A189.glb renders/library/A189-open.png --preserve-materials --rotate-z '微波炉_门左铰轴' -96
```

窗桌盆栽、卫浴日用品和家政熨烫依次从小家电阶段接续。各脚本默认渲染对应安装实景，使用 `--build-only` 可仅更新模型及装配。壁挂熨衣板的默认工程为收拢态，展开图在渲染前临时追加资产并转动三个轴，工程重开后保留收拢状态。

```powershell
foreach ($step in 'window_plant', 'bathroom_accessories', 'utility_ironing') {
    & $blender -b -t 10 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$step.py" -- --build-only
    if ($LASTEXITCODE -ne 0) { throw "生成 $step 失败" }
}
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/utility-ironing/house.blend A192 A193 A194 A195 A196 A197
```

A198–A209 从家政熨烫阶段接续，依次归档家用设备、日用配件、柜下洗碗机、烹饪与计量工具及玄关双肩包。洗碗机保存为闭门状态。`--render-only` 重开洗碗机工程渲染关门和下翻门、拉出下篮两图。

```powershell
foreach ($step in 'home_devices', 'fixture_details', 'dishwasher', 'cooking_tools', 'daypack') {
    & $blender -b -t 10 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$step.py" -- --build-only
    if ($LASTEXITCODE -ne 0) { throw "生成 $step 失败" }
}
$assets = 198..209 | ForEach-Object { "A$_" }
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend $assets
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A205/A205.glb renders/library/A205-open.png --preserve-materials --rotate-x '洗碗机_门下翻轴' 90 --translate-y '洗碗机_下篮伸出轴' -0.235
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA
```

A210–A236 从双肩包阶段接续，依次生成厨房收纳、卫浴日用品、玄关与家政工具、家用设备、收纳护理及备餐清洁资产。对应阶段工程保存在 `stages/S003/`，相机名可在阶段脚本的落位表中查到。`--prefix ''` 会使用入库实景的文件名。

```powershell
foreach ($step in 'kitchen_storage', 'bathroom_daily', 'entry_utility_items', 'home_essentials', 'storage_and_care', 'preparation_and_maintenance') {
    & $blender -b -t 8 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$step.py" -- --build-only
    if ($LASTEXITCODE -ne 0) { throw "生成 $step 失败" }
}
$assets = 210..236 | ForEach-Object { "A$_" }
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend $assets
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1200 --samples 36 kitchen-balloon-whisk kitchen-box-grater utility-trigger-spray bathroom-plunger living-television
```

A237–A249 从备餐与清洁阶段接续，制作梳洗、便捷备料、送风与温控、称重、磨刀及玄关收伞的首款。阶段输出分别在 `stages/S003/grooming-and-ventilation/`、`stages/S003/household-climate/` 和 `stages/S003/small-daily-fixtures/`。

```powershell
foreach ($step in 'grooming_and_ventilation', 'household_climate', 'small_daily_fixtures') {
    & $blender -b -t 8 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$step.py" -- --build-only
    if ($LASTEXITCODE -ne 0) { throw "生成 $step 失败" }
}
$assets = 237..249 | ForEach-Object { "A$_" }
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house house.blend $assets
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1200 --samples 36 bathroom-personal-scale kitchen-knife-sharpener entry-umbrella-stand
```

A250–A252 从 `small-daily-fixtures` 接续，生成炖锅、封口夹和笔记本电脑的 BLEND、GLB、搪瓷贴图及阶段工程。

```powershell
& $blender -b -t 8 --factory-startup --python-exit-code 1 --python scripts/build_s003_pantry_and_window_desk.py -- --build-only
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/pantry-and-window-desk/house.blend A250 A251 A252
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1400 --samples 32 kitchen-enamel-braiser kitchen-food-bag-clip dining-window-laptop
```

A253–A254 在 `pantry-and-window-desk` 基础上制作扭簧晾衣夹及无线鼠标。

```powershell
& $blender -b -t 8 --factory-startup --python-exit-code 1 --python scripts/build_s003_laundry_and_desk.py
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/laundry-and-desk/house.blend A253 A254
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1250 --samples 32 utility-clothespin dining-window-mouse
```

A255–A256 在 `laundry-and-desk` 基础上制作圆珠笔和长柄簸箕。

```powershell
& $blender -b -t 8 --factory-startup --python-exit-code 1 --python scripts/build_s003_writing_and_floor_care.py
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/writing-and-floor-care/house.blend A255 A256
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1350 --samples 32 dining-window-ballpoint utility-long-handled-dustpan
```

A257 从 `writing-and-floor-care` 接续，制作合盖并收拢拉杆的硬壳登机箱。

```powershell
& $blender -b -t 8 --factory-startup --python-exit-code 1 --python scripts/build_s003_travel_storage.py
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house stages/S003/travel-storage/house.blend A257
& $blender -b house.blend --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1350 --samples 32 bedroom-carry-on
```

A258–A265 从 `travel-storage` 接续，依次重跑下列四个阶段。各阶段保存住宅副本，并写出独立的 BLEND、GLB 及适用的 2K 贴图。

```powershell
$builds = 'daily_carry_and_table', 'woven_basket', 'desk_and_tabletop', 'reading_and_hydration'
foreach ($build in $builds) {
    & $blender -b -t 8 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$build.py"
    if ($LASTEXITCODE -ne 0) { throw "生成 $build 失败" }
}
$project = 'stages/S003/reading-and-hydration/house.blend'
$assets = 258..265 | ForEach-Object { "A$_" }
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project $assets
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 4.6 8.2 6.99 9.8 dining-window-clipboard dining-watering-can dining-reading-glasses
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 0 4.6 4.1 9.8 living-stoneware-vase
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 6.7 7.5 9.82 9.82 kitchen-oak-trivet kitchen-enamel-braiser
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 7.02 1.25 9.8 3.7 entry-insulated-bottle
& $blender -b --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A265/A265.glb renders/library/A265-open.png --preserve-materials --view rear --translate-z '水瓶_旋盖装配轴心' 0.048
```

住宅渲染在内存中共用内容、色彩空间及 Alpha 解释相同的贴图引用。`--focus-zone` 适用于单件实景验收，在指定世界坐标矩形内保留房间、材质、光照及相交的资产实例。平面和整屋渲染使用完整场景。

A266–A268 从 `reading-and-hydration` 接续，制作防粘饭勺、台式厨房擦手纸卷架和胶带座。

```powershell
& $blender -b -t 8 --factory-startup --python-exit-code 1 --python scripts/build_s003_serving_and_stationery.py
$project = 'stages/S003/serving-and-stationery/house.blend'
& $blender -b --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A266 A267 A268
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 8.75 6.28 9.82 7.5 kitchen-rice-paddle
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 6.7 7.5 9.82 9.82 kitchen-paper-towel
& $blender -b --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 5.6 8.2 6.99 9.82 dining-tape-dispenser
```

A269–A271 从 `serving-and-stationery` 接续，制作玻璃量杯、订书机和手动柑橘榨汁器。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_measuring_and_fastening.py
$project = 'stages/S003/measuring-and-fastening/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A269 A270 A271
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 40 --focus-zone 6.7 7.7 9.82 9.82 kitchen-measuring-jug kitchen-citrus-juicer
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --prefix '' --width 1320 --samples 36 --focus-zone 5.40 8.8 7 9.82 dining-window-stapler
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A270/A270.glb renders/library/A270-open.png --preserve-materials --rotate-x '订书机_压柄轴心' -42
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A271/A271.glb renders/library/A271-lifted-refined.png --preserve-materials --translate-z '柑橘榨汁器_滤件提取轴' 0.044
```

A272–A276 从 `measuring-and-fastening` 接续，先制作咖啡器具、洗衣网袋与充电线，再从 `brewing-and-care` 制作工作照明和便签。住宅的工作灯另有矩形光源，独立模型的扩散罩保留 PBR 发光参数。

```powershell
foreach ($build in 'brewing_and_care', 'task_light_and_notes') {
    & $blender -b -t 4 --factory-startup --python-exit-code 1 --python "scripts/build_s003_$build.py"
    if ($LASTEXITCODE -ne 0) { throw "生成 $build 失败" }
}
$project = 'stages/S003/task-light-and-notes/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A272 A273 A274 A275 A276
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 38 --focus-zone 5.35 8.55 9.82 9.82 kitchen-shelf-task-light dining-window-memo-pad
```

A277–A281 从 `task-light-and-notes` 接续。烤盘和冷却架分别导出，住宅用两个独立链接复核套放和承托。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_baking_and_serving.py
$project = 'stages/S003/baking-and-serving/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A277 A278 A279 A280 A281
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 8.05 9.00 9.69 9.80 kitchen-rolling-pin kitchen-stone-mortar kitchen-winged-corkscrew
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 9.05 4.73 9.80 5.91 kitchen-baking-sheet-and-rack
```

A282–A284 从 `baking-and-serving` 接续。漏斗在住宅内倒扣，独立模型保留注液方向。刮板和计时器各有独立的工作面与承托结构。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_kitchen_prep_tools.py
$project = 'stages/S003/kitchen-prep-tools/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A282 A283 A284
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 7.15 8.74 8.45 9.80 kitchen-filling-funnel
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 8.85 5.58 9.80 7.84 kitchen-bench-scraper kitchen-counter-timer
```

A285–A287 从 `kitchen-prep-tools` 接续。卷尺与螺丝批落在折叠台上，门挡按实际家政门底和走廊地板确定位置。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_household_tools.py
$project = 'stages/S003/household-tools/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A285 A286 A287
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 4.58 2.45 6.14 4.05 utility-tape-measure utility-phillips-screwdriver
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 4.96 3.53 6.88 5.4 utility-rubber-doorstop
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A285/A285.glb renders/library/A285-markings.png --preserve-materials --view top --focus 0 -0.071 0.010 --ortho-scale 0.105
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A286/A286.glb renders/library/A286-tip.png --preserve-materials --view front --focus 0.099 0 0.003 --ortho-scale 0.035
```

A288–A290 依次从 `household-tools` 接续。眼罩平放于床头柜开放层，挂历钉在玄关侧墙，热水袋按主卧薄被表面确定落位高度。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_sleep_mask.py
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_wall_calendar.py
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_hot_water_bottle.py
$project = 'stages/S003/quilt-hot-water-bottle/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A288 A289 A290
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 0.22 0.51 1.08 1.60 bedroom-ink-sleep-mask
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 42 --focus-zone 6.85 1.46 8.75 3.80 entry-wall-calendar
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A289/A289.glb renders/library/A289-binding.png --preserve-materials --view front --focus 0 -0.009 0.308 --ortho-scale 0.088
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 42 --focus-zone 0.22 0.26 3.8 3.95 bedroom-knit-hot-water-bottle
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A290/A290.glb renders/library/A290-cuff.png --preserve-materials --view rear --focus 0 0.114 0.026 --ortho-scale 0.080
```

A291 从 `quilt-hot-water-bottle` 接续，冲孔篮坐在翻面的接滴盖上，整组落在餐桌裸露木面。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_tea_infuser.py
$project = 'stages/S003/dining-tea-infuser/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A291
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 40 --focus-zone 4.70 5.55 7.92 8.85 dining-tea-infuser
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A291/A291.glb renders/library/A291-perforations.png --preserve-materials --view rear --focus 0 0.005 0.039 --ortho-scale 0.136
```

A292 从 `dining-tea-infuser` 接续，落在玄关衣帽柜开放层板。隔片是独立件，可沿前后导筋换挡。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_open_organizer.py
$project = 'stages/S003/entry-open-organizer/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A292
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 40 --focus-zone 6.85 1.46 9.78 4.10 entry-open-organizer
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A292/A292.glb renders/library/A292-interior.png --preserve-materials --view front --focus 0 0 0.052 --ortho-scale 0.380
```

A293 从 `entry-open-organizer` 接续，按实际冷藏门表面定位，安装原点在磁座背面。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_magnetic_memo_clip.py
$project = 'stages/S003/refrigerator-memo-clip/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A293
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 40 --focus-zone 2.92 7.15 6.24 9.89 kitchen-magnetic-memo-clip
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A293/A293.glb renders/library/A293-hinge.png --preserve-materials --view side --focus 0 -0.011 0.000 --ortho-scale 0.061
```

A294 从 `refrigerator-memo-clip` 接续，原点在背面安装平面与柜底交接处。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_kitchen_wall_cabinet.py
$project = 'stages/S003/kitchen-wall-cabinet/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A294
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1440 --samples 40 --focus-zone 7.50 7.55 9.92 9.89 kitchen-wall-cabinet
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A294/A294.glb renders/library/A294-open.png --preserve-materials --view front --rotate-z '厨用吊柜_柜门垂直转轴' -93 --focus 0 -0.405 0.325 --ortho-scale 1.03
```

A295 从 `kitchen-wall-cabinet` 接续，用台面射线命中点确定两处支承标高。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_pastry_brush.py
$project = 'stages/S003/kitchen-pastry-brush/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A295
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 8.85 8.27 9.92 9.53 kitchen-pastry-brush
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A295/A295.glb renders/library/A295.png --preserve-materials --view rear --focus 0 -0.010 0.010 --ortho-scale 0.23
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A295/A295.glb renders/library/A295-bottom.png --preserve-materials --view bottom --focus 0 -0.010 0.010 --ortho-scale 0.24
```

A296 从 `kitchen-pastry-brush` 接续，定位到 A183 窗桌，并把已装配的 A254 鼠标移到织面。

```powershell
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/build_s003_mouse_mat.py
$project = 'stages/S003/dining-mouse-mat/house.blend'
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/check_asset_library.py -- --house $project A254 A296
& $blender -b -t 4 --factory-startup $project --python-exit-code 1 --python scripts/render_s003_review.py -- --device CUDA --prefix '' --width 1320 --samples 36 --focus-zone 5.48 8.80 6.79 9.86 dining-window-mouse-mat
& $blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_geometry_check.py -- assets/A296/A296.glb renders/library/A296-edge.png --preserve-materials --view front --focus 0.087 -0.105 0.002 --ortho-scale 0.077
```

## 多视角渲染预览（可选，不影响正式画质）

已有 Tripo GLB 的材质对照可使用：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b -t 4 --factory-startup --python-exit-code 1 --python scripts/render_tripo_views.py -- tripo/outputs/reading-chair/tripo-original.glb tripo/outputs/reading-chair/material-diagnostic material-diagnostic
```

该模式先渲染原材质，再仅将粗糙度替换为常数 0.5，恢复原粗糙度连接后断开 Normal，最后再替换 Base Color 为中性色；金属度始终保持原样。不同结果用于缩小排查范围，不证明 UV、贴图或去光的单一根因；不会修改输入 GLB。输出目录若已有同名结果会被覆盖，应为新的试验指定独立目录。省略最后一个参数时沿用原来的五向渲染。

当需要同时比较正面、背面、侧面和近景等多张 Blender 渲染图时，优先用仓库自带的 `scripts/preview_views.py` 生成**一张小型联系表**，再把联系表提供给 Codex 查看。这样避免同一轮直接输入四五张完整PNG，减少长会话的历史图片负载。

在项目根目录执行（本机已安装 Pillow 的 Python 位于 `D:\Python\python.exe`）：

```powershell
& D:\Python\python.exe scripts\preview_views.py "stages\S002\A031-study\reconstructed-v2-views"
```

脚本输出生成的 JPEG 文件路径，位置为 `.tools/view-previews/`（Git 已忽略）。支持读取**指定目录中**的 PNG/JPG/WebP，按 `front/back/left/right/top/close` 优先排序、带标签排列；输入图有更新时重新生成。再次查看同一批未修改图片可直接复用预览。在其他环境中可用已安装 Pillow 的 Python 调用，无需依赖 Blender，也不要求修改 Magpie 或 Codex 设置。

**质量边界**：此工具仅供总览；不修改原始渲染图、2K/4K贴图、模型或Blender工程。需要检查织纹、缝合、拓扑、UV/PBR或真实成品验收时，照常打开对应原始图片/必要的局部放大，绝不能把联系表当作最终质量验收。工具可选，不应拖慢建模与生产。

单张高清渲染图也可以用同一脚本生成较轻的JPEG预览；需局部像素级核对时使用无缩放、无损PNG裁切，参数为原图中的左上角XY坐标和宽高（像素）。裁切不修改原图：

```powershell
& D:\Python\python.exe scripts\preview_views.py tripo\outputs\reading-chair\views\close.png
& D:\Python\python.exe scripts\preview_views.py tripo\outputs\reading-chair\views\close.png --crop 180 160 512 512
```

图片生成工具可能把完整新图直接返回给Codex会话，**该脚本无法拦截或消除已经返回的图片数据**。需要Images 2.6时继续使用，但应按必要角度分阶段生成、及时保存原始参考图；后续反复核对优先用联系表/单张轻量预览/针对性裁切，避免重复打开同一张整图。对于工具/网页/命令的大量文本输出，先用精准搜索与限量摘要定位，再按需读取局部，不将全部日志和重复全文带入长会话。若经过较大阶段积累，先把关键进展、路径、当前阻断与下一步写入HANDOFF.md、REPORT.md、tripo/WORK_LOG.md并核对Git状态，再使用Codex官方压缩功能；不得直接裁剪、修改或删除会话数据库和原始证据。

### 整条图像制作链的低负载查看方式（已实测）

除原先的单目录联系表、单张高保真JPEG预览和无损原像素裁切，现在还可直接处理 Codex 已落盘生图、跨目录多来源参考与前后版本对比。以下均从项目根目录运行；请把 `<实际会话ID>` 改为当前 Codex 正式会话ID：

```powershell
# Images 2.6自动保存过的原始生图：只读最新6张，输出一张联系表；原图不复制不修改
& D:\Python\python.exe scripts\preview_views.py "$env:USERPROFILE\.codex\generated_images\<实际会话ID>" --newest 6

# 8-12张或更多参考图：同一目录自动每6张一页；最多24张，避免单次大量回传
& D:\Python\python.exe scripts\preview_views.py references\reading-chair

# 参考图分布在不同目录：选入同一分批联系表，无需复制源文件
& D:\Python\python.exe scripts\preview_views.py --files references\reading-chair\front-candidate.png tripo\outputs\reading-chair\views\left.png

# 旧版与新版的相同视角严格成对比较；有缺失视角则报错，绝不悄悄跳过
& D:\Python\python.exe scripts\preview_views.py stages\S002\A031-study\reconstructed-views --compare stages\S002\A031-study\reconstructed-v2-views

# 在同一原像素坐标处无损并排查看两个文件，RGB/RGBA像素和alpha都原样保留
& D:\Python\python.exe scripts\preview_views.py tripo\outputs\A030\material-diagnostic\original.png --compare tripo\outputs\A030\material-diagnostic\without-normal.png --crop 150 160 512 512
```

所有预览仍只生成在Git忽略的 `.tools/view-previews/`，每张联系表旁附有同名 `.json`，记录各格对应的**原始完整路径、尺寸及位置**，供Codex在发现问题时精准回到高清原件。多图自动分页，单页最多6张；前后对照单页最多3组。变更输入后缓存失效，生成时原子写入以避免留下半张损坏图片。缓存只是查看证据，不可作为Tripo正式输入、UV/PBR数值判断或最终验收替代品。8/16位材质通道请查看原始数值贴图，16位不允许伪装成8位“像素无损”并排图。

**生产顺序**：多源高质量原始参考图完整保存 → 用本工具选择/核对视角一致性 → 用真正的原图生成/上传Tripo（而非轻量JPEG）→ Blender保留GLB、2K/4K PBR与正式渲染 → 小联系表查看形体 → 必要时单张高保真预览/无损ROI/原图定位缺陷 → 使用本工具严格成对对比修复前后 → **只按原图、模型、UV/PBR和真实房间近景做最终验收**。质检不能因为缩图看不清就宣布通过。

回归命令：`D:\Python\python.exe scripts\test_preview_views.py -v`。已运行的测试、压缩数据、已知限制与交接留痕参见 `scripts/IMAGE_PREVIEW_QUALITY.md`、`tripo/WORK_LOG.md`。

## 三维生成环境

已验证的环境为 WSL Ubuntu、Python 3.11、PyTorch 2.6.0+cu124，完整包版本见 `requirements-hunyuan-linux.txt`；Hunyuan3D-2 代码版本及官方权重修订见 `REPORT.md`。从项目根目录用 `bash scripts/run_hunyuan.sh shape 输入图片 输出.glb` 启动形状生成，或用 `bash scripts/run_hunyuan.sh texture 网格.glb 参考.png 输出.glb` 启动纹理试验。入口在 Python 启动前设置项目内 OpenGL 库路径，并默认使用项目内模型与缓存；`HY3DGEN_MODELS` 和 `HF_HOME` 可覆盖默认值。形状生成只输出几何。

纹理试验需要 CUDA 编译器、GCC、CPU/GPU 扩展、`libOpenGL.so.0`、官方权重和足够内存。当前构建环境位于 WSL 的 `~/.cache/house-building-mamba/cuda-build`，不随项目自动迁移；可用 `HOUSE_CUDA_BUILD` 指向等价环境，并执行 `bash scripts/build_texture_extensions.sh` 编译。`check_texture_extensions.py` 使用 GPU 三角形验证光栅器。`hunyuan_texture_smoke.py 网格.glb 参考.png 输出.glb` 使用 CPU 内存卸载生成颜色纹理；它不是完整 PBR 管线。环境安装记录、权重校验及未完成事项见 `REPORT.md`。
