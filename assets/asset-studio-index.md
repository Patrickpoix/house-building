# 独立资产工作室 · 本地资产索引

## Lune-P01｜麦芽色人字纹软墩

- 最新本地版：`assets/Studio/Lune-P01/r02/`。落地中心为原点，Z 向上；外廓约 638 × 492 × 395 mm。BLEND 和 GLB 均只含资产，摄影棚和灯光不入库。
- 结构：16 道等弧宽收缝、椭圆弧肩、双包扣局部收褶、织物包芯、384 针立体明线、内退底座和四个毡垫。收褶为按受力位置控制的曲面，不是布料动力学结果。
- 面料：经纬纱间距 1.05 mm，每 16 根经线换向，134.4 mm 平铺。复用原贴图写入器；由同一交织高度场生成 2048² 底色、粗糙度、切线法线；金属度 0。细绒以着色器模拟，不含独立毛发。
- 对照：[Muuto Five Pouf](https://www.muuto.com/product/Five-Pouf) 的包覆支撑和软硬轮廓对比、[Kvadrat 羊毛织物](https://www.kvadrat.dk/en/our-wool/products) 的混色织造启发。自行设计长椭圆轮廓、拉扣与分缝。未使用厂商模型、照片贴图或扫描数据。
- 首轮在转肩、扣边出现沿投影轴拉长的纱线。第二轮用截面弧长展开肩部和包扣，保留面中央的布纹方向；包芯单独按周长分配 UV。明线线端三角化，消除 GLB 切线导出警告。
- 复核：Blender 5.2.3 LTS，Cycles OptiX。重开 BLEND、回导 GLB 后各有 10 个封闭网格，均有 UV，无非流形边、零面积面或负体积。BLEND 贴图打包，GLB 图片内嵌。整体、背侧和顶面缩览，另查明线和两种材料交界的 540 像素局部、包扣的 480 像素局部。摄影棚可独立复用；未装入住宅，不计入整屋验收。

### 重建

从仓库根运行，使用尚未占用的修订号。资产目录内自动创建本地忽略标记，模型、贴图、审计 JSON 和渲染不随文本同步。生产脚本拒绝覆盖已有修订；以下使用 r03 作为示例。

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lune.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lune-P01 r03 blend 2048 64 front reverse pull plan
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lune-P01 r03 glb 1920 48 front seam
```

建议先看 `blend-front-2048.png`、`blend-reverse-2048.png`、`blend-pull-2048.png` 和 `glb-seam-1920.png`。正式背侧用抬高机位的 BLEND 图，旧机位 GLB 图顶缘可见摄影棚地平线，留作技术对照。

## Orbifolia-B01｜圆叶竹芋与白陶盆

- 最新本地版：`assets/Studio/Orbifolia-B01/r04/`。外廓约 591 × 597 × 582 mm；原点在盆底中心。植物 14 叶，含下层幼叶与中心一片卷生叶，配分体陶盆、露胎足和基质。
- 参考：[Kew 接受名](https://powo.science.kew.org/taxon/60461168-2)、[RHS 物种页](https://www.rhs.org.uk/plants/357191/goeppertia-orbifolia/details) 和 [RHS 属级栽培资料](https://www.rhs.org.uk/plants/calathea)。按本种银绿色叶背和横向浅银条带设计，未套用其他竹芋的红背。尺寸、斑纹和叶序是原创室内栽培个体的取值，并非实测标本。
- 沿中脉积分弯角，截面表现卷展、起伏和薄叶缘。叶面与叶背分色，纹理和几何起伏共用侧脉坐标。内嵌 2048² 正反面底色、切线法线和粗糙度。BLEND 有轻微次表面散射，GLB 以双面几何及分色近似，不保证不同查看器下透光一致。
- r02 的叶序偏空、银带机械。r03 补下层叶和卷叶，复查发现一处卷叶未接柄及两组叶柄相交。r04 将各圈叶柄错开、延长卷叶接点并增加脉间色素层次。BLEND 重开及 GLB 回导都确认 14 个叶柄接到各自叶片和基质，无异叶穿插或叶柄互穿。
- 两格式各 32 个网格。GLB 的 510 粒基质因分面法线拆为逐面顶点；仅在独立检查副本上按 10⁻⁹ m 合并重合点，18,360 个分裂角点对应 4,080 个位置，复核无开边、无零面积面。原模型、法线和渲染未做焊接修改。
- 检查全株正反面、俯视、卷叶和叶脉，另查实渲中叶柄与叶背衔接、主脉侧脉的 510–530 像素局部。逆光视角用于检查叶背接点，部分叶缘被相邻叶遮挡。独立资产，不改已有住宅或 A192 豆瓣绿。

从仓库根运行。使用新的修订号，已有文件和旧轮次留在原位置。

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/orbifolia.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Orbifolia-B01 r05 blend 1920 48 opposite crown scroll
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Orbifolia-B01 r05 glb 1920 48 foliage backlit vein
```

## Meridian-I01｜平背机械百分表

- 最新本地版：`assets/Studio/Meridian-I01/r03/`。58 mm 外圈、50 mm 表盘印刷域、约 110 mm 轴向长度，平背落地，表面朝上。图形为手写矢量路径栅格化，未使用商标、厂商模型或外部字体。
- [Mahr 810 A](https://metrology.mahr.com/ja/%E8%A3%BD%E5%93%81/article/4311050-810-a-messuhr-10-mm---001-mm/) 参考外廓比例和分度；[Mitutoyo 2046AB-11](https://dev.pim.mitutoyo.com/products/small-tool-instruments-and-data-management/indicators/dial-indicators/ansi-agd-type-metric-dial-indicator-series-2/) 参考平背与硬质测头。自主设计石墨色滚花外圈、香槟铜锁钮和副表盘；不宣称实物计量精度、内部机芯或行业认证。
- 主盘 100 格，每格 0.01 mm，每圈 1 mm。r01 量程标注被零位指针遮挡，r02 移到右上方；r03 的副盘用 11 个位置标 0–10，末端留空。10 mm 和 0 mm 主针均指零，副针不再重合。脚本在 0、0.01、0.99、1、2.37、9.99、10 mm 校验双针与柱塞传动，拒绝低于 0 或高于 10 mm 的输入。导出的交付姿态为零位，不是交互式仪表。
- 独立表镜、嵌圈、156 槽滚花、锁钮、密封圈、套筒、滑杆和测头；2K 印刷底色、切线法线及粗糙度随文件打包。BLEND 和 GLB 各 28 个网格；复查读数、细刻线、表镜、滚花和测头。重开模型后按实际变换核对：9.99 → 10.00 mm 主针前进一格、回零，副针落在 10；满量程测头套与防尘圈还剩 1.55 mm，主轴帽到表镜底面净距 0.79 mm。局部几何只表达外观与可见配合，不替代制造图。

从仓库根运行，修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/meridian.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Meridian-I01 r04 glb 1920 44 print gauge lock
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Meridian-I01 r04 blend 1920 44 scale bezel contact
```

## Arc-S01｜鞍革悬挂躺椅

- 最新本地版：`assets/Studio/Arc-S01/r02/`。外廓约 716 × 741 × 822 mm。两根横杆间的连续皮面与钢制雪橇架独立设计，保持原有阅读椅和沙发不变。按未加载状态成形，非人体承载仿真，不宣称结构安全或适合实物生产。
- [Fredericia](https://www.fredericia.com/product/the-spanish-chair-2226-222620750501) 用于对照鞍革承托及多层皮面连接；[Cuero](https://www.cuerodesign.com/products/leather-butterfly-chair/) 用于对照金属骨架悬挂及皮革张力。未使用厂商文件、木扶手、交叉蝶形架或既有商品轮廓。
- 以横杆圆心和 16 mm 半径迭代求中性面切点。按弧长采样，包覆段和自由段相切，中性线全长约 1,008 mm。再作横向收分、坐面下沉和端部受力褶，沿两侧布置双道实体明线。鞍革正面、背面和封边分别着色；2K 粒面底色、粗糙度和法线由同一组皮纹谷线及细孔生成。r02 收敛了正面的镜面高光和涂层反射。
- 两格式复验：31 个独立网格，四个脚垫接地且连接侧架，两根横杆分别连接两侧，后撑两端相接，12 枚铆钉同时接入皮面及相应横杆，侧架未切入皮面。首轮整图裁脚及低角度地平线已通过调整镜头和临时弧形背景解决。以全椅、侧向、背部、鞍缝和包杆固定处判断，临时摄影棚不写入资产。背光或极浅掠射时，皮面显得比正视角浅；微距可见较规整的粒面分区，不能等同于实物扫描。

从仓库根运行，修订号必须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/arc.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Arc-S01 r03 blend 1920 44 sling fold profile
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Arc-S01 r03 glb 1920 44 back stud
```

## Tide-L01｜折纸手提灯

- 最新本地版：`assets/Studio/Tide-L01/r01/`。外廓约 182 × 182 × 299 mm。关灯版 `Tide-L01` 及开灯版 `Tide-L01-on` 均有 BLEND 和 GLB。便携状态使用内置电池和底部两枚充电座触点，不挂固定电缆，不含充电座或市电部件。
- [LE KLINT 26](https://www.leklint.com/products/le-klint-26) 用于研究纸褶和柔和光色。自行设计带微扭的鼓腹轮廓、橄榄金属底盖及拱形提梁。44 道褶，按未倒圆前的 6.841 mm 等宽折面反求峰谷位置，再用局部二次曲线收圆；纸厚 0.44 mm。纤维、纸浆和收口明暗均程序生成。形态研究，不是可直接裁纸生产的折线展开图。
- 4 份文件各 17 个封闭网格，纸面无自交，同格式开关灯顶点位置最大差为零。上下扣圈、内柱、提梁、触点及旋钮复核接合。摄影棚另加于本地复验过程，未打包相机、场地或摄影灯。
- 可见亮度为纸面辐射近似，非实测透射率。开灯 GLB 带 [KHR_materials_emissive_strength](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_emissive_strength/README.md)：纸面 1.48，内柱 2.10；不含独立点光源。纸罩自身发亮和地面被间接照亮是两项不同效果。后者取决于查看器的间接光支持，不能以 Cycles 回导结果承诺实时查看器也有光晕。

- 1920 × 1440 复核：两格式各两档整体；BLEND 另有 `blend-pleat-1920.png` 和 `blend-socket-1920.png`，GLB 回导另有 `glb-on-pleat-1920.png`。纸纤维在关灯掠光下最显眼，开灯时对比变低，仍能读出褶面转折。不是纸浆透光的物理仿真。

### 固定机位暗光对照

同一摄影棚、曝光、1040 × 780、34 采样，在输出图像上取平均编码亮度（0–255，RGB 权重 0.2126 / 0.7152 / 0.0722），不是光照度或光通量。像素方框以左上为原点，右下不含。

| 区域 | BLEND 关 → 开 | GLB 回导关 → 开 |
| --- | ---: | ---: |
| 纸面 (465,331)–(575,453) | 20.87 → 169.84 | 21.63 → 167.52 |
| 近地 (654,515)–(736,581) | 17.04 → 46.44 | 17.19 → 43.66 |
| 远地 (862,560)–(945,632) | 27.57 → 36.43 | 27.59 → 35.79 |

从仓库根运行，修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/tide.py -- r02
foreach ($state in @('Tide-L01','Tide-L01-on')) {
    foreach ($format in @('blend','glb')) {
        & $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- $state r02 $format 1040 34 halo
        & $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- $state r02 $format 1920 40 lantern
    }
}
```

## Estuary-T01｜河口蓝双股穗羊毛披毯

- 最新本地版：`assets/Studio/Estuary-T01/r06/`。未折主体约 146 × 167 cm，两端各约 8.6 cm 穗。参考 [Avoca 毛毯](https://avoca.com/collections/avoca-lambswool-throws/products/miners-spectrum-double-sided-lambswool-throw) 的尺寸级别与斜纹质感、[Ashford 收穗教程](https://www.ashford.co.nz/booklet/learn-to-fringe-twist.pdf) 的两股反捻与半毡化收尾，未采用厂商图案或素材。
- 单片实体横向对折后沿长度方向来回折成六层，转弯处按中性线半径及内外层偏移嵌套；波纹、松垂和角部抬升共用同一连续形变。颜色和粗糙度 4096²，按展平经纬坐标生成。第二套 UV 用 2048² 细法线按 8 × 9 重复，每格 108 × 112 根经纬，与 864 × 1008 整体组织对齐；线穗另有 1024² 双色图和细捻法线。穗上短绒为 8181 根稀疏几何纤维，非全毯毛发模拟。
- 两端各 146 束，每束两股。相对的股线沿螺旋同步旋转，避免转弯时彼此切入。复核毯体自交、股线间穿插、穗根接合和支承面间距，以及 GLB 回导后的整件、折返和股线近景。折叠外包约 773 × 742 × 61 mm，包含两端穗。

- 为避免 GLB 回导后纺织面料明显漂白，[绒光颜色](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md) 在两格式中都直接保存强度，主布为线性 RGB (0.125, 0.125, 0.125)，不再依赖额外乘数。固定机位 1920 × 1440、48 采样，取 (315,240) 至 (1590,1210) 半开框，两格式每通道平均绝对差由 12.10 降至 0.02（量程 0–255）。位置、拓扑、法线、UV 和图片未变；重导只有 6 个切线标量另有不超过 0.000101 的浮点差异。这是同一 Cycles 环境内的复核，不代表所有实时引擎。

从仓库根运行，修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/estuary.py -- r07
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Estuary-T01 r07 blend 1920 48 throw border nap
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Estuary-T01 r07 glb 1920 48 throw return ply
```

## 绒光复核｜仅更新以下 GLB

以下文件优先于各条目早期 GLB。BLEND、贴图和原始渲染仍在原目录，不改、不迁移。新目录位于 `assets/Studio/`，附 GLB 回导复核图。

| 资产 | 主文件目录 | 新 GLB 目录 | 机位 | 相对 BLEND 的 RGB 平均绝对差，原 → 新 |
| --- | --- | --- | --- | ---: |
| Arc-S01 | r02 | r03 | sling | 8.742 → 0.005 |
| Lune-P01 | r02 | r03 | front | 6.531 → 0.010 |
| Tide-L01 | r01 | r02 | lantern | 1.893 → 0.006 |
| Tide-L01-on | 同上 | 同上 | lantern | 0.686 → 0.006 |

Blender 5.2.3 Cycles 同一灯光和机位，704 × 528、20 采样，左上原点，取 (180,105) 至 (527,430) 半开框，量程 0–255。皮革和面料原先掠射偏白，纸罩侧褶带白边，亮灯态差异较小，随关灯态同步保持同一纸材。只改已有静态 `sheenColorFactor`；核验其余 JSON 等价，含几何和贴图的 BIN 逐字节不变。不是其他渲染器的色准保证。

在仓库根调用 `scripts/asset_studio/sheen_parity.py`，参数为资产名、源目录号、未占用的目标目录号，可追加同名亮灯态。例如：

```powershell
& .tools/blender-5.2.3-windows-x64/blender.exe -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/sheen_parity.py -- Tide-L01 r01 r03 Tide-L01-on
```

## Silex-O01｜折叠式口袋放大镜

- 本地 `assets/Studio/Silex-O01/r01/`。展开外廓约 92.01 × 39.04 × 12.85 mm。两片酒红漆面护板、旋纹月相嵌线、金属转架、滚花镜筒和双凸镜。参考 [Eschenbach 金属折叠镜](https://www.eschenbach-vision.com/de-DE/produkte/einschlaglupen-aus-metall) 的器物类型，自行设计尺寸与图案，非厂商型号。
- `Swivel / open 0 closed 180` 节点绕世界 Z 轴旋转，带动 9 个零件。分别对 BLEND 和回导 GLB 每 15° 检查一次 0–180°，活动件与固定件均未相交。转轴与内孔最小径向余量约 0.053 mm；垫片对转架轴向余量 0.050 mm，护板对转件和玻璃分别约 0.46 和 1.68 mm。绕 Z 旋转不改变这组轴向范围或径向包络。以上是几何间隙，不是制造公差或耐磨测试。
- 直径 30 mm，中心厚 5.64 mm，表面曲率半径 ±64 mm，折射率参考 [SCHOTT N-BK7](https://media.schott.com/api/public/content/5a407c766ca04bb19392e41efdcbd549?v=6a265694#page=1) 的 1.5168。几何光学近轴有效焦距约 62.86 mm。正交相机下，标线面距镜片中心 32 mm，等距 2 mm 的中间刻线间距由 44.492 px 变为 88.500 px，BLEND 和 GLB 回导均约 1.989 倍。外侧标线有弯曲，不是消畸变镜组。
- 实测限 Blender 5.2.3 Cycles，GLB 存有 IOR 与透射参数。这里测的是固定物距下的画面间距比，不是[人眼角放大率](https://openstax.org/books/university-physics-volume-3/pages/2-7-the-simple-magnifier)，也不保证实时查看器能折射背景。仅复验时加入自发光刻线测试板以隔离阴影，不把测试板、相机或摄影灯打进资产。

仓库根运行，目标修订号需未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/silex.py -- r02
foreach ($mode in @('blend','glb','measure')) {
    & $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/silex_proof.py -- r02 $mode
}
```

## Lepal-B02｜白蝴蝶兰切枝

- 本地 `assets/Studio/Lepal-B02/r05/`，外廓约 361 × 67 × 383 mm。单根弧形切枝，5 朵开放花和 3 枚未开花蕾。无盆器、花艺组合或场景。切口为定位基准，实际摆放需要支撑。
- 形态参考 [Kew：Phalaenopsis amabilis](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A650501-1/general-information) 和 [新加坡 NParks](https://www.nparks.gov.sg/florafaunaweb/flora/5/8/5881)。背萼片钝圆，侧萼片偏尖，两片花瓣由狭基展开；唇瓣分三裂，侧裂片有黄缘，中裂片呈十字形、末端伸出两根回卷细须。斑点位置和花姿为设计变化，并非特定标本的复刻。
- 花瓣以余弦间距采样，圆钝顶端不靠截断轮廓。沿花面局部方向给厚度，避免小曲率区沿法线相互穿插。5 张 2048² 程序贴图分别表达花被、唇瓣与花蕾的颜色，以及花瓣粗糙度和细脉法线。近景对照中额外次表面散射只稍微减弱阴影，保留相同的双格式表面方案，未标定强逆光下的实际透光量。
- BLEND 与 GLB 回导各 105 个封闭网格，均未检出网格自交或跨朵相交。各自 139 对接触关系构成单一连通组，花蕾、细须与隆起的唇盘均有附着；同朵花器官根部及枝梗接合处有意相接。1920 × 1440 复核整枝、正面单花、唇瓣、蕾、背面花梗。

从仓库根运行，目标修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/moth.py -- r06
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lepal-B02 r06 blend 1920 42 spray face labellum
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lepal-B02 r06 glb 1920 42 face buds raceme
```

## Pinna-H01｜开放式头戴耳机

- 本地 `assets/Studio/Pinna-H01/r04/`，外廓约 198 × 105 × 216 mm。两根扁弧弹片与独立悬吊带，耳罩由侧叉、双耳轴支承。双侧各有一个下斜的插孔；不含连接线、内部驱动单元或声学仿真。双弓、悬带和短绒材料组合的参考见 [Meze 109 Pro](https://mezeaudio.com/pages/109-pro)，并非该产品的复刻或尺寸模型。
- 插孔布尔切削后，圆柱面孔沿使用径向法线，避免孔内壁牵拉壳体高光。两侧各排 72 根带扭转的渐宽弧肋，由中心镶件过渡至外圈；开孔下有独立织网。耳垫截面内侧收褶、外圈滚边，接触面较平整。短绒和织网各用一套 2048² 颜色、粗糙度和法线贴图，短绒另有掠射光泽。调节件上的 L、R 为独立倒角金属字。
- BLEND 和 GLB 回导各 61 个封闭网格，未检出单个网格自交，78 对接触组成一组。两侧在半径 12、24、34 mm 处交替投射，每个格式的 864 条射线均按预期命中格栅或背网。插孔中心及偏移 1.55 mm 处命中孔底，偏移 2.45 mm 处命中套环，深差 7.00 mm。1920 × 1440 核对整体、标记、绒垫、插孔和格栅。同一 Blender/Cycles 灯光与相机下整机 RGB 平均绝对差为 0.0058（0–255）；不同实时查看器对光泽及各向异性的支持可能不同。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/pinna.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Pinna-H01 r05 blend 1920 42 phones slider cushion
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Pinna-H01 r05 glb 1920 42 phones socketdetail driver
```

## Maris-G01｜框口皮革手提包

- 本地 `assets/Studio/Maris-G01/r05/`，外廓约 336 × 143 × 270 mm。湖绿色细粒皮面、金属双口框和翻盖扣、内收侧褶、弧形提手和四枚底钉。按闭合姿态制作外观，包内为封闭体，不含内衬或可操作锁芯。近摄选用 r05（GLB 49.65 MB），非特写可用保留的简化线迹 r04（33.42 MB）。
- 参考 [Maxwell-Scott 的框口结构](https://jp.maxwellscottbags.com/men/business/leather-doctors-bag.html) 和 [Tandy 手工鞍缝](https://tandyleather.com/blogs/tandy-blog/tandy-skills-saddle-stitching)。包型、五金和色彩为独立设计。沿曲线弧长排针，用双股起伏截面沿带倾角的弧线压入皮面，表现外部线迹，不模拟藏在夹层中的走线。
- 四个裁片的纹理中心分别对齐，UV 接缝藏入竖滚边。每排按垂直于横截线的平均上升距离展开，避免侧褶内收时纹理翻转。包身侧壁 182,208 个三角形中未检出 UV 反转。内嵌 3 张 2048² 程序贴图，颗粒、染色深浅与粗糙度分别控制。
- BLEND 和 GLB 回导各 52 个封闭网格、114 对接触，未检出单网格自交；逐段检查，包身 458 针、提手 196 针均与对应皮面相接，四枚底钉均落在零高度。1920 × 1440 复核整包、压线、侧褶、提手根部及扣件；侧褶机位避开正面镜面反光。相同 Blender/Cycles 机位下，双格式整包和压线近摄的 RGB 平均绝对差分别为 0.0032、0.0144（0–255）。

从仓库根运行，目标修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/maris.py -- r06
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Maris-G01 r06 blend 1920 42 casebag ferrule welt
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Maris-G01 r06 glb 1920 42 casebag gusset flap welt
```

## Orin-U01｜音乐会型尤克里里

- 本地 `assets/Studio/Orin-U01/r03/`，平放外廓约 601 × 209 × 77 mm。外形比例参考 [Kala KA-15C 规格](https://kalabrand.com/products/ka-15c-satin-mahogany-concert-ukulele-bundle)，品位计算参考 [StewMac](https://www.stewmac.com/fret-calculator/)，镜像对花原理见 [Taylor](https://blog.taylorguitars.com/buyers-resources/variations-in-grain-patterns-guitar-tops)。腰线、琴头、斜镶音孔饰环和叶片嵌花为原创。
- 面板以中心线镜像木纹，侧板沿弧长展开。音孔为实际贯通的开口，正投射线在中心及距中心 22、25 mm 处命中背板，在 27 mm 处命中面板。四条弦从下端固定点经下弦枕、上弦枕连续缠至各自弦柱；背面有独立弦钮、轴套和防转固定耳。
- 公称弦长 378 mm。18 品按距上弦枕 `378 × (1 − 2^(−n/12))` 排布。在 BLEND 和 GLB 回导中逐品核对中心，并测量 4 × 18 处弦底与品冠的净距，均为正。第 1、12、18 品分别约 0.66、2.55、3.17 mm。两种格式各 106 个封闭网格，未检出单网格自交，151 对接触构成一个连通组。尺寸检查仅说明模型的几何关系，不代表调音、弦长补偿或声学仿真。
- 1920 × 1440 复核整琴、俯视方向、音孔、上弦及背面弦钮、十二品、琴桥。背面展示仅在临时摄影环境翻转，不写回原件。相同 Blender/Cycles 摄影环境下，整琴双格式 RGB 平均绝对差为 0.001（0–255）。

从仓库根运行，目标修订号须未占用：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/orin.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Orin-U01 r04 blend 1920 42 strings rosette tuning octave
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Orin-U01 r04 glb 1920 42 strings head gear saddle
```

## Cove-S02｜弧背圈绒椅

- 本地 `assets/Studio/Cove-S02/r04/`。弧形靠背沿座面包过半圈，靠背由扶手向中心抬升，内侧设 13 道竖向软包。底座与座面分件，扶手和靠背共用一片连续软包。底部采用内收金属台座，只表现外观，不模拟机械转动。
- 材料参考 [Kvadrat Acca](https://www.kvadrat.dk/en/products/upholstery/600767-acca)，包围感与底座组织参考 [Poliform Kaori Lounge](https://www.poliform.it/en/products/kaori-lounge-armchairs/)。轮廓、绗缝和贴图均为原创。低处靠垫接触区的竖槽逐渐变浅，背面保持连续；横截面末端沿扶手切向收圆，避免所有表面挤在一个极点。
- 材质通过两层不等大、相互覆盖的随机弧圈叠在经纬组织上，同一高度场导出 2K 颜色、粗糙度和法线。掠射光泽使用 [Blender Principled BSDF 的 Sheen](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html)，不把纹理噪声当作完整纱线仿真。
- 实验版另加的 3,846 个几何纱圈在常用机位没有明显优势；正式版保留表面细节及立体绗缝、滚边，GLB 从实验版的 66.85 MB 降为 34.18 MB。1:1 局部仍可看到圈绒的起伏，轮廓处不表现单根纤维。
- 外廓约 838 × 822 × 773 mm。座面与围背按高度和方位采样，每种格式有 40,092 个可比较间距。用实际座面轮廓对围背作局部让位，采样最大径向重叠从 BLEND 4.70、GLB 4.72 mm 降至 0.88、0.90 mm，保留软包接触，不代表工程公差或载荷计算。两种格式各 12 个封闭网格、18 对接触，未检出单网格自交。底环六个方向触地。1920 × 1440 检查全椅、压槽、圈绒、扶手、背面和台座。相同 Blender/Cycles 机位下整椅 RGB 平均绝对差为 0.031（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/cove.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Cove-S02 r05 blend 1920 42 tub loop tuck
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Cove-S02 r05 glb 1920 42 tub rear armrest skirt
```

## Lyris-B03｜剑蕨叶丛

- 本地 `assets/Studio/Lyris-B03/r05/`。以 [Kew 的 Nephrolepis exaltata](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A17160830-1/general-information) 和 [World Flora Online](https://worldfloraonline.org/taxon/wfo-0001109173) 的羽片尺寸、基部耳突、叶缘与轴端形态为依据；[UF/IFAS](https://edis.ifas.ufl.edu/publication/AG120/pdf#page=6) 参考褐色鳞片。原创栽培型表现，不鉴定具体品种。仅含冠部与叶丛，底部供入土，不含盆、完整根系或孢子囊群。
- 三层共 21 枚弧形羽状叶，沿叶轴排交替羽片，沿轴同步改变卷转、弯折和耳突方向。中层落在下层相邻两叶之间；轴端间距、宽度连续收小。叶中部的单片长约 32–48 mm，实际建出厚度、浅齿和中肋。分叉叶脉与叶肉共用一组原创 2K 颜色、粗糙度及切线法线；同一图集分三种叶色，每种另有较浅背面。无透明裁片，不模拟叶肉透光。
- 外廓约 1,195 × 1,198 × 489 mm。修正早期版本相邻叶穿插与裸露叶尖。BLEND 和 GLB 回读均为 66 个封闭网格，世界空间碰撞检查未检出网格自交或跨叶穿插，1,352 枚羽片均与各自叶轴相接。七张 1920 × 1440 检查图覆盖整丛、俯视、叶面、叶尖、叶背和基部；同一 Blender/Cycles 整丛机位 RGB 平均绝对差为 0.0045（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lyris.py -- r06
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lyris-B03 r06 blend 1920 42 rosettefern pinna frondtip
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lyris-B03 r06 glb 1920 42 rosettefern fronds pale sword
```

## Nacre-C01｜腰平双反相机

- 本地 `assets/Studio/Nacre-C01/r02/`，打开取景罩时约 127.65 × 111.89 × 171.51 mm。参考 [Science Museum Group](https://collection.sciencemuseumgroup.org.uk/objects/co8204206/rolleiflex-camera-twin-lens-reflex-camera) 与 [Leitz Museum](https://www.leitzmuseum.org/CameraMakes/TLR/TLR.html) 的上下镜头、磨砂屏和折叠罩构造。机身比例、扇形镶件、标记和饰面均为原创，不复刻品牌。
- 外观定格在 2 m、1/125 s、f/8。以 80 mm 为标称焦距，按[薄透镜关系](https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses)用 `f²/(物距−f)` 排非等距刻度。镜圈和快门盘复用同一图集的外环与内圆。距离盘、刻度、颗粒皮面各一组原创 2K 颜色、粗糙度与切线法线，共 9 张。
- BLEND 和 GLB 回读都得到 130 个封闭网格，接触图单一连通，未检出网格自交。光圈八个方向沿轴投射，叶片到轴心各 5.00 mm。修正内挡圈与前镜片相交，镜片仅与压环接触。GLB 保留透射 1 和折射率 1.518。实体孔径不代表入瞳实测；无完整光学组或快门联动，磨砂屏不显示真实取景图像。
- 9 张 1920 × 1440 检查图覆盖整机、镜片、光圈、快门、距离盘、过片摇臂、罩面和取景屏。同一 Blender/Cycles 整机视角 RGB 平均绝对差为 0.0042（0–255），其他查看器的玻璃外观取决于材质扩展与光照。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/nacre.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Nacre-C01 r03 blend 1920 42 twinlens aperture focusing shutter
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Nacre-C01 r03 glb 1920 42 twinlens coating advance hood level
```

## Arundo-W01｜弧面六向藤编杂志架

- 本地 `assets/Studio/Arundo-W01/r03/`，外廓约 392 × 251 × 279 mm。参照[西澳博物馆编织记录](https://museum.wa.gov.au/explore/intertwined/stitch-types/seven-step-caning-stitch)与 [Heritage Crafts](https://heritagecrafts.org.uk/craft/chair-seating-caning/) 的双经、双纬、两路斜篾关系。这里采用预织后入槽的原创弧面结构，不模拟逐孔穿藤工序。
- 在平面上先生成 38 经、58 纬、96 斜共 192 根封闭藤条，按跨距安排压挑，再把厚度沿法向映射到半径 73 mm 的底弯与两侧直段。藤条上拱、底面略平，纹理按每根纤维的弧长走向铺设；藤皮与油饰木杆分别带原创 2K 颜色、粗糙度和切线法线。包边、弯管支脚、端套、铜饰及脚垫分件。
- 初版斜篾与经纬的交点悬空约 0.36 mm，修正经纬起伏相位并调整套筒包覆。BLEND 和 GLB 各沿曲面法线检查 7,780 个交点，均符合预期上下顺序。2,204 个经纬中心压入 0.010–0.026 mm；4,484 个斜篾与经纬交点中心的间隙或压入不超过 0.008 mm。两路斜篾间 1,092 处留空，不要求直接接触。192 根篾均搭到边框，214 个封闭网格构成一个接触组。以上为几何检查，不代表承重或弯折仿真。
- 7 张 1920 × 1440 检查图包括整架、端面、弧底、侧封边、套筒和编织。BLEND 与 GLB 在同一 Blender/Cycles 整架机位的 RGB 平均绝对差为 0.0226（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/arundo.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Arundo-W01 r04 blend 1920 42 news sixway railcap
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Arundo-W01 r04 glb 1920 42 news seating arcbed elevation
```

## Echo-V01｜旋棱玻璃香水瓶

- 本地 `assets/Studio/Echo-V01/r02/`，约 82 × 46 × 121 mm。以大都会博物馆藏[带金属装饰与瓶塞的玻璃香水瓶](https://www.metmuseum.org/art/collection/search/187363)为工艺参考。原创扁椭圆厚底、24 道扭转棱、切面蓝绿玻璃塞与车纹金属箍。瓶内留空，无液体。金属箍配原创 2K 颜色、粗糙度和切线法线。
- 瓶口、内腔和外壁为同一封闭壳体，11 个网格回读后单组连通。BLEND 与 GLB 在高 15–60 mm 范围各做 6,624 次径向测量，径向壁厚 3.14–8.56 mm（不等于法向最薄值）。瓶塞与颈内壁各 3,456 个径向采样的间隙为 0.167–0.188 mm。沿轴向上移 0–14 mm，每 0.5 mm 检查一次，29 个位置未检出玻璃芯与瓶身相交；不代表密封测试。
- [KHR_materials_volume](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md)：本机 Blender 5.2.3 下，保留 `glTF Material Output` 的空 `Occlusion` 输入，再设置 `Thickness`。同模型仅移除前者，GLB 的 BIN 段不变但带体积扩展的材质由 3 个变成 0 个。正式版三种玻璃均保留透射、折射率 1.522 与体积吸收。瓶身、塞头、塞芯的厚度因子为 4、17、13 mm，是光栅渲染近似，不是壁厚图。
- 七张 1920 × 1440 检查图包括正侧、棱面、塞头、底足、去塞瓶口。黑旗只在临时摄影棚内。相同 Blender/Cycles 整瓶机位 RGB 平均绝对差 0.387（0–255），不推断其他查看器效果。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/echo.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Echo-V01 r03 blend 1920 64 flacon stopping footrim
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Echo-V01 r03 glb 1920 64 flacon broadside flutes cavity
```

## Kora-T02｜针织三叶结抱枕

- 本地 `assets/Studio/Kora-T02/r02/`。约 384 × 387 × 190 mm，管轴全长 1,639 mm。材料构造参考 [Design House Stockholm 的针织填充管](https://designhousestockholm.com/products/knot-cushion-cream)，织物正面参考 [Ghent University 单面纬编结构](https://backoffice.biblio.ugent.be/download/467969/1878712#page=28)。本款为原创单管非对称三叶结，不复制商品的绕法或外形。
- 横截面沿弧长展开，转回起点时将余扭均分。交叠处以相邻管段的中分面压平，并在两侧略为鼓起；内弯保留收褶，底面有三个独立压扁区。管面微起伏与 2K 颜色、粗糙度和法线共用 V 形针圈高度场，表现并股纱，不逐根模拟毛纤维、内部填充或真实受力。
- 周期纹理在管长方向排 480 行，圆周 64 针。按材质坐标在 320 个周向位置插值 480 行，检查 153,600 个行距。调整转动和分配行距后，5–95 分位由 1.76–5.30 mm 收窄至 1.94–4.86 mm；纵横线夹角余弦绝对值的 95 分位由 0.513 降到 0.328。仍保留内弯压缩和外弯拉伸，不强求等距。
- BLEND 与 GLB 回读均为单个封闭网格，未检出自交或 UV 翻转。7 张 1920 × 1440 检查图覆盖整结、俯视、交叠、压地和织纹特写。同一 Blender/Cycles 整体机位 RGB 平均绝对差为 0.0166（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/kora.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Kora-T02 r03 blend 1920 42 knot stockinette purl
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Kora-T02 r03 glb 1920 42 knot trefoil jersey grounding
```

## Corol-B04｜球心芍药切枝

- 本地 `assets/Studio/Corol-B04/r03/`，高约 350 mm，花冠俯视外包约 115 × 104 mm。花径和四枚萼片参考 [Flora of China](https://efloras.org/florataxon.aspx?flora_id=2&taxon_id=200008034)，外护瓣与内层窄瓣的组合参考 [American Peony Society 的 Bomb 花型](https://americanpeonysociety.org/wp-content/uploads/2019/03/Peony-Flower-Anatomy-1-2-3-Hollingsworth1.pdf#page=7)。原创园艺切枝，不指认特定品种。
- 17 枚护瓣与 93 枚内瓣分层错开，改变弧度、倾角和瓣缘波形。近花轴逐渐收小褶幅，避免挤压瓣尖产生倒折。薄瓣正背共用三角剖分方向，保留实厚；两组复叶各有三片小叶。花瓣、绿叶各用 2K 颜色、法线与粗糙度，主要靠瓣缘高光、纵脉和层间阴影塑形，不模拟透光组织。
- BLEND 和 GLB 回读各 133 个封闭网格。逐瓣查自交、瓣间相交均未检出，110 枚均接花托。8 张 1920 × 1440 检查图覆盖整枝、花冠两侧、俯视、瓣心与皱边、叶片和萼片。Blender/Cycles 同机位 guard 的 RGB 平均绝对差 0.0308（0–255）。微距仍可见少量折线状瓣缘；底部补光仅用于检查，不含在模型中。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/corol.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Corol-B04 r04 blend 1920 42 bombe guard swirl frill
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Corol-B04 r04 glb 1920 42 guard peony leaflets sepals
```

## Virel-M01｜开放式机芯手摇八音盒

- 本地 `assets/Studio/Virel-M01/r03/`，外包约 117.5 × 75 × 51.9 mm。滚筒、钢针和簧梳的配合参考 [REUGE 机芯工艺](https://www.reuge.com/en/factory/nos-savoirs-faire/mouvements-a-musique-mecanique)，齿形参考 [KHK 的渐开线原理](https://khkgears.net/pdf/gearabc_a1.pdf#page=10)。本款以手柄直接驱动 20 齿小轮和 40 齿滚筒轮，不带发条或调速机构。
- 18 枚渐短簧片，57 枚拨针按原创 64 步序列排列。深蓝簧座上的黄铜点阵就是这张针谱，从左到右为时间，低音在下。木座沿长边铺纹，黄铜滚筒车纹绕轴一周。两种材质各配 2K 颜色、粗糙度与法线。
- 两种格式回读均在静置时让开簧片。逐针转至拨动点，57 枚均只碰到预定的那一片。模数 0.8 mm，压力角 20°，中心距 24.08 mm。齿轮按 2:1 反转，一个齿距内取 41 个姿态未见穿插；曲柄扫一圈取 144 个姿态，未碰大齿圈、轮毂、滚筒轴端或底座。仅检查静态外形和抽样间隙，不作连续动力学、声学校准或加工依据。
- 9 张 1920 × 1440 检查图覆盖整体、俯视、针谱、簧尖、啮合、摇柄、滚筒和木座。Blender/Cycles 同机位 music 的 BLEND 与 GLB 回读 RGB 平均绝对差 0.0062（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/virel.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Virel-M01 r04 blend 1920 42 music steel cylinder inlay
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Virel-M01 r04 glb 1920 42 music movement pinion winder scorecard
```

## Serein-T03｜暮潮斜纹丝巾

- 本地 `assets/Studio/Serein-T03/r03/`，展开名义边长 450 mm，摆放后约 317 × 455 × 39 mm。参考 [45 规格真丝斜纹方巾的卷边做法](https://www.hermes.com/us/en/product/jumping-scarf-45-H891526Sv03/) 和 [Theory of Silk Weaving](https://www.gutenberg.org/cache/epub/14600/pg14600-images.html) 的斜纹组织。落日、飞鸟、潮线与菱形边饰均用原创曲线绘制。
- [Blender 布料](https://docs.blender.org/manual/en/5.2/physics/cloth/settings/collisions.html)以平面为静止形状，预置疏密不一的褶皱再落在临时桌面上，开启自碰撞。66 帧后只保留布面，校正经纬与对角间距，沿弯曲较大的方向按弧长重采样。是陈列表面的静态造型，不是实测真丝力学标定。
- 印花 4K 整幅不平铺，第二套 UV 以 37.5 mm 为周期承载 2K 斜纹法线与粗糙度。中面两轴网格间距相对名义值的第 5–95 分位分别为 98.82–101.60% 和 99.99–100.94%；急弯局部仍会压缩。布身厚 0.168 mm，外围渐变成卷边，380 处斜向藏针贴着卷边进入布面。
- BLEND 与 GLB 回读均未检出布身与针脚各自的自交，380 处针脚均接触布身。8 张正式 1920 × 1440 检查图覆盖整幅、日轮、褶谷、光泽、斜纹与卷边针脚。Blender/Cycles 同机位 tideprint 的 RGB 平均绝对差 0.0035（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/serein.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Serein-T03 r04 blend 1920 42 tideprint foulard storm foldline
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Serein-T03 r04 glb 1920 42 rollhem tideprint silksquare sunset
```

## Lento-S03｜弯木高背摇椅

- 本地 `assets/Studio/Lento-S03/r04/`，外包约 672 × 1,029 × 992 mm，未受压座面中部高 437 mm。实木摇椅尺度参考 [Fredericia](https://www.fredericia.com/product/wegner-j16-rocking-chair-16000-16000164250000000)，弯木原理参考 [USDA 木材处理资料](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr190/chapter_19.pdf#page=4)。原创开放式框架，前腿向上连入逐渐加宽的扶手，两根后柱托住三道弧形横撑。
- 白蜡木纹沿杆件展开，皮面有独立的粒纹、毛孔和粗糙度。靠背错列 14 个包皮扣，先在皮面向内牵出菱形褶，再按周边最高点设置每个扣帽，只有扣柄进入软垫。四道滚边、靠背 428 针和坐垫 407 针在两种格式回读后都接触对应皮面。靠背和坐垫之间留缝，未检出彼此穿插。
- 摇弓外半径 1,270 mm。BLEND 与 GLB 各自按几何圆心从 −17° 到 +17° 每隔 0.5° 采样一次。69 个姿态中，左右弧脚最低点均相同，距地面最大绝对偏差小于 0.004 mm，其他零件离地至少 17 mm。仅验证几何接地，不作受力、稳定性或安全测试结论。
- 9 张 1920 × 1440 检查图覆盖整体、侧后方、扶手、弧脚、靠背、拉扣和缝线。Blender/Cycles 同机位 lento 的 RGB 平均绝对差 0.0052（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lento.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lento-S03 r05 blend 1920 42 lento press flax veneers
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Lento-S03 r05 glb 1920 42 lento rock hilt toe tufts
```

## Fenestra-B05｜龟背竹成熟切叶

- 本地 `assets/Studio/Fenestra-B05/r05/`，叶片投影约 465 × 555 mm，整枝高 916 mm。形态参考 [邱园](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A87478-1/general-information) 的心形叶基与叶枕、[明尼苏达大学](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/propagating-monstera-deliciosa) 的成熟叶裂隙与窗孔。单枝陈列，不含茎节或栽培结构。
- 叶面、叶背和叶柄各有一组颜色、粗糙度和法线贴图。用三角形重心坐标把脉序投回实际叶片平面，再生成有物理尺度的微纹。按叶片正面三角形面积加权，叶基（局部 y < 0）从纹理到表面的长短轴拉伸比 P95 由 41.68 降至 1.17，整面从 8.90 降至 1.29；同机位近看叶基的横向拖纹消失。放大到叶基特写仍受 2K 纹理分辨率限制。
- 两种格式分别回读：叶片是闭合有厚度的网格，亏格 17；11 处主窗、6 处内窗和 13 处侧裂射线均畅通，30 处邻近对照均命中叶片。不用透明卡片。叶柄与叶背相接，未在正面近景露头。9 张 1920 × 1440 检查图覆盖整体、两面、叶枕、窗孔和裂缘；Blender/Cycles 同机位 fenestration 的 RGB 平均绝对差 0.0015（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/deliciosa.py -- r06
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Fenestra-B05 r06 blend 1920 42 cutleaf fenestration openings sinus
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Fenestra-B05 r06 glb 1920 42 fenestration abaxial pulvinus lobes bladeedge
```

## Dorsal-D01｜可可棕素面德比鞋

- 本地 `assets/Studio/Dorsal-D01/r03/`，单只左鞋（鞋头朝 −Y，内侧朝 −X），外包约 112 × 305 × 105 mm。构造参考 [Crockett & Jones 开襟说明](https://www.crockettandjones.com/en-eu/blogs/the-article/crockett-jones-style-guide-part-one) 及[制鞋工序](https://www.crockettandjones.com/en-eu/pages/in-the-making)。原创非对称鞋楦外形，前帮与鞋舌连成一片，后帮叠在前帮上。采用两组闭环弹力鞋带形成四道横条，不是单根绑带。表现外观和可见层次，不模拟穿着变形或内部固特异缝制工艺。
- 粒面皮的染色、压纹和粗糙度与沿条切面分别生成。鞋眼逐一开孔并压入铜色卷边圈；鞋带沿弧线绕进孔内，在后帮内侧返程。前掌保留浅屈折纹。鞋跟另做外包片、双线与叠层露边。
- 两种格式各自回读：后帮亏格 8，8 处孔轴均畅通，横向探测在每个孔内恰好命中一条鞋带。鞋带与鞋眼圈贴合，顶点抽测最大接触重叠 0.022 mm；未检出与皮片、滚边的穿插或自身交叉。后帮 211 针、后包 104 针、沿条 197 针均接触各自承载面。前掌外底和后跟垫最低点均为 0。
- 9 张 1920 × 1440 检查图覆盖前后、侧面、头型、开襟、鞋带、叠跟和沿条。Blender/Cycles 同机位 derby 的 RGB 平均绝对差 0.0030（0–255）。极近处鞋眼下沿的细纹略有放射状拉伸。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/dorsal.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Dorsal-D01 r04 blend 1920 42 derby eyestay roundtoe lifts
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Dorsal-D01 r04 glb 1920 42 derby stack throat braid edgewax
```

## Noria-V02｜双弦玻璃沙漏

- 本地 `assets/Studio/Noria-V02/r02/`，高 174 mm、端座直径 78 mm。透明沙钟尺度参考 [Ichendorf Milano](https://www.ichendorfmilano.com/en/products/times/hourglass-clear-5min/)；上下沙形参考 [Balmer 的沙钟研究，第 7 页](https://www.mgh-bibliothek.de/dokumente/a/a149949.pdf#page=7)。原创弧形双杆、纵向旋纹和双面接触环，可从任一端观察。仅为静态陈列，不作流量、时长或受力模拟。
- 母线沿法线偏移得到两层有相反法向的封闭光学界面。两种格式回读后，最窄处内径 2.86 mm、径向玻璃厚度 1.26 mm。玻璃只接触两端软垫；两根杆各自接入上下座，未检出沙粒穿入玻璃。
- 堆积的沙用闭合体和颗粒 PBR 表现，另加 1,129 颗上层、1,169 颗下层表面颗粒，回读后每颗均接触所在沙面。中间为 2,570 颗彼此分开的下落颗粒，特写能看到离散间隙。对半径 2.3–12.8 mm 区间的沙面上包络作线性拟合，凹坑约 +31.1°、下堆约 −30.8°。极近处仍可辨出低多面体颗粒。
- GLB 包含 transmission、ior 和 volume 扩展，折射率 1.522。9 张 1920 × 1440 检查图含整体、喉口、沙柱、上下沙面和端座。Blender/Cycles 同机位 noria 的 RGB 平均绝对差 0.0275（0–255）。不保证其他查看器的多层折射相同。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/noria.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Noria-V02 r03 blend 1920 54 noria reservoir stream spire
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Noria-V02 r03 glb 1920 54 noria thimble hour shoulder gorge
```

## Cirrus-T04｜绗缝立领背心

- 本地 `assets/Studio/Cirrus-T04/r03/`，外包约 425 × 277 × 716 mm。防撕裂表布和袖窿包边做法参考 [Patagonia 产品说明](https://www.patagonia.com/product/mens-down-sweater-insulated-vest/84623.html)，拉链组成参考 [YKK](https://ykkamericas.com/the-structure-of-a-zipper/)。原创石油蓝表布、橙色里布、斜口贴袋及铜色拉片。静态陈列形态，不模拟人体试穿或拉链全行程运动。
- 从带门襟的参数网格剪出两个袖窿，给外层、内层和边界独立厚度。接近绗线、门襟和袋底时减薄填充。每道绗线用射线找真实面，线头穿入布面；两种格式回读后，1,535 针绗线和 221 针口袋缝线均接触各自布面。
- 每侧袖窿 9 × 9 道横向射线全通。袋口边缘在离底 125–200 mm 范围内每 5 mm 取样，左右与衣身的最近间隙中位数均约 15 mm。297 个拉链齿各自附着于带材，对排交错而不穿插；滑块上下翼经四道折边扣住两侧布带。两种格式均未检出单网格自交。
- 11 张 1920 × 1440 检查图覆盖正背面、领口、袖窿、拉头、齿列、插销、贴袋、绗线和防撕裂格纹。Blender/Cycles 同机位 cirrus 的 RGB 平均绝对差 0.0033（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/cirrus.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Cirrus-T04 r04 blend 1920 42 cirrus lining handwarm baffle ripstop
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Cirrus-T04 r04 glb 1920 42 cirrus gilet armscye pulltab elements bind
```

## Scribe-I02｜前击式机械打字机

- 本地 `assets/Studio/Scribe-I02/r05/`，约 297.5 × 264 × 130 mm；原创海松色烤漆机壳、黄铜滚边凹面键帽、双色织带与开放式击杆扇。结构参考 [便携打字机使用手册](https://site.xavier.edu/polt/typewriters/RoyalOmanual1936.pdf#page=2)、[四排 42 键与 84 字符](https://site.xavier.edu/polt/typewriters/olivettim1.html)、[击杆](https://patents.google.com/patent/US2034357A/en)和[色带机构](https://patents.google.com/patent/US1189627A/en)。未复刻商标或机型。
- 42 个字符键、5 个控制键和独立空格键。用自绘笔画生成键面、双字模和每英寸 10 格的纸尺。字面微凸依靠法线和粗糙度，不是可制版的实体活字。两盘余量不同，按卷径求出带切线，沿两侧导柱折向中间窗口。
- 击杆按投影间距排布，两端渐疏。字模按各自的击杆角反转补偿，折弯托臂绕开邻字。BLEND 与 GLB 分别回读：42 根击杆逐根从静止到 90°，每 1° 采样，排除自身和预定接触的支轴、弧座、毡垫后无其他面交叉。主字中心均落在 (0, 93.8, 98) mm 附近，最大单轴偏差小于 0.001 mm。纸车左右各移 40 格，共 81 个离散位置，除导轨外未检出与机身碰撞。
- 静态近景资产。只检验单杆和独立纸车的几何路径，不模拟送纸、色带升降、联动及打字功能。11 张 1920 × 1440 检查图覆盖正反、键盘、字模、走纸尺、带盘、回车杆和手轮。Blender/Cycles 同机位 scribe 的 RGB 平均绝对差 0.0053（0–255）。

从仓库根运行，选用空闲修订号；verify 可单独检查已生成的修订版：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/scribe.py -- r06
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/scribe.py -- r06 verify
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Scribe-I02 r06 blend 1920 42 scribe keytops dies pica rearcase
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Scribe-I02 r06 glb 1920 42 scribe returnarm rows spools keylegend shaft
```

## Jacana-B06｜鹤望兰切枝

- 本地 `assets/Studio/Jacana-B06/r07/`，长宽高约 219.3 × 74.2 × 535.7 mm；一朵开放、一朵仍收在苞内。按 [Kew](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:798194-1/general-information)、[SANBI](https://pza.sanbi.org/strelitzia-reginae) 和 [NSW Flora](https://plantnet.rbgsyd.nsw.gov.au/cgi-bin/NSWfl.pl?lvl=gn&name=Strelitzia&page=nswfl) 区分橙色外萼、两片蓝紫内瓣、短小的第三片内瓣、五枚雄蕊与三条柱头分枝。按 [原亚种描述](https://biodiversityadvisor.sanbi.org/search/detail/54de1cf9-8bd1-46a2-97b9-6af275c1d054) 控制柱头，回读分枝中线约 30.2–31.8 mm。
- 苞片从包茎斜缝经弯颈展开为舟形。由内壁射线命中位置反推子房基部，避免调整外形后花朵悬空。卷曲萼片按各段横截面轴加厚，避免沿表面法线偏移在尖折处造成自交。蓝紫内瓣形成实际狭槽，花丝及花柱位于其中。结构为静态近景表达，不模拟传粉运动。
- 花葶、舟形苞、萼片、蓝紫内瓣四组 2048 × 2048 自制 PBR 纹理。两格式回读均为单一接触网络，三片萼各触子房且彼此不交叉，单网格未检出自交。花基部保留各器官的嵌接，不是单体可打印实体。11 张高清图覆盖整体、正反花冠、萼脉、舟形苞与内瓣槽。Blender/Cycles 同机位 crested 平均 RGB 绝对差 0.0010（0–255）。

从仓库根运行，选用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/jacana.py -- r08
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Jacana-B06 r08 blend 1920 42 jacana crested petaloid spathe scape
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Jacana-B06 r08 glb 1920 42 crested winged stigma nectary channel stigmatic
```

## Shoal-S04｜洗水靛蓝落地软座

- 本地 `assets/Studio/Shoal-S04/r03/`，832 × 972.2 × 621 mm。连片座兜绕至底部合拢，两侧按不同拉力收出褶皱，后侧有皮提环。填充软座的结构类别参考 [Zanotta](https://www.zanotta.com/ContentsFiles/2_zanotta_catalogo_Tecnico_2025_SACCO%280%29.pdf#page=1)；为静态造型，未模拟内部颗粒和承重。
- 织法依据 [CottonWorks](https://cottonworks.com/learning-hub/denim/denim-basics/) 的右斜 3/1：每 89.6 mm 对应 216 根经纱和 164 根纬纱。2048² 自制 PBR 织物，滚边另循弧长展开。提环截面逐点投向后兜再抬升，峰值净空 46.5 mm；两铆钉同时接触皮与布。951 个布面线迹、126 个皮面线迹均与承托面接触。
- `fabric_cut.unroll` 为普通布片与周期侧片交替做局部刚性展开和自由边界泊松重建。固定外壳 668,160 个三角形，以 UV 到表面的雅可比奇异值比衡量局部形变（1 为等比）。相较弧长加侧投影，按表面积加权的 P95 从 2.736 降至 1.165，大于 1.5 的面积从 34.17% 降至 0.00037%，最差 1.535。两格式回读均无翻面 UV。肩部固定光位近景可见纬线浮点不再挤成竖条。
- 本地 11 张 1920 × 1440 图。Blender/Cycles 同机位 shoal 平均 RGB 绝对差 0.00486（0–255），两格式均无检出网格自交。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/shoal.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Shoal-S04 r04 blend 1920 42 shoal pocket hemline bias grip floorpad
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Shoal-S04 r04 glb 1920 42 shoal quay gusseted tack twill
```

## Delta-V03｜旋棱玻璃冷泡壶

- 本地 `assets/Studio/Delta-V03/r03/`，111.4 × 111.0 × 278.4 mm。螺旋凸棱在肩颈处收平；软木球由两张独立 2048² 保角半球图集共享一个三维颗粒场。玻璃折射率 1.4714 参考 [SCHOTT](https://www.schott.com/en-us/products/borofloat/technical-details)，饮液按[水](https://iapws.org/technical-guidance/release/Rindex)近似。液面参考[平壁弯月面模型](https://www.cmu.edu/biolphys/deserno/pdf/meniscus.pdf)，接触角设 30°。两格式回读液体均 675.000 mL，壁沿比中央高 2.62 mm。玻璃与液体故意留 0.016 mm 避免共面，代价是存在额外光学界面，不等同真实润湿。
- 一个封闭体只用一个吸收材质。分段使用不同材质会在 [Cycles 体积栈](https://github.com/blender/blender/blob/main/intern/cycles/kernel/integrator/volume_stack.h) 中引起出入不匹配，实测会把琥珀色染绿。Cycles 按密度 ×（1 − 颜色）计算消光，而 [glTF](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md) 用负对数。按相同消光系数缩短参考光程，令两种约定接近。
- 单独校准体吸收，暂时置折射率 1、粗糙度 0，线性 EXR 白底比较 0、30、60、90、180 mm。90 mm 设计透过率为 (0.772, 0.343, 0.059)。直接填色与本版最大通道绝对误差分别为 0.38246 和 0.000178，两格式均由 Blender/Cycles 回读，非对其他渲染器的保证。6 张高清图；delta 全景 RGB 平均绝对差 0.1009（0–255）。

从仓库根运行，用空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/delta.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Delta-V03 r04 blend 1920 56 delta plugseat wetline
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Delta-V03 r04 glb 1920 56 delta quercus clear
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/volume_meter.py -- Delta-V03 r04 glb Infusion 90 .772 .343 .059
```

## Dovetail-M02｜手动黑胶唱机

- 本地 `assets/Studio/Dovetail-M02/r04/`，439 × 376.02 × 138.86 mm。暖木饰面、青釉顶板、双轴承支架、滚花配重、四根分色引线和微型针尖。按 [RIAA E4 原表](https://www.bostonaudiosociety.org/pdf/RIAA%20Bulletins%20E1%20%26%20E4_1978%20LP%20dimensional%20standards.pdf#page=1) 设唱片直径 301.6 mm、厚度 1.9 mm。唱片名与曲目均为虚构。圆角饰面沿周长展开成连续木纹，整周期在背面合缝，避免箱体分轴投影在转角处截断。
- 臂长参考 [Pro-Ject](https://www.project-audio.com/en/product/signature-tonarm-9/)，安装尺度参考 [Ortofon](https://ortofon.com/pages/dj-faq)。以唱片半径和针尖至转轴的距离联立求交，针尖落点 109.75 mm，臂长 230 mm、超距 18 mm。两格式实测螺钉中心距 12.70 mm，按两个螺钉及针尖还原偏置角 23.92°，几何切向误差零点约 66.04、120.47 mm。
- 两格式各从 60.5 至 146 mm 每隔 0.5 mm 旋转唱臂组件复核，172/172 个位置均为针尖触盘，排除固定转轴嵌合后，未检出活动组件碰撞其余固定件。四根导线各接一枚端子，彼此不相交。未测试抬臂、动力、针压或音频功能。
- 单面 4 段录音区按不同螺距展开，绕一周相位错开一槽。用切向法线和粗糙度表达，不是实体沟槽或音频编码。按回读三角形插值，静态针尖与 UV 槽中心的径向相位差小于 0.3 μm，这是坐标计算，不代表贴图分辨率或加工精度。12 张近景及全景，Blender/Cycles 同机位 dovetail 的 RGB 平均绝对差 0.00658（0–255）。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/dovetail.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Dovetail-M02 r05 blend 1920 44 dovetail stereo runout pitch gimbal contactpatch
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Dovetail-M02 r05 glb 1920 44 dovetail pressing retip leads outputs rim
```

## Nerita-B07｜捕蝇草与深釉陶杯

- 本地 `assets/Studio/Nerita-B07/r03/`，143.44 × 164.07 × 139.34 mm。六开一合，七枚翼状叶柄、两枚新芽。内侧用两类色素和有独立粗糙度的腺点，外侧沿缘脉展开；叶缘从正反两图之间切出单独的绿色窄带，防止内侧红色被拉到外沿。釉面按车削剖面弧长铺开。
- 参考 [NC State](https://plants.ces.ncsu.edu/plants/dionaea-muscipula/) 与 [触毛形态研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC11538643/)。每片裂片有三根带收腰基部的触毛，成熟叶杠杆顶端距建模表面分别约 3.12、2.80、3.12 mm，幼叶按捕虫夹长度缩放。腺体密度为视觉设计，未标定微观尺度。
- 叶柄凹槽与夹瓣尖端在逐点法向加厚时容易翻折，改为高度场和固定瓣面方向偏移。两格式在 Blender 内分别复查：未检出非邻面自交；42 根触毛、214 根边刺各只接触所属夹瓣；闭合夹的 30 根边刺全部跨过中面但不相交。叶柄在土下搭接，植株与陶杯共 289 件，接触图连通。仅为静态模型，无闭合动画。
- 11 张全景与近景，Cycles 回读同一机位 nerita 的 RGB 平均绝对差 0.00237（0–255）；wing 机位根据七个夹体的投影间隔另选。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/nerita.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Nerita-B07 r04 blend 1920 42 nerita frost edgecomb adaxial peat
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Nerita-B07 r04 glb 1920 42 nerita spiral podium hinge folio wing
```

## Solana-W02｜墨蓝罗纹带宽檐草帽

- 本地 `assets/Studio/Solana-W02/r03/`，345.74 × 393.11 × 124.09 mm。沿 [Heritage Crafts](https://heritagecrafts.org.uk/craft/straw-hat-making/) 与 [Coggeshall Museum](https://coggeshallmuseum.org/straw-plaiting/) 记录的帽顶起针、螺旋扩展至檐边工艺，做连续压叠帽壳。每绕一圈，与下一道复用一排顶点，首尾逐渐收尖。中心线长约 21.04 m，剖面方向每圈前进约 7.56 mm。帽壳、明线、包边、帽带、汗带和蝴蝶结均为几何体；草秆交叠和罗纹细节用原创 PBR 表达，不是单秆实体。
- 按明线实际轨迹弧长布针，避免帽顶与檐边因半径不同而针脚疏密悬殊。在 BLEND 中逐段检查 5,160 针的落针中心与针背中点，前者全部在表面以内，后者全部在表面以外。罗纹带的回折处按截面平均行程配纹，避免用等角分布把结心横纹挤成一条。
- 不压平帽檐，按三处自然低点确定整体摆放角度。两格式均检出三点着地（容差 0.001 mm），原点在支撑三角形内，其余几何离地至少 0.346 mm。蝴蝶结两翼均接触中扣和底带，9 件接触图连通，未检出非邻面自交。11 张验收图，Cycles 内同机位 solana 回读的 RGB 平均绝对差 0.01123（0–255）。内侧图仅在临时摄影棚中翻转，资产本体仍为正放。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/solana.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Solana-W02 r04 blend 1920 38 solana silkbow sennit hem boss
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Solana-W02 r04 glb 1920 38 solana cartwheel hatform gather pinch shore
```

## Sotto-I03｜黄铜双配重节拍器

- 本地 `assets/Studio/Sotto-I03/r02/`，122.66 × 97 × 251.1 mm。木质立框、蓝釉面板、穿孔上弦钥匙、游码压片、红色指示沿、蓝钢色盘面和双向波形机刻纹。正放 84 BPM。两张演示图 offbeat 和 pulse 仅在临时摄影棚把 16 件摆组分别绕轴转到 +30° 和 −24°。模型不含动画和发条擒纵机构。
- 按 [Wittner 的读数方法](https://wittner-gmbh.de/mobil/wittner-metronome-maelzel-instruction-manual.html) 用游码上沿对线。参考 [PLOS ONE 的双配重建模](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0243616) 考虑摆杆质量。对成形后的几何做四面体积分，赋名义密度，计算关于摆轴的质量矩与惯量，用平行轴公式反求 40–208 BPM 共 39 条刻度。采用 30° 有限振幅的自由摆周期，未计摩擦、驱动与装配压合处的微小重叠体积修正。
- 两格式均从成品贴图反读 39 条横线，用独立四点积分和周期数值求积复核，最大偏差小于 0.008 BPM。84 上沿与印刷线中心相差不到 0.005 mm。上述为几何与数值一致性，不代表实物计时精度。
- 两格式的 39 个位置仅压片接触摆杆；−30° 至 +30° 每 1° 采样，活动摆组与固定机体仅轴尖接触端石，游码全量程包络避开机体。12 张图，Cycles 同机位 sotto 的 RGB 平均绝对差 0.00136（0–255）。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/sotto.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Sotto-I03 r03 blend 1920 43 sotto rider rosecut clamp count offbeat
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Sotto-I03 r03 glb 1920 43 sotto note agate arbor trill pulse
```

## Largo-S05｜菱格深拉扣钢琴凳

- 本地 `assets/Studio/Largo-S05/r03/`，680.4 × 398.92 × 509.41 mm。参考 [Jansen 演奏凳](https://jansenpianobenches.com/products/jansen-artist-bench) 的演奏高度和支撑比例，以及 [BoothCraft 的深拉扣工艺](https://boothcraft.co.uk/styles/deep-button/)。原创酒红色粒面座垫、烟色锥腿、双侧波齿手轮、暖色金属足套和贴地脚垫。静态外观资产，不含隐藏升降机构或联动。
- 5/4/5 错列包扣贴合各自凹穴，沿斜褶叠起不对称唇边；翻边与垫面共边，底沿包绳单独成形。96 mm 粒面瓦片含毛孔、皮纹凹脊、粗糙度和法线。座面复用裁片展开；覆盖折沟的 429,600 个顶面三角形均未检测到 UV 翻转，面积加权各向异性 P95 从 XY 投影的 2.80 降至 1.19。
- 近景发现球冠边缘平面投影拉长皮纹，改用沿母线的弧长分摊弯曲压缩，并错开各扣取样。两格式各抽查一枚同型包扣的顶部 1,260 个三角形，按实际表面积加权的各向异性 P95 从 29.04 降至 2.31，UV 翻转从 168 个降至 0。两格式各 49 件形成同一相交接触组，14 枚包扣均只接触皮面。8 张 1920×1440 图，同机位 largo 在 Cycles 重新导入的 RGB 平均绝对差 0.00232（0–255）。r02 保留未改动的足套、木饰面及手轮的额外近景。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/largo.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Largo-S05 r04 blend 1920 41 pleat tucked largo side
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Largo-S05 r04 glb 1920 41 stud largo seating flank
```

## Melea-B08｜蛇头贝母切枝

- 本地 `assets/Studio/Melea-B08/r04/`，170.35 × 176.55 × 265.06 mm。以 [Kew](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:535213-1/general-information)、[Tatarenko 等](https://doi.org/10.1111/1365-2745.13886) 和[威斯康星大学实拍](https://hort.extension.wisc.edu/articles/guinea-hen-flower-fritillaria-meleagris/)核对 Fritillaria meleagris 的株姿、方肩钟形和色斑。单枝不含球根或花瓶；五叶、反曲花梗、两轮各三片花被、六枚雄蕊和三岔花柱。非标本扫描。
- 沿弧长累积肩部曲率；外轮沿法线错开，保留瓣缘微卷。前后表皮共用斑纹的低频形变，分别调色；每片独立内外 UV，内侧蜜腺用凹槽和绿色晕染，花药与花丝按实长分别取样。两种格式的 36 件为同一接触组，花被片各只与花托相交；叶和瓣为有厚度的闭合面。
- 参照[蜜腺形态研究](https://doi.org/10.1007/s00606-012-0609-5)。从 GLB 内嵌色图沿中线取最连续的绿色区（8 位色值 G/(R+1)>0.92），以成品 UV 换算曲面弧长。六处起点距基部 3.21–3.54 mm，着色长 8.46–9.37 mm，中宽 1.03–1.20 mm。此为模型色区，不把它等同于实测组织。
- 24 张内嵌贴图。六瓣 GLB 透射 0.159、IOR 1.381。10 张 1920×1440 图，棚拍下补光不写入资产；Cycles 同机位 cloche 的 RGB 平均绝对差 0.00134（0–255）。裁片 2K；极近的 pattern 像素级有柔化，不保证其他查看器透射等效。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/melea.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Melea-B08 r05 blend 1920 39 melea cloche style pattern peduncle
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Melea-B08 r05 glb 1920 39 cloche mask rim nectar foliage
```

## Filare-M03｜手摇缝纫机

- 本地 `assets/Studio/Filare-M03/r04/`，421.84 × 206 × 267.5 mm。[馆藏尺度参照](https://victoriancollections.net.au/items/60d923306e5f99545134c847)，[GATE 实物](https://gates-museum.com/sewing-machines/1096-2/)参照轮廓；[Jones 手册第 3 页](https://ismacs.net/jones/manuals/jones-hand-sewing-machine-manual.pdf#page=3)核对上线经过张力盘下侧、挑线臂和针眼的次序。原创外形与线刻题字，不复刻特定机型。
- 连续搪瓷铸体与开槽钢针分别按 0.76 / 0.032 mm 网格采样隐式曲面。六根弯辐、车木摇柄、滚花旋钮，104 圈卷线，出线沿弧长展开三股捻纹。针与针板分别有实体通孔，底座仅做暗槽。静态陈列，不含内部传动、梭芯或缝纫仿真。
- BLEND 和 GLB 回读均为 185 件、同一接触组。针眼中心沿轴双向通透，横截面约 0.748 × 1.947 mm；∅0.264 mm 线穿针无相交。七个导环中心截面上线的最大径向位置为 1.711–1.712 mm（环内半径 1.720 mm），这是虚拟几何余量，非制造公差。轮组 15 件绕轴全周扫掠包络与其余零件除共轴连接外至少留 6 mm。
- 12 张 1920×1440 图。Cycles 同机位 BLEND 与 GLB 重导的 RGB 平均绝对差（0–255）：全貌 0.0262，针眼 0.0242。针眼微距可见线股与贯穿余隙，也能辨出针眼内缘细小离散面；未验证其他渲染器。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/filare.py -- r05
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Filare-M03 r05 blend 1920 40 filare eye foot spool path lift
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Filare-M03 r05 glb 1920 40 filare eye feed dial plate marque
```

## Sirocco-W03｜悬挂棉绳吊床

- 本地 `assets/Studio/Sirocco-W03/r02/`，悬挂包络 3130.79 × 1148 × 606.87 mm。参考 [Hatteras 工序](https://hatterashammocks.com/about/factory)、[Pawleys Island 展开杆](https://pawleysislandhammocks.com/about-us/hammock-workshop)与 [INCA 比例](https://www.incahammocks.com/cotton-rope-hammocks.html)。原创绳网和两端收束结构，无支架。仅为空载陈列姿态，不是受力仿真或可承重设计。
- 沿悬链线弧长展开 30 根通长绳，逐排换邻绳，交替单圈绞合。最小转角输运剖面，实长捻纹叠加短纤纹理，直段加稀疏实体浮毛。两根木杆各 30 个带圆角喇叭口的贯通孔，护套与棉绳作轻微压合；回头环双股外绕 14 圈扎线。
- BLEND 与 GLB 重导各自从成品网格取 392 处交绞，每处切 13 个平面，按两截面中心连线的累积转角复核 0.9978–1.0021 圈。绳间无三角形相交，60 孔中轴均贯通，绳在每孔中央的截面半径上界 3.756 mm，未穿木；每端分别接触护套、扎线与金属横轴。3,938 束短纤各自与对应绳身相交，无悬空束。
- 12 张内嵌贴图。11 张 1920×1440 图；Cycles 同机位 RGB 平均绝对差（0–255）全貌 0.0121、交绞微距 0.0257。浮毛在全貌下小于像素，不保证不同查看器或缩略图保留细纤。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/sirocco.py -- r03
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Sirocco-W03 r03 blend 1920 39 sirocco span crown joint stitch
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Sirocco-W03 r03 glb 1920 39 sirocco crown coil scallop eye fan
```

## Zephyr-B09｜部分散落的蒲公英果球

- 本地 `assets/Studio/Zephyr-B09/r03/`，46.44 × 46.17 × 211.15 mm。参照[得克萨斯大学](https://w3.biosci.utexas.edu/prc/K12/pages/Taraxacum%20officinale.html)形态、[IDTools 实物](https://idtools.org/id/weed-tool/key/GrapeSeedKey/Media/Html/fact_sheets/Tar-off.html)及[威斯康星大学果球照片](https://hort.extension.wisc.edu/articles/dandelion-taraxacum-officinale/)。一枝空心花葶、两轮反折总苞，115 个着生位留 90 枚果、25 枚脱落痕。果体凹棱与倒齿为几何；冠毛盘中央单独表现花柱残迹。
- [Cummins 等](https://doi.org/10.1038/s41586-018-0604-2)测定冠毛数、毛长及宽度；模型按相邻果的径向分界面限制展开，缺口处自然外张。BLEND 与 GLB 均逐根回读：每果 91–104 根，8,721 根与各自盘面相交，无邻伞互穿或碰总苞。平均弧长 7.415 mm；六边形截面周长除以 π，沿轴按弧长加权的平均投影宽 16.308 μm。适用于在枝状态，不等同于离体完全展开的孔隙率或飞行模拟。
- 15 张内嵌贴图；10 张 1920×1440 图。Cycles 重导同机位 RGB 平均绝对差（0–255）果球 0.162、冠毛盘 0.425。全枝图单毛投影仅 0.10 像素；同机位只隐藏 GLB 冠毛作对照，果球中心外 16.65–20.95 mm 的投影环带内，保留冠毛的 RGB 均值比对照高 100.42/255，缩到 256 像素宽仍高 100.91/255（Lanczos 缩图）。这是成束可见度，不是单根分辨率。不能据此承诺实时引擎显示每根冠毛。

从仓库根运行，选空闲修订号：

```powershell
$b = '.tools/blender-5.2.3-windows-x64/blender.exe'
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/zephyr.py -- r04
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Zephyr-B09 r04 blend 1920 41 zephyr fuzz clock seats ruff
& $b -b --factory-startup -t 4 --python-exit-code 8 -P scripts/asset_studio/lookdev.py -- Zephyr-B09 r04 glb 1920 41 zephyr fuzz full arc tuft
```

## Solarium-I04｜北纬 30° 桌面赤道日晷

- 正式本地资产：`assets/Studio/Solarium-I04/r02/`。开放式等时角时圈、极轴、子午支架、三足调平座及独立真北标记。底座不是磁罗盘。原创台式构型；赤道晷的几何参照[大都会博物馆馆刊的技术图解](https://resources.metmuseum.org/resources/metpublications/pdf/The_Metropolitan_Museum_of_Art_Bulletin_v_26_no_4_December_1967.pdf#page=12)。时圈和针轴给出**当地视太阳时**，未换算时区标准时，无均时差补偿。
- 仓内脚本按毫米建模；时圈内半径 115 mm，每小时 15°，五分钟一格。49 个网格在两个成品中均组成同一组，实测 68 对接合。保留金属车削、滚花、端帽和轴座；刻度、真北花盘与氧化饰面共 9 张 2048² 底色／粗糙度／切线法线贴图，BLEND 内打包、GLB 内嵌。
- 从重开的 BLEND、回导 GLB 表面反查真实刻线：07:00–17:00 每五分钟共 121 条；中心相对设计时角的最大偏差折算 3 秒（采样步长 2 秒）。两格式各用 −23.44°、0°、+23.44° 三种太阳赤纬逆向投射，363/363 条中心射线命中极轴，726/726 条前后四分钟对照不被遮挡。**这是模型配准误差，不是实物计时精度**；有限太阳视直径会令影子有宽度，清晰读数还依赖水平与真北对准。
- 本机 13 张 1920×1440 Cycles OptiX 图：首看 `blend-solarium-1920.png`、`blend-pivot-1920.png` 和 `glb-sun0920-1920.png`／`glb-sun1200-1920.png`／`glb-sun1440-1920.png`。三档光照能看出台时、极轴投影和边缘半影，1:1 还可见刻线和铣边；正午刻线会部分被影遮住。相同 Cycles 场景中 BLEND/GLB 重导正面、正午图平均绝对 RGB 差分别 0.0026、0.0058/255，不保证别的渲染器相同。
- 复核现有资产（不重建、不改文件）：从仓库根用便携 Blender 5.2.3 对 `scripts/asset_studio/sunpath.py -- r02 blend` 和 `-- r02 glb` 各运行一次。新建工件则用 `solarium.py` 加**未使用的修订号**，再用 `lookdev.py`、`sunpath.py` 渲染。模型、贴图、实渲与审核图全留本机，不提交 LFS。

## Vesper-C02｜月照河口透光瓷屏

- 正式本地资产：`assets/Studio/Vesper-C02/r04/`。原创 126 mm 宽拱顶瓷板嵌入油饰胡桃木座，毡衬夹口、四枚敲圆金属销及底垫分别建模。迎光看得见浮雕刀痕；逆光后，月亮、水面、芦苇、帆影和远山从不同瓷厚里显出来。没有把风景画印在底色图上，也没有把背光灯打包进资产。[Getty 对 lithophane 的工艺术语](https://www.getty.edu/vow/AATFullDisplay?find=genre&logic=null&note=&subjectid=300310111)。
- 材质：瓷胎细颗粒、釉面和木纹共 6 张原创 2048² 底色／粗糙度／切线法线贴图，BLEND 打包、GLB 内嵌。四周窄边单独按弧长与厚度展开，避免法线贴图在封边处挤成一条线：BLEND 与 GLB 的 2,592 个侧边三角均有非零 UV 面积。14 个网格在两格式均闭合、正体积、无零面积面。
- 对重开的两份成品用前后射线量厚：避开陡峭过渡的 484 点为 0.587–2.220 mm，与设计函数的最大差 0.021 mm。相同 960×720 取景、灯光、材质、Cycles 采样数的配对测试中，原始板厚与背光线性亮度的相关系数为 BLEND、GLB 均为 −0.998。仅在未保存的对照场景将板压平至 1.45 mm，该相关系数变为 BLEND −0.011、GLB −0.007，原景随之消失。结果说明图案由板厚形成，不是实测瓷种的光学标定；不支持体积吸收的查看器可能不同。
- 本机 10 张 1920×1440 成图，另有 4 张 960×720 配对试验图。首看 `blend-hero-lit-1920.png`、`blend-reflected-1920.png`、`glb-transmitted-1920.png`；`blend-moon-1920.png`、`glb-reeds-1920.png`、`blend-joinery-1920.png` 与 `glb-rim-1920.png` 供 1:1 查釉面、浮雕转折、木座和封边。两格式同景 RGB 平均绝对差：正面透光 0.0022/255，斜视背光 0.0019/255。
- 复现：从仓库根用便携 Blender 5.2.3 对 `scripts/asset_studio/vesper.py` 传入**未使用的修订号**，然后 `vesper_light.py -- <修订> blend|glb transmitted|flat-control 960 48`。仅脚本与索引入仓，不传模型、PBR 图或渲染。

## Porina-B10｜虞美人双蒴果干枝

- 正式本地资产：`assets/Studio/Porina-B10/r03/`。按虞美人（*Papaver rhoeas*，不是罂粟）的成熟蒴果制作：两枚宽倒卵形、无毛的干果置于带展毛的果梗上；果顶柱头盘各有 10／9 条辐射线。壳体在盘下开真实孔口，剪下的一枝不带花瓣、不做种子或散播动画。形态参照 [Kew 分类记录](https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A306058-2/general-information)、[《中国植物志》英文版](https://www.efloras.org/florataxon.aspx?flora_id=2&taxon_id=200009166)和[德州大学标本园形态记录](https://w3.biosci.utexas.edu/prc/K12/pages/Papaver%20rhoeas.html)。果壁、盘缘、斑驳颜色和茎毛均为原创，不复用照片。
- BLEND 重开、GLB 重导：各 8 个闭合正体积网格、59,856 顶点。实际中心射线穿过 19/19 个孔，相邻分隔和上下孔缘均命中实体；扫描估计主果孔高 1.15–1.53 mm、副果 1.01–1.25 mm，壳厚抽样 0.282 mm 左右。339＋183 根展毛分别与所属茎相接。主、侧枝相交不等于切面已藏好：实际剖检侧枝底部 43 点，最浅也在主茎内 0.877 mm。
- 两果壁、两柱头盘及干茎共 15 张 2048² 原创底色、粗糙度、切线法线图，BLEND 打包、GLB 内嵌。主脊和干燥皮面在顶部用极坐标；盘缘改用周长与截面距离铺图，不把顶面斑纹拉长到薄边。两格式均有真实厚度的内、外壳，不用黑点贴图伪造孔口。
- 本机 10 张 1920×1440 Cycles 图。`blend-spray-1920.png` 看完整切枝和大小果关系；`glb-port-1920.png`、`blend-disc-1920.png`、`blend-fork-1920.png`、`glb-hairs-1920.png` 检查孔缘、柱头辐线、分枝收口和毛根。整枝／主果同机同景的两格式平均绝对 RGB 差分别为 0.00033／0.00538（0–255）。这些尺寸与射线核对的是模型，并非实物标本测量。
- 复现：从仓库根用便携 Blender 5.2.3 执行 `porina.py -- <未使用的修订号>`，再对新修订执行 `porina_study.py -- <修订> blend|glb audit`，渲染时将 `audit` 换成 `spray 1920 48` 或所需视角。工件、贴图、渲染全部留在本机。

## Aurelia-W04｜银杏版画竹骨折扇

- 正式本地资产：`assets/Studio/Aurelia-W04/r03/`。144° 展开，15 根浅竹内骨、两根深色护骨贯穿同一根铆轴；单片纸叶背面直接坐在细扇骨上。靛青底银杏图、叶脉、两条细印边和纸纤维全为原创，背面保留未印纸色；不是复刻馆藏。[美国文物保护学会的折扇结构图解](https://cool.culturalheritage.org/coolaic/sg/bpg/annual/v05/bp05-04.html)与[史密森尼馆藏木骨纸扇](https://www.si.edu/object/handheld-fan-used-madame-lillian-evanti%3Aacm_2002.0006.0050)用于核对扇钉、护骨、托纸细骨的结构关系。
- 两格式各 23 个闭合正体积网格，17 个真实轴孔。沿各孔 48 个方向共量 816 次，铆轴径向余量为 0.064–0.065 mm；17 根扇骨两两检查无互穿。408 个背面取样的贴合量为 0.015–0.017 mm（小量重合，不是开缝）。在 151 mm 半径处的 16 条峰折实测高 3.657–3.668 mm；纸层竖向厚度抽检 0.166–0.168 mm。
- 正面版画、未印纤维纸、浅竹材及烘色护骨共 12 张 2048² 原创底色／粗糙度／切线法线图，BLEND 打包、GLB 内嵌。扇面按每一排的实际折线路程展开图案，不把平面照片直接投到折峰上；纸背细纤维不构造成布纹。资产为**展开静态造型**：另算的 144°→120° 简化收扇会让部分纸面三角边伸缩超过 3%，故未打包为可用动画；不声称验证了合扇行程。
- 本机 10 张 1920×1440 Cycles 图。`blend-fan-1920.png`、`glb-reverse-1920.png` 供看正反；`blend-hinge-1920.png` 看护骨和转轴，`glb-glue-1920.png` 看纸背扇骨，`blend-fold-1920.png` 看真实折面。重新载入的 BLEND 与 GLB 在相同 Cycles 灯光下，正面／印面近景的平均绝对 RGB 差为 0.00174／0.00223（0–255）。
- 复现：从仓库根用便携 Blender 5.2.3 对 `aurelia.py -- <未使用的修订号>` 建模，用 `fan_fit.py -- <修订> blend|glb audit` 检验轴孔、曲面与折面；以 `fan 1920 62` 代替 `audit` 可渲染。模型、纹理、高清图与审核图只留本机。

## Calamus-I05｜墨窗金色笔尖钢笔

- 正式本地资产：`assets/Studio/Calamus-I05/r02/`。原创墨绿纹杆、琥珀观察窗和素金色通长笔夹；笔帽是独立空腔，开帽摆放与闭帽都用同一组工件。笔尖中心有真正连通的圆孔和开缝，下面是带纵槽和集墨鳍片的深色笔舌。结构名词参见 [Pilot 的笔尖、笔舌和笔握示意](https://www.pilot.co.jp/support/warranty/en/warranty_assets/pdf/fountain_type_p_en.pdf)；未复制厂商商标、字样或产品纹饰。
- 两格式均为 19 个闭合网格；圆孔测得 1.190 mm，沿尖缝 23 处实测宽 0.073–0.104 mm，两枚笔尖颗粒彼此间隔 0.042 mm，均与相应金属尖接合。笔握前缘至笔尖／笔舌的抽样最小径向余量约 0.280 mm。笔夹中段离帽身 0.622–0.852 mm，夹头局部贴入约 0.048 mm，非弹力或夹持力标定。
- 实体公、母螺纹螺距 0.94 mm。沿对应旋转／轴向位移的 13 个位置、每位置 13 个轴向站点和 24 个方位，共 4,056 次测得径向余量 0.093–0.268 mm。完全闭帽时，重开的 BLEND／回导 GLB 的笔帽与笔身组件无网格互穿；沿笔尖最前点至帽内壁还留 4.58 mm。为静态产品与配合几何复核，不推断实物密封、强度、书写或供墨性能。
- 暗纹树脂和原创笔尖追錾花纹使用 6 张 2048² 底色／粗糙度／切线法线图。琥珀套管内部另有透明储墨筒及水平静置的深蓝墨体；侧向背光下有分界线，因曲壁折射和高光**不能把影像当墨量刻度**。13 张 1920×1440 Cycles 图全在本机，重点看 `blend-pair-1920.png`、`glb-closed-1920.png`、`glb-vent-1920.png`、`glb-feed-1920.png` 与 `blend-window-side-1920.png`。双格式同景平均绝对 RGB 差：成对全貌 0.00239/255、笔尖近景 0.00443/255；实时查看器的透射表现可能不同。
- 复现：用便携 Blender 5.2.3 从仓库根运行 `calamus.py -- <未使用修订号>`，随后 `ink_fit.py -- <修订> blend|glb audit` 做几何复核，或换成 `window-side 1920 72` 渲染观察窗。BLEND、GLB、贴图和原始高清渲染不进入 GitHub／LFS。

## Bressay-T05｜赭褐色混纺罗纹围脖

本地成品 `assets/Studio/Bressay-T05/r04/`：BLEND、嵌入贴图的 GLB、六张原创 2048² PBR、十张 1920×1440 Cycles 图和双格式检查记录。主图：`blend-cowl-1920.png`；辨认正反针和三股捻纱：`blend-rib-1920.png`；`inspection-relay/sheen-rgb-comparison.png` 是两处原尺寸裁图，不是放大插值。

- 用一根连续螺旋纱线构成 96 纵列、36 行、3,456 圈；两端分别藏入下摆和领边。两道开口每边有三条绞边，低垂领沿保留真实空隙，没有用不透明筒体垫底。含藏线的建模中心线长约 85.77 米，是几何量，不是织造说明。宏观垂坠面与纱线细节分层参考 [Yuksel 等的 Stitch Meshes](https://research.cs.cornell.edu/stitchmeshes/)；此处曲线、绞纱及表面纹理均为本资产原创，不含布料动力学或穿戴动画。
- 重新载入两个交付文件：161/161 道中央视线穿过领口，侧面 5,429 道视线中 517 道穿过真实针孔；这个比率只描述指定方向和采样网格，不是透气率。两端边带实际相交覆盖各 36/36 方位，纱端中心埋入约 0.65 mm。3,332 根局部绒毛全部与纱体相接。对照稿曾铺 21,200 根，单一近景有无绒毛的平均 RGB 差仅 0.19/255，因此没有为几乎看不见的复杂度保留整层毛壳。
- 原生与交付格式同镜位近景暴露出纱毛反光不符：GLB 带了未按权重减弱的 sheen 颜色。只校正三种材质的 sheen 导出值，不改几何或贴图。主图及纱线特写的同像素 RGB 平均绝对差分别从 3.46、6.27 降至 0.127、0.108（0–255）；这是同一台 RTX 4060、同一 Cycles 环境的复导比较，不是所有实时引擎保证。
- 从项目根使用 Blender：`bressay.py -- <未使用的修订号>` 新建本地产物；`rib_fit.py -- <修订号> blend|glb audit` 检查几何，视图 `cowl`、`rib`、`edge`、`pores` 等可用于另行渲染。脚本拒绝覆盖已有修订。大型二进制、图像和缓存不进 Git。

## Pallia-N01｜大扇贝的一对壳瓣

原创空壳标本，以大扇贝 *Pecten maximus* 为形态参照。两瓣可各自摆放，左瓣较平、粉褐，右瓣浅乳色且明显隆起；右前耳有小足丝缺刻，非对称的不是两只耳朵的总体大小。依据：[英国海洋生物协会 MarLIN 的形态鉴别](https://www.marlin.ac.uk/species/detail/1398)、[Mason 描述生长纹的原始研究](https://plymsea.ac.uk/id/eprint/1853/1/The_age_and_growth_of_the_scallop%2C_Pecten_maximus_%28L.%29%2C_in_Manx_waters.pdf)。没有扫描、贴用馆藏照片或借纹路推算年龄。

- 实物化尺度：左 118.43 × 101.21 × 8.63 mm，右 119.33 × 101.77 × 30.49 mm。两个交付文件复导后，各瓣的实际截面各识别出 16 条宽放射肋。右前耳与后耳同角度轮廓的径向差为 2.60 mm；左瓣对应角度无此缺刻。每瓣 1,173 次竖直测厚约 0.49–2.01 mm，不等同于法线壁厚。
- 试渲时，单查腹缘未发现背铰方向张开的黑缝；现以真实几何刚性对合，82 对背缘测点相距 0.234–0.302 mm，121 对近腹缘测点相距 0.61–0.96 mm，两瓣三角面无穿插。交付的是可摆拍分离壳，不含软体、活动韧带或水密闭合。
- 1:1 特写还暴露出初稿同心细纹过疏。按 MarLIN 引述的约 0.1–0.3 mm 间距重作外壳切线法线。两瓣实际交付法线图的中央 30–75 mm 区间各读出 193 个纹峰；峰距 P10–P90 为约 0.22–0.25 mm，而不是给物种所有位置指定同一刻度。外壳原本的宽放射肋和大生长阶仍为几何。改进对照：`inspection-relay/striae-at-actual-size.png`。
- 本地 `assets/Studio/Pallia-N01/r03/`：BLEND、内嵌图像的 GLB、九张原创 PBR（两张外壳法线为 4096²，余七张为 2048²）、十张 1920×1440 Cycles 视图及验收 JSON。主图 `blend-pair-1920.png`，`blend-closed-1920.png` 用于核对合瓣姿态，`glb-notch-1920.png` 查看前耳。双格式同镜主图/纹理近景逐像素平均 RGB 差为 0.0057/0.0118（0–255，同机 Cycles）。
- 根目录运行 Blender：`pallia.py -- <新修订号>`；`valve_fit.py -- <修订号> blend|glb audit`。仅脚本和索引进 Git。

## Iride-V04｜海色千花玻璃镇纸

一只磨光清玻璃圆顶，包住 49 截原创复合花芯和彩色碎玻璃底。中心九瓣，外圈穿插青绿、深蓝、杏橙及胭脂色星花；每截花芯的上下切面、外围细条和侧壁都是真实表面分区，不是贴在玻璃外面的花纹。工艺结构参考[康宁玻璃博物馆的嵌芯镇纸](https://glasscollection.cmog.org/objects/7650/paperweight)和[该馆列出的复合玻璃棒熔合、包覆、切磨工序](https://glasscollection.cmog.org/objects/13140/paperweight)；不复刻藏品图样，也不把数码花芯作为制作配方。

- 两个交付文件分别复导：49 截花芯相互无面穿插；在花芯和底托上取 16,050 点向上下射线，最薄包覆方向仍有 1.589 mm 清玻璃。另取 39,249 个同 XY 点检查花芯相对色底，最小竖直间隙约 0.305 mm；此处由清玻璃填充，不是气泡。
- 透过实际曲面按折射定律追迹，中央花芯的正交横截投影从 8.1875 增至 11.9875 mm，约 1.464 倍。独立 Cycles 对照仅去掉玻璃、保持相机不变，BLEND 与复导 GLB 的中心行着色轮廓均为 352→515 像素（1.463 倍）。不是手持观察的通用放大率，也不保证所有实时 GLB 查看器的多次折射。
- 原尺寸特写暴露花瓣轮廓分段，中心花芯由每圈 128 段改善到 368 段，其余 248 段。为嵌色玻璃增加共用的轻微色丝和粗糙度。导出时实查八个色芯材质的颜色系数与共用纹理，避免中性纹理吞掉色芯原色。原大矩形灯斑也收成条光，能辨读被折射的边缘花芯。
- 本地 `assets/Studio/Iride-V04/r04/`：BLEND、嵌图 GLB、5 张原创 2048² PBR、10 张 1920×1440 Cycles 图、4 张 1200×900 光学对照图；本机同场景原生/复导 GLB 的主图、近景平均逐通道 RGB 差为 0.0225、0.0294（0–255）。主图 `blend-hero-1920.png`；`inspection-relay/compound-cane-actual-size.png` 为切面实像素裁图。
- 从根目录运行 Blender：`iride.py -- <未使用修订号>`；`cane_fit.py -- <修订号> blend|glb audit`、`section`、`optic` 与 `bare-optic` 分别核对包覆、色底及折射。只将脚本和索引送入 Git。

## Rivo-M04｜樱桃木横向卷帘文具柜（含开合动画）

原创桌面小柜：右端半圆回转，木帘向右让开两个文具格，回收在弧形侧壁后；不是另一套住宅场景。传统狭木条粘接帆布的结构参照 [LACMA 的 tambour desk](https://collections.lacma.org/object/69334) 及[圣路易斯艺术博物馆的横移式卷帘](https://www.slam.org/collection/objects/44840/)。横切木纹重点参考[普渡大学对黑樱桃木孔隙和木射线的说明](https://www.arboretum.purdue.edu/explorer/features/fnr-bk-cherry/)，没有沿用馆藏外形或照片贴图。

- BLEND 与 GLB **都保存可播放动作** `Rivo | Slide, reveal, close`，24 fps、第 1–96 帧。一个 28 骨骼机构使每根木条保持刚性，布背在相邻两根导骨之间过渡。并非用三张静态图冒充动画。完全关闭到开启行程 178 mm，黄铜拉手随首根木条移动。上、下弧形槽是真实空隙。
- 两格式逐帧复验各 2,688 个木条姿态，实际顶点对解析轨道的最大偏差小于 0.00007 mm；按实际顶点采样的最小槽边余量约 0.63 mm，木条端头吃入槽内至少 3.67 mm。39 个额外等距位置检查活动木条、拉手与固定部件及相邻木条，没有三角面干涉。逐帧查布背仍贴在木条上，中心接合量 0.028–0.070 mm。它是可播放的运动模型，不是木材涨缩、胶接或寿命的制造认证。
- 开门实渲发现旧稿左侧立板上下悬空。修正两端落座并给真正横切处独立端纹；50 对实际接合采样的嵌入量约 0.020 mm。包边与木条导槽仍保持分离。见 `inspection-relay/jamb-before-after.png` 与 `cherry-jamb-and-pull-actual-size.png`；双格式同镜位开门全景及黄铜拉手特写的平均逐通道 RGB 差为 0.0063、0.0964（0–255，同台 Cycles）。
- 本机 `assets/Studio/Rivo-M04/r04/`：BLEND、嵌图及动作的 GLB、9 张原创 2048² PBR、10 张 1920×1440 交付图及三张同机位关键帧。展开 `blend-opened-1920.png` 查看收纳格，`glb-track-1920.png` 为临时隐藏顶板的机构视图，不是另一份缺顶柜体。
- 新建本地修订 `rivo.py -- <新修订号>`。在真实文件上运行 `track_fit.py -- <修订号> blend|glb audit`、`contact`、`joint`、`motion`；`key-1` 至 `key-96` 按交付动作的原始帧渲染。只同步脚本和索引，不上传二进制。

## Citra-F01｜粉肉柚半果，横切汁囊与厚白皮

- **本地成品**：`assets/Studio/Citra-F01/r05/` 内有 BLEND、GLB、9 张原创 2048² 贴图、10 张 1920×1440 Cycles 成品图及同规格关透射对照图 1 张。提交只含脚本与本索引。用 Blender 5.2.3 从项目根运行 `scripts/asset_studio/citra.py -- rNN`（新修订目录）；`pulp_fit.py -- rNN blend|glb audit|tissue|fluid|pockets` 重开独立核验。
- **形体**：以[加州大学河滨分校文旦柚藏品](https://citrusvariety.ucr.edu/crc3244)了解粉肉/厚皮变异，以[美国农业部柑橘检验图解](https://www.ams.usda.gov/sites/default/files/media/Florida_Citrus_Inspection_Instructions%5B1%5D_1.pdf)核对剖面。作品是一枚自拟的无籽粉肉标本，不指定品种。13 瓣含 3,237 组独立闭合汁囊切面、厚白皮、瓣膜与八条中轴纤维；色素连续跨越瓣界，不借用实物摄影。
- **双格式实测**：221/221 条瓣膜探针露出；2,496 条果肉区域探针中 2,385 条命中汁囊。13 处剖面得外皮与白皮合厚 7.92–12.24 mm；所有八条中轴纤维均接入白瓤，16 端帽均未错接果肉，中轴洼深 4.12 mm。642 条有效射线得肉床在湿表面下 2.65–3.39 mm，169 处瓣膜脊连续。2,285 个开囊与 952 个完好囊尖的缘部减中心高度中位数为 0.139 / 0.002 mm；是作品几何量，不是实物组织学测量。
- **近景和限制**：固定机位关透射，汁囊近景 RGB 平均绝对差 20.69/255；保留透射时，重导 GLB 对原生近景仅 0.0149/255、整体 0.0065/255（同一 Cycles 布光）。切面呈块状多边形，未重建显微级细胞与流体运动；关闭透射在其他渲染器中的差异未测。

## Argus-N02｜印度孔雀上尾覆羽，双面穿透式眼斑

- **本地**：`assets/Studio/Argus-N02/r04/` 中保存 BLEND、GLB、羽轴原创建模贴图 3×2048²、10 张长边 1920 的成品渲染及 6 张 768×576 入射角对照。建模：`argus.py -- rNN`；重新打开本地文件：`plume_fit.py -- rNN blend|glb audit|roots`（或给定视角、长边、采样）。仅文本上库。
- **参考与造型**：印度孔雀（*Pavo cristatus*）雄鸟尾屏的上尾覆羽，不当作真正的尾飞羽。参阅 [Dakin 等的尾屏力学研究](https://doi.org/10.1371/journal.pone.0152759) 与[印度孔雀眼斑光学论文](https://pubmed.ncbi.nlm.nih.gov/30298782/)。原创约 239 mm 羽轴段，松散下羽枝和密集眼斑来自交错的实体羽小枝，正面着色、反面偏褐，没有眼斑底片或照片。展品形态不是个体分类凭证。
- **实体检查**：288/288 根主羽枝进入羽轴；50,066 个独立闭合羽小枝全部与所属小组的羽枝轴表面实际相交，两个文件分别通过。对眼斑和松散下部各打 1,800 条垂直射线，有 1,510 / 202 条碰到羽小枝，余下可透过；这不是生物标本的面积分数。
- **光学验收**：角蛋白/黑色素及空隙造成的实物结构色，用有正反面的倾斜几何和 7 种 `KHR_materials_iridescence` 材质近似。初稿导出时丢失扩展，后续发现 Blender 5.2.3 重导非默认厚度有偏差，定稿取两端一致的固定 400 nm 着色器厚度、分材质调整有效折射率。它不是羽毛的薄膜厚度测定或光谱重建。
- **实渲**：固定机位与白光光源的功率、距离，只改入射角（14° / 62°）；屏幕 RGB 关虹彩的平均绝对差分别为 12.31 / 8.08（8 位通道）。重导 GLB 与 BLEND 的同角差从 r03 的 4.58 / 3.84 降到 0.031 / 0.046；整体与眼斑原尺寸图差 0.009 / 0.051。受普通光照、遮挡、材质方向共同影响，并非整个角度差皆由虹彩贡献。

## Isola-P02｜等深线烫铜裸脊手缝本

- **本地成品**：`assets/Studio/Isola-P02/r08/` 中保留 BLEND、GLB、13 张 2048² 原创 PBR 图与 10 张 1920×1440 RTX Cycles 渲染。脚本 `isola.py` 生成新修订目录；`binding_fit.py -- rNN blend|glb audit|cords|self` 在实际重新打开的资产上检查。Git 只存程序与本索引。
- **装订结构**：参考[犹他大学 Marriott 图书馆的 Coptic binding 结构条目](https://oab.lib.utah.edu/artist_book_term/coptic-binding/)和[堪萨斯大学图书馆装帧模型](https://exhibits.lib.ku.edu/exhibits/show/bookbinding/byzantine-binding)，制作当代六站裸脊练习本，非历史文物复原。11 帖，每帖四张完整对折纸；共 44 张对折片、88 叶、176 个书写面。双封板各有六个真实孔；六条独立连续蜡线贯穿折口和封板。封面布纹、海岸等深线铜箔与蜡线纹理均为原创；不含可翻页动画。
- **针路验证**：两格式分别重开。264/264 次检查能射穿单张叶的折口孔，偏开孔位的 264 条射线则均遇真实纸壁；132/132 处有线。66 次绕前道线的环扣，各查 19 个角度（共 1,254），均同时照见内侧站线与绕行线。两者间表面间距约 0.20–0.22 mm，是几何净空而非受力强度。回归检查六条线不自穿、不同线之间不互穿，也不穿纸或封板。
- **近景**：早版布封面在布尔打孔后被空材质槽遮住，实渲后修正；最终版另分开处理线长方向与圆周方向的纤维尺度。原尺寸装订近景中，与光滑蜡线对照，同为线色的像素平均变化 21.53/255；重导 GLB 与 BLEND 该视图整帧只差 0.014/255。实际装订的翻开、受力及寿命未作模拟。

## Lucca-G02｜鞍棕皮野手手套，开窗 H 网与真实指套

- **本地成品**：`assets/Studio/Lucca-G02/r08/` 中有 BLEND、GLB、9 张原创 2048² PBR 图和 10 张 1920×1440 Cycles 渲染。由 `lucca.py -- rNN` 建新修订；用 `cavity_fit.py -- rNN blend|glb audit|webfit|trimfit|edgefit` 重开验收。GitHub 只收代码与索引。
- **形体与参考**：[美国棒球名人堂馆藏手套保护记录](https://baseballhall.org/glove-conservation)及[野手手套厂商技术介绍](https://www.rawlings.com/behind-the-rawlings-rev1x.html)用于核对腕口、网片、皮带和指套用途。作品是单独的原创鞍色手套，不含品牌标记。用有真实内里和背口的皮壳、实际开孔的双色 H 网、滚边及手滑入后的凹袋区区分背面和接球面。
- **双格式实测**：五条腕口至指端路径共 390 处采样，无一穿过皮壳；其中 56 处正确在开背处露出。24 条横向探针确认相邻指腔分隔。两窗 48/48 条探针透空，12 个皮壳与网片共轴孔有 60/60 条探针透过，两条连续生皮带在 36/36 个孔内深度点能被找到。调整皮带绕孔的折弯后，两条皮带不穿皮壳、网片或自身。五道沿实物曲面滚边附着；316 针及两处腕口滚边均实际接入皮面。
- **近景限制**：H 网、开背、掌面同灯位双格式整帧 RGB 平均差分别为 0.00425、0.00126、0.00123（255 级）。原尺寸看到内口锯齿后仅加密开背附近；720 条实射线测得轮廓局部二阶跳变 P95 从 1.416 降到 0.597 mm，重导 GLB 同样通过。逐像素核对了缚带穿孔、毛孔和裸露内里。皮面失形和手指运动未模拟；不作为真实手套的动作适配、尺寸认证或防护证明。

## Kestrel-C03｜燕麦奶油釉侧把壶，真滤孔与可提盖

- **本地成品**：`assets/Studio/Kestrel-C03/r06/`，BLEND、GLB、6 张 2048² 原创 PBR 图、10 张 1920×1440 成品图和 1200 像素对照图。用 `kestrel.py -- rNN cream` 生成新修订；`pour_fit.py -- rNN blend|glb audit|vessel` 重开核验。先前的铁褐流釉保留本地，未用作最终的暖家居配色。GitHub 仅存代码与索引。
- **形体与造型**：原创低身陶壶，侧把、空心壶嘴、可移壶盖、盖上通气孔和随壶身烧成的 19 孔陶滤；未复制展品。窑色变化是制作纹理，不模拟化学或窑火。铁釉早期形色研究参考[大都会艺术博物馆茶碗馆藏](https://www.metmuseum.org/art/collection/search/48117)；定稿采用暖米白的燕麦奶油釉，保留足底露胎。
- **结构验收**：两个格式的独立壶身、盖均闭合；19/19 滤孔、96/96 孔间实体、22/22 壶嘴段通路、44/44 壶嘴壁探针及盖孔通过。重新指定布尔连接处的三角化后，GLB 开边从早版 21 条降为 0。216 个盖沿高度检查得 0.0169–0.0231 mm 轴向净空，432 个径向检查 0.306–0.449 mm；盖从 0 到 16 mm 的十个抬起姿态没有穿插。在 46.5 mm 水平面以下，从实际腔体截面作两种数值积分，得 264.90–265.11 mL。非器皿容量公差、倾注流水或食品接触认证。
- **近景验收**：保持构图、照明、粗糙度与法线不变，把有窑火微差的底色替换为单色；局部 1:1 RGB 平均绝对差 28.37/255。正确颜色下的 GLB 重导与 BLEND 同一近场平均差 0.0072/255，差值是渲染结果而非实物测色。

## Morrow-L02｜浅白蜡木与燕麦色亚麻筒罩台灯

- **本地交付**：`assets/Studio/Morrow-L02/r04/` 内有 BLEND、GLB、8 张原创 2048² PBR 图、13 张长边 1920 的产品视角与开/关、去内衬光学对照。由 `morrow.py -- rNN` 在新修订中生成；`morrow_fit.py -- rNN blend|glb audit|loom` 重开核验。Git 只收代码与索引。
- **独立原创造型**：椭圆浅白蜡木底座、削细灯杆、圆筒渐展罩，保留露底环，不复用 Tide-L01 折纸提灯的结构。木纹参考 [USDA 白蜡木解剖说明](https://www.fpl.fs.usda.gov/documnts/TechSheets/HardwoodNA/pdf_files/fraxinuseng.pdf)，织纹参考 [V&A 对平纹经纬交织的说明](https://www.vam.ac.uk/articles/a-z-opus-anglicanum)；罩体使用闭合实体线束，不靠透明贴图。米色滚边、连续半透乳白内衬和三只暖色金属托杆分别建模。
- **双格式检查**：430 根独立经线与 120 根环形纬线，864/864 实射线正确读到平纹交替上下次序；18/18 经线区块接入上下滚边。1,152 条罩面采样中 176 条通过几何孔隙，384/384 条罩内衬探针能命中。三个托杆均与底环和金属座相接，内衬与内部发光体不重叠。孔隙统计是指定方向的实射结果，不是已校准的布料透射率。
- **光学**：开关仅改变可携带的灯泡自发光，机位、曝光与外照保持相同；另做一组低外照模拟晚间。压低中性外照的晚间对照中，罩上半区开关亮度差的 P75 为 29.18/255。保持灯泡、机位、曝光不变隐藏或保留内衬时，1:1 近景亮点 P99 由 254.78 降到 222.60/255，织纹垂直像素差 P90 由 7.93 升至 9.21/255。修正早期 GLB 导出的亚麻绒光色因没有乘原生权重而偏白的问题；修正版中等外照开灯图的重导 GLB 与 BLEND 整帧差 0.140/255，晚间开灯图差 0.191/255。实际电学、安全、实物照度与其他实时查看器均未测。

## Hale-W05｜浅枫木弯片托盘，双燕尾搭接与铜钉

- **本地交付**：`assets/Studio/Hale-W05/r05/` 含 BLEND、GLB、6 张 2048² 原创 PBR 图及 8 张 1920×1440 Cycles 成品图。由 `hale.py -- rNN` 建新修订，`tray_fit.py -- rNN blend|glb` 重开检查。所有二进制仅本机。
- **造型**：以[大都会艺术博物馆收藏的 Shaker 枫木椭圆盒](https://www.metmuseum.org/art/collection/search/2468)作弯片技法参考，创作可与奶油釉壶和亚麻灯搭配的独立低托盘。围边是连续弯木片，搭接处有两个实际羽薄燕尾、六枚头部略扁的铜钉和齐底四只薄软木脚。底板另用较平静的顺长纹，不把弯木纹路直接贴到另一个受力方向。
- **重开检查**：BLEND 与 GLB 均为闭合围边和底板，弯木片没有自相交；25 条搭接射线分别击中双层四个表面，层间最近样本 0.2195–0.2208 mm。四只软木脚均接合底板、六枚铜钉均接入围边。接缝近景的重导 GLB 与 BLEND 整帧 RGB 平均绝对差 0.0126/255。数值是作品几何检查，不是实物的湿胀、载重或食品接触性能。

## Eira-T06｜燕麦色羊毛毡收纳篮，陶红夹缝包边

- **本地交付**：`assets/Studio/Eira-T06/r02/` 内有 BLEND、GLB、6 张原创 2048² PBR 图、8 张 1920×1440 实际渲染。由 `eira.py -- rNN` 建新修订，`eira_fit.py -- rNN blend|glb audit` 重开。Git 只收程序与本索引。
- **材料和形体**：参考 [V&A 对机械毡化的材料说明](https://www.vam.ac.uk/blog/design-and-society/christien-meindertsma-on-wool)制作现代收纳篮，非历史复原。浅暖灰燕麦色厚毡、略内收的软角、两侧真提手、陶红羊毛包边及原色锁边线；不把毡做成一层编织网。首版顺圆柱 UV 的水平纤维被拉成长条，原尺寸核对后换成近似方形的物理尺度，另布置细小立体短绒。
- **双格式验证**：两个提手各 133/133 条探针通透，孔外各 38/38 条探针命中实体；84 个壁厚样本范围 4.20–5.59 mm。2,581 根独立、闭合短绒均与真实毛毡表面相接；连贯锁边线无自穿，八排包边都接入篮口。实际同视窗图，GLB 重导相对 BLEND 在整体、提手和包边的全图 RGB 平均差分别为 0.058、0.026、0.054/255。静态原创模型，未模拟装满后的变形或受力。

## Luma-B11｜奶油釉盆栽球兰，成对厚叶与双层蜡花

- **本地交付**：`assets/Studio/Luma-B11/r06/`，BLEND、GLB、27 张原创 2048² PBR 图及 10 张长边 1920 的 Cycles 图。由 `luma.py -- rNN` 建新修订；`hoya_fit.py -- rNN blend|glb audit` 重开检查。原图和主文件不进 Git。
- **素材研究**：依[英国皇家园艺学会球兰物种说明](https://www.rhs.org.uk/plants/8852/hoya-carnosa/details)及[其室内球兰栽植指南](https://www.rhs.org.uk/plants/hoya)做成深绿肉质叶、浅粉红心伞形花簇和可见扭绕。原创建模盆栽、枝叶与双层五瓣结构；不是原图扫描、个体品种凭证或自动生长动画。奶油釉盆、粗细不同树皮屑和弯木支撑是单件资产的一部分。
- **实物网格检查**：52 片对生叶均接入叶柄而且彼此无自穿型交叉。两簇各 28 朵的所有花冠接入花梗；每朵两个独立的冠层，共 112 层全部接合。两边藤茎和弧木的底端确实接入土中，490/490 个土面树皮屑与不平整的真实表面相接。早版浮空支脚、叶间穿插与平滑土面均由真实图和重开检查发现并处理。
- **近景**：同灯位重导 GLB 与 BLEND 的整体、花簇 FHD 整图 RGB 平均绝对差 0.0069、0.0173/255；花簇 1:1 保留浅粉肉质外冠、乳白内冠和红心细棱。未对整株生物力学、开花运动或实物栽植条件作模拟。

## Linden-I06｜白蜡木暖调桌钟，三针可播放

- **本地交付**：`assets/Studio/Linden-I06/r04/` 内有原生 BLEND、GLB、9 张原创 2048² PBR 图和 14 张 1920×1440 Cycles 图。脚本 `linden.py -- rNN` 生成修订；`clock_fit.py -- rNN blend|glb audit` 在本地重开验证。仅代码与索引进入 Git。
- **造型**：浅白蜡木分件座、暖米白印刷纸面、原绘十二个时位数字和 60 道刻度、灰色指针与一点氧化红色。钟面与玻璃是独立厚片；早期实际渲染在平玻璃上出现错误的凸透镜形变，修正了面的法线后，斜视也能看到全部刻度。重导 GLB 的整体和正面图与 BLEND 的全图 RGB 平均绝对差 0.00203、0.00328/255。
- **可播放三针**：60 秒展示从 10:08:28 开始，秒针扫过 360°，分针累计前进 6°，时针累计前进 0.5°。并非三针都复位的循环。实际重开文件每秒检查三个指针、各 183 个角度；两格式误差均低于 0.00005°。两格式分别检查 21 个样本姿态，指针彼此及相对玻璃、纸面和外壳无穿插。GLB 中三路曲线收拢到单一同步片段，不能误把三个独立动画当作一只钟。是静态家具资产加演示动画，不是接入系统时钟或机芯模拟。

## Tarn-S06｜浅白蜡木矮凳，凹弧纸绳编座

- **本地交付**：`assets/Studio/Tarn-S06/r03/` 含 BLEND、GLB、9 张原创 2048² PBR 图、10 张 1920×1440 Cycles 图。用 `tarn.py -- rNN` 建新修订；`paper_fit.py -- rNN blend|glb audit` 重开检查。Git 只同步脚本与索引。
- **材质与形体**：参考 [Carl Hansen & Søn 的纸绳编织介绍](https://www.carlhansen.com/en/en/inspiration/craftsmanship/weaving)，制作原创白蜡木小矮凳，不重制既有家具或借用其样式。凹弧坐面经纬分开建模、两端有实际绕梁回折，天然燕麦和浅赭条纹来自不同线股，能从底面看见穿绕。
- **验证**：80 根经、62 根纬，两种格式各 520 次实射线确认交错顺序正确。首版只有交错顺序正确，部分编绳仍自相穿过；定位实际穿插后缩小绳径为 2.50 mm，并修正起伏曲率。两格式再开，全部经向与纬向组合的 BVH 检查零穿插。各编绳组都接到两侧承托横梁，四脚均接合双向上梁及下撑。没有做承载、材料伸长或工艺公差试验。
- **原尺寸图**：以同灯位核对木孔、纸绳细纹、边绕线和座面弧度；编纹直接来自几何，非烘焙假眼。匹配光线下，全景与绕边近景的两格式 RGB 整帧平均差分别为 0.026、0.139/255。

## Sora-S07｜奶油水磨石三脚边几

- 定版 `r06`，本机 `assets/Studio/Sora-S07/r06/`。桌面约 432 × 446 mm、高 467.5 mm，米白矿物基底，暖白、赭石、陶红和低饱和石板色碎粒，三根淡白蜡木渐细桌腿独立成型，下有软木接地垫。
- 原创矿物图集仅负责综合色纹，不替代几何骨料。1181 块顶面颗粒以 467.516 mm 的共同平面磨平；346 块侧缘独立碎粒沿真实圆角下侧散布。桌面、颗粒、木腿和脚垫的接合在原生 BLEND 与重新导入的 GLB 上各做三角几何核对，两类碎粒全部扎根，顶、侧及彼此交叉数为零，三个腿座和脚垫都有接触。开放边为零（若存在导出分材边，在不保存的副本上以 1 nm 位置容差核对）。
- r02 去掉 r01 光滑顶面法线造成的假凹坑；r05 在平面加了原创石纹，r06 按实际弧长校准侧壁映射并取消一条等距颗粒带。RTX 4060 Cycles 的 1:1 侧壁裁片确认过渡更自然、两格式同视角平均 RGB 绝对差约 0.001/255；全貌、俯视和桌腿接合画面用于补充验收。10 张原创 PBR 图储存在本机。
- 水磨石做法参照 [NTMA 工艺问答](https://ntma.com/why-terrazzo/faqs/)，材质设计和几何完全原创。数字静态家具资产，不代表承载、耐污或量产验证。BLEND、GLB、贴图及高清图仅保存在本机。
- 源码：`sora.py`、`warm_terrazzo.py`、`terra_fit.py`、`studio_geometry.py`。

## Oriel-V05｜烟琥珀六浪口吹制玻璃花器

- 定版 `r01`，本机 `assets/Studio/Oriel-V05/r01/`。原创建模约 151.2 × 141.9 × 156.3 mm。淡烟琥珀腹体含七道不等距模纹，内壁变化弱于外纹；口沿有六道偏心软浪、实物感火抛圆唇，磨脚平面连续。实体只有一套封闭玻璃壳，口腔开放，不以 Alpha 或贴片模仿透明。
- BLEND 与实导入 GLB 均通过 149 道内腔垂直射线和 840 道内/外壁顺序射线；径向截距 2.906–5.544 mm，内底测试高度 7.030–7.248 mm，封闭实体及正体积完整。将 1.523 作钠钙玻璃光学参考而非实物鉴定；GLB 有 IOR、transmission 与 volume 扩展。
- RTX 4060 Cycles 实渲 9 张 1920 × 1440 图。全貌、1:1 口沿及固定条纹板的两格式平均 RGB 绝对差约 0.032、0.019、0.093/255。条纹板有/无玻璃的内部区域平均差 57.0/255，能直接看到实际条纹折弯；不是校准光学测量，也不代表任意实时查看器。
- 光学模具做法参考 [Corning Museum of Glass 的 dip mold](https://allaboutglass.cmog.org/definition/dip-mold)，可见光折射率参考 [Pilkington 技术公报](https://www.pilkington.com/-/media/pilkingtonredesign/downloads/usa/architectural/technical-bulletins/ats-129---properties-of-soda-lime-silica-float-glass.pdf)。原创造型仅作数字装饰，不代表防漏、强度或制造验证。所有模型和高清图仅保存在本机。
- 源码：`oriel.py`、`oriel_fit.py`。


## Tess-C04｜雾鼠尾草绿窑釉浅钵（r02）

- 本机 `assets/Studio/Tess-C04/r02/`；口缘包络约 268 × 260 × 72 mm，雾绿微开片釉、内釉积色与露胎修足，BLEND/GLB。
- 两格式均无开边及退化面；616 个壁厚探针、44 个足底支承探针；中心底壁约 6.15 mm。
- 8 张 1920 × 1440 独立正式图均复开，核过主体、口沿、内釉与足圈，双格式外观一致；未装入住宅，不代表食品接触认证。重跑：`tess.py`、`tess_fit.py`。

## Fallow-M05｜浅白蜡木手摇磨豆机（r02）

- 本机 `assets/Studio/Fallow-M05/r02/`；浅白蜡木机体、缎面暖青铜漏斗，独立抽屉、曲柄和内外磨芯。BLEND/GLB。
- 两格式各 22 网格；35 个抽屉位与 43 个曲柄角度无干涉，672 个磨芯采样最小间隙 0.696 mm，56 条进料开孔探针通过。
- 8 张正式图复开并查整体、抽屉、磨芯、握钮；未装入住宅，不代表实际磨豆性能。重跑：`fallow.py`、`fallow_fit.py`。

## Vela-T07｜燕麦亚麻细条纹拉链靠垫套（r06）

- 本机 `assets/Studio/Vela-T07/r06/`；燕麦亚麻染经棕条纹、斜裁缘条、双内折遮挡带与哑铜拉头，BLEND/GLB。
- 各格式 324 个线圈连结，零线圈对穿，83/83 开口探针通过；内翼未在表层形成显眼凸线。整体及拉链特写两种格式视觉一致。
- r06 四张正式图解码并目视验收；辅助角度保留 r05，仅作历史对照。未装入住宅。重跑：`vela.py`、`vela_fit.py`。

## H001｜矿物暖白折弯钢书立（r01）
- 本机 `assets/Studio/H001/r01/`；单件约 122 × 119 × 157 mm。折弯粉末喷涂钢板 2.6 mm，内侧弯半径 4.2 mm，软木底垫 1.8 mm；成对仍计一类。
- BLEND 重开、GLB 回导各四个可编辑件；焊合检查无开边，双侧均实测四点钢厚与九个承托/量规采样，2K 贴图打包；见 `h001_bookends.py`。
- 1560 × 1170 整体图及折边、软木局部已目视通过。未装入住宅，不代表实物承重认证。参考 Muuto Compile、BENT Heavy Duty。

## H301｜浅枫木搓衣板（r01）
- 本机 `assets/Studio/H301/r01/`，132 × 284 × 22.2 mm；连续铣槽浅木、两条内退软硅胶支承条。
- 两种格式各三可编辑件，45 条握孔通透射线及 18 个承托样点；搓面峰谷 4.66 mm，支承实测无缝。
- 整体、近景、背面实渲已复开目视，未装屋或声称实物使用测试。复建 `h301_washboard.py`。

## H101｜燕麦釉带罩黄油碟（r01）
- 本机 `assets/Studio/H101/r01/`；约 176 × 101 × 67 mm，燕麦釉盖与浅暖褐炻器底，双件可编辑。
- 双格式 16 点坐合、288 条定位射线、35 条净空探针；实测最小定位余量 0.989 mm、腔体净高至少 34.477 mm。
- 整体、提钮近景和开盖实渲已复开目视；不声称食品接触或制造认证。复建 `h101_butter_dish.py`。

## Silva-B12｜银透果荚干枝（r02）
- 本机 `assets/Studio/Silva-B12/r02/`。独立干枝，茶褐有脊茎、银白纸状隔膜、黄褐保留果瓣。
- BLEND/GLB 均 81 闭合网格，21 处枝梗及果隔膜实连接、6 保留果瓣与 4 种籽有附着，无隔膜相交。
- 9 张原定图与补充两张全枝安全构图均解码、目视；末梢完整，局部半透与边缘自然。保留原裁切镜头但不作全枝验收；未装入住宅。`silva.py`、`silva_fit.py`、`silva_frame_review.py`。

## Mira-C05｜奶油釉指环烛台与未点蜡烛（r02）
- 本机 `assets/Studio/Mira-C05/r02/`；暖釉炻器浅盘、镂空指环、独立蜡柱及三股棉芯。保留 r01，仅修正 r02 隐蔽蜡脚的两个截面。
- 双格式各六网格；792 条套筒探针实测 0.207–0.434 mm 径向间隙、0.037 mm 轴向间隙，蜡体和陶瓷相交为零，35 条指环通透射线。整体双格式及耳、蜡顶、盘面五张正式图均复开目视。
- 未点燃、未装入住宅，不代表真实热安全或制品认证。`mira.py`、`mira_form.py`、`mira_fit.py`、`mira_repair_r02.py`。

## H002｜浅榉木脱靴器（r01）
- 本机 `assets/Studio/H002/r01/`，124.5 × 300.7 × 58.0 mm；浅榉木、弹性护跟衬、两处底止滑。
- 两个格式共各 8 个独立件；4 个刚性跟形截面每侧余量 0.77–0.84 mm、6 个底承托点。非真实靴具承重试验。
- 整体与夹口细节实图通过，复建 `h002_boot_jack.py`。

## H201｜浅白蜡木戒指锥座（r01）
- 本机 `assets/Studio/H201/r01/`，直径约 30.1 mm、高 52.6 mm；暖浅木纵纹与独立嵌入皮底。
- 双格式各两件，49 个底脚相接探针，测试内径 15.7、18.2、21.0 mm 的圆圈均沿实际锥面落座。
- 整体、底脚近景及补充佩饰摆放场景均通过；戒圈为临时道具，不含在交付件中。`h201_ring_cone.py`、`h201_ring_cone_review_use.py`。

## H401｜暖黄铜袖珍卷笔刀（r02）
- 本机 `assets/Studio/H401/r02/`；主体约 32 × 18.4 × 10.5 mm，暖蜜色黄铜、独立不锈钢刀片和有槽镍色紧固件。
- 双格式三可编辑件，r02 所有面正确绑定材质；34 条轴向通道射线、入口约 8.39 mm、5 条排屑探针。保留 r01，不声称实际切削测试。
- 整体、刀片近景和尾部实图已验收。复建 `h401_pencil_sharpener.py`。

## H302｜雾鼠尾草绿宽浅浸洗盆（r01）
- 本机 `assets/Studio/H302/r01/`，449.5 × 332 × 114 mm。暖雾绿哑光 PP，宽浅开口、两端外翻底握、连续底脚圈。
- 双格式 99 条清空盆底射线、44 个接地采样点、14 个握槽探针，最小净空 18.6 mm，实测壁厚 4.71–7.09 mm。
- 整体、握槽、倒置脚圈三图通过。与提水桶在形体和用途上区分，未测试液密或承重。复建 `h302_soaking_basin.py`。

## H102｜燕麦釉立蛋杯（r01）
- 本机 `assets/Studio/H102/r01/`，外廓约 56.5 × 56.5 × 46.27 mm；连续炻器杯壁、暖燕麦釉与烤棕底足。
- 双格式闭合无退化；24 个底足承托采样、最薄壁 6.419 mm，三种测试蛋形环座与空杯勺形探针通过。
- 整体使用态及空杯细节实图已看。鸡蛋只在摄影临时场景、不随模型交付，不代表食品接触认证。`h102_egg_cup.py`。

## H203｜暖金柔弧实心指环（r01）
- 本机 `assets/Studio/H203/r01/`，21.94 × 21.94 × 3.85 mm，最窄内径 18.44 mm；暖金缎面、带独立粗糙度和法线的抛光边与连续内舒适弧。
- 两格式同形，正体积、无开边；217 贯通射线、192 触地采样、1056 内壁采样通过。
- 整体及抛边特写实图通过，无商标或真实尺寸适配承诺。与 H201 的临时佩饰道具分开，复建 `h203_ring.py`。

## H004｜悬空白蜡木门牌「27」（r01）
- 本机 `assets/Studio/H004/r01/`，木板 202 × 100 × 10 mm，独立暖黄铜数字、2 个金属间隔柱和实槽螺丝；数字为虚构示例。
- 双格式各 7 个实件；孔心距 162 mm，悬空柱 13 mm，实测驱动槽 1.16 mm，封闭体及 3 张贴图通过。
- 正面阅读性与背部安装细节实图通过；未做真实耐候及承重试验。复建 `h004_house_number.py`。

## H304｜雾面刻度洗衣液投放球（r01）
- 本地 Blender 与 GLB 均已复开；六槽 54 条贯通射线，入口 15.6 mm，盖座最大间隙 0 mm。
- 刻度实测 34.73 / 49.73 / 64.73 mL；雾面壳与可取软绿盖在整体、刻度侧视、GLB 槽细节三图均通过。
- 脚本：`scripts/asset_studio/h304_laundry_dosing_ball.py`；成品留本地 `assets/Studio/H304/r01`。

## H402｜白蜡木双深度桌面笔筒（r01）
- 本地 BLEND、GLB 复开四部件；78 条笔径取放、96 处壁厚，双仓落底高差 34.1 mm，三组装配网格均零相交。
- 浅木包边、软绿可取垫、隐藏铁镇和软木底；整体、内部分仓、装笔使用三图均通过，装笔道具不入成品。
- 脚本：`scripts/asset_studio/h402_pencil_cup.py`；成品留本地 `assets/Studio/H402/r01`。

## H104｜暖粉陶土餐巾拱环（r01）
- 本地 BLEND、GLB 复开均通过；25 个落地采样，180 条轴向通孔、1,800 条径向射线，餐巾束最小径向净空 2.83 mm。
- 暖粉低光釉、独立宽底与前唇旋削纹，已目视通过空环与穿亚麻的两张实图；亚麻布仅作道具。
- 脚本：`scripts/asset_studio/h104_napkin_ring.py`；成品留本地 `assets/Studio/H104/r01`。

## H403｜燕麦苔绿滑套橡皮（r01）
- 实际 BLEND、GLB 复检两闭合件：横向 450 点取样，11 档滑移、30 条贯通路径；套芯净空 0.170–0.618 mm，复核底部搭接。
- 温白芯、燕麦与苔绿纸套，整体、近景及后推使用图均通过，使用摆位只留在拍摄场景。
- 脚本：`scripts/asset_studio/h403_sleeved_eraser.py`；成品留本地 `assets/Studio/H403/r01`。

## H003｜独柱暖陶土信箱（r02）
- 实际 BLEND、GLB 均复查 43 个闭合零件、3 个立柱接面、4 个排水孔；5 条投信线、9 条取信线通畅。
- 暖陶土下折滴檐、独立雨槽盖与下翻门，整体、细节与开启三图通过。r01 终止由审计量程不足引起，未覆盖。
- 脚本：`scripts/asset_studio/h003_mailbox.py`；成品留本地 `assets/Studio/H003/r02`。

## H103｜浅青白釉双槽筷枕（r01）
- 实盘 BLEND、GLB 各复开，封闭且无坏面；两个槽各采 5,733 射线，参考筷尖离桌 13.64 / 13.83 mm，12 个底面探针无间隙。
- 原图浅底轮廓不足；另留栗色台与临时胡桃筷的整体、使用两图，两个鞍槽和支撑清晰，模型与原图保留。
- 脚本：`scripts/asset_studio/h103_chopstick_rest.py`、`scripts/asset_studio/h103_presentation_clay.py`；成品留本地 `assets/Studio/H103/r01`。

## H204｜浅暖金椭链横棒扣项链（r01）
- 本地 BLEND 与 GLB 各复开，70 个闭环与 69 对几何互扣；展开中心长 407.55 mm，横棒 13×1.72 mm，扣眼真实贯穿。
- 追加暖梅色背景整体及搭扣近景，链全轮廓和开启扣两端可辨；原浅底渲染保留。
- 脚本：`scripts/asset_studio/h204_necklace.py`、`scripts/asset_studio/h204_necklace_review_plum.py`；成品留本地 `assets/Studio/H204/r01`。

## H105｜双色釉立式纸餐巾架（r01）
- 实盘双格式封闭无坏面；28 个接地、35 个槽底及 42 条抽取射线，22 mm 厚纸叠最小侧净空 6.221 mm。
- 暖陶前挡和奶油釉后托，空架与插纸两张图均通过；纸叠不入模型。
- 脚本：`scripts/asset_studio/h105_upright_napkin_holder.py`；成品留本地 `assets/Studio/H105/r01`。

## H306｜燕麦色热泵干衣机（r01）
- 101 部件双格式复开；180 个后板孔与桥位、4 个前口探针、36 个开门姿态，门缘前廓留 38 mm。
- 灰玻璃门、金属内桶、抽水盒及绒屑维护口，整体、开门、GLB 维护三图通过；不宣称实际干衣性能。
- 脚本：`scripts/asset_studio/h306_heat_pump_dryer.py`；成品留本地 `assets/Studio/H306/r01`。

## H404｜三支装低反光握区黑板粉笔（r02）
- 三支共计一类，实盘 BLEND 和 GLB 中各为 63 mm，均接地、网格关闭、零坏面、零交叠。
- 瓷白、浅赭、淡鼠尾草握区和粉笔断面，黑板使用线仅作临时展示；整体及近景清晰。
- 脚本：`scripts/asset_studio/h404_blackboard_chalk.py`；成品留本地 `assets/Studio/H404/r02`，原失败修订保留。

## H005｜榉木肩托雨衣滴挂架（r02）
- 双格式实盘查验 15 个闭合件、4 个胶脚、4 条肩托通气路径、9 个接水落点，托盘坡差 15.222 mm。
- 浅榉肩托、燕麦色弯架、鼠尾草接水盒；整体、肩托近景和抽盘三个视角均已看图通过。
- 脚本：`scripts/asset_studio/h005_raincoat_valet.py`；成品留本地 `assets/Studio/H005/r02`，原失败修订保留。

## H006｜波齿带抽盘的鞋底刮泥器（r01）
- 双格式实盘均通过 12 个榫座、30 处齿峰及 15 条落泥线；托盘竖向净空 10.2 mm。
- 暖铸侧架与浅橄榄集泥盘；整体、刮棱近景、抽盘三图通过。与脱靴器及单纯鞋盘用途区分。
- 脚本：`scripts/asset_studio/h006_shoe_mud_scraper.py`；成品留本地 `assets/Studio/H006/r01`。

## H206｜暖金微扭开口手镯（r01）
- 双格式单闭壳、零开边与坏面；实际开口 31.50 mm，25 条开口射线、504 个内圈采样、178 个椭圆截面拟合姿势。
- 梅棕暗台整体、圆头与抛边近照均通过。非真人试戴结论。
- 脚本：`scripts/asset_studio/h206_open_cuff.py`；成品留本地 `assets/Studio/H206/r01`。

## H205｜暖金鹅卵石耳钉与可拆蝶堵（r01）
- 双格式每枚四闭合件；每枚 113 条穿孔线、616 条针与套筒线，实测针径 0.802 mm、通孔 0.896 mm、卡槽 0.690 mm。
- 暖缎面鹅卵石、抛面耳针与蝶堵整体及拆卸近景均通过。一对算一类；不作弹性或佩戴实测承诺。
- 脚本：`scripts/asset_studio/h205_pebble_studs.py`；成品留本地 `assets/Studio/H205/r01`。

## H305｜暖浅色压毡羊毛烘干球（r01）
- BLEND 与 GLB 实盘复开均见实心压毡核与 4,740 根实体卷纤维；50 个根点均嵌入，保留三张 2K 材质图。
- 第三组中性曝光的整体、掠光毡面近景与深亚麻 GLB 双球均通过。两球是展示实例，只记一品类；原曝光较浅的图未覆盖。
- 脚本：`scripts/asset_studio/h305_wool_dryer_ball.py`、`scripts/asset_studio/h305_felt_review.py`、`scripts/asset_studio/h305_felt_neutral.py`；成品留本地 `assets/Studio/H305/r01`。

## H307｜燕麦色便携衣物去球器（r01）
- 本地双格式复查 15 件、198 个真穿孔、594 条孔射线、132 处转子净空测点，最小护罩间隙 3.321 mm。
- 暖浅壳、鼠尾草键、独立烟琥珀储杯；整体、孔罩特写与 GLB 拆洗图均通过。非实际机器的性能或安全验证。
- 脚本：`scripts/asset_studio/h307_fabric_shaver.py`；成品留本地 `assets/Studio/H307/r01`。

## H007｜浅榉木自行车前轮地泊座（r01）
- 本地 BLEND/GLB 各过实盘；用 676×42 mm 参考轮型验证两侧净空各 4.2 mm，4 个脚撑与 7 mm 坡唇。
- 木导向板与橡胶衬，整体、导向近景及滚入负载示意图清楚；车轮仅展示，不入资产，未做实际承载试验。
- 脚本：`scripts/asset_studio/h007_bike_floor_stand.py`；成品留本地 `assets/Studio/H007/r01`。

## H106｜暖珊瑚釉烹饪勺沥汁碟（r02）
- 实盘 Blender 与 GLB 均通过，4,723 个成对厚度采样最薄 3.15 mm，估计收滴 17.69 mL、离最低口 2.22 mm；原薄壁 r01 未覆盖。
- 勺碗与勺柄分别落座、尾端架离地 11.60 mm；整体和胡桃勺使用图通过，展示勺不进成品。
- 脚本：`scripts/asset_studio/h106_spoon_drip_rest.py`；成品留本地 `assets/Studio/H106/r02`。

## H406｜暖铜色双环回形针（r01）
- BLEND 和 GLB 实盘单闭壳，线径 0.916 mm；形态键的 0.42 mm 夹纸见证测试 20 个近接点，保留 0.018–0.019 mm 净空。
- 整体、弯端特写与夹纸使用图均清楚；道具不进成品，也未做实际夹力试验。
- 脚本：`scripts/asset_studio/h406_double_loop_clip.py`；成品留本地 `assets/Studio/H406/r01`。

## H308｜浅鼠尾草手持挂烫机（r01）
- BLEND/GLB 复开 16 件，蒸汽面 15 真孔、45 条贯通射线，示意水位体积 118.72 mL，底厚 3 mm。
- 竖直喷头、站立握把与烟茶水胆；整体、孔面特写和 GLB 水胆图均通过，未测试蒸汽、电器或熨烫性能。
- 脚本：`scripts/asset_studio/h308_garment_steamer.py`；成品留本地 `assets/Studio/H308/r01`。

## H207｜雾绿暖金叶形胸针（r01）
- 双格式实盘复查九个固体件，96 个铰孔采样、138 个护座采样及 21 条开口射线，护座越过针尖约 0.69 mm。
- 雾绿浅釉、金属边与叶脉，正面整体与背面铰轴/针扣的单独近照通过。只做数字装配验证。
- 脚本：`scripts/asset_studio/h207_leaf_brooch.py`；成品留本地 `assets/Studio/H207/r01`。

## H405｜雾绿椭圆窗双卷轴修正带（r01）
- 双格式 15 闭合件，带宽实测 5 mm，69 条外滚轮射线对应 0.0556–0.0564 mm 净空，8 档前帽滑出位置。
- 燕麦浅壳与雾绿窗盖；整体、施贴头以及抬盖可见卷轴的服务图均通过。模型文件不改，审计射线修正后复验。
- 脚本：`scripts/asset_studio/h405_correction_tape.py`；成品留本地 `assets/Studio/H405/r01`。

## H107｜双釉钟形脚蛋糕台（r01）
- 双格式闭壳且无坏面；224 mm 承托区平面波动 0.1855 mm，台面最薄 7.447 mm，40 mm 偏心投影余量 24.462 mm。
- 燕麦辐棱钟脚、雾绿台面，整体、底座特写和盛放蛋糕三张实图通过；蛋糕不入成品。
- 脚本：`scripts/asset_studio/h107_cake_pedestal.py`；成品留本地 `assets/Studio/H107/r01`。

## H208｜燕麦釉面活动横棒袖扣（r01）
- 一对算一类，双格式每件六个实体；120 条铰孔射线、91 档转动，横棒离面板最小 0.811 mm，竖向适配参考扣洞。
- 暖金柔方与燕麦釉配合；整体与竖棒开启的细节图通过，照片动作不改原资产。
- 脚本：`scripts/asset_studio/h208_cufflinks.py`；成品留本地 `assets/Studio/H208/r01`。

## H008｜暖橄榄带实体表盘落地打气筒（r01）
- 双格式实盘检查 4 脚、杆套净空 1.02 mm、筒内半径 17.8 mm、开启夹嘴直径 8.24 mm、51 道表刻度和两端软管连接。
- 木横握、暖橄榄筒与夹嘴可辨，整体、仪表及软管细图通过；不声称实测胎压或密封。
- 脚本：`scripts/asset_studio/h008_bike_floor_pump.py`；成品留本地 `assets/Studio/H008/r01`。

## H309｜暖榉木桌面悬臂套袖熨板（r01）
- 实际双格式 20 件、42 条套袖通道射线，鼻部 85 mm 空间；两格式各约四千包边顶点，拟合最坏占比 0.7272。
- 独立悬臂用于套入闭合袖筒，整体、缝边、GLB 使用图清楚；袖筒仅用于摄影，未测真实熨烫。
- 脚本：`scripts/asset_studio/h309_sleeve_board.py`；成品留本地 `assets/Studio/H309/r01`。

## H407｜雾绿钢片长尾票夹（r01）
- 双格式均复查三闭合网格，两个真实卷边铰孔；夹口从 0.1906 mm 到 1.3906 mm 的造型可承容 1.33 mm 纸叠见证。
- 雾绿夹体和暖镍双把手，整体、铰接特写和夹纸图目视通过；纸叠不入成品。未做真实夹力或疲劳试验。
- 脚本：`scripts/asset_studio/h407_foldback_clip.py`；成品留本地 `assets/Studio/H407/r01`。

## H108｜香槟铜四槽吐司立架（r01）
- 双格式实盘八闭合件、120 条插取探针；四槽约 20.64 mm，吐司底离碎屑盘 6.8 mm、最小杆轨嵌入 4.265 mm。
- 香槟铜拱与暖瓷盘，空架与装吐司图通过；临时吐司不进资产。
- 脚本：`scripts/asset_studio/h108_toast_rack.py`；成品留本地 `assets/Studio/H108/r01`。

## H310｜米麦棉与雾绿羊毛双面裁缝烫馒头（r01）
- BLEND 和 GLB 各复检两轴凸度和 48 个包边点；纵轴两侧落差约 17.82 / 14.08 mm，用于曲缝而非平袖板。
- 两面主图、包边和省道使用四图通过；示意布不入模型，未做热或真实缝纫试验。
- 脚本：`scripts/asset_studio/h310_tailors_ham.py`；成品留本地 `assets/Studio/H310/r01`。

## H009｜松绿燕麦罩城市婴儿推车（r01）
- 实盘双格式复开前轮 148 mm、后轮 190 mm，四轮齐地、五独立束带、开口储篮与罩形验证。
- 空车整个、座位/遮篷近景和后侧实图均通过。是陈设模型，不作制动、折叠、承载或儿童安全声明。
- 脚本：`scripts/asset_studio/h009_city_stroller.py`；成品留本地 `assets/Studio/H009/r01`。

## H109｜暖柿陶土带低嘴浇汁船（r01）
- 两格式实盘封闭无坏面，360 点沿口采样、3,744 条内腔径向线；几何定义容积 375.49 mL，握孔 38.03 mm，注嘴侧翼高出 4.538 mm。
- 低敞口、奶油内釉、独立把手；整体和俯斜注嘴/内壁图均通过。无实际防滴或食品接触测试。
- 脚本：`scripts/asset_studio/h109_sauce_boat.py`；成品留本地 `assets/Studio/H109/r01`。

## H408｜亚麻燕麦板与雾绿布脊的三环活页夹（r01）
- 两个格式均 14 个闭合件、107.95 mm 环间距，三组形态键闭缝约 0.118 mm、开缝 10.731 mm；纸孔最小净空 1.344 mm。
- 整体、环座特写、真实开环和临时纸页使用图均通过。纸页不打包，不声称真实翻页寿命。
- 脚本：`scripts/asset_studio/h408_three_ring_binder.py`；成品留本地 `assets/Studio/H408/r01`。

## H010｜榉木弧顶门洞陈设护栏（r01）
- 两格式检查 12 个门框探针、11 根木栅与三个开门包络，最小底边 Z=39 mm。
- 浅榉木栅、暖鼠尾草 U 型框与独立调整件；整体、锁面细节、虚拟门洞开合三图都通过。仅陈设，不代表实际安全或安装合规。
- 脚本：`scripts/asset_studio/h010_pressure_gate.py`；成品留本地 `assets/Studio/H010/r01`。

## H410｜烟绿燕麦六格风琴分类夹（r01）
- 双格式验证 6 真槽、展开和压缩状态各 18 个底面支撑点和 24 对侧隙，收拢最窄槽 4.45 mm，兼容 297 mm A4 示意页。
- 独立站立、真布折与错位标签，整体、侧褶细节及插纸实图通过；纸只作照片。
- 脚本：`scripts/asset_studio/h410_concertina_file.py`；成品留本地 `assets/Studio/H410/r01`。

## H409｜陶土色可拆三指握笔器（r01）
- 双格式单件真通孔，216 条轴向线，7 mm 对边示意笔杆净隙 0.144–0.770 mm、最小壁厚 0.806 mm；三指槽独立清晰。
- 暖陶土哑光套、主图、通孔近景及套铅笔实图通过；铅笔不入成品。不作人体工学认证。
- 脚本：`scripts/asset_studio/h409_removable_pencil_grip.py`；成品留本地 `assets/Studio/H409/r01`。

## H311｜浅木单体裁缝凉压木（r01）
- 本地双格式实体复验，189 个底面射线显示底面变化 0.0075 mm，66 个握槽测点为 4.895–4.926 mm。
- 整体、木纹与握槽，以及补拍的 GLB 压缝图通过；布不进模型。不代表真实压烫性能。
- 脚本：`scripts/asset_studio/h311_tailors_clapper.py`；成品留本地 `assets/Studio/H311/r01`。

## H110｜暖琥珀枫木六槽蜂蜜蘸棒（r01）
- 实际双格式闭壳无坏面，576 条槽头射线；六槽深 2.756–4.115 mm，抓握区与桌面的净空 2.975–7.793 mm、两端支点均接地。
- 独材圆槽，整体和槽头近景均通过。不代表真实蜂蜜流动或食品接触认证。
- 脚本：`scripts/asset_studio/h110_honey_dipper.py`；成品留本地 `assets/Studio/H110/r01`。

## H210｜暖杏陶色错齿抓发夹（r02）
- 双格式 22 闭合网格，13 颗错齿、55 档启闭；夹嘴 1.25 至 18.32 mm。改后 138 个销径采样最小净隙 0.1257 mm，原相交 r01 保留。
- 整体和真轴/弹簧侧面通过，不宣称真实夹力或耐用性。
- 脚本：`scripts/asset_studio/h210_claw_clip.py`；成品留本地 `assets/Studio/H210/r02`。

## H011｜燕麦色烟透明双摆宠物小门（r01）
- 双格式实盘通道宽 167.6 mm，15 个通道射线采样，检查 ±63° 展示姿态。
- 暖燕麦饰圈、烟透明转板和扫条，整体、边缘细节及开启图通过；未做宠物实际适配、密封或锁闭试验。
- 脚本：`scripts/asset_studio/h011_manual_pet_flap.py`；成品留本地 `assets/Studio/H011/r01`。

## H211｜燕麦软包弧形发箍（r01）
- 双格式闭壳、453 条内衬径向和 51 条开端射线；刚性虚拟头形最小归一净隙约 3.01%，不作真人适配结论。
- 宽软包层、内侧细纹与尼龙芯，整体和衬边近景均通过。
- 脚本：`scripts/asset_studio/h211_headband.py`；成品留本地 `assets/Studio/H211/r01`。

## H312｜雾绿楔形熨斗停放座（r01）
- BLEND、GLB 实盘复验 17 个托肋、7 条中间空道、22 底轨采样；用现有 A196 底板 10,512 点确认几何净空，原资产不改。
- 整体、托肋特写与 GLB 实姿停放三图通过；止滑隔热仅造型，不作实际耐热认证。
- 脚本：`scripts/asset_studio/h312_iron_parking_rest.py`；成品留本地 `assets/Studio/H312/r01`。

## H209｜砖陶亚麻不等褶发圈（r02）
- 本地双格式实盘零开边，217 条内孔贯通与 128 个半径点；最小孔半径 16.21 mm，独立内弹带与真内外布壁。
- 不等距圆褶、细布纹和内沿接缝在新增低角度掠光图两张清楚；旧较平机位与 r01 保留。仅静态造型，无弹性试验。
- 脚本：`scripts/asset_studio/h209_scrunchie.py`；成品留本地 `assets/Studio/H209/r02`。

## H012｜暖苔双色双轮市场拉车（r01）
- 实盘双格式有 50 个独立件、两只 202 mm 轮、两站脚，9 个布袋内腔及 9 个开盖装载路径样本实际通畅。
- 暖苔燕麦织纹、开料盖和拉链侧细节在整体、使用、近景图均通过；不作防水或承载测试。
- 脚本：`scripts/asset_studio/h012_market_pull_trolley.py`；成品留本地 `assets/Studio/H012/r01`。

## H411｜暖珊瑚双孔办公打孔器（r02）
- 双格式实盘复查 16 姿态通道、80 mm 孔距、5 个 7.21 mm 喉部点，闭合入模 0.3628 mm；修正默认轴座形变后 r02 不再偏移。
- 压板与拉尺、双模和集屑盘，整体、机构及进纸实图都通过。不声明实际冲压力、张数或耐用。
- 脚本：`scripts/asset_studio/h411_two_hole_punch.py`；成品留本地 `assets/Studio/H411/r02`。

## H412｜雾紫软握订书钉拔除器（r01）
- 双格式 24 件、23 个形态通道，三姿态核验；默认爪开 9.410 mm，闭合错爪 1.937 mm，见证侧滑 0.86 mm。
- 扣片、转轴和弹簧单独可见；整体、开爪与纸上拔钉示意实图通过，道具不进模型。
- 脚本：`scripts/asset_studio/h412_staple_remover.py`；成品留本地 `assets/Studio/H412/r01`。

## H111｜榆木香槟轴承餐桌转盘（r02）
- 双格式实盘 16 滚珠、24 个旋转姿势和 5,376 处滚道净空比较；两端各 144 对安装采样均贴合。有效承托直径 362 mm。
- 整体、转盘分解及餐桌示意图通过。保留原 r01，不作实际耐久或承重声明。
- 脚本：`scripts/asset_studio/h111_lazy_susan.py`；成品留本地 `assets/Studio/H111/r02`。

## H212｜蜜枫木与雾青陶端单簪（r02）
- 本地两格式闭合无开边，256 对套箍和 320 对瓷端孔射线，81 条盲孔测量；实际套箍/瓷端最小净空 0.051/0.118 mm。
- 圆钝枫木杆、暖金双滚边与青釉端，整体和接头特写通过；r01 重复截面保留，未作实际佩戴测试。
- 脚本：`scripts/asset_studio/h212_celadon_hair_stick.py`；成品留本地 `assets/Studio/H212/r02`。

## H313｜暖浅洗衣机限位接盘（r02）
- 双格式实盘，289 盘面、20 周边、36 落脚和 64 限位采样，来自真实 A116 的四组脚隙 3.5 mm；凹汇水位低 7.551 mm。
- 整体、软胶脚座近景及实际 A116 临时摆放的 GLB 图通过；既有 A116 不改，不宣称真实防漏或承重。
- 脚本：`scripts/asset_studio/h313_washer_capture_tray.py`；成品留本地 `assets/Studio/H313/r02`。

## H112｜胡桃-浅白蜡通风厨刀收纳座（r01）
- 实盘两格式各查六通道 8–13 mm，27 条每槽尺寸样件接近射线；独立托盘深 20.6 mm，样件端离盘至少 21.6 mm。
- 原位双木侧开窗、梯形导条与陶色盘，整体和通风口近景通过；资产无随附刀具，不作实际流体/承载声明。
- 脚本：`scripts/asset_studio/h112_ventilated_knife_holder.py`；成品留本地 `assets/Studio/H112/r01`。

## H213｜香槟金单片回折领带夹（r01）
- 本地两格式单闭体、765 对夹口样点；最小法向间隙 1.790 mm，1.18 mm 理想织物余量 0.580 mm。
- 双细压线、圆滑入口与实物式滑夹，整体、夹口近景及搭领带图通过；领带临时展示不入模型。
- 脚本：`scripts/asset_studio/h213_tie_bar.py`；成品留本地 `assets/Studio/H213/r01`。

## H013｜暖矿物灰双舱落地包裹投递箱（r01）
- 实盘两格式 60 个独立 UV 部件、7 套 GLB 材质，两条装取矩形几何通道各自清楚。不是 H003 信箱放大。
- 陶棕上翻斗、下取包门和独立缓冲底；整体、收包、取包、细节四图均通过。道具纸箱不进模型；无实际防盗或天气认证。
- 脚本：`scripts/asset_studio/h013_parcel_drop_cabinet.py`；成品留本地 `assets/Studio/H013/r01`。

## H113｜燕麦釉五毫升分度定量糖罐（r01）
- 实盘两格式检验 37 档旋转均无两口同开；几何计量腔 5.0053 mL、储腔估算 454.13 mL，转子轴隙 0.10/0.12 mm。
- 燕麦陶罐、灰绿入出口与暖铜旋环，主图、爆炸构造图均清楚；无实际颗粒流量、防潮或质量精度承诺。
- 脚本：`scripts/asset_studio/h113_metered_sugar_pourer.py`；成品留本地 `assets/Studio/H113/r01`。

## H315｜暖可可卡扣透汽熨斗保护鞋（r01）
- 双格式实盘 12 个真蒸汽窗与现有 A196 的 12 个凹口对位，60 条贯通、24 条隔桥与 36 个托位点验证，鞋底留 0.65 mm，无外壳与扣件穿模。
- 整体、通孔细节与 GLB 套上真实 A196 的临时展示图通过。无真实蒸汽、耐热或兼容性承诺。
- 脚本：`scripts/asset_studio/h315_press_through_iron_shoe.py`；成品留本地 `assets/Studio/H315/r01`。

## H114｜暖香槟透明宽腹醒酒器（r01）
- 两格式实盘 960 个壁厚样点，2.608–7.402 mm，32.824 mm 实颈孔；750 mL 的模型液位为 41.84 mm、面积约 279.24 cm²。
- 鬈颈、低注嘴与光学厚底清楚；空壶主图和装液示意图均通过，示意液体不入成品。
- 脚本：`scripts/asset_studio/h114_wine_decanter.py`；成品留本地 `assets/Studio/H114/r01`。

## H214｜暖白蜡木绒衬首饰盒（r01）
- 两格式模型实盘复查 90 个开合姿态、264 个销孔采样和 280 个戒指槽采样。开启到 102°，盖壳最小净隙 0.510 mm、五道戒指槽最窄 1.366 mm。
- 白蜡木、浅蘑菇色软格及黄铜双轴，开盖整体与绒格近景通过。无实际绒层夹持、承载或耐用声明。
- 脚本：`scripts/asset_studio/h214_jewelry_case.py`；成品留本地 `assets/Studio/H214/r01`。

## H413｜燕麦与灰绿斜面办公计算器（r02）
- 两格式复开各 24 个独立按键形态，288 个孔壁点，键程 1.04 mm、最小间隙 0.2447 mm；r02 修后数字网面无退化。
- 主图、刻字/液晶近景及书写场景清楚；示意纸不入库，不代表计算功能。
- 脚本：`scripts/asset_studio/h413_office_calculator.py`；成品留本地 `assets/Studio/H413/r02`。

## H316｜暖灰绿木摇柄双辊绞衣机（r01）
- 两格式实盘 74 闭合件，29 点辊口净空 1.80 mm，10 条轴孔、65 个排水坡点、10 个夹座量点和摇柄整周轴向净隙 18 mm。
- 暖青架、暖白滚筒和胡桃摇柄，整体、辊口与 GLB 模拟夹布三图清楚；无真实挤水/受力声明。
- 脚本：`scripts/asset_studio/h316_twin_roller_wringer.py`；成品留本地 `assets/Studio/H316/r01`。

## H414｜胡桃木柄四带旋转日期印章（r01）
- 两格式实盘核验 4 条独立 12 格字带，三种状态各测 315 个印面点；实际可形成 14 MAR 2026、24 MAR 2026、25 APR 2027 的凸字轮廓。
- 胡桃木、灰绿框和深梅橡胶字带；整体、真实凸字与纸上印迹示意三图通过，不代表实际墨迹性能。
- 脚本：`scripts/asset_studio/h414_rotary_date_stamp.py`；成品留本地 `assets/Studio/H414/r01`。

## H115｜胡桃提把真金属丝餐桌防虫罩（r01）
- 两格式实盘 1,728 条真孔射线，丝径 0.22 mm，罩可容直径约 303 mm、高 54 mm 见证餐盘，整圈接地。
- 圆拱胡桃把和细网出图，整体/丝网细节均可辨，网孔不是半透明贴图；不作真实防虫标准承诺。
- 脚本：`scripts/asset_studio/h115_mesh_food_cover.py`；成品留本地 `assets/Studio/H115/r01`。

## H215｜暖橡木圆腔单表腕表上链器（r01）
- 两格式实盘 384 条转杯径向线、73 个数字姿态；最小转杯径隙 1.360 mm，软枕旋转净空 22.98 mm。
- 暖木罩、古铜环与软枕，含临时无牌腕表的整体图及裸机近景通过。腕表不进成品，无电机或真实上链声明。
- 脚本：`scripts/asset_studio/h215_watch_winder.py`；成品留本地 `assets/Studio/H215/r01`。

## H015｜暖陶低跨儿童平衡车（r01）
- 两格式 636 mm 轴距、两轮直径 302 mm，约 201 mm 跨高，座杆可切换几何高度 39 mm。
- 无脚踏/站板，陶粉车架、棕把与座面，整体及转向/座位近景清楚；停车托仅照片。无儿童安全性能声明。
- 脚本：`scripts/asset_studio/h015_sandpiper_balance_bike.py`；成品留本地 `assets/Studio/H015/r01`。

## H314｜暖骨白洗衣机双路进水切断阀与地面探头（r01）
- 两格式实盘 38 个闭合件，四个真口、104 个弯管壁探点，两路最小区间距 62.4 mm；独立地面探头六触点取样。
- 整体、黄铜端口、GLB 墙面/地面示意图清楚。仅外观与几何，不代表实际安装、防水、电气或切断性能。
- 脚本：`scripts/asset_studio/h314_washer_inlet_guard.py`；成品留本地 `assets/Studio/H314/r01`。

## H016｜暖燕麦可侧换门底毛刷挡风条（r01）
- 两格式实盘 23 组独立网格、2,480 根闭合刷丝与五个调节槽。贯通轨留 108 mm 展示抽换空间。
- 整体、毛刷近景、侧抽与门底安装示意均通过；门扇只是照片道具。未做气密、阻燃或摩擦测试。
- 脚本：`scripts/asset_studio/h016_fallow_brush_door_sweep.py`；成品留本地 `assets/Studio/H016/r01`。

## H415｜杏白铰盖可换芯印台（r01）
- 实盘两格式 17 件、7 个姿态通道、15 印面采样，90×50 mm 印面与盖内净空 3.34 mm，墨芯可抬起 9.2 mm。
- 杏白铰盖、黄铜轴和深梅色绒垫，开盖、纤维、闭盖和更换姿态四图均通过。仅造型，不作储墨或密封声明。
- 脚本：`scripts/asset_studio/h415_hinged_ink_pad.py`；成品留本地 `assets/Studio/H415/r01`。

## H014｜暖青绿折叠三轮脚踏滑板车（r03）
- 两格式实盘 70 独立网格，双 120 mm 前轮与 96 mm 后轮，折叠后舵柱高约 157.88 mm；踏面九点和后罩两位置复查。
- 整体、收折、轮组近景通过；r01 和 r02 保留，不作真实制动、承载或儿童安全承诺。
- 脚本：`scripts/asset_studio/h014_reedline_kick_scooter.py`；成品留本地 `assets/Studio/H014/r03`。

## H017｜暖钛外装双节折臂闭门器（r01）
- 两格式复开 31 个独立网格，0°、22°、43°、57° 四姿态的三处销轴关系通过。
- 原首图低反差，暗色门框的额外安装与开启实图清楚；模型与旧图保留，无真实速度、防火或承载认证。
- 脚本：`scripts/asset_studio/h017_sere_scissor_arm_closer.py`、`scripts/asset_studio/h017_h018_alt_photo.py`；成品留本地 `assets/Studio/H017/r01`。

## H018｜暖黄铜水滴环叩门器（r01）
- 两格式复查真贯通销和独立承击块；闭合接触面差约 0.02 mm，展示抬起后分离 73.44 mm。
- 暖金环与墨棕底座，暗木门板补拍整体与抬环近景通过；未实际测试冲击、声或安防。
- 脚本：`scripts/asset_studio/h018_river_stone_ring_knocker.py`、`scripts/asset_studio/h017_h018_alt_photo.py`；成品留本地 `assets/Studio/H018/r01`。

## H116｜暖珊瑚摆臂桌面拉可雷特融炉（r01）
- 本地双格式实盘 0–90° 每 10° 无刚体干涉；托架落座零差，枢轴径隙 0.450–0.454 mm，接盘 4.9 mm 深。
- 暖暗舞台补拍整体与出餐姿态，托盘、斜奶酪和转臂清楚；示意奶酪不进成品，不含电气/温控。
- 脚本：`scripts/asset_studio/h116_raclette_melter.py`、`scripts/asset_studio/h116_presentation_sienna.py`；成品留本地 `assets/Studio/H116/r01`。

## H217｜雾苔青陶拱形耳饰展示屏（r01）
- 双格式实盘六个闭合件、30 个真孔，每孔 32 位核验；面板最薄 6.70 mm、木槽两侧净空约 0.880–0.906 mm。
- 松烟木脚、软木座及陶拱，暗色整体和裸孔细节清楚；临时耳饰不进入模型。
- 脚本：`scripts/asset_studio/h217_earring_screen.py`；成品留本地 `assets/Studio/H217/r01`。

## H216｜肉桂皮绒衬旅行首饰卷（r01）
- 双格式 19 个可编辑件，6 真穿孔、口袋最窄约 8.42 mm，三个临时戒围数模检查。整块背片和扣舌分别核验高度。
- 低曝光可可背景的耳饰/戒圈使用图与缝口细节通过；原图和模型不改，道具不导出。
- 脚本：`scripts/asset_studio/h216_jewellery_roll.py`、`scripts/asset_studio/h216_jewellery_roll_review_cocoa.py`；成品留本地 `assets/Studio/H216/r01`。

## H019｜香槟色双套筒带遮片门镜（r01）
- 实盘两格式验证四片独立光学几何、内遮片 109° 展示、两种透射材质；镜轴、遮片与夹筒均能编辑。
- 主图、轴端和门板安装内侧图通过；门板仅作照片。不声称实际视场/认证或隐私性能。
- 脚本：`scripts/asset_studio/h019_loam_optical_door_viewer.py`；成品留本地 `assets/Studio/H019/r01`。

## H416｜森林绿黄铜花纹干式压花器（r01）
- 两格式实盘三姿态共 990 个模面样点；40 mm 互补图模，杆行程 7.922 mm、闭合纸隙 0.218 mm。
- 暖绿喉体、栗棕把和实黄铜互补模，整体与近景均通过；不声明实际压花力、纸张适配或制造能力。
- 脚本：`scripts/asset_studio/h416_dry_embossing_press.py`；成品留本地 `assets/Studio/H416/r01`。

## H317｜暖燕麦灰绿双风道烘鞋座（r01）
- 真实两格式 47 个闭合件、两中空风道、16 个开放侧窗，原 A166 拖鞋内 18 个位置测得最小几何净隙 1.018 mm 且零穿模。
- 整体、孔窗近景与 GLB 真鞋临时装入图均通过；原 A166 未改、不打包，也不承诺实际风量或温度。
- 脚本：`scripts/asset_studio/h317_twin_duct_shoe_dryer.py`；成品留本地 `assets/Studio/H317/r01`。

## H117｜丁香浅暖亚麻折叠餐巾（r01）
- 真实两格式单连续 430 mm 方料，49 条四层探针，最小层间气隙 1.717 mm，920 段实体针脚，不是平面贴图。
- 折层整体与织边近景均通过；只作静态折叠造型，不是布料物理测试。
- 脚本：`scripts/asset_studio/h117_folded_linen_napkin.py`；成品留本地 `assets/Studio/H117/r01`。

## H318｜茶透筒外置洗衣排水纤维过滤器（r01）
- 双格式实盘 13 个闭合零件、3,344 个实际滤孔、176 个连接肋，10 条口轴和 56 处弯管内半径验证；可拆篮 16 处落座样点。
- 浅绿盖、茶透滤罐、黄铜真中空弯口；整机、细节、GLB 拆篮三图均通过。仅造型，不代表流量或过滤效能。
- 脚本：`scripts/asset_studio/h318_washer_drain_fiber_filter.py`；成品留本地 `assets/Studio/H318/r01`。

## H218｜胡桃托盘 14 规格戒围量具（r01）
- 两格式实盘 14 规格 15–21.5 mm，249 点每规格孔径、83 点每槽配合；最大孔径误差约 0.0065 mm。整套仅一品类。
- 真钢数字、深梅绒槽与木托盘，整体和移出一枚看槽的图都通过；不作实体量具认证。
- 脚本：`scripts/asset_studio/h218_ring_gauge_kit.py`；成品留本地 `assets/Studio/H218/r01`。

## H118｜砖暖红把双钳口海鲜开壳钳（r01）
- 两格式实盘两档圆钳口 11.081/16.301 mm、每侧 14 道钝防滑纹，7 档数字开合，铰销径隙约 0.171–0.173 mm。
- 整体与圆钳口近景清楚；不作真实承压、食品接触或耐用性声明。
- 脚本：`scripts/asset_studio/h118_shellfish_leg_cracker.py`；成品留本地 `assets/Studio/H118/r01`。

## H417｜暖砂灰绿容器手摇碎纸机（r01）
- 两格式实盘 114.1×2.75 mm 真实进纸口、8 组可转零件、服务抬起间距 35.2 mm，转把姿态验证。
- 暖砂上盖、灰绿透明存纸箱，整体、开口和进纸使用图均通过。无安全等级、碎纸性能或软件数据销毁声明。
- 脚本：`scripts/asset_studio/h417_manual_shredder.py`；成品留本地 `assets/Studio/H417/r01`。

## H319｜暖骨白鼠尾草毡头去渍预处理笔（r01）
- 两格式实盘 8 个闭合件、1,800 根毡纤维，112 个盖净隙点和 119 个斜头表面采样，最小盖壁净隙 0.357 mm。
- 整体、毡尖细节与 GLB 接触布面示意图通过；区别于整桶投放，未装化学内容，不作去污效果声明。
- 脚本：`scripts/asset_studio/h319_felt_stain_pretreat_pen.py`；成品留本地 `assets/Studio/H319/r01`。

## H020｜暖铜室内门用独立链节防护链（r02）
- 两格式实际 12 个闭合链节，两种展示姿态都保持 13 处交套，节距 12.4 mm。r01 未覆盖，端点计算改双精度。
- 深木门环境中的整体、细节与门缘微开图通过；仅陈设，不作强度或安防评级。
- 脚本：`scripts/asset_studio/h020_ember_interior_door_chain.py`；成品留本地 `assets/Studio/H020/r02`。

## H119｜暖杏石灰岩餐位名牌座（r01）
- 两格式实盘 58 mm 贯通矮槽，宽 1.342–1.596 mm、后倾 11.75°；39 条插卡线和 15 个软底点均过。
- 暖杏石底、深铜后座，空座与立卡实图通过；卡片仅道具。
- 脚本：`scripts/asset_studio/h119_place_card_holder.py`；成品留本地 `assets/Studio/H119/r01`。

## H418｜暖陶盖 A4 热熔过塑机（r01）
- 两格式实盘 29 个部件，241.5 mm 真通道，62 个辊子位置采样；正常辊隙约 0.358 mm、释放后 2.108 mm。
- 整体、端口、临时过纸与拆壳外观均通过。无实际加热、覆膜、电器性能承诺。
- 脚本：`scripts/asset_studio/h418_thermal_laminator.py`；成品留本地 `assets/Studio/H418/r01`。

## H021｜暖石色可拆斜接窗用纱网框（r01）
- 两格式实盘两向封闭纱丝 384 / 566 根，网距 1.48 / 1.42 mm，15 个开孔采样；不用透明片模拟网。
- 整体、压条及窗内安装图均通过，窗架仅为照片场景。无防虫等级或窗型兼容承诺。
- 脚本：`scripts/asset_studio/h021_silt_window_insect_screen.py`；成品留本地 `assets/Studio/H021/r01`。

## H219｜暖陶土双指套美妆刷洗垫（r01）
- 两格式实盘三件闭合，真排液沟落差约 2.775 mm，36 个挂孔射线，64 个双指见证点最小净隙 0.788 mm。
- 条纹、凸粒与挂孔整体、翻面看指套两图均通过；无实际清洁效果或舒适度声明。
- 脚本：`scripts/asset_studio/h219_brush_washing_pad.py`；成品留本地 `assets/Studio/H219/r01`。

## H022｜暖棕包覆钢索窗限位器（r01）
- 两格式实盘关窗与 −13° 两姿态中索长均 178 mm，铸鼻端与相对窗座可编辑。与 H020 实链不同。
- 整体、固定座近景及微开窗图通过；窗口仅拍摄，不代表实物防坠、安装或安防标准。
- 脚本：`scripts/asset_studio/h022_umber_sheathed_window_restrictor.py`；成品留本地 `assets/Studio/H022/r01`。

## H320｜暖灰绿排水软管 U 形导架（r01）
- 两格式实盘 47 处开放侧口、141 个示意软管径向点，最小净空 0.796 mm。五条扎带眼真孔和 16 个立管定位点通过。
- 整体、内槽特写及 GLB 导向示意图通过；软管/立管不进模型，非实际安装规格。
- 脚本：`scripts/asset_studio/h320_washer_drain_u_guide.py`；成品留本地 `assets/Studio/H320/r01`。

## H419｜灰梅色开盖式桌面标签打印机（r01）
- 实盘两格式 33 件、21 条出标口射线，卷宽 58.08 mm，轴芯径隙约 0.270 mm，开盖高度变化约 109.95 mm。
- 整体、BASIL 标签近景、开盖卷仓与背口四图通过；不声明真实打印或电子性能。
- 脚本：`scripts/asset_studio/h419_label_printer.py`；成品留本地 `assets/Studio/H419/r01`。

## H023｜暖胡桃木独立叶片横向百叶（r01）
- 两格式复开各 24 独立叶片；开 5° 时投影净缝 29.451 mm，合 63° 时投影叠压 7.749 mm，三张 2K 木纹保存。
- 整体、梯带特写和两种窗内姿态照片均通过，窗框仅摄影，不声明真实遮光系数或儿童安全。
- 脚本：`scripts/asset_studio/h023_bracken_wood_venetian_blind.py`；成品留本地 `assets/Studio/H023/r01`。

## H220｜暖燕麦圆三角绒面粉扑（r02）
- 两格式实盘五闭合件，侧织带 72 个角度和净空探针，最小开口余量 0.441 mm；两侧锚固定，滚边凸出 0.427–0.494 mm。
- 玫瑰绒与实滚边，暗石台低机位织带和反翻绒面补拍通过；旧模型 r01 空目录与原机位保留。
- 脚本：`scripts/asset_studio/h220_velour_powder_puff.py`、`scripts/asset_studio/h220_velour_powder_puff_review_madder.py`；成品留本地 `assets/Studio/H220/r02`。

## H221｜暖无花果伴杏色折叠睫毛梳（r01）
- 双格式 23 独立钝齿，齿间最小 0.748 mm；181 个折叠姿态，最小槽底净隙 0.630 mm，闭合齿尖低于护唇 6.578 mm。
- 开放的齿列已用原分辨率裁区实见，折叠、收纳图通过。仅造型，不作真实眼部适用或安全承诺。
- 脚本：`scripts/asset_studio/h221_folding_lash_comb.py`；成品留本地 `assets/Studio/H221/r01`。

## H120｜硬壳野餐保温箱
- r01。可翻盖浅奶油顶、青瓷绿硬壳、珊瑚色搭扣和两侧提手。闭合、打开和铰链特写均可读。
- BLEND 重开及 GLB 回读通过：11 个部件组，实际箱腔约 22.59 L，铰链径向间隙 0.215 mm，开盖 10–104° 八个位置通过几何检查；不宣称保温、密封或承载性能。
- 配方 `scripts/asset_studio/h120_picnic_hard_cooler.py`；模型和三张验收图保留本机。

## H222｜旋转唇膏管
- r01。粉玫瑰色旋管、香槟内套和可拆中空帽，斜切膏芯与双螺旋机构有三张可读的验收图。
- BLEND 重开和 GLB 回读通过；真实双螺旋槽及导槽，73 个角度和 2920 个从动销截面样点通过几何检查，18 mm 升降；不作材料、生产配合或化妆品功能声明。
- 配方 `scripts/asset_studio/h222_rotary_lipstick.py`；模型和图片本机保存。

## H321｜可补充牙线盒
- r01。雾茶色外壳、浅鼠尾草色翻盖，牙线实际从导孔穿出；近照可辨内凹切片，回导图展示独立补充线轴。
- BLEND 重开和 GLB 回读通过；穿线孔、线轴、切片下方空间及七个开盖姿态通过几何检查，不作牙科或材料功效声明。
- 配方 `scripts/asset_studio/h321_refillable_dental_floss_box.py`；模型和三图保留本机。

## H025｜成对窗台花箱夹架
- r01。成对浅鼠尾草色弯带绕过窗台，旋紧垫和托臂前唇可见；安装视图中的粉陶花箱仅为展示。
- BLEND 重开和 GLB 回读通过，44 个闭合 UV 网格，夹垫间距 36.95 mm，四个支撑托垫同高。仅几何验证，无承载或防坠声明。
- 配方 `scripts/asset_studio/h025_tern_window_planter_clamp.py`；模型、空载图、特写和安装图保留本机。

## H121｜手柄铰接压蒜器
- r02。暖鼠尾草手柄、缎面浅金属杯和可拆筛盘，平放、开盖及筛孔细节均已观察；保留 r01，不计入验收。
- 重建筛盘为 37 个实际锥形通孔，消除 r01 的 GLB 退化三角；新 BLEND 和 GLB 双验通过。101 处运动采样检查压杆、活塞与杯的间隙。仅几何核验。
- 配方 `scripts/asset_studio/h121_garlic_press.py`，模型和渲染保留本机。

## H421｜翻页润指海绵盒
- r01。浅青釉外壳、暖软木提手和琥珀色湿指海绵；主图、海绵近景与合盖图可读。
- BLEND 重开和 GLB 回读通过。可拆五孔托架、分件棉芯与真实水槽，棉芯同时接触水面内与海绵底；仅几何验证。
- 配方 `scripts/asset_studio/h421_fingertip_moistener.py`，模型和图片存本机。

## H024｜弧形墙装帘束座
- r01。暖黄铜开口臂和深灰绿亚麻明确分离；主图及夹布补拍通过，原画与模型保留，布为摄影示意。
- BLEND 重开和 GLB 回读均通过，13 个闭合 UV 网格，包含墙座、两实际固定孔及圆钝前挡。
- 配方 `scripts/asset_studio/h024_calima_curtain_holdback.py`、`scripts/asset_studio/h024_calima_alt_photo.py`；模型和图存本机。

## H420｜预打孔收据穿纸针座
- r01。暖橡木底、圆头收据杆和浅橄榄色防护帽。宽主图完整留白，特写可见帽仓，使用图纸张不随资产。
- BLEND 重开与 GLB 回读通过：实测杆、底座固定件、圆顶帽和停放窝空间；只面向预打孔纸张，未做锋利尖端。
- 配方 `scripts/asset_studio/h420_receipt_spindle.py`，模型、主图和使用图留本机。

## H322｜台式储水式冲牙器
- r01。暖骨色机座、茶霜水箱、雾绿柄与真实绕管；主图、换嘴特写和 GLB 拆箱图验收通过。
- BLEND 重开及 GLB 回读通过，39 个闭合组件、真实水腔、两支通孔喷嘴和中空软管。仅几何验证，不声明电气、水压或医疗性能。
- 配方 `scripts/asset_studio/h322_countertop_oral_irrigator.py`，模型与三图存本机。

## H026｜画轨与可调悬挂线
- r01。暖象牙细轨、两钢索和可移动落点。主图、轨口特写及悬画示意通过；样画只作示意。
- 实际 BLEND 重开和 GLB 回读通过，50 个闭合部件，下开口轨槽，吊点横移 85 mm，挂钩升降 45 mm；仅几何核验。
- 配方 `scripts/asset_studio/h026_emberline_wall_picture_rail.py`，模型与三图留本机。

## H123｜铰接钢丝煮蛋切片器
- r01。暖砖色底、燕麦蛋托、香槟金属框及独立细钢丝。平置和开盖使用图均可读，白煮蛋是摄影示意。
- BLEND 重开与 GLB 回读通过，九段钢丝与九条真实收纳槽通过 54 个位置检查，八个几何开合姿态通过。
- 配方 `scripts/asset_studio/h123_hinged_wire_egg_slicer.py`，模型和渲染存本机。

## H027｜织面吸音墙板
- r01。暖砂红织面和浅木斜接框，细节见织纹；拆解图明确分开织面、纤维芯体与背板。
- 实际 BLEND 重开和 GLB 回读通过，16 个闭合体、可编辑分层和打包贴图；不声明实际声学性能。
- 配方 `scripts/asset_studio/h027_ochre_fold_acoustic_wall_panel.py`，模型和三张渲染留本机。

## H323｜侧窗透气陶瓷牙刷立座
- r01。青灰圆釉体、独立三足和双侧窗。空座、通风窗和 GLB 放入牙刷后的位置均已目检；旧牙刷仅是未改动摄影道具。
- 实际双格式复开通过。5 个闭合件、真实双滴道和对刷柄实体的适配空间；仅模型几何，不声明卫生或通用适配。
- 配方 `scripts/asset_studio/h323_aerated_toothbrush_stand.py`，模型和三图留本机。

## H122｜连续钢丝马铃薯压泥器
- r02。暖樱桃木圆握柄、真实贯通挂孔、浅金属套头和一根连续七条压面的弯曲钢丝。总体和压面特写实际可读。
- 重建木柄挂孔消除 r01 导出非流形，双格式实盘通过；六道 6.1 mm 开放间隙及共面压面通过。r01 保留且不计数。
- 配方 `scripts/asset_studio/h122_wire_potato_masher.py`，模型和两张渲染留本机。

## H028｜柔软家具桌角包覆件
- r01。暖陶粉双翼贴合形体，翻底有实际三角空腔、内衬和浅筋；模拟台面只用于图像。
- 实际 BLEND 重开及 GLB 回读通过，10 个闭合体，五处角位净空通过。仅造型，不保证人身、儿童安全或黏附性能。
- 配方 `scripts/asset_studio/h028_frove_table_corner_cushion.py`，模型与内外两图保留本机。

## H423｜拇指套环式压页器
- r01。暖胡桃木双翼和苔绿软内圈；正视、内圈近照及双翼贴住书页的使用图通过，书页仅摄影道具。
- BLEND 重开和 GLB 回读通过，四个闭合件、240 个真实内孔截面与双翼纸面接触点检查通过。
- 配方 `scripts/asset_studio/h423_thumb_reading_ring.py`，模型与三图留本机。

## H225｜手持锥形散粉刷
- r01。亮胡桃油木细柄和香槟空芯金属套；整体斜放与刷头纹理近景通过。
- 实际 BLEND 重开和 GLB 回读通过，2,920 个真实闭合毛束、镶入均匀；区别 H219 洗刷垫与 H220 粉扑。仅造型和几何验证。
- 配方 `scripts/asset_studio/h225_tapered_makeup_brush.py`，模型及渲染均存本机。

## H029｜家具墙系织带
- r01。浅燕麦织带、两端低调金属座与开槽中扣。主图、扣具细节和墙与家具之间示意通过。
- 实际双格式复开通过，32 个闭合网格；25 mm 织带、独立套环和销轴可编辑。仅造型，无实物安装或防倾倒性能声明。
- 配方 `scripts/asset_studio/h029_nettle_furniture_anti_tip_strap.py`，成品与图留本机。

## H224｜滑盖式六格眼影盘
- r01。暖浅陶底与可移透明滑盖；移盖后可实见六块暖中性色，原图与补拍均保留。非 H223 单盘镜盖。
- 两格式实际复开通过，18 个闭合件、双真 C 形导槽与 81 滑动姿态，滑盖 40 mm 行程。
- 配方 `scripts/asset_studio/h224_eyeshadow_palette.py`、`scripts/asset_studio/h224_eyeshadow_palette_review_uncovered.py`；模型和图留本机。

## H223｜带镜翻盖粉饼盒
- r01。暖陶椭圆壳、内嵌镜、粉芯与独立压粉盘；留白宽图完整、镜面有低调反光梯度，结合原特写与合盖图。
- BLEND 重开和 GLB 回读通过，原件不重建；实际网格 560 个铰轴截面样点通过，新验收消除原三角共享边取样误判。
- 配方 `scripts/asset_studio/h223_pressed_powder_compact.py`、`scripts/asset_studio/h223_pressed_powder_compact_review_wide.py`；模型与图片保留本机。

## H324｜单轴牙膏卷管器
- r01。暖砂底、苔绿双支座、香槟卷轴与蜜木旋钮，空机、穿槽近景和原 A213 软管示意见图。
- BLEND 与 GLB 回读通过，实盘卷轴穿槽、径向和轴向间隙通过；与 H316 双辊绞水机构不同。原软管不改、不导出。
- 配方 `scripts/asset_studio/h324_toothpaste_single_mandrel_winder.py`，模型及三图保留本机。

## H030｜可开盖双槽地面过线桥
- r01。暖砂坡面、陶土铰接盖；整体、真槽和翻盖全开照均可读。示意线不导出。
- BLEND 重开与 GLB 回读通过，27 个闭合体、两条实际贯通槽、四条落地条和 78° 开盖空间；无电气、通行或承载声明。
- 配方 `scripts/asset_studio/h030_hearthpath_dual_channel_floor_cover.py`，模型与图留本机。

## H424｜倒挂晾干式毛笔架
- r01。暖白蜡木拱梁、五枚铜钩和青釉滴盘。空架、挂钩近景和五笔悬挂示意均通过；毛笔仅用于摄影。
- 实际 BLEND 重开及 GLB 回读通过，14 个闭合件；钩位节距 44 mm，可拆盘，最长见证笔距盘底约 50.2 mm。
- 配方 `scripts/asset_studio/h424_calligraphy_brush_hanger.py`，模型和三图留本机。

## H124｜手摇离心甩干沙拉篮
- r01。浅叶绿开孔转篮、透明集水盆与燕麦盖、珊瑚曲柄。闭盖主图、开盖与独立传动实拍通过。
- BLEND 重开及 GLB 回读通过。108 个真实开孔，约 3.21 L 转篮，九种角度实际净空；GLB 保留透明材质参数。仅几何核验。
- 配方 `scripts/asset_studio/h124_salad_spinner.py`，模型和三图留本机。

## H422｜A4 薄型通电描图灯板
- r01。雾绿壳、暖砂边、薄四层结构和玻璃面；暗棚补图可见发光工作面与纸上线稿，原图全部保留。
- 实际双格式复开通过。312.4×221.4 mm 完整工作面、折脚、侧电源口和边尺可辨；仅几何，不声明电气或亮度规格。
- 配方 `scripts/asset_studio/h422_tracing_light_pad.py`；模型、原图和补拍本机保存。

## H325｜双握柄弧形刮舌器
- r01。暖缎钢钝圆弧与双雾松绿握片，整体、钝边和尺寸对照图均通过；参照牙刷不导出。
- 实际 BLEND 重开和 GLB 回读通过。五个闭合件，27 个连续弧截面及握套净空检查通过；无口腔卫生、临床或使用效果声明。
- 配方 `scripts/asset_studio/h325_double_grip_tongue_scraper.py`，模型和图均保留本机。

## H032｜门廊四瓶鲜奶交接箱
- r01。雾绿固定交接箱、浅陶木质盖，实见四个单独竖直井、缓冲底和开启后的装取空间；不同于可携带野餐保温箱。
- BLEND 重开和 GLB 回读通过，36 个闭合网格。仅造型，无冷藏和食品安全保证。
- 配方 `scripts/asset_studio/h032_clover_doorstep_milk_dock.py`，模型与三图留本机。

## H125｜带侧窗苹果去芯器
- r01。暖梨木、深铜接箍与真中空钢管；总体和侧开释芯窗口近景均通过。
- BLEND 重开及 GLB 回读通过；轴向净孔与侧窗口的几何探针通过。仅模型演示，不声明实物性能。
- 配方 `scripts/asset_studio/h125_open_tube_apple_corer.py`，模型和两图存本机。

## H426｜弧底滚动吸墨器
- r01。暖胡桃木弧底、暖铜开口把手、可换桃色吸墨纸；整体、近景及沾墨纸示意图已验收。
- 实际 BLEND 重开和 GLB 回读通过，八个闭合件，五种滚动角度仅纸面接触台面，几何净空约 0.72–0.80 mm。
- 配方 `scripts/asset_studio/h426_rocker_blotter.py`，模型和三张图保留本机。

## H327｜带贯通腔的牙套辅助咬棒
- r01。暖豆沙圆润短管，两端贯通、上下有短浅槽。整体、孔口与透明托盘参照图通过，托盘不打包。
- 实际 BLEND 重开和 GLB 回读通过；一体闭合单通道，166 个贯通孔位置与外槽压力无关的几何检查通过。无咬合、医疗或适配声明。
- 配方 `scripts/asset_studio/h327_hollow_aligner_seater.py`，模型和三图均在本机。

## H034｜齐平木面提取式地板检修盖
- r01。暖浅木嵌条、双折提环与低位套框。整体、下沉提环和移开盖板后净孔清楚，摄影地板不导出。
- BLEND 重开及 GLB 回读通过，29 个闭合网格，提环收起平齐、翻出位置及开口净空完成验证。无承载或防火认证。
- 配方 `scripts/asset_studio/h034_alden_flush_floor_hatch.py`，模型和渲染留在本机。

## H126｜台式单果樱桃去核压机
- r01。燕麦搪面悬臂、肉桂木钮、桑莓色座与琥珀落核杯。总体及实际单果定位示意通过；樱桃为临时摄影道具。
- 实际 BLEND 重开及 GLB 回读通过，11 个闭合体、通孔和约 31 mm 下压行程检查通过；区分 H125 苹果长芯管。
- 配方 `scripts/asset_studio/h126_countertop_cherry_press.py`，模型和两图本机保存。

## H228｜可拆平收假发支架
- r01。蜂蜜桦木交叉插片、可拆顶圈和软垫，完整、窗孔近照、拆平和假发示意见图；无人物、假发不随资产。
- 实际 BLEND 重开与 GLB 回读通过，七个闭合体、八个真透孔、61 个互插姿态与顶圈安装距离检查通过，无承载保证。
- 配方 `scripts/asset_studio/h228_portable_wig_stand.py`，模型和四图留本机。

## H427｜圆钝竹制折纸压痕器
- r01。温琥珀竹面、缓收圆钝端和浅拇指窝。整体、端部和折纸接触示意均通过；纸不打包，不是裁刀。
- 实际 BLEND 重开及 GLB 回读通过，单一闭合实心体，压面连续，真实最端厚度约 1.6–2.5 mm。
- 配方 `scripts/asset_studio/h427_bamboo_crease_burnisher.py`，模型与图均保存本机。

## H035｜四扇脚轮手风琴折叠隔断
- r01。较暖的木框和干玫瑰织面；整件、脚轮/铰链特写与半收、展开四张照片验收。
- 实际 BLEND 重开及 GLB 回读通过，133 个闭合网格、七个接地脚轮和九处铰接，三个使用姿态；无防夹、额定载荷声明。
- 配方 `scripts/asset_studio/h035_sorrel_rolling_accordion_divider.py`，模型与四图本地保存。

## H127｜掌压旋转蔬菜螺旋切丝器
- r01。燕麦掌圈、灰橄榄模座和旋转护手；真落料口、刀面及临时蔬菜压装图可读。
- 实际 BLEND 重开及 GLB 回读通过，中心实出口、模孔、六齿和压把运行净隙验证通过；和 H129 平移切片不同。
- 配方 `scripts/asset_studio/h127_palm_vegetable_spiralizer.py`，模型和三图留本机。

## H328｜带可提孔篮的义齿浸泡盒
- r01。暖燕麦浸泡盒、雾绿翻盖、暖陶独立孔篮，整体、孔位和取篮的 GLB 视图通过。
- 实际 BLEND 重开及 GLB 回读通过，10 个闭合部件、84 真底孔、铰轴和八个开盖姿态。仅几何，不宣称清洁、水密、消毒或医疗。
- 配方 `scripts/asset_studio/h328_denture_soak_basket_case.py`，模型及三图保留本机。

## H031｜双端回墙木楼梯扶手
- r02。暖浅木连续倾斜握杆、端部回墙和三套浅古铜托座；整体、托座近照、楼梯见证三图通过。
- 重建托座窄折弯倒角后，BLEND 重开和 GLB 回读通过。连续握持直段离墙净距约 59.85 mm。仅几何，不声明结构或法规符合性。
- 配方 `scripts/asset_studio/h031_larkspur_inclined_wood_handrail.py`，本机保留模型、图片与未计数 r01。

## H428｜三行盲文点写板与圆头点笔
- r01。深砂玫瑰铰接上盖、杏金定位底、白蜡木握笔。开启、网窗、压合及纸片示意图通过；示例纸仅见证。
- 实际 BLEND 重开及 GLB 回读通过。48 个真实通窗、288 个对应凹穴、1,440 个点笔通路与贯通铰链按几何核验；不作规范符合或使用声明。
- 配方 `scripts/asset_studio/h428_braille_slate.py`；模型与四图保留本机。

## H425｜有引墨槽和独立墨面的砚台
- r01。暖茶灰石、单独白蜡木托和向深池下降的真实磨面。暗棚主图和使用图显示深墨面而非过曝光斑；临时磨墨条不随资产。
- 实际 BLEND 重开和 GLB 回读通过，四个闭合件、30 个磨面检查点和 11 个引墨槽位；原资产和图片保留。
- 配方 `scripts/asset_studio/h425_inkstone.py`，模型、原图和补拍留本机。

## H229｜华夫织面系带晨袍
- r01。温蜂蜜燕麦色织面、开放袖筒、不对称领口、松结腰带和真胸侧袋，整体及纹理近景通过；无人形模特。
- 实际 BLEND 重开及 GLB 回读通过，12 个闭合裁片、袖口和袖窿及真实袋口；与扣襟衬衫不是颜色变体。
- 配方 `scripts/asset_studio/h229_waffle_wrap_robe.py`，模型和两图留本机。

## H128｜双头瓜果取球勺
- r01。暖木握柄、烟古铜接箍和两端薄金属球碗，整体与果球、排气孔近照通过，瓜球只作摄影见证。
- 实际 BLEND 重开和 GLB 回读通过；七个闭合件、两个真实排气孔。作为一个品类计数，区别带活动刮片的硬冰淇淋挖球器。
- 配方 `scripts/asset_studio/h128_double_melon_baller.py`，模型与两图本机保存。

## H226｜罩式发髻定型网
- r01。暖褐开放交叉网和弹性低圈。低侧光补图能逐格辨读网眼、丝圈与罩住发髻见证的姿态；无头发或人偶随资产输出。
- 实际 BLEND 重开和 GLB 回读通过，56 根独立真实纱线、63 个贯通菱形孔和 30 处交错。原件和原图均保留。
- 配方 `scripts/asset_studio/h226_hair_bun_shaping_net.py`、`scripts/asset_studio/h226_hair_bun_shaping_net_review_chestnut.py`；模型及渲染留本机。

## H036｜铰臂折叠式外窗遮阳篷
- r01。暖烟铜、肉桂浅条织篷与燕麦缝边；整体、铰臂近景、收篷和真实窗场景见图。窗为临时摄影见证。
- 实际 BLEND 重开和 GLB 回读通过，77 个闭合组件，非缩放的固定长双臂与四行程、铰眼、卷轴处几何通过。无建筑或承载性能声明。
- 配方 `scripts/asset_studio/h036_bracken_folding_awning.py`，模型和四图留本机。

## H033｜室内跨高差门槛缓坡
- r01。暖砂缓坡和高端衔接薄唇；较深补拍清楚显示从低坡脚到 34.6 mm 高端与门槛接面。原图和几何保留，门槛不导出。
- 实际 BLEND 重开及 GLB 回读通过，19 个闭合体、三条连续缓升路径和五条底垫。无实际无障碍合规、轮椅适配或额定承载。
- 配方 `scripts/asset_studio/h033_sable_sill_threshold_ramp.py`、`scripts/asset_studio/h033_sable_sill_alt_photo.py`；模型和渲染保存于本机。

## H329｜可抽绳悬挂皂网袋
- r01。暖棉麻实体经纬、低饱和陶土条纹及百里香抽绳管。整体、实织孔近景和 GLB 真实肥皂见证均可读；旧皂块不随资产。
- 实际 BLEND 重开与 GLB 回读通过，10 个闭合部件、48 处贯通织孔、三股绳和真吊眼、旧皂块插入净空核验。
- 配方 `scripts/asset_studio/h329_soap_saving_pouch.py`，模型和三图留本机。

## H429｜折平式桌面反射提词器
- r01。暖木与哑赭护框、真实 45° 透明分光镜和可拆深色罩。开启、正向读取 TAKE A BREATH 和折平收纳均通过；示意屏词只在摄影场景。
- 实际 BLEND 重开和 GLB 回读通过，16 个闭合组件，真实分光路径、后相机观察孔与折平净空通过。仅几何模型，无光学产品性能声明。
- 配方 `scripts/asset_studio/h429_fold_flat_teleprompter.py`，模型和三图留本机。

## H326｜带透气帽的径向牙间刷
- r01。暖陶色短柄、双绞芯、径向浅色刷丝、茶霜护帽；带黑暖侧光补拍后，叶色握区和每根细丝都可辨，原图都保留。
- 实际 BLEND 重开及 GLB 回读通过，336 根闭合刷丝，6 个贯通透气窗，护帽两种插位的几何核验；无医用尺寸、适配或疗效声明。
- 配方 `scripts/asset_studio/h326_radial_interdental_brush.py`、`scripts/asset_studio/h326_brush_contrast_review.py`；模型和图本机保存。

## H037｜双板带对流翅片暖气片
- r01。暖焦糖玫瑰搪面、真实顶栅、青灰墙，整件、前压纹和翅片服务角度及窗下示意见图，窗不进交付。
- 实际 BLEND 重开与 GLB 回读通过；107 闭合网格，两组各 31 对流翅片、32 个贯通顶孔及空心接管。仅造型，不作热功率或建筑声明。
- 配方 `scripts/asset_studio/h037_ember_bay_panel_radiator.py`，模型和四图留本机。

## H129｜双轨卡持护手蔬菜薄片器
- r01。烟椒红置架、暗云杉承料板、暖棕滑动护手和实际落片口。主图、轨道与刀阶特写、临时胡萝卜薄片见证均通过。
- 实际 BLEND 重开及 GLB 回读通过，双 T 轨在 36 个位置验证 179 mm 行程；实际刀阶约 2.8 mm。与 H127 旋切丝用途不同。无实物安全或切削性能声明。
- 配方 `scripts/asset_studio/h129_captive_rail_mandoline.py`，模型和图留本机。

## H230｜水洗牛津布长袖扣襟衬衫
- r01。暖橄榄织面、贝色扣、前胸弧袋与后肩拼线。整体、前襟/袖窿近景和后视实际通过，无人物。
- 实际 BLEND 重开与 GLB 回读通过；12 个闭合裁片，真实袖口、袖窿、胸袋、7 个门襟扣眼和 14 个纽扣孔。非 H229 系带晨袍变色。
- 配方 `scripts/asset_studio/h230_washed_oxford_shirt.py`，模型和三图留本机。

## H430｜带物理滑盖的桌面摄像头
- r01。暖烟熏木配重底、鼠尾草头壳、肉桂陶色滑舌。镜头开、遮闭及后部接口三个实际视图清楚。
- 实际 BLEND 重开和 GLB 回读通过，开放时 71 个视线透过，遮闭时同样 71 个被实件挡住；具真实 USB 口和小俯仰头。仅造型，无电气或隐私安全保证。
- 配方 `scripts/asset_studio/h430_desktop_webcam.py`，模型与三图留本机。

## H330｜可滑拆刷头长柄身体干刷
- r01。烟熏蜂蜜栎、百里香掌带、暖色真实刷丝，整体、植毛及 GLB 抽出刷头后可见滑轨。
- 实际 BLEND 重开和 GLB 回读通过，17 个闭合组件；96 个实际植毛孔、3,936 根闭合纤维和七个无干涉滑轨位置。非家务刷或洗发软齿刷。
- 配方 `scripts/asset_studio/h330_body_dry_brush.py`，模型和三张渲染本机保存。

## H431｜机械文稿逐行定位尺
- r01。暖白蜡木纸边低轨、黄铜七档、珊瑚抬杆和清晰窄窗。整体、放在文件上以及分行近景通过，稿件道具不进模型。
- 实际 BLEND 重开和 GLB 回读通过，11 个闭合体，38.4 mm 逐行运动，当前与邻行的真视线检查。区别虚拟提词和托书压页。
- 配方 `scripts/asset_studio/h431_mechanical_line_guide.py`，模型与三图留本机。

## H039｜浅拱交织壁炉网屏
- r01。暖烟铁浅拱、烟铜内边、实际编织面、双弧支脚和底垫。整体、原分辨率实线近景和炉龛示意验收；炉龛不进资产，无火。
- 实际 BLEND 重开和 GLB 回读通过；276 条几何纱线成真实网目，不以透明纹理替代。仅造型，无防火或安全等级。
- 配方 `scripts/asset_studio/h039_ember_veil_hearth_screen.py`，模型和四图留在笔记本。

## H131｜菠萝旋切成环取芯器
- r01。暖银双径刀、烟铜双 D 接头和暖胡桃横把。整体、双径与连续果肉出环示意均通过，水果只摄影。
- 实际 BLEND 重开和 GLB 回读通过；约 11 mm 实螺距、贯通内芯和卸柄后滑出果环的裸轴净空。区别苹果去芯及蔬菜旋切丝。
- 配方 `scripts/asset_studio/h131_pineapple_ring_extractor.py`，模型与三图本机保存。

## H227｜双凹槽调妆板和双头刮棒
- r01。暖象牙釉、实际拇指孔、双浅盲池和双头刮棒支座。全景加第二轮有色膏在真实凹池中，圆形池沿可辨；膏是临时摄影。
- 实际 BLEND 重开和 GLB 回读通过，6 闭合体；真孔、两种不同深度盲池和可取放的刮棒通过。与眼影盒不同，正式资产不附膏。
- 配方 `scripts/asset_studio/h227_cosmetic_mixing_palette.py`、`scripts/asset_studio/h227_cosmetic_mixing_palette_review_raked.py`、`scripts/asset_studio/h227_cosmetic_mixing_palette_review_filled_wells.py`；模型和图保留本机。

## H432｜阔弧托枕式桌面耳机架
- r01。油润樱桃木细弧、燕麦底和蜂蜜色曲面垫。空架、托枕特写和真实耳机位置均通过；耳机摄影道具不导出。
- 实际 BLEND 重开和 GLB 回读通过，11 个闭合体；止滚唇、软垫配合、耳杯离台几何均通过。仅造型，不声明承重。
- 配方 `scripts/asset_studio/h432_desktop_headphone_stand.py`，模型和三图留本机。

## H040｜弧托通风柴薪架
- r01。焦褐弧形挑空托带、烟铜边和两枚铸拱脚，整体、弧带细节、临时装柴图通过。柴薪不随资产。
- 实际 BLEND 重开及 GLB 回读通过：26 个闭合体、空心纵梁、四条弯托和三处通风间距。仅造型，无实际承载/防火声明。
- 配方 `scripts/asset_studio/h040_cinder_cradle_firewood_rack.py`，模型与三图保留本机。

## H132｜分级孔香草脱叶片
- r01。暖拉丝钢、小巧橄榄木掌垫及实际挂眼。整体和迷迭香穿孔近景通过，植物仅摄影。
- 实际 BLEND 重开及 GLB 回读通过，七个不同直径的真实工作孔与独立挂眼，数百通孔探针通过。作为一件功能品类计数，不按尺寸拆开。
- 配方 `scripts/asset_studio/h132_graduated_herb_stripper.py`，模型和两图本机保存。

## H332｜可拆锥齿洗发按摩刷
- r01。燕麦壳、雾绿手拱、陶泥双高度圆钝齿区，整体、齿区和 GLB 取下卡匣的图均清楚。
- 实际 BLEND 重开与 GLB 回读通过，7 个闭合体，21 个圆钝齿，六个无交叉拆卸位置。与家务刷、干刷和普通梳用途独立。
- 配方 `scripts/asset_studio/h332_scalp_shampoo_massager.py`，模型和三图留本机。

## H041｜陶舟接灰盘带斜孔香插
- r01。浅橄榄池釉与烟铜球座，整体、真实孔口特写、未点燃线香的示意已通过。线香不导出。
- 实际 BLEND 重开和 GLB 回读通过，五个闭合体，33° 真实盲孔、独立口圈及接灰几何。仅造型，无消防、安全或燃烧性能声明。
- 配方 `scripts/asset_studio/h041_tidepool_incense_tray.py`，模型及三图留本机。

## H433｜桌面 USB 多端口数据集线器
- r01。暖樱桃木掌盖、鼠尾草灰壳和细微琥珀提示点。整件、不同端口特写和真实插头使用见证通过；线缆不随资产。
- 实际 BLEND 重开及 GLB 回读通过，21 闭合部件，前向两 A 两 C、后方 C 主机口，实体绝缘舌和插入间隙通过检查。仅造型。
- 配方 `scripts/asset_studio/h433_usb_data_hub.py`，模型和三图留本机。

## H434｜单口便携固态盘
- r01。暖陶偏斜防滑筋、暖铜氧化色边、隐藏单 C 口和真实挂耳。整体、接线和内部层件示意均通过；腕绳和线为道具。
- 实际 BLEND 重开与 GLB 回读通过，13 闭合件，36 个挂耳孔探针和 18 个接口探针。功能不同于 H433 扩展端口和 H435 读卡。
- 配方 `scripts/asset_studio/h434_portable_ssd.py`，模型和三图留本机。

## H042｜蜂蜜玻璃无火藤条扩香器
- r01。暖蜂蜜压制玻璃、暖铜可拆环、金色液面与暖木藤条。整体、颈口、补液拆件和微孔端部视图清楚。
- 实际 BLEND 重开及 GLB 回读通过，11 个闭合网格，独立液面、真开口环、每根藤条七个连续微孔；不作真实香味或扩散性能声明。
- 配方 `scripts/asset_studio/h042_lantern_reed_diffuser.py`，模型与四图保留本机。

## H133｜带集壳碗的台式螺杆核桃压壳器
- r01。栗木横把和底座、暖赭臂、古铜螺母与烟绿集壳件，整体、螺杆/碗和试摆核桃均通过；核桃不随资产。
- 实际 BLEND 重开及 GLB 回读通过，真公母螺纹约 5.2 mm 节距、16.4 mm 的几何行程和匹配净空；不是剪钳，未声明真实压壳性能。
- 配方 `scripts/asset_studio/h133_threaded_walnut_press.py`，模型和渲染存本机。

## H435｜双卡仓 SD 与 microSD 存储卡读卡器
- r01。矿物湖蓝外壳、暖麦纤维盖、消光黄铜接口端；整体、卡口近景与两张真半插卡的使用图验收。卡为摄影道具。
- 实际 BLEND 重开和 GLB 回读通过，13 个闭合件，两卡槽和旁路 USB-C 有不同止挡深度，实际插片空间通过；不声明电子性能。
- 配方 `scripts/asset_studio/h435_sd_card_reader.py`，模型与三图保留本机。

## H130｜双配重宽板豆腐压水器
- r01。烟琥珀集水箱、松青滤胆、可拆双配重和暖木钮。整体、独立滤胆/压板、装料姿态均可读；临时豆腐不随资产。
- 实际 BLEND 重开及 GLB 回读已通过，63 个真实排水孔及约 238 mL 的几何集水空腔。只修摄影导入缺项后补齐三张，不更建双档，不声明食品或压水性能。
- 配方 `scripts/asset_studio/h130_rectangular_tofu_press.py`，模型和三图留本机。

## H333｜多层束网起泡浴花
- r01。暖杏陶土多层真实薄网、枣色束带、真吊眼。整体、实体网丝近景及 GLB 挂置图验收，挂钩不随资产。
- 实际 BLEND 重开与 GLB 回读通过，22 个闭合部件、19 道束褶及逾一万贯通孔。区别有装皂内腔的 H329；不作耐用或起泡性能声明。
- 配方 `scripts/asset_studio/h333_mesh_bath_pouf.py`，模型和三图留本机。

## H232｜倒箱褶棉麻 A 字中裙
- r01。暖桑葚棉麻、两道真实三层倒箱褶和成形腰衬。整体和褶层近景清晰，衣物无人体。
- 实际 BLEND 重开与 GLB 回读通过；24 个无自穿剖面、48 处褶层间隙、内袋及实际开衩由几何检查。功能款式独立，不是直筒裤或颜色变体。
- 配方 `scripts/asset_studio/h232_box_pleat_midi_skirt.py`，模型及图保留本机。

## H038｜壁装旋钮室温调节器
- r02。暖陶壳、暖金实槽转钮、黑色界面和独立壁板。实际复拍显示正常方向的 SET 21°C / HEAT，调整图正读 22°C，原 r01 保留未计。
- BLEND 重开和 GLB 回读通过；实体字形与 48 槽旋钮、背通气口及安装孔通过，非独立温湿度计，不声明电子性能。
- 配方 `scripts/asset_studio/h038_loam_room_thermostat.py`，模型和渲染本机保存。

## H043｜信封式干花薰衣草香囊
- r01。暖燕麦亚麻、烟紫立体刺绣、褐色边缝、扁提环及封闭内芯。整体、刺绣、抽屉与拆芯示意均可读。
- 实际 BLEND 重开及 GLB 回读通过，19 个独立闭合件，搭缝与内芯隔离检查通过。与装皂的敞口织袋功能独立。
- 配方 `scripts/asset_studio/h043_orchard_quiet_lavender_sachet.py`，模型和四图均保留本机。

## H134｜带接液碗的蛋黄分离器
- r01。暖杏陶釉托盘、月牙排液槽和烟湾绿接液碗。整体和模拟蛋黄/蛋壳示意均通过，食材不进资产。
- 实际 BLEND 重开及 GLB 回读通过，三条真槽、105 个通孔样点和低倒嘴；与承托煮蛋、切片不同，仅几何。
- 配方 `scripts/asset_studio/h134_egg_yolk_separator.py`，模型和两图保留本机。

## H436｜无屏绘图数位板与独立手写笔
- r01。陶暖粉壳、深桉叶灰工作面、黄铜滚轮、四快捷键与泊笔槽。整体、落笔示意及快捷键特写通过。
- 实际 BLEND 重开与 GLB 回读通过，19 个闭合部件，真实笔尖回缩和按键形变、停笔间隙已查。不作电子或压感性能声明。
- 配方 `scripts/asset_studio/h436_pen_drawing_tablet.py`；模型和三图留本机。

## H331｜贯通吊孔浴用浮石
- r02。暖灰石面不规则实体凹孔、三股棉绳；整体、凹孔实拍和 GLB 悬挂三图清晰。挂钩不随资产。
- 实际 BLEND 重开和 GLB 回读通过，四个闭合部件、上下各抽查 41 个凹孔、贯通吊孔；r01 半成品保留，旧 UV 索引异常仅在新版本修正。
- 配方 `scripts/asset_studio/h331_bath_pumice_stone.py`，模型与图均留本机。

## H334｜敞顶双侧导流洗发帽檐
- r01。晨雾绿宽檐、燕麦接触边、陶泥四孔后扣。整体、扣件及无脸展示头模图均通过，头模不随资产。
- 实际 BLEND 重开和 GLB 回读通过，8 个闭合件、真敞顶、左右导坡和实体后扣。仅造型，不声明尺寸适配、儿童安全或防水。
- 配方 `scripts/asset_studio/h334_baby_shampoo_rinse_visor.py`，本机保留模型和三图。

## H044｜桌面电子相框
- r01。暖胡桃斜接、亚麻卡纸和原创晨湖发光画。面板画面、背部支架、散热与走线的实际渲染通过。
- 实际 BLEND 重开与 GLB 回读通过，36 个闭合组合、16 真通风槽、沉入口及穿线环。原创屏图非个人照片，无电子性能声明。
- 配方 `scripts/asset_studio/h044_stillwater_digital_photo_frame.py`，模型和三图留本机。

## H231｜斜纹直筒长裤
- r01。暖栗棕斜纹、开口腰和裤脚、前斜袋和后嵌线袋。全身和后视先通过，补拍正反腰部看清带环、双孔扣及两式袋口，原图保持。
- 实际 BLEND 重开及 GLB 回读通过，7 个闭合网格，真实双侧袋、后袋及腰带环，不属于裙装或同款配色。
- 配方 `scripts/asset_studio/h231_straight_twill_trousers.py`、`scripts/asset_studio/h231_straight_twill_trousers_review_waist.py`，模型与图留本机。

## H437｜双峰织物桌面掌托腕垫
- r01。暖燕麦赤陶斜纹中空套、软芯、天然软木倒角底、拉环和双掌支撑曲面。总体、织面近照及与键盘组合的使用图通过。
- 实际 BLEND 重开与 GLB 回读通过，8 个闭合体，织物厚度和与垫芯的 132 点真实射线验证；键盘仅摄影。
- 配方 `scripts/asset_studio/h437_woven_palm_rest.py`，模型和三图均留本机。

## H335｜卵石壳漂浮浴水温度计
- r01。暖杏卵石壳、燕麦底、烟绿探头护笼和带 DEMO 标识的透明数字窗。整体、探头及 GLB 水面示意均通过，水面不导出。
- 实际 BLEND 重开与 GLB 回读通过，12 个闭合件、真实护孔和透明窗层。仅几何，无漂浮、测温、适配或儿安声明。
- 配方 `scripts/asset_studio/h335_floating_bath_thermometer.py`，成品与图留本机。

## H045｜带记忆针的无液气压计
- r01。暖木、熏铜表圈和奶油 hPa 盘。整体、正向刻度、背通气和内双波纹机构近景通过。
- 实际 BLEND 重开和 GLB 回读通过，33 个闭合部件，双独立针、真实玻璃轴孔、后通孔及内无液胶囊。示例读数不作真实测量声明。
- 配方 `scripts/asset_studio/h045_low_sky_aneroid_barometer.py`，模型与四图留本机。

## H234｜运动连体泳装
- r01。哑光烟桉绿、暖马鞍棕包边、弧形低背和双层裆片；正面、肩桥及背部三图已验收。仅衣物，无人体。
- 实际 BLEND 重开与 GLB 回读通过，真开口的包边、实际内衬厚度及肩桥截面通过。与普通衣物功能独立，不按配色或尺寸计数。
- 配方 `scripts/asset_studio/h234_scoopback_onepiece_swimsuit.py`，模型和三图留本机。

## H438｜台面机械音量旋钮控制器
- r01。烟熏橡木底、暖石墨斜面与细纹香槟旋头。整体、三后接口和连接摆拍通过，线仅摄影。
- 实际 BLEND 重开及 GLB 回读通过，32 个闭合件、真实转轴、旋转限位和三个实际通孔。只做几何，不声明真实音频性能。
- 配方 `scripts/asset_studio/h438_desktop_volume_controller.py`，模型和三图留本机。

## H136｜贯通软筋硅胶剥蒜滚筒
- r01。烟莓红哑光双口软管、浅外斜纹与内反向筋，整体、扩口和整蒜瓣示意实际通过，食材不进资产。
- 实际 BLEND 重开与 GLB 回读通过，单连通实通管，八条内侧真实软纹。用于整瓣滚动去衣，和 H121 压碎不同。
- 配方 `scripts/asset_studio/h136_silicone_garlic_peeling_roll.py`，模型和两张图留本机。

## H046｜六空心音管悬挂风铃
- r01。暖木冠、烟铜六支管、铜叶舵及真绳结，整体、击槌与木冠挂孔及悬挂图均实际通过。
- BLEND 重开及 GLB 回读通过，40 个闭合件及实际通孔；摆动几何接触可见，不作音律或承重保证。
- 配方 `scripts/asset_studio/h046_drift_lark_tubular_wind_chime.py`，模型和四图留在笔记本。

## H336｜独立深身盛浴缸
- r01。暖燕麦矿物壳、不对称抬高靠背、深暖陶石底带与真实开口深缸。总体、排溢口处和 GLB 水面示意通过，水不入模型。
- 实际 BLEND 重开与 GLB 回读通过，包括贯通排口和固定溢流、内胆与外裙无交叉；未复制独立塞、滤网或罩。无载荷、管路或水密声明。
- 配方 `scripts/asset_studio/h336_freestanding_soaking_bathtub.py`，模型与三图存本机。

## H439｜A4 平板文件扫描仪
- r01。暖亚麻纹盖、蓝灰壳、真实透玻璃和可见内小车。开启、闭合及纸背朝上使用图通过，纸只供摄影。
- 实际 BLEND 重开及 GLB 回读通过，22 个闭合件、A4 玻璃和双铰链、299 mm 实际运动路径。与描图灯板或打印机功能独立，无电子性能声明。
- 配方 `scripts/asset_studio/h439_a4_flatbed_scanner.py`，模型和三图留本机。

## H235｜双空心软罩无钢圈文胸
- r01。暖玫瑰杏色日常无钢圈衣物，双空心软罩、内衬、肩带和背扣姿态。正、近、反三张实渲通过，无人物。
- 实际 BLEND 重开及 GLB 回读通过，九件独立部件，实穿双槽肩带和两钩三档闭合姿态。不声明支撑或者人体适配。
- 配方 `scripts/asset_studio/h235_wirefree_everyday_bra.py`，模型和渲染本机保存。

## H047｜三脚落地倾轴地球仪
- r01。暖木三足、烟铜半子午环与浅海蓝球壳。整体、极轴、两个转向的海岸图均已目视验收。
- 实际 BLEND 重开与 GLB 回读通过，25 个闭合部件、23.44° 极轴和回转空间。4K 海岸使用公有领域 Natural Earth 数据，不含政治边境。
- 配方 `scripts/asset_studio/h047_meridian_vale_floor_globe.py`，模型和四图留本机。

## H337｜带导流口长柄浴用水瓢
- r01。烟松绿深杯、暖奶釉内壁、桧木长柄和缎铜盲套。整体、导流口近照及 GLB 盛水示意验收。
- 实际 BLEND 重开及 GLB 回读通过，六闭合体、实际低浇口、真吊眼、盲套键与六组装配位置。与厨房薄壁汤勺用途与形态独立。
- 配方 `scripts/asset_studio/h337_long_handle_bath_water_dipper.py`，模型和三图留本机。

## H137｜台夹式手摇绞肉机
- r01。炉松绿铸体、奶油进料盘、暖铜圈和栗木手柄。整体、真实出料孔与舍内拆件图验收，摄影台板不导出。
- 实际 BLEND 重开及 GLB 回读通过；13 个实体部件，贯通料槽、实际螺旋送料轴、四翼及36个出料孔。仅几何，无食物接触或性能声明。
- 配方 `scripts/asset_studio/h137_crank_meat_grinder.py`，模型与三图留本机。

## H233｜罗纹中筒羊毛袜一双
- r02。蜂蜜燕麦与焦栗织面、真实中空罗纹口、后跟袋和封闭加固袜头。整双、开口和后跟补图区分清楚。
- 修正装配后实际 BLEND 重开及 GLB 回读通过；原 r01 失败目录未动。两只同类产品合计一个品类，不按镜像或颜色拆算。
- 配方 `scripts/asset_studio/h233_merino_crew_sock_pair.py`，模型和三图均留本机。

## H440｜家用 A4 喷墨打印机
- r01。暖亚麻壳、陶土出纸托、深草灰真实纸路；总体、进出纸示意及打开维护盖后墨车位置通过。图纸仅参与摄影。
- 实际 BLEND 重开与 GLB 回读通过，51 个闭合件，238 个几何纸路探测、54 mm 伸缩托和 177 mm 小车移动。不同于扫描仪和标签机。
- 配方 `scripts/asset_studio/h440_home_inkjet_printer.py`；模型与三图留本机。

## H048｜壁挂四管水培繁殖架
- r01。暖白蜡木、烟铜实环和错落四支开放玻管，整体、真根近照、取出管与分离壁挂件均通过。植物只用于照片。
- 实际 BLEND 重开及 GLB 回读通过，37 个闭合部件含独立液面和互补壁挂斜面。不同于扩香瓶和盆中攀附架；不作承载或生长声明。
- 配方 `scripts/asset_studio/h048_root_ledger_wall_propagation_rack.py`，模型与四图存本机。

## H138｜双面厨房松肉锤
- r01。暖银浅圆角厨房头、暖橄榄木柄和暗青铜箍。正反图可辨平面和 25 个圆顶浅纹。
- 实际 BLEND 重开及 GLB 回读通过，平拍面、浅纹高度和柄箍配合经过真实几何探测。仅厨房造型，不声明烹饪或使用性能。
- 配方 `scripts/asset_studio/h138_double_face_kitchen_mallet.py`；模型与图留本机。

## H236｜双层门襟莫代尔平角内裤
- r01。焦糖燕麦布、无标罗纹腰与短裤脚。整体、腰口/前片与连接门襟的真实开口近景通过。仅衣物，无人体。
- 实际 BLEND 重开和 GLB 回读通过，六个闭合部件，双层错位门襟可通而不正面直通，和连体泳装或裤装功能独立。
- 配方 `scripts/asset_studio/h236_modal_boxer_briefs.py`，模型和三图留本机。

## H338｜伸缩式跨沿浴缸置物桥
- r01。蜂蜜白橡横条、松绿实际排水嵌槽、旧缎铜双轨与折叠读物撑。全景、轨部和 GLB 搭入 H336 浴缸见证已通过，浴缸不导出。
- 实际 BLEND 重开及 GLB 回读通过，40 个闭合件，14 个伸缩位、双转轴及净空。与普通墙架和婴儿浴托功能独立，无承载或适配声明。
- 配方 `scripts/asset_studio/h338_spanning_bath_caddy.py`，模型及三图留本机。

## H135｜折叠厨房探针温度计
- r01。烟珊瑚壳、云杉软护套、真实钝示意探针和工作转轴。新补光全景及读数近摄可见正向 42.8°C 纯示例，原图不改。
- 实际 BLEND 重开及 GLB 回读通过，转轴实测间隙、折叠通道与收针深度局部通过。不声明测温精度、烹饪温度或实际仪器性能。
- 配方 `scripts/asset_studio/h135_folding_kitchen_thermometer.py`、`scripts/asset_studio/h135_presentation_espresso.py`，模型及图均留本机。

## H049｜插土拱形植物攀爬架
- r01。暖白蜡木软拱、双色烟铜菱格与独立插土脚。整体、植物支撑示意、交错带近景均通过，盆与蔓只用于摄影。
- 两格式实际重开和回读通过，24 个闭合部件、12 条真交错带、双插脚和开口枝夹。与水培繁殖架功能不同。
- 配方 `scripts/asset_studio/h049_bracken_arch_pot_trellis.py`，模型和三图留本机。

## H441｜卡式幻灯正片观片器
- r01。暖栗木底、奶油瓷感镜罩、深丹宁后舱。整件、插槽装片和真实双凸镜里透出的原创正片图都通过；正片道具不导出。
- 实际 BLEND 重开与 GLB 回读通过，16 闭合件、真实卡槽和镜片，光路和装配几何已查。不是文件扫描、描图灯或提词器。
- 配方 `scripts/asset_studio/h441_mounted_slide_viewer.py`，模型和三图留笔记本。

## H139｜铰接式饺子合模压边器
- r01。暖杏陶色半月模、深暖木手耳与古铜双端轴；展开、压边近景及闭合示意通过。面皮与成品为摄影道具。
- 实际 BLEND 重开与 GLB 回读通过；真实可折转轴、互补压纹、可编辑活动件及枢轴坐标均通过几何检查。与寿司卷帘或平拍器功能独立。
- 配方 `scripts/asset_studio/h139_hinged_dumpling_crimper.py`，模型与三图留在笔记本。

## H050｜独立育苗杯集水盘与透罩
- r01。暖陶集水盘、鼠尾草育苗杯、透明罩与实孔通气旋件。整体、育苗摆拍、单杯排水及开孔近景通过。土和幼苗道具不导出。
- 实际 BLEND 重开和 GLB 回读通过，28 个闭合体，12 杯位、48 通底孔和转盖开闭空间。仅几何，不作种植效果或水密声明。
- 配方 `scripts/asset_studio/h050_small_dawn_seed_starter_tray.py`，模型及图留本机。

## H237｜带帽格织宽摆雨披
- r01。暖矿棕格织外观、宽摆、真实开帽口与帽檐、帽绳及暗扣。整体、开帽特写及背面已观察通过，衣物无人。
- 实际 BLEND 重开与 GLB 回读通过，真实下摆、双侧出臂通道和四组合扣通过。与挂雨衣支架及其他衣物功能独立，不声明防水。
- 配方 `scripts/asset_studio/h237_ripstop_rain_poncho.py`，模型与三图留本机。

## H339｜四吸盘浴缸靠头枕
- r01。燕麦织面、弧形颈托、烟绿后凹杯与拉片。面枕、凹杯及 GLB 装到 H336 缸内的示意均通过，浴缸不随资产。
- 实际 BLEND 重开和 GLB 回读通过，16 个闭合件、四枚真实凹杯及实体吊眼。仅数字摆放，不作吸附、承载或人体适配保证。
- 配方 `scripts/asset_studio/h339_suction_bath_headrest.py`；模型及三图留本机。

## H051｜单探针数字土壤水分计
- r01。暖陶壳、挂孔、低眩光数字窗和单钝探针的实金属分区。整体、屏部近照和盆内两种示例读数清楚，花盆和植物仅摄影。
- 实际 BLEND 重开和 GLB 回读通过，28 个闭合件、实际绝缘带和镜面间隙，SOIL 6/10 与 2/10 为正向示意。无测量精度声明。
- 配方 `scripts/asset_studio/h051_root_note_soil_moisture_probe.py`，模型与四图留本机。

## H140｜竹条穿线寿司卷帘
- r01。琥珀色竹条和烟红棉线，平铺、真实穿线细节和卷起用图通过。临时食品不随资产导出。
- 实际 BLEND 重开及 GLB 回读通过，41 个独立竹条和五条双向穿线、弯姿竹条净空可核。区别普通亚麻餐垫。
- 配方 `scripts/asset_studio/h140_bamboo_sushi_rolling_mat.py`，模型和三图本机保存。

## H052｜玻璃储水陶锥缓释补水器
- r01。灰绿三瓣玻璃、赤陶空心锥、咖啡铜圈和可拔塞。盆中摆放、接头、补水与通道拆解的实拍通过，植物/盆仅摄影。
- 实际 BLEND 重开及 GLB 回读通过，9 个闭合件、玻璃和陶锥有真实连通水路，独立约 228 mL 水体仅示意，不作渗透或养护性能声明。
- 配方 `scripts/asset_studio/h052_fen_drop_clay_irrigator.py`，模型与四图本机保存。

## H141｜双锅沿穿孔防溅盖网
- r01。微弧拉丝钢、暖樱桃木柄及真实挂眼。整体、孔口近照和罩在模拟锅沿的照片通过，锅只用于摄影。
- 实际 BLEND 重开及 GLB 回读通过，一体钢片有1,176 个真实贯通孔和两处支承台。不同于滤勺、静置防虫罩，不作实际防油性能声明。
- 配方 `scripts/asset_studio/h141_perforated_pan_splatter_screen.py`，模型和三图留本机。

## H053｜双光头伸缩植物补光台灯
- r01。暖木底、双短光头与伸缩柱。整体、下照双盆使用示意和两独立光学口近景通过；盆栽不进资产。
- 实际 BLEND 重开及 GLB 回读通过，46 个闭合部件、真实通孔与下沉镜片，柱轴有实套合空间。仅造型，不声明电气或植物生长性能。
- 配方 `scripts/asset_studio/h053_canopy_lintel_grow_light.py`，模型与渲染本机留存。

## H341｜浴缸排口常开可提式毛发滤篮
- r01。暖枣陶色承座、缎铜色提篮、烟绿提桥。总体、拆篮及 H336 排口中的 GLB 摄影通过，浴缸不随资产。
- 实际 BLEND 重开及 GLB 回读通过，5 个闭合件，68 真底孔、36 真侧窗和竖提净空检测。与实心止水塞不同，无实际流量或拦毛声明。
- 配方 `scripts/asset_studio/h341_bath_drain_hair_strainer.py`，模型和三图本机留存。

## H238｜穿针扣全粒面皮革腰带
- r01。暖山核桃皮、咖色磨边和哑黄铜圆窗扣框。整体、扣合近景和调节孔图通过。
- 实际 BLEND 重开与 GLB 回读通过；七个真实孔、扣针入第4孔及两道实际穿带环。不同于肩背带，不分尺码、配色计数。
- 配方 `scripts/asset_studio/h238_bridle_leather_belt.py`，成品和三图本机保存。

## H142｜软木提梁硅胶煎蛋定形圈
- r01。肉桂色圆角真通底圈、暖金属提梁和软木握。总体、提梁与锅中蛋形摄影通过，锅和蛋不随资产。
- 实际 BLEND 重开和 GLB 回读通过，256 条通底路径、128 处平面接触及植入双脚受几何检查。和立蛋杯、切片器、蛋液分离器不同；无食品性能声明。
- 配方 `scripts/asset_studio/h142_cinnamon_egg_forming_ring.py`，模型及三图留本机。

## H445｜独立带接收件收纳仓的演示翻页器
- r01。苔绿鹅卵石壳、暖樱桃木掌面，前后及黑屏三键、尾部可抽惰性接收件。整体、抽仓、按键与讲稿摆拍通过。
- 实际 BLEND 重开和 GLB 回读通过，17 个闭合部件，三个真实行程与五个插拔几何位置。无激光、无线和电子实现。
- 配方 `scripts/asset_studio/h445_slide_presentation_remote.py`，模型和渲染保留本机。

## H143｜四孔干意大利面份量规
- r01。暖烟熏榉木、蜜色青铜环与浅陶瓷浮字。整体、镶圈与穿干面束的照片通过，食物和碗仅摄影。
- 实际 BLEND 重开和 GLB 回读通过，四个真实孔的截面积比约 1:2:3:4，计为一类，不按孔尺寸拆件。不是熟面捞勺，也不声明克重。
- 配方 `scripts/asset_studio/h143_beech_spaghetti_portion_gauge.py`，模型和三图留本机。

## H055｜家用前投影仪
- r01。暖橄榄灰壳、偏置铜环与深色镜头。整体、光学近景、后接口及原创建筑式画面投影示意通过；画幅不随模型。
- 实际 BLEND 重开及 GLB 回读通过，52 个闭合件、27 真开口、三片独立曲面镜片及三点支撑。非显示屏，无光电性能声明。
- 配方 `scripts/asset_studio/h055_cedar_gate_home_projector.py`，模型及四图均留本机。

## H342｜浴缸上窗式溢流罩
- r01。暖缎铜弧罩、烟绿饰条、真实长窗及双藏卡舌。整体、背件和实际浴缸定位的 GLB 图均通过；浴缸不随资产。
- 实际 BLEND 重开及 GLB 回读通过，五个闭合件，罩衬贯通，55 条实际路径通向 H336 后腔，六位置撤出。无兼容、水密或安装声明。
- 配方 `scripts/asset_studio/h342_upper_slot_tub_overflow_cover.py`，模型和三图留本机。

## H144｜长齿沥水意面捞爪
- r01。暖橄榄木握柄和矿物暖灰勺头，深碗和真圆钝高齿清楚。整体、排水孔近照及捞宽面示意验收，面不随资产。
- 实际 BLEND 重开与 GLB 回读通过，13 连续型齿与六实排水通道；实木/金属连接和真挂孔通过。区别无钩的普通网漏勺。
- 配方 `scripts/asset_studio/h144_olivewood_draining_pasta_server.py`，模型和三张图留本机。

## H239｜三夹式 Y 形裤装肩背带
- r01。苔绿焦糖细条、鞍棕 Y 结、暖黄铜三夹。整体、开放夹口及背部近形通过；没有裤装或人物。
- 实际 BLEND 重开与 GLB 回读通过；13 个闭合部件，包括真实穿带的调节扣、锚扣，19 个夹口姿态受检测。区别腰带。
- 配方 `scripts/asset_studio/h239_y_back_clip_suspenders.py`；模型和三图均留本机。

## H056｜手拉卷收式家用投影幕
- r01。暖砂卷盒、炭色配重和木拉把，真实浅色 16:9 幕面。展开、卷入真槽、芯轴切面和原创画面示意通过，投影画面只摄影。
- 实际 BLEND 重开和 GLB 回读通过，22 个闭合件；卷起和展开用同长度真实布几何，非缩放动画。不同于百叶、屏风及投影仪。
- 配方 `scripts/asset_studio/h056_loam_cinema_retractable_screen.py`，模型、四图留本机。

## H442｜家用五口网络交换机外观模型
- r02。橄榄粉体、暖青铜底、五个深键槽和独立供电口。整体、实孔与插两线图通过，线不随资产。
- 实际 BLEND 重开及 GLB 回读通过；修正贴图噪声调用，保留原失败 r01。68 个独立闭合网格及端口实体几何通过；无电子或联网实现。
- 配方 `scripts/asset_studio/h442_home_network_switch.py`，模型及三图留本机。

## H343｜双法兰壁装浴用扶手
- r01。烟香槟铜回弯、焦糖暗槽和两端隐藏法兰。整体、拆饰罩显示真孔、GLB 湿区安装姿态通过。背景不进资产。
- 实际 BLEND 重开和 GLB 回读通过，15 个闭合件、回弯空腔和六贯孔实际可检。非楼梯或厨房挂杆；无安装、承重或实物安全声明。
- 配方 `scripts/asset_studio/h343_wall_mounted_bath_grab_bar.py`，模型和三图本机保存。

## H446｜十三轴框式算盘
- r01。暖桤木、烟灰分梁、深樱桃上珠及枫木苔色下珠。整体、实轴与珠列近照及 4,242 试算摆拍通过；纸卡不导出。
- 实际 BLEND 重开与 GLB 回读通过，118 闭合件讲得清楚；91 枚独立珠和 13 条真穿梁轴、12 个几何算例。不声明教学或标定。
- 配方 `scripts/asset_studio/h446_framed_abacus.py`，模型及三图留本机。

## H057｜四脚轮 VESA 移动电视架
- r01。暖胡桃立柱、橄榄钢宽底、四脚轮和独立刹件。空架、墙前装屏、VESA 孔及脚轮近景通过，屏幕为临时摄影道具。
- 实际 BLEND 重开及 GLB 回读通过；84 个闭合件，实 VESA 长槽和四轮几何。区别壁挂电视，不声明真实承载或安装规范。
- 配方 `scripts/asset_studio/h057_aster_carriage_rolling_tv_mount.py`，模型与四图本机。

## H145｜扣锅缘撑盖排汽夹
- r01。暖红陶色一体软夹、可见 C 槽与拨片。空件、扣槽特写和实际锅盖撑开摆拍通过；锅和盖仅摄影。
- 实际 BLEND 重开及 GLB 回读通过，实配锅沿和低盖座，示例几何缝约 9.66 mm。与台面锅盖立座不同，不声明防溢效果或耐温。
- 配方 `scripts/asset_studio/h145_cinder_rim_lid_prop.py`，模型与三图存本机。

## H240｜小腿圆环式吊袜带一对
- r01。肉桂梅色弹织、鞍棕皮片和香槟铜锁孔。整对、锁定口与开放入扣位置清晰，总计一个品类。
- 实际 BLEND 重开和 GLB 回读通过，16 闭合部件，真实通孔、夹槽和留布隙通过检查；不是肩挂裤夹、袜子或普通腰带。
- 配方 `scripts/asset_studio/h240_cinder_calf_loop_sock_garters.py`，模型及三图留本机。

## H344｜真实排水孔独立淋浴座椅
- r01。暖砂鞍形座、鼠尾草轻框和浓茶色杯形脚套。总体、座面实孔和 GLB 湿区摆放均清楚，布景不导出。
- 实际 BLEND 重开和 GLB 回读通过，11 个闭合件、15 真排水槽与两个提孔，四脚几何触地。无承载、防滑或使用声明。
- 配方 `scripts/asset_studio/h344_freestanding_drained_shower_seat.py`，模型和三图留本机。

## H241｜斜裁人字纹羊毛丝领带
- r01。暖烟草玫瑰色织面、独立梅色衬尖、真实反面穿带扣；总体、宽尖和穿扣图验收。
- 实际 BLEND 重开与 GLB 回读通过，五个闭合可编辑网格，细尾可通过实际背扣。旧领带夹摄影见证不占此独立品类。
- 配方 `scripts/asset_studio/h241_rowan_bias_woven_necktie.py`，模型和图留本机。

## H447｜六提杯陶瓷水彩调色盘
- r01。暖奶油铁斑釉、浅青杯、油蜡白蜡木底；总体、三坡池、有色用图和抽杯照片均通过，画笔及颜料仅拍摄。
- 实际 BLEND 重开及 GLB 回读通过，12 个闭合体、三真实导水坡和六可单独提杯。不同于 H227 调妆板和预装眼影盒。
- 配方 `scripts/asset_studio/h447_watercolor_palette.py`，模型和四图留本机。

## H146｜三面折叠灶台防溅挡板
- 暖米色三板、自立边条与四处独立铰链；展开围住置景煎锅，收折图可辨板叠关系。
- 实际重新载入 BLEND/GLB，审查板、脚条、独立销与翻折活动结构。
- r01 主、细、折叠和使用图通过；锅仅布景。

## H059｜三头滑轨可调筒灯
- 暖青铜灯筒、磨砂浅色天花轨；真实轨槽卡翼及独立转轴，三灯以不同角度照墙。
- 实际重新载入 BLEND/GLB，验证轨道、独立衬条、灯体倾角及退入镜片。
- r01 主、槽、轴、使用实渲通过；墙画和演示灯光不导出。

## H444｜电子墨水阅读器
- 暖陶红侧键与低反光墨水页，逐字正读的书页仅作演示。
- r02 重新载入 BLEND/GLB 且实查重新构造的充电口与内部空腔；保留旧修订。
- 主图、翻转、背部和充电口近图通过。

## H340｜提环式浴缸排水塞
- 淡鼠尾草色带软缘密封塞和独立黄铜提环；底面可见密封轮廓。
- r01 已实际重开 BLEND/GLB；浴盆只用于安装摄影，不随资产导出。
- 采用 r01 无裁切的新俯视安装图；原渲染保留。

## H054｜画作照明灯
- 暖缎面铜、壁装盖和长条低眩光下照灯；图中画面有可见向下光洗。
- r02 实际重新载入 BLEND/GLB，复核真实灯罩、各导槽和安装基座；保留旧修订。
- 主图、使用光图、光学部件下视图通过，画作仅布景。

## H242｜裤脚自行车束带
- 暖陶色软带，独立缝边和分段银面，一只展开和一只合环展示同一套。
- 实际重开 BLEND / 回导 GLB，复核钩面、圈面、圆弧带与闭合结构。
- r01 主图、束合近景与钩扣细节实渲通过。

## H448｜油画调刀
- 暖木柄、铜箍与弯颈钝头薄调片，使用图展示在调色面上的接触，不是厨房锅铲。
- 实际重开 BLEND 与回导 GLB；四个闭合件，两格式均以 21 点验证调片真实截面与握持间隙。
- r01 主图、颈部近景与颜料使用实渲通过，颜料和底板仅呈现。

## H345｜浴缸龙头缓冲护套
- 鼠尾草色软护套及暖珊瑚束口，真中空、上开提杆窗，下方出水口独立。
- r01 实际重开 BLEND 和回导 GLB，均核验四闭合部件、35 条后口和 42 条出水射线。
- 主图、反面与安装使用图通过；台盆和龙头仅呈现，不作安全性能认证。

## H147｜熬汤香料球
- 暖铜扣环、可分开的带孔两半与有实体节链；打开图展示汤料可取出。
- r01 实际重开 BLEND / 回导 GLB，双格式均有实际配合报告。
- 主图、孔位链扣特写与展开图通过；香料只作摄影。

## H061｜双滚轮手动唱片清洗槽
- 浅苔色清洗槽、两对导轮与两侧独立刷排；用图竖放展示唱片和刷槽，不是另算一张唱片。
- r01 实际重开 BLEND、回导 GLB，两格式实际检验通过；真中空盆和真实刷束。
- 主、刷、滚轮、使用图逐张通过；展示唱片只用于摄影。

## H449｜帆布画架
- 落地 H 架，蜂蜜色木侧框、雾绿升降杆与实体孔位；验证可容纳约 614 mm 的画布净跨。
- r01 BLEND/GLB 实际重开回导；38 个闭合件、85 道卡档射线与 8 个装取姿势通过。
- 主、装画、后架和调节特写通过；摄影画布不随资产导出。

## H148｜罐头瓶提夹
- 暖杏握把与带软衬圆弧夹口，实体剪式销；使用图可见夹口绕在罐颈而非夹住瓶盖。
- r01 实际重开 BLEND 与回导 GLB，双报告记录配合。
- 主、关节细节、展开与夹持图通过；示例罐只用于摄影。

## H062｜转盘唱片镇压重
- 暖木握面、车削浅金属底座和唱标保护环，是真实中心盲孔。
- r01 实际重开 BLEND/GLB，核验独立导套、护垫和主体；不同于唱臂配重。
- 主、轴心孔和唱片中心放置图通过；唱片仅作布景。

## H346｜织物浴帘
- 约 1711 × 159 × 1867 mm，暖燕麦细织、陶红边与实挂环；七组隐藏下摆配重。
- r01 独立重开 BLEND、回导 GLB；35 可编辑件，12 真穿环，双格式孔位、接触和垂挂筛查通过。
- 整体、上孔、垂边和浴室挂起图通过；展示墙与杆不算资产。

## H063｜旋转护盖唱片碳纤干刷
- 暖木握把、暖铜转盖与两条实体碳纤刷排；轻放在唱片上展示干刷方向。
- r01 实际重开 BLEND/GLB，核验独立全穿销、刷排与护盖开闭，不是清洗槽耗材。
- 整体、闭盖、刷底与使用照通过；唱片只布景。

## H149｜油汤分离壶
- 约 193 × 97 × 139 mm，透明壶、杏色握把、可取 84 孔滤片与真实低位取汤管，功能不同于酱汁船。
- r01 BLEND/GLB 实际重开回导；25 道入口、168 道滤孔射线，两格式检验通过。
- 主、下接口、取滤和分层使用实渲通过；演示汤液不导出。

## H450｜伸缩画稿筒
- 深雾绿外筒、陶棕内筒、软肩带与暖铜抽销；有效伸缩 280 mm。
- r01 实际重开 BLEND/GLB，17 闭合件、9 盲定位档、退盖及滑动中位检验通过。
- 主图、伸长、开盖置入和锁销特写通过；纸卷只作摄影。

## H347｜伸缩浴帘杆
- 实测约 1999 × 67 × 67 mm，暖香槟套管、蕨绿色软帽和连续真中空。
- r01 BLEND/GLB 实际重开回导，六个伸缩样位、两端帽和 192 个墙垫接触见证通过。
- 主、端帽、套接、安装图通过；使用图采用已验 H346 幕布做布景，不重复计数。

## H243｜高跟鞋防陷稳跟套
- 暖陶色一对可套跟件，约 12.35 mm 盲套深，内肋抓握和底面纹理是真实体；不是另一双鞋或鞋带。
- r01 实际重开 BLEND/GLB；两件分别核验 53 探针、底面轮廓及实际鞋跟适配间隙。
- 整体、盲口和割面跟部安装实渲通过；鞋仅作呈现，未做真人防滑/承载确认。

## H443｜笔记本屏幕防窥滤片
- 14 英寸 16:10 展示适配，暖绿挂边和陶红抽片；1060 片真实微遮光片，不是实心黑屏。
- BLEND/GLB 实际复开回导；161 条正视畅通射线、322 条侧视遮挡射线通过。
- 保留原图；新同侧装前/装后对比，侧向文字完全遮住，而覆片正视仍清楚可读。电脑仅布景，不作产品光效或安全认证。

## H064｜家用模拟调谐收音机
- 缎面胡桃木与雾绿前板，金属伸缩天线与独立旋钮，真实透孔扬声器格栅。
- r01 BLEND/GLB 重开回导；格栅、21 个实体刻度、双面壳体与天线路径通过。
- 整体、实字刻度和伸展天线图通过；不另计天线和附件。

## H058｜悬挂式装饰灯串
- 暖杏色灯罩、连续双垂弧软线、三点可辨挂接与九个独立灯头；区别于刚性轨道照明。
- r01 BLEND/GLB 实际重开回导并通过结构；保留原暗景与灯头特写。
- 补拍 2304 像素浅色日景，原图分段放大可辨九灯、弧线、三挂点及插头末端。

## H150｜手摇爆米花锅
- 约 361 × 224 × 206 mm，暖砖釉锅身与桤木握把，曲柄直驱锅底搅杆，活动翻盖。
- r01 双格式实际重开回导，验证 8 个真排汽孔、直轴、翻盖与搅动净空。
- 主、结构、翻开和爆米花演示图通过；玉米不进模型。

## H348｜可调式手持花洒墙座
- 约 77 × 101 × 75 mm，暖香槟墙座、鼠尾草内衬和胡桃色起伏调钮；C 口真穿。
- r01 BLEND/GLB 实际重开回导；13 闭合件、双面 36 个实体定位齿、实际槽口和 9 次调角核验通过。
- 主、定位齿与加装花洒实渲通过；花洒和软管不导出。

## H451｜绘画配色轮
- 暖象牙旋片、烤色软木背、12 色三明度及 6 个实体露色窗，不装颜料。
- r01 BLEND/GLB 实际重开回导；12 个锁止、12 个解锁中位、360 道窗口探测通过。
- 主、退转机构细节、正面和配色演示图通过；色卡只作呈现，非颜料测色。

## H065｜独立单碟 CD 播放机
- 浅胡桃侧面、烟橄榄面及香槟前门；真实 12/8 cm 双碟座、滑轨和取光槽。
- r01 两实际格式复开回导，通过滑轨搭接、双级托盘和正读字符。
- 主、空托盘、已装示例碟与放大显示 `CD 03 02:17` 检验通过；示例碟只入图。

## H244｜免缝自锁裤腰收省扣
- 暖香槟青铜板、独立弹舌与两背扣，三个真穿孔、15 mm 行程；夹局部布省，不替换衣扣。
- r01 BLEND/GLB 实际重开回导；三档下扣约 1.093 mm，背扣三瓣与遮盖针头均过实际检查。
- 主、开口、背面、扣舌和布样安装图通过；布样仅布景。

## H452｜版画上墨滚筒
- 暖榉木柄、雾青金属叉与墨绿平滑胶辊；倒放几何留 8.11 mm，不让湿辊贴台。
- 实际 BLEND/GLB 重开回导通过，15 闭合件、16 旋转位置和 23 面探针；不同于长绒墙漆滚筒。
- 主、端部、倒放与蕨叶版上墨实渲通过；版材只布景。

## H151｜铸铁压肉板
- 约 172 × 107 × 71 mm，石墨铸铁面、烟铜连接与暖胡桃桥柄；七条共面压棱与六条开槽。
- r01 实际 BLEND 重开和 GLB 回导，两格式检查真实疏油通路与把手净空。
- 主、手柄、压面和锅内使用实渲通过；示例锅和培根只是布景。

## H060｜插座感应夜灯
- 暖象牙面与铜缘、真实下向凹槽扩散件和独立感光窗。
- r01 双格式实际重开回导并通过结构核验；没有改变提交归档。
- 新同机位昼夜补拍通过：暗景明确从下口照出暖色墙洗，日景同位置熄灯。需同步主脚本和补拍脚本；不声称光学/电气认证。

## H245｜可拆衬衫领撑片
- 一对约 64 × 9 mm 暖丝光黄铜片，钝边尖、真尾孔，与已有领子不是同一件。
- r01 BLEND/GLB 实际重开回导；领袋 9 个插位和 1881 道探测，露尾 9.17 mm。
- 主、尾口、尖部和插袋实渲通过；领布和缝线只呈现。

## H349｜折叠婴儿浴盆托网
- 约 439 × 462 × 127 mm 展开，浅苔网、暖壳与四处真挂钩的原创数字模型。
- r01 BLEND 重开和 GLB 回导；1708 个实网孔、10 个收纳端点和 5 个折叠姿势核验通过。
- 整体、折叠、网眼和空盆挂装实渲通过；空盆只布景，不作实物承托或安全测试。

## H152｜锅盖直立搁座
- 约 156 × 123 × 100 mm，杏釉接滴盘、香槟弓撑和可拆软座；离锅竖放，与锅沿撑盖器不同。
- r01 BLEND/GLB 实际重开回导，核对双弓撑安装和直径 209 mm 示例盖的双后垫配合。
- 主、口沿接座近景及锅盖直立图通过；示例锅盖只用于摄影。

## H453｜滚珠马连拓印器
- 暖桤木盘、深胡桃掌桥、烟绿限位圈和 37 颗同面滚珠；用于纸背拓印，不是上墨滚筒。
- r01 BLEND/GLB 实际重开回导；48 闭合部件、74 次转动检查与底部留隙通过。
- 主、底、细节、纸背使用图实渲通过，原创新潮线成片仅呈现。

## H350｜三卷备用厕纸筒
- 约 159 × 159 × 363 mm，熏绿竖棱、白蜡木盖与青铜提杆；是地面备用筒，不是取纸架。
- r01 实际重开 BLEND、回导 GLB；用实际 A159 三卷纸轮廓检验罐壁、闭盖和整叠抬取。
- 主、盖和三卷抽提实渲通过，旧纸卷仅布景，不随模型导出。

## H067｜家用立体声功率放大器
- 暖青铜与熏木，双表、独立双散热架、18 道顶槽和四个盲孔接线柱；与被动音量旋钮、音箱及唱机音源区分。
- r01 实际重开 BLEND、回导 GLB 并校验真实旋钮档位、后部各接口和内部翅片。
- 主、正面、后部、接线与开壳实渲通过；线缆只用于照片，不声称电路性能。

## H153｜双格电华夫饼炉
- 约 297 × 283 × 83 mm，暖桂杏机身和枫木握把，实体上下两面各 64 个格位。
- r01 BLEND/GLB 实际重开回导；两盘、双铰轴、闭合间隙和开盖检查通过。
- 主、开盖、格盘近景及示例华夫使用实渲通过；食品只入图，不声称电气或温控性能。

## H454｜蓝晒接触印相夹框
- 暖樱桃木框、透光玻璃、烟绿双片压背与独立青铜闩；用于接触成像而非装饰相框。
- r01 实际重开 BLEND / 回导 GLB；37 闭合件、221 光学见证、两片背板各自开启和实际堆叠通过。
- 主、单页开启、五金与印相使用图实渲通过；叶片、纸和蓝色成片只是呈现。

## H068｜地面数字电视机顶盒
- 暖淡石色顶壳、双同轴 RF 与独立红外窗；接收地面信号，不是内置显示电视或音频功放。
- r01 BLEND/GLB 实际重开回导，五个后端口、真实螺纹及正读频道见证通过。
- 主、前、后、接线和可辨 12.1 频道实渲；线缆只呈现，频道读数为示范。

## H351｜绕便器脚踏凳
- 约 621 × 285 × 172 mm，暖白蜡木 U 面、蕨绿鞋垫和陶色脚。
- r01 实际 BLEND/GLB 重开回导；144 着地见证、18 脚垫探点及 A115 真模型周边净空核验。
- 主、脚垫、空位装配实渲通过；便器仅布景，不声称承重、防滑或健康效果。

## H154｜带刻度的餐厨计量勺组
- 红胡桃与暖拉丝钢，1.25／2.5／5／15 mL 四勺为一个品类。
- r01 BLEND/GLB 实际重开回导，核对实体勺腔容积、柄内盲座和静置支撑；不是计量餐匙之外的普通汤匙。
- 主图、容量差异和盛装示例实渲通过；内容物仅呈现，容量为数字几何测量。

## H069｜插卡式家用游戏主机
- 暖石白、烟陶和深苔配色，真实插卡井及上翻盖、24 槽风栅和九片独立风叶；不含手柄。
- r01 BLEND/GLB 实际重开回导，确认卡口深度、盖活动范围和六后部接口。
- 主、后、插卡、抬栅、翻盖与孔位实渲通过；虚构示例卡仅照片布景。

## H455｜装订穿孔锥
- 暖李木掌柄、缎面黄铜套和椒红保护帽，短金属针专用于纸帖装订。
- r01 BLEND/GLB 实际复开回导，核对保护帽抽取净空、针座、抗滚面与 1440 道检测。
- 主、闭帽、露针近景和纸帖使用实渲通过；纸帖只呈现。

## H352｜手持洁身喷枪
- 约 272 × 110 × 545 mm，烟绿弯柄和赭铜拇指拨片，壁座及暗锡弯软管。
- r01 BLEND/GLB 实际重开回导；19 开喷孔、190 道孔光线、两管端内腔、5 扳机姿势和 5 取放姿势通过。
- 主、喷面与安装场景实渲，原图放大确认喷头、拨片、座和软管；旧便器只呈现，不声称实物卫生或水压表现。

## H155｜手摇双辊压面机
- 暖椒红壳、缎钢双辊、胡桃曲柄和台缘夹，约 150.8 mm 有效辊宽、3.3 mm 开口。
- r01 BLEND/GLB 实际重开回导，双辊、齿轮、六瓣曲柄孔与桌夹口均实际检查。
- 主、露齿、曲柄和过辊示例实渲通过；面带和台板只摄影。

## H070｜双摇杆游戏手柄
- 暖燕麦双掌壳、覆盆子口件、双真转摇杆与两独立扳机；与旧遥控器和空主机不同。
- r01 实际重开 BLEND、回导 GLB，真壳孔、四动作键、扳机及十字活动检查通过。
- 主、控制面、扳机和按压实渲可辨真配合；不声称真实输入响应。

## H248｜成套西装挂放防尘衣罩
- 暖燕麦棉麻与百里香包边，立体封底罩腔内宽约 582–598 mm、深约 87–99 mm；供悬挂防尘，不是平放旅行袋。
- r01 BLEND/GLB 实际重开回导，确认吊孔、实齿拉链、独立拉环、织物内腔、封底与衣物净空。
- 整挂、拉链开口和使用原图放大通过；示例衣架、杆和里层西装均不导出。

## H156｜台面鲜面条晾架
- 暖白蜡拱形撑脚、雾橄榄脚轨与七根可提晾杆；杆长约 341.5 mm，节距约 30.4 mm。
- r01 实际重开 BLEND 与回导 GLB，七条杆的坐落净空和提离路径、四个落脚位通过。
- 整体、杆座及悬挂鲜面实渲通过；示例面条仅呈现。

## H353｜儿童坐便训练圈
- 约 411 × 414 × 71 mm，燕麦壳、橄榄内唇和陶红双提环；独立缩口，不是抬高成人坐面。
- r01 真实 BLEND/GLB 复开回导；在旧 A115 座面核对，数字开口由约 271 × 361 mm 变为约 174 × 210 mm。
- 主、底与实际嵌套图片通过；旧便器不导出，不作真人、承重或安全声明。

## H066｜紧凑型盒式音频磁带
- 琥珀透壳、珊瑚唱标、双真卷轴和一条连续 3.81 mm 磁带，独立于各类播放设备。
- r01 实际 BLEND/GLB 重开回导，39 个闭合件及三处真开口、带路、正读唱标验证通过。
- 保留原图；新暖中间调整体、唱标、揭盖与真实带路互证，放大可辨 LOW TIDE 和 A，不含录音。

## H157｜意式薯团搓纹板
- 暖樱桃木一体搓纹板、软木底垫和实际挂孔；26 真槽距 3.97 mm，深 1.37 mm，搓纹而非擀面。
- r01 BLEND/GLB 实际重开回导；双格式皆核对槽数、坡度、孔径和三点台面支撑。
- 主图、木槽细节与薯团搓纹示例通过；食物不导出。

## H071｜桌面麦克风
- 暖陶棕与烟铜桌架，实体编织格、独立拾音膜和双轴可调支撑。
- BLEND/GLB 实际重新载入；226 真格孔、60 根交织、立式铰轴与内侧隔振结构均复核。
- r01 主、织面、开壳、倾斜和桌面接线图通过；线材只呈现，不声称录音性能。

## H354｜厕盖末端触碰缓冲垫
- 烟苔色成对小拱垫、琥珀接触面与实体通气孔，加装在盖板下；不同于已有旋转阻尼销和座圈承压脚。
- r01 BLEND/GLB 实际重开回导，结合实际旧盖 1 mm 间隙核验端段姿势、孔位和拱下空腔。
- 主、剖开与安装原图放大可辨；旧便器只用于布景，不作实测降噪或粘附性能声明。

## H457｜短铅笔延长夹
- 深鼠尾草握筒、白蜡尾、滑铜箍和三道真实夹缝，可接续短铅笔，不是套住全长笔的软握套。
- r01 真实重开 BLEND/GLB，通过套环约 7.05 mm 滑程、实体停止点、夹口和 36 个开口见证。
- 整体、松开、短笔写字和前端细节实渲验证；短笔和纸为临时样品。

## H249｜台面叠衣板
- 约 606 × 629 × 12 mm 展开，暖杏基板、鼠尾草三折翼、真通风手孔与圆轴；用于折衣，不是收纳袋。
- r01 实际重开 BLEND 和回导 GLB；三轴活动、板孔、软脚和已实测轴净空通过。
- 整体、铰接、折翼和铺衣服实渲通过；T 恤只呈现，不进归档。

## H072｜低台式唱针压力计
- 暖白壳和浅陶按键，唱针专用偏置低台、实测点凹窝和台阶力梁；区别于普通厨房秤。
- r01 两实际格式重开回导；核验测点与展示针尖相合、低位支承和独立电池槽。
- 主、针尖接触、转盘和实读 0.00 g 的近图通过；唱臂和读数只是演示，非校准结果。

## H158｜阀控面糊分份漏斗
- 暖砂釉料杯、浅白蜡握把和脚架；底端弹簧闸可开闭，以 200／400／600 mL 标记辅助分份，不是固定剂量泵。
- r01 实际重开 BLEND、回导 GLB；8.90 mm 真出料口、接触阀座、约 5.98 mm 阀杆行程与支架配合通过。
- 主、阀件和入纸杯使用示范图通过；面糊和纸杯只作摄影。

## H458｜平行边距木工划线规
- 暖胡桃导尺和鼠尾草刻度梁，接木板边后用可调石墨头划固定平行偏距；不切削。
- r01 实际 BLEND/GLB 重开回导，导槽、石墨孔、锁钮和 30.000 mm 演示偏距皆核验。
- 主、背面、锁紧与板边用图通过；木板与描线只作布景。

## H355｜成人夹装式坐便增高座
- 约 521 × 439 × 133 mm，奶油壳与朱砂双调轮，在旧 A115 裸陶座沿数字增高约 102 mm，保留成人尺度开口。
- r01 两格式实际重开回导，核对双夹、螺杆、侧移与提离；区别于 H353 儿童缩孔圈。
- 主、夹、模拟装配实图通过；旧便器只作布景，无医疗、承重或实物适配保证。

## H073｜落地可调乐谱架
- 暖灰木谱面、深橄榄伸缩杆、三点支撑，真折页檐和两个独立纸夹；不是夹紧帆布的画架。
- r01 BLEND/GLB 实际重开回导并核验三脚共面、伸缩搭接与俯仰、谱页接触面。
- 主、升起、夹页与实际接触近图通过；原创示例谱页不进交付文件。

## H159｜三角饭团压模
- 暖桂色三角外壳、橄榄底板、燕麦压件与樱桃木拇指位，实际顶出示例不同于卷寿司或夹饺边。
- r01 两格式实际重开回导；几何成型空间约 85.84 mL，压制高度 29 mm，底板和压件配合经核验。
- 主、拆开和顶出饭团图实渲通过；两枚饭团只作布景。

## H247｜可拆长距背部拉链牵引环
- 约 459 mm 暖陶色束带、大指环和烟铜弹门，辅助拉够背部原拉片，不替换拉链零件。
- r02 两格式实际重开回导；保留 r01，验证 17 个开门姿势、1206 截面及双耳销的真实径轴间隙。
- 整体、扣件、开闸与挂在原拉片上的使用实渲通过；布样和拉链只摄影。

## H250｜衣柜可降式高位挂衣拉杆
- 暖棕双转臂、烟金横杆与赤杨握套，横杆保持水平，可降约 539 mm 同时向前约 324 mm；不是固定杆。
- r01 实际重开 BLEND / 回导 GLB；双侧枢孔、套接和 19 个运动姿势均确认。
- 主、枢轴特写、升位与柜内下拉挂衣图通过；柜、衣物只作摄影，不作承载声明。

## H459｜绘图圆规
- 鼠尾草双腿、燕麦转握、铜色摩擦轴和可拆石墨，一腿定位另一腿画定半径。
- r01 BLEND/GLB 实际重开回导，枢轴与笔芯座、实开合和归档约 77 mm 半径核验。
- 主、宽开、轴部近图及纸上共面实渲通过；纸和弧线只作摄影。

## H356｜旋转隔舱式尿布桶
- 约 396 × 273 × 711 mm，燕麦竖棱桶、杜松色盖和杏色真盲转舱；不同于旧踏板直开桶。
- r01 实际重开 BLEND / 回导 GLB；16 件闭合，13 个转角、真实轴孔和投放到落料隔舱通过。
- 主图、投放和转舱视角通过；仅数字结构，不作实测防味或儿童安全声明。

## H160｜台面食物真空封口机
- 砖玫瑰底壳、燕麦翻盖、胡桃拉条与双封合轨；透明试袋见实槽，区别于酒瓶抽气器。
- r01 实际重开 BLEND 与回导 GLB；286.54 mm 袋口、贯通抽气孔、双密封与开盖配合通过。
- 整体、开盖和入袋实渲通过；袋与食材只呈现，未实际测真空度或食品保存性能。

## H456｜手工抄纸帘框
- 暖桤木可取框、鼠尾草底框、青铜筛和七根白蜡背筋；与压片光学框和旧卷管器不同。
- r02 实际重开 BLEND 与回导 GLB，独立确认 7992 个真贯孔、736 个周界点、364 处侧壁及 156 个装配穿流格。保留 r01。
- 主、分离、背筋和湿纸置入实渲通过；盆、水和纸料仅作布景。

## H075｜双钮孔提花吉他背带
- 50.8 mm 暖陶棕提花，真皮端片和两道真实回穿槽。独立背带不是普通包带或附属琴体。
- r01 实际重开 BLEND、回导 GLB，核验真实针眼、滑扣余隙、双钮孔与几何长度。
- 主体、穿扣、织纹与放大扣合图通过；示意琴钮和琴身木片不随模型导出。

## H460｜双边变曲率曲线板
- 暖茶琥珀半透明曲线片，外缘和真中孔都提供变曲率描线边；与圆规或直线规功能不重。
- r01 BLEND 和 GLB 实际重开回导，144 真贯孔透线、648 描线型面见证，防渗墨台阶实测约 1.49–1.53 mm。
- 主、俯视、工作边和纸上比对实渲通过；纸和示意墨线仅摄影。

## H357｜双面弧形指甲锉
- 约 170 × 23 × 5 mm，铁陶与烟绿两层磨面、蜂蜜夹芯；区别于指甲剪的剪切刃。
- 实际重开 r01 BLEND 和回导 GLB；五闭合层、85 处几何点、850 道层面检测，并确认两面独立粗糙度。
- 正、反、边缘起伏近景均通过，纹理示意不等于真实磨粒等级检测。

## H251｜衣架级联下挂链
- 约 353 mm 垂长、黄铜顶钩与七个实体交链片、六处下挂位；只为多个普通衣架错位悬挂。
- r01 BLEND/GLB 实际重开回导，验证链环交接、衣杆安装路径及三个独立衣架间隙。
- 主、钩细节和三衣架错位使用实渲通过；衣杆、衣架和布仅摄影，不作荷载声明。

## H161｜银杏叶饼干压切模
- 暖樱桃木柄、雾绿轮廓与真实九条叶脉压头；环刀切出形，独立压件压纹。
- r01 BLEND 与 GLB 实际重开回导；贯通外模、压件 13 mm 退出路径和叶纹凸度通过实际检查。
- 主、分离和生熟饼坯示范实渲通过；饼坯仅用于摄影。

## H076｜独立电钢琴三踏板组
- 暖胡桃与雾橄榄箱、三枚蜜铜独立脚踏、内回簧与实际后插口；不含琴或琴凳。
- r01 BLEND/GLB 实际重开回导；三个独立机构、轴套、支脚接触和不同踏程实测通过。
- 主图、同机位半踩及全踩、内机件和背口通过。无电气功能或兼容性声明。

## H358｜斜口弹臂眉镊
- 约 95 × 9 × 10 mm，杜松色回弹薄臂、肉桂握面与 25° 双斜口；不是睫毛弧面夹。
- r01 实际 BLEND/GLB 重开回导，9 档开合、720 对面探测与真实磨口间隙验证。
- 主、张口和近闭合细节图通过；仅数字形态，无夹持性能声明。

## H252｜壁挂穿孔围巾收纳板
- 暖木板与五个真贯孔，板后约 61 mm，穿入丝巾而非夹挂普通衣架。
- r01 实际 BLEND/GLB 重开回导；前后孔缘、螺钉实际配合与 81 道布路、84 道后托见证通过。
- 整件、木孔细节、三色围巾穿挂实渲通过；围巾和墙面不导出。

## H162｜可换花嘴裱花袋套组
- 暖桂色柔袋、燕麦螺接环和三种真实喷嘴（星、圆、叶），是手挤装饰，不是阀控重力漏斗。
- r01 实际重开 BLEND 与回导 GLB，真袋口、共享凸缘、旋合牙距与三种喷嘴的真实开口通过核验。
- 主、取下套环与竖握挤出图通过；示意奶油仅摄影。

## H077｜木制国际象棋整套
- 暖枫与胡桃镶棋盘，铜边、64 格和 32 枚可独立棋子；六种雕型不是换色增类。
- r01 实际重新打开 BLEND 与回导 GLB，标准起始格、正读坐标、棋子足底和车/象实体细节通过。
- 整体、起始俯视、六种棋型与开局实渲通过；仅数字原创建模，不作赛事认证。

## H359｜弧形软垫睫毛夹
- 缎面金属弓、玫瑰色软垫、真手指环和独立滑动连接；弧面压合，不是斜口眉镊或梳。
- r01 BLEND/GLB 实际复开回导；21 闭合件、9 开合位、1242 弧面和 216 实槽验证。
- 主、张开和近闭合实渲通过；未模拟眼部或安全功效。

## H163｜藤编面团发酵篮
- 蜂蜜色连续盘藤、燕麦亚麻可取衬与实际绑扎，圆无柄发酵篮区别于玄关储物篮。
- r01 实际重新加载 BLEND 与回导 GLB；核实一根藤 20 圈、内衬和外圈间隙，外宽约 228 mm。
- 裸篮、内衬和面团置入实渲通过；示意面团只进照片。

## H463｜双面手工裁切垫
- 约 460 × 330 × 3.24 mm，百里香密标面和陶红疏标面，实体五层，不是厚木砧板。
- r01 两格式实际重开回导；245 平面测点、196 层边验证、700 道边界射线和标准 A3 定位吻合。
- 主、反面、层边和布样定位实渲通过；不声称材料实测自愈，无刀具随附。

## H246｜纽扣穿引辅助器
- 约 168 mm 榆木柄、暖铜套和连续真钢丝环；用于穿扣眼，不是原装纽扣或拉链延长器。
- r03 实际重开 BLEND/GLB，通过两真锚孔、钩线实截面和五层按钮柄路径；完整保留 r01/r02。
- 主、锚座与捕住钮扣的实渲通过；布和钮扣只布景。

## H078｜十九路围棋整套
- 蜜木棋盘、陶棕棋罐、可倒放收子的盖，以及 181 枚深子和 180 枚浅子；落在线交点，不是国际象棋格子。
- r01 BLEND/GLB 实际重开回导；361 个交点、9 星位、真空腔及棋子堆叠通过。
- 主、开局、提子和棋罐实渲；原图放大可见交点、两色棋子与提子示范。

## H253｜侧装抽拉式七杆裤架
- 暖木前梁和七根独立裤杆、左右各三节滑轨，约 390 mm 抽行程；不是普通衣架加裤杆。
- r01 实际 BLEND 重开 / GLB 回导，双边各 21 位、实际限位、分节搭接与裤样净空通过。
- 整件、导轨、柜内抽出与试挂两件裤子实渲通过；柜和衣物仅布景。

## H164｜侧开可拆底蛋糕模
- 暖梅色钢圈、可分开的底盘和香槟侧扣；区别于整张烤盘和没有侧扣的多穴模。
- r01 实际双格式重开回导，闭合面、真底槽、开侧约 1.76 mm 径向净空及释放变形实测通过。
- 整件、侧扣局部和脱模状态实渲通过；示例蛋糕只摄影。

## H360｜中空透气自粘卷发筒
- 约 42 × 42 × 63 mm，鼠尾草通风筒、蜂蜜背衬、暖陶细钩与软边；无电器。
- r01 BLEND/GLB 实际重开回导，112 真通风孔、4732 个几何细钩及空心通路复核。
- 主体、微钩细节与空筒轴向实渲通过；不作实际抓力或热效说明。

## H074｜夹式乐器调音器
- 陶棕夹座、烟绿屏和铜色铰，独立振动触点、真实卷簧与两个可转屏轴。
- r02 BLEND/GLB 实际重开回导，保留 r01；重做突出的软垫并通过实际琴头双面接触、净空与姿态核验。
- 整件、屏读 A、拾振垫、转屏和真实装夹实渲通过；示意琴头与读数不导出。

## H464｜手动陶艺绘纹转盘
- 暖鼠尾草钟形底、米陶手拨圈、真定心环和只能正向放置的可拆坯板；区别于转菜盘和静态蛋糕座。
- r01 两格式实际重开回导；轴套、留轴结构、坯板键配合和五道约 0.314 mm 实体定心槽核验。
- 整件、裸盘、器皿摆放和拆出坯板实渲通过；陶碗和笔刷只呈现。

## H165｜一体六穴玛芬烤模
- 上面暖香槟、底部陶铜的六凹穴一体盘；两端真椭圆提孔，与单穴可拆环模功能不同。
- r01 BLEND 和 GLB 实际重开回导；六穴约 31.08 mm 深，体积各约 72.75 mL（数字几何），真实底厚和提孔通过。
- 主、压形反面和带玛芬白纸杯的实渲通过；糕点仅摄影。

## H254｜无电衣柜吸湿集液盒
- 雾绿五槽罩、燕麦可拆料篮与烟茶半透集液腔；不是有风道、电控的房间除湿机。
- r01 实际 BLEND/GLB 重开回导；槽孔贯通、封底、189 道装配排水路径及拆装配合经核查。
- 整体、罩槽与取盖摄影通过。惰性示意颗粒不入归档，不作真实吸湿率声明。

## H079｜多米诺骨牌
- Terrace 暖瓷骨牌、白蜡木滑盖盒与织纹内衬。
- 完整双六 28 枚，168 个点孔、28 道中槽；两排各 14，轨道侧隙 0.71 mm。
- 复开 BLEND、回导 GLB，均通过；核对摆列、点孔、滑盖及全套图。

## H166｜硅胶冰格
- 赤陶硅胶八格、雾绿骨架和暖白盖；约 212×108×43 mm。
- 格深 30.24 mm，几何容积约 38.35 mL/格；单格顶出 10.75 mm，相邻格不动。
- 复开 BLEND、回导 GLB，盖配合及外观、反按和装冰实图通过。

## H361｜理发推剪（交错齿刀头）
- 鼠尾草外壳、砂色定位梳和缎面刀头；裸机 51.0×175.1×32.3 mm。
- 固定齿、活动齿、可卸梳分别 29/25/15 齿；造型审计 20 个闭合部件，不含真实器械性能或安全验证。
- 复开 BLEND、回导 GLB，实看机身、分层刀头和装梳细节。

## H255｜雪松防蛀木块及挂绳
- 浅雪松雕槽、编织挂绳和固定扣；57.5×36.6×207.2 mm，含垂挂绳。
- 木件实穿孔最小约 9.04 mm，绳眼与扣止挡均在两格式复测；不作防蛀功效声明。
- 复开 BLEND、回导 GLB，实看独立外形、雪松近景、穿线和悬挂使用图。

## H167｜披萨铲
- 宽 320.72 mm 的浅暖金属铲面、红棕木柄；真实 56 槽可落粉。
- 前缘厚 0.575 mm，铲头主体厚 2.10 mm；柄端插座轴向余量 4.77 mm。
- 复开 BLEND、回导 GLB；整体、透槽薄边和承托面团照片通过。

## H362｜吹风机卷发扩散罩
- 雾绿漏斗罩、赤陶孔盘和香槟薄边；159.5×159.5×112.2 mm。
- 121 个真实盘孔、19 个中空导风指；只用原 A202 数字网格核对装配余隙，不代表实物兼容或性能。
- 复开 BLEND、回导 GLB，核对整体、孔盘近景及与原吹风机示意装配。

## H461｜比例规
- 双拼樱桃木、深绿设比旋钮和暖金触尖；205.0×88.1×18.2 mm。
- 两端 37.09/74.17 mm 真开距，存档 1:2；220 次穿轴检测和 176 次轴壁检验均通过。
- 保留原 r01 双格式，独立复开/回导；补齐整体、1:2、1:3 使用及轴心细节实图。

## H168｜披萨滚轮切刀
- 缎银轮盘、浅金护挡及温红木柄；实际轮径 97.26 mm。
- 独立轮轴与两垫片，盘厚 1.38 mm；最小径向间隙 0.310 mm，护挡离旋转包络 6.92 mm（数字几何）。
- 复开 BLEND、回导 GLB，实看整体、滚轮轴接近景和披萨滚切摆放。

## H256｜衣柜分类尺码分隔环
- 淡雾绿开口环、铜色转轴，S/M/L 三牌同属一个用途、一组计数。
- 14 mm 实体字，厚 1.03 mm；扣舌啮合约 7.99 mm，关合和打开轨迹均在真实网格上核查。
- 复开 BLEND、回导 GLB，实看成组标签、开环、细节及挂杆使用。

## H462｜可调角度丁字尺
- 陶土色横头、暖木尺身和鼠尾草色关节；291.8×123.2×15.8 mm。
- 18 个部件、7 个实际定位角、168 条定位盲孔探针；轴间隙 0.147–0.205 mm。
- 留原 r01 并复开 BLEND、回导 GLB；补齐整体、转角定位、使用和扣锁照片。

## H082｜猫砂盆
- 雾绿无缝盆、暖白可拆三边高护围，低门槛便于进出。
- 真实卡窗、柔性扣钩、底部加强与独立硅胶脚；实图核对卡扣与开合。
- 复开 BLEND、回导 GLB，两格式结构通过；整体、入口、装砂和拆护围实图通过。

## H467｜钉线编织机
- 暖木方框、青绿色针座与金属立针；151.9×151.9×29.5 mm。
- 84 针、28 针组，168 条针套实孔探针；针座配合间隙 0.103–0.106 mm。
- 实看空框、上经、交织、边缘近景；复开 BLEND、回导 GLB。

## H363｜电热直发夹（铰接热板）
- 雾青外壳、暖白双陶瓷板；收合机身 37.6×295.8×40.0 mm（不含电缆）。
- 真实铰轴有 168 条穿孔探针，双板 630 次接触面检测；九个角度仅核对数字几何。
- 复开 BLEND、回导 GLB，独立看开启、闭合及双板近景；模型不模拟发热。

## H169｜面粉手摇筛
- 暖杏色筛杯、缎铜手摇轴和真实交错金属丝筛网；腔体几何容积 758 mL。
- 73×73 根交错丝，50 条实穿气路；拨叶与网面最小净空 0.882 mm。
- 复开 BLEND、回导 GLB，实看杯身、内部拨叶和筛粉姿态。

## H257｜立式服装陈列人台
- 燕麦软织包面、成型缝线、暖铜伸缩柱与浅木三脚。
- 可升 120 mm，最高仍有 104.65 mm 双管实重叠；底座插入 112.12 mm。
- 复开 BLEND、回导 GLB；整件、表面、三脚、升高及服装上身照片通过。

## H083｜猫砂铲
- 雾青铲头、暖粉软握柄，真实挂孔。
- 18 个贯通筛孔，喉宽 6.45–6.67 mm；保留搭接加固颈和手指防滑纹。
- 复开 BLEND、回导 GLB；实看整体、孔口、颗粒筛分及盆内使用。

## H170｜烘焙排气滚针
- 暖木手柄、浅铜弓架和淡青滚筒；筒身 116.94×27.32 mm。
- 实分件 70 针置于真盲座，突出 6.52 mm；有梭形交错图案和独立转轴。
- 复开 BLEND、回导 GLB；实看整体、滚针细节及面片实际放置。

## H364｜粉扑架（通风悬托）
- 雾青开孔底座、暖金悬钩；105.0×84.0×51.4 mm。
- 以原 H220 网格验证丝带取放和悬挂，仅新底架入库；63 条几何通风路径。
- 复开 BLEND、回导 GLB；实看空架、挂粉扑和挂环近景，不声称实物干燥效果。

## H468｜木制绕纱伞架
- 暖樱木剪式撑臂、青绿桌夹、缎铜轴；展态约 656.1×571.1×472.8 mm。
- 六点托纱，夹口 28.59 mm；111 个连杆姿态测点、180 条真实穿孔探针。
- 复开 BLEND、回导 GLB；整体、展开托绞纱、收合和枢轴近景通过。

## H171｜揉酥油切拌器
- 温润木握柄、暖金侧板与五条缎银弧刃；作业宽 120.75 mm。
- 弧刃之间真开口 8.90–10.41 mm，16 条通道采样；倒角与柄轴正间隙通过。
- 复开 BLEND、回导 GLB，实看整体、刃间、以及碗内切拌黄油摆放。

## H258｜穿袜辅助器（硬壳撑开袜筒）
- 暖白开口弧壳、燕麦双拉绳、软握片和止滑底。
- 双绳实际路径各约 599.5 mm，硬壳量规插入 61 mm；仅验证数字结构。
- 复开 BLEND、回导 GLB，实看开口、穿带、底面和套袜使用。

## H365｜台面化妆喷笔（杯壶与微型喷嘴）
- 雾绿台机、燕麦托架和浅金杯壶；展示约 199.1×152.3×77.2 mm。
- 35 个独立部件；杯深 13.0–20.0 mm，156 条轴向及 156 条环隙探针；仅数字模型。
- 复开 BLEND、回导 GLB；实看台机、可见杯腔和真实喷嘴近景，不含流量或压力验证。

## H469｜绳结编织盘
- 赤陶与燕麦双层圆盘、暖白可拆中心环；156.6×156.6×13.4 mm。
- 32 个实卡槽，512 次过槽、96 个中心孔测点，卡口约 0.94 mm。
- 复开 BLEND、回导 GLB；实看俯视、八股绕法及下垂绳结实图，绳只作布景。

## H172｜台面面包切片导向架
- 浅烟橡木、楔形双排导槽和暖铜落屑抽屉。
- 十对贯通槽，节距 18.4 mm，210 条无阻路径；136.24 mm 净面包宽，抽屉可滑 103 mm。
- 复开 BLEND、回导 GLB；实看整件、槽细节、放置面包和清屑抽屉。

## H080｜拼图收拢板
- 浅桦木框、雾绿色工作面与亚麻软盖，691.34×480.42 mm 有效面，围唇高 8.72 mm。
- 四个独立抽屉可拉 286 mm；536 个轨道探针及 45.18 mm 最小留榫。
- 保留 r01，r02 复开 BLEND、回导 GLB；实看放拼图、分类抽屉、导轨与罩盖。

## H081｜猫抓柱
- 浅白蜡木底、可拆空心柱和天然色剑麻绳；高 819.64 mm。
- 104.25 道连续绳绕、实绳径 6.17–6.49 mm，隐藏端头与底座配重可拆（只核对数字结构）。
- 保留 r01；r02 重开 BLEND、回导 GLB，实看整体、织纹、紧固、拆层与室内尺度。

## H259｜独立落地衣帽架
- 蜜橡木立柱、哑光铸铁配重脚和暖铜错层六钩；615.4×615.4×1681.9 mm。
- 真实 33.25 mm 盲孔钩座；可拆罩脚、双转接套与立柱插轴实际核对。
- 复开 BLEND、回导 GLB；实看全貌、双层钩、底座及包袋挂放。

## H173｜防派皮鼓起的烘焙压重链
- 暖银色整串压重与扁铜色提环；实际中心线长 1,798.6 mm。
- 194 颗真实通孔重珠沿独立长索，970 条穿索检查最小净隙 0.308 mm。
- 复开 BLEND、回导 GLB；整体、提环/珠孔近景、派皮内布置均通过。

## H085｜宠物饮水机
- 暖青陶蓄水盆、暖银饮水盘、宽出水嘴及可拆滤盒。
- 12 条真实回水道、144 条贯通探针，独立格栅和泵体仅表现数字几何。
- 复开 BLEND、回导 GLB；实看水帘、回水组件、滤盒及泵。水只用于照片。

## H366｜化妆棉片抽取筒（侧开口推取）
- 青釉筒身、浅木盖；74.2×73.9×154.5 mm。
- 真侧口、余量窗和 16 个单片抽取姿势；9 个尝试表明第二片被隔挡。
- 复开 BLEND、回导 GLB；实看单片侧抽、上方补充及透窗；试棉不入模。

## H470｜家用珠串设计板
- 暖胡桃木外框、百里香绿可提绒芯；369.1×291.2×21.7 mm。
- 三槽真实中心长度 579.268、508.551、436.577 mm，四个独立分类窝和实体刻度。
- 复开 BLEND、回导 GLB；实看空盘、量长轮廓、穿珠前排布及槽细节。

## H174｜派皮边缘防焦环
- 焦杏色哑光硅胶整圈、双穿孔提耳与包边坐裙。
- 中央全开直径 202.69 mm，径向遮边 20.45 mm；320 条中央贯穿路径，示范盘侧隙 1.12 mm。
- 复开 BLEND、回导 GLB；实看空环、提耳截面与边缘遮罩，未做烘烤性能验证。

## H260｜白噪音助眠机
- 燕麦矿石外壳、古铜穿孔罩与低位三键；145.1×140.9×68.5 mm。
- 140 个真实通孔，独立音量钮与三键结构；数字模型不验证音频或助眠效果。
- 复开 BLEND、回导 GLB；实看整机、音孔与实物近视使用角。

## H471｜橡皮章承印定位台
- 暖木平台、灰绿铰框、浅琥珀透板；开态 222.8×220.1×207.9 mm。
- 双轴贯通孔、实体纸边双挡与磁压位；实板厚 5.085 mm，采 180 个纸边点。
- 复开 BLEND、回导 GLB；实看开合、贴纸落位、隔板和铰链近景。

## H175｜夹心面包封边器
- 鼠尾草承座、燕麦绝缘外壳和胡桃掌钮；分立钢修边圈与封边头。
- 36 道实际封边纹、19 mm 行程，封边与修边最小间隔 7.025 mm，中央保留 23.34 mm。
- 复开 BLEND、回导 GLB，实看组装、双环拆分及封压成型布景。

## H086｜宠物牵引绳
- 松绿人字织带和暖棕弧形软握，独立主环及近牵环；带路 1,423.46 mm。
- 旋转轴实余隙 0.440 mm，锁舌 49 个几何姿态，挂钩实开口 14.63 mm。
- 重开 BLEND、回导 GLB；整体、织纹、转轴、锁舌和联扣照片通过，不作承载验证。

## H368｜棉签（绕棉双头）
- 柔鼠尾草纸轴、双奶白绕棉头；76.69×5.44×5.40 mm。
- 32 道实际绕棉和 1,224 短纤，364 条轴包覆探针；只描述数字结构。
- 复开 BLEND、回导 GLB；实看双头、纸搭缝及原像素棉纤近景。

## H176｜曲奇裱挤枪
- 透明琥珀料筒、薄荷色模座、樱桃木手杠和三块可换贯通模片。
- 料筒实际内径 53.81 mm，21 道齿位，单档 4.52 mm、几何移料约 10.11 mL。
- 重开 BLEND、回导 GLB；实看料筒、模片、齿条与装料成型示意。

## H261｜睡眠耳塞及随身盒
- 赤陶色柔顺三裙耳塞、暖陶滑圆盒；盒闭合 54.9×37.7×19.9 mm，一组计一类。
- 两个独立真盲井；井底 0.106 mm 净空、盒盖至少 3.39 mm；真轴与吸合圆片。
- 复开 BLEND、回导 GLB；实看盒体、双塞、打开及合拢，不声称降噪。

## H472｜流苏制作框
- 蜜枫木双导轨、暖肉桂横梁、缎铜滑销；收纳态 87.2×134.4×20.2 mm。
- 五个真实档位、10 个贯通锁销孔；123 个姿态采样，最小搭接 16.09 mm。
- 复开 BLEND、回导 GLB；实看空架、绕线、最短档、锁扣与制成样穗。

## H369｜双指佩戴式甲油瓶托
- 陶粉色开格杯架、灰绿双开口环；49.6×39.5×44.7 mm。
- 四条真实内托和开格通道；350 个椭圆孔位、324 次穿窗探针，仅数字量规。
- 替换与 H401 重复的削笔器。复开 BLEND、回导 GLB；试瓶和示范量规仅在照片中。

## H087｜犬用胸背带
- 陶棕胸背软垫、松绿织带与暖铜扣眼；Y 型前胸双路线。
- 四个真实回穿调节器，左右快扣实测 43 个释放位置，前后独立 D 环。
- 复开 BLEND、回导 GLB；实看体模、前胸、扣合/释放，体模与牵引片不随模型导出。

## H177｜手摇冰淇淋机
- 暖陶珐琅壳、樱桃木手柄、可提出银色内桶与透明盖。
- 实际工作容积约 1.632 L，内桶取出环隙 1.85 mm；48° 可编辑驱动姿态，刮片整圈净空约 1.19 mm。
- 复开 BLEND、回导 GLB；实看手摇组装、拆桶与刮片、驱动和盛出示意。

## H084｜宠物运输箱
- 暖白上盖、陶棕底盆、雾绿内垫和缎色可开铁门。
- 40 个侧孔＋14 个背孔，15 根门栅；实壳搭接 5.04 mm，95 个运动测点；不作实物安全或尺寸适用声明。
- 保留 r01；r02 复开 BLEND、回导 GLB，整体、开门、通风、锁扣、提手、分壳及背面实图通过。

## H473｜盆栽排水垫脚组
- 烧杏陶三拱、灰绿色承托条和可可色软木脚；同一排水用途一组计一类。
- 实架空 26.19 mm；90 道拱口、254 道径向排水探针，托底接触不穿盆。
- 复开 BLEND、回导 GLB；实看组三件、拱口、放盆及剖面排流，无材料载荷声明。

## H370｜美甲分趾器（柔性趾间隔片）
- 柔雾绿色一片成型，四片渐变隔翼、五个开放槽；104.9×53.57×16.34 mm。
- 245 道开槽和 196 道外翼探针；用惰性椭圆量规验证几何，不代表人体适用。
- 复开 BLEND、回导 GLB；实看外形、四翼高度与摆放量规，照片道具不导出。

## H465｜泥条挤压器
- 灰绿壁挂壳、浅蜂蜜木握柄与暖铜拆卸环；86.3×173.1×351.5 mm。
- 独立 28 个实体，真活塞和可换空心模，160 个连续断面与 16 个穿模见证；仅数字结构。
- 原 r01 BLEND/GLB 复查通过且未改写；补齐整体、装料、使用、模口照片。

## H262｜床笠防滑三角拉带
- 温灰绿色三向织带、暖铜色夹、软胶夹口；371.9×253.7×12.8 mm。
- 三夹独立真轴和回穿槽；969 处开合测点，示范织片最小余量 0.113 mm。
- 复开 BLEND、回导 GLB；实看三路整体、夹口及布片夹持，示范织片不入模。

## H466｜陶坯修形肾形刮片
- 暖陶色聚合物一件成形，肾形柔顺轮廓和实穿指孔；110.6×51.8×3.9 mm。
- 180 个贯通孔见证、120 个圆钝修形边测点，主握区厚 3.10–3.88 mm。
- 复开 BLEND、回导 GLB；实看正反、圆边和配陶坯的使用示意。

## H178｜巧克力调温熔炉
- 砂岩浅壳、不锈钢转碗、鼠尾草隔板与巧克力色旋钮。
- 几何容积 592.95 mL，14 个贯通孔，36° 旋转姿态可编辑；31.5°C 仅为展示读数。
- 复开 BLEND、回导 GLB；实看空碗、取碗、使用和控制面板。

## H088｜宠物除浮毛梳
- 浅榆木握柄、雾绿本体与肉桂色推板；弯针和板孔分立。
- 96 根钢针与 96 个贯通槽，退板行程 14.65 mm，41 个数字姿态。
- 复开 BLEND、回导 GLB；实看脱毛状态、拆分、按钮以及原像素弯针细节。

## H371｜带盖剃须泡沫搅打钵（握耳与打泡筋）
- 浅烟青外釉、蜂蜜燕麦内釉、浅木盖和开口握耳；144.05×114.42×56.99 mm。
- 六道真实同心月牙搅打筋，972 条内面探针及 15 次移盖测点。
- 复开 BLEND、回导 GLB；实看带盖、碗内筋和打开形态，不验证起泡效果。

## H474｜盆栽环绕嫁接夹
- 灰茴香与暖杏双壳、琥珀内衬；20.56×10.90×16.13 mm。
- 双真实观察窗、独立锁扣及可开合真轴；窗有 102 道通行探针，轴隙约 0.102–0.105 mm。
- 复开 BLEND、回导 GLB；实看成品、开夹与惰性见证杆，未评估实际嫁接效果。

## H089｜逗猫杆
- 油润榆木握柄、苔绿色细杆、暖铜端眼和暖杏毡种子吊饰。
- 杆实中心长 403.13 mm，辫绳 215.29 mm；弯形示意不伸长，不作施力声明。
- 复开 BLEND、回导 GLB；实看摆动、杆口、辫绳、缝制花瓣及手柄近景。

## H263｜被芯防移夹扣
- 燕麦 U 形柔夹、暖陶滑套和独立防滑衬；无针。
- 真实锁套行程 18.4 mm，两层织物见证最小余量 0.174 mm，带前后机械限位。
- 复开 BLEND、回导 GLB；实看打开、锁套及两层织样，试织物仅为布景。

## H179｜弹柄冰淇淋挖球器
- 暖胡桃柄、缎银半球勺与蜜铜色压杆。
- 半球容积 37.32 mL，11 齿，138° 内刮释放，实际最小壁隙 0.39 mm。
- 复开 BLEND、回导 GLB；实看勺、联杆、释放端和盛球示意。

## H367｜洗脸用可复用棉柔卸妆圆片
- 暖燕麦毛圈、低绒玫瑰色反面和陶色包边；84.12×84.11×4.33 mm。
- 两层真实织物，214 道包边线；121 个厚度测点，基布层 2.43–2.68 mm。
- 原 r01 BLEND、GLB 实审通过且未改写；独立补拍两面和针脚，真实织纹与两面色差可见。

## H372｜剃须刷（密集穹顶刷丛）
- 烟青短掌托、燕麦和栗色刷丛；47.6×46.8×93.6 mm。
- 5,376 根实几何刷丝和 102 个根部嵌入抽样；独立陶瓷底座、毛丛与束口。
- 复开 BLEND、回导 GLB；实看整体、刷丛和底窝，不声称湿洗或起泡表现。

## H475｜种子透光收纳检视盒
- 暖樱桃木盒、茴香色编号组六格、可翻浅深衬板；164.0×112.9×31.6 mm。
- 六透明盲底格，透明底 2.108 mm，108 道真实光学孔位，双轨和真止挡。
- 复开 BLEND、回导 GLB；实看拉盖、翻板和外部透照，示范件不随模型导出。

## H264｜床垫抬升楔板
- 暖杏砂壳、双承托坡和两条柔软底条；143.2×292.7×68.6 mm。
- 真通提手，前圆鼻约 3.40–5.00 mm；床垫样块仅用作几何见证，无承重测试。
- 复开 BLEND、回导 GLB；实看整体、提手及楔板与床垫剖面。

## H090｜猫隧道
- 暖芦绿织面、燕麦里布、肉桂窥孔包边和连续弹簧套。
- 内径宽高约 292.5×285.4 mm，真实贯通与侧窗；收起至 135.33 mm，弹簧长度在三姿态不变。
- 复开 BLEND、回导 GLB；实看入口、窥孔、收拢和织面，两种格式为实际可编辑模型。

## H180｜立式搅拌厨师机
- 果园鼠尾草釉外壳、浅麻底座、缎银碗与三件可更换搅拌头。
- 碗几何容积 3.386 L，机头可抬 34°；实测搅拌桨最小过碗隙约 6.8 mm。
- 复开 BLEND、回导 GLB；实看整机、碗、三件搅拌头及抬头接口，不验证电机。

## H373｜睫毛膏（螺旋刷杆与刮口）
- 暖桑色储管、陶色握盖和软金领环；22.1×21.5×113.2 mm。
- 真中空储管、旋盖螺纹与刮口，624 根刷丝；只验证数字开合几何。
- 复开 BLEND、回导 GLB；实看整件、刮口及原像素缠丝与刷毛。

## H476｜换盆防泼土垫
- 蕨绿单层涂面布、暖蘑菇包边与真黄铜四角扣；约 596.4×467.0×67.8 mm。
- 布层厚 0.876 mm，成型挡边约 55.38 mm；136 个锁扣与 396 个围边数字探针。
- 复开 BLEND、回导 GLB；实看展开、扣角、围挡和换盆布景，不声称防水性能。

## H091｜宠物玩具漏食球
- 暖琥珀透明球罩、鼠尾草下半球与肉桂滚垫；一件三档，不将档位计为不同品类。
- 真通孔直径 5.67/8.57/12.05 mm，实测分档矩阵；三处旋扣，壳缝约 0.22 mm。
- 复开 BLEND、回导 GLB，透明材质和档孔通过；实看整体、滚动及孔径近景，演示颗粒不入模。

## H265｜床头跨床桌（两侧跨床落地）
- 蜜橡连续桌面、暖白双伸缩柱、四独立脚轮，无低位横梁；约 1813×529×922 mm。
- 最高姿态双套柱仍咬合 106.74 mm；数字床样床面净距 222.07 mm。
- 复开 BLEND、回导 GLB；实看跨床、台边、升高及脚轮，床仅作摄影见证。

## H374｜家用凝胶美甲灯（不通电外观）
- 燕麦色开口罩、柔梅色内壁和雾绿抽板；187.8×153.5×73.9 mm。
- 14 组无发光装饰片，真导轨与 15 个抽板几何位置；无电路、无实际光照。
- 替换与 H424 重复的晾挂架。复开 BLEND、回导 GLB；实看整体、罩口和托板抽出。

## H181｜锥形手冲咖啡滤杯
- 深杜松青釉锥杯、蜂蜜白蜡木可拆托环。
- 15 条真实螺旋导气筋、22.60 mm 贯通孔与三处杯沿通道；真孔通过 600 条轴向射线。
- 复开 BLEND、回导 GLB；实看滤杯、凹凸筋、托座与滤纸置杯。

## H477｜园艺移栽铲
- 暖榆木握柄、松灰绿内凹铲头与暖铜独立套环；255.6×52.4×33.2 mm。
- 33 个连续铲面截面，圆钝尖厚 2.85–3.13 mm；55 条真实盲孔/套环轴向探针。
- 复开 BLEND、回导 GLB；实看铲底曲率、握柄套孔和无活体试栽布景。

## H092｜水族箱
- 低铁玻璃四壁、熏榆木提手、分体盖板及苔绿垫，玻璃壁厚 6.15 mm、底板 7.15 mm。
- 80 个斜接测点、10 个盖板支座；后缺口 27.96×20.60 mm，透明材质与实际回导通过。
- 复开 BLEND、回导 GLB；实看空箱、开盖、斜接和水线，水/造景只作摄影布景，未做压力或漏水验证。
- 后缺口过线另用 h092_fenlight_cable_alt.py 补拍，原档不重建。

## H478｜开穴播种棒
- 暖橡木圆掌柄、缎绿钝端和暖杏调深环；50.1×44.8×115.5 mm。
- 真实螺纹与可定位挡环；462 道配合探针，真实螺纹径向间隙 0.228–0.238 mm。
- 复开 BLEND、回导 GLB；实看调节范围、拆件和惰性孔穴试块。

## H182｜奶泡拉花缸
- 暖可可铜色外身、拉丝内壁、软弧开口柄与细瓣形嘴。
- 内壁真实 101/202/300 mL 近似刻度，侧壁 1.65–1.71 mm；握柄净空 25.11 mm。
- 复开 BLEND、回导 GLB；实看整件、聚束嘴和倾倒布景，不作真实流动测试。

## H375｜按压式固体皂刨片给皂器（整块补充）
- 烟青整块补充仓、浅木盖、茶色窗及暖陶按片；92.34×114.07×154.00 mm。
- 观窗、圆钝示意盘和集料座独立；11 个滑片位置、10 个干态补料位置。
- 复开 BLEND、回导 GLB；实看整件、滑片与补充。区分预制薄片收纳，不作实际刨切测试。

## H183｜咖啡压粉锤
- 六面起伏樱桃木柄、暖铜套与缎银平底；实压面直径 58.40 mm。
- 360 个平面测点、双 D 防转榫与真实盲槽，示范粉篮径向余隙约 0.141 mm。
- 复开 BLEND、回导 GLB；实看整件、榫套拆分、底盘及压粉篮放置。

## H266｜床边辅助起身扶手
- 暖橡床下座、烟铜双伸缩柱与鞍色弧握；约 736.3×326.0×449.0 mm。
- 双位置演示升幅 76 mm，高位仍有 77.11 mm 几何套接；双真实穿带孔。
- 复开 BLEND、回导 GLB；实看床侧、握把、底座和升高姿态，仅模型，无安装或安全结论。

## H479｜手动播种分配器
- 蜜琥珀半透明仓、暖陶滑片和橄榄导槽，可取盖；102.75×49.74×56.49 mm。
- 三个实际开孔档及实心关闭位，111 道真孔探针、23 个导槽测站；只核对数字几何。
- 复开 BLEND、回导 GLB；实看开盖及调档，示范用惰性颗粒不导出。

## H184｜咖啡粉渣敲击桶
- 暖石色外桶、深苔内兜及独立古铜轴与橡胶套。
- 两处开放式卸杆座，约 687.77 mL 几何容积；960 条惰性粉渣落入路径。
- 复开 BLEND、回导 GLB；实看拆杆、支座、整体和粉碗示意。

## H376｜卸妆油按压棉润湿盒（下压托盘供液）
- 烟琥珀壶、奶油凹盘、暖铜环及肉桂翻盖；72.65×72.29×108.78 mm。
- 七条真实贯通孔和 175 个干态路径；独立托盘演示下移至 4.54 mm，未测试液量。
- 复开 BLEND、回导 GLB；实看翻盖、盘孔与按压位置，试棉不导出。

## H480｜植物压花器
- r01，约 196 × 141 × 55 mm，蜜栗木层板、橄榄旋钮、黄铜轴套与可分离瓦楞夹层。
- 实际重开 BLEND 与回导 GLB，29 个网格；复核螺纹净空、贯通气道及承压接触。
- 实看整体、旋钮与叠层特写、展开使用图；未验证压紧力或干燥速度。

## H267｜床下滚轮抽屉（低矮、侧面可拉出）
- r01，浅木围边配柔雾绿衬底，正面开口嵌手。
- 实际重开 BLEND 与回导 GLB；复核装配面、滚动轴与侧拉净空。
- 整体、嵌手、轮组及床边侧抽实渲可读；床仅为摄影道具。

## H185｜虹吸式咖啡壶（上下真空容器）
- r01，约 219 × 144 × 310 mm；透明上下玻璃配琥珀金属承架、鼠尾草色无源底座和樱桃木盖钮。
- 实际重开 BLEND 与回导 GLB；复核连续导管、通气、微织网孔、分离和装合间隙。
- 目视整体、接合特写、使用和拆分视图；液体仅供示范，未测抽吸或加热。

## H095｜儿童拉行玩具
- r01，浅木轮架、淡苔绿龟壳与编织牵绳；木轮滚动带动独立尾部。
- 重开 BLEND 与回导 GLB；复核四轮落地、真实轴孔、53 个凸轮姿态与外露绳锚。
- 实看整体、拉行、尾部两态和机构特写；仅数字展示，未验证玩具适龄或安全性。

## H481｜可插移栽根系隔离网袋
- r01，约 168 × 112 × 107 mm，雾绿开孔网体、燕麦包边和短提耳；花盆与植株为示范。
- 重开 BLEND 与回导 GLB 均通过，复核 3,040 个侧网格、630 个底网格、真实肋条及提耳座。
- 目视独立、网纹近景、插入及就位实渲；未模拟根系、过滤或生长表现。

## H268｜婴儿床音乐旋转挂铃
- r01，淡桦木弧臂、亚麻色音盒外壳、黄铜色阀帽与低饱和布艺吊件。
- 实际重开 BLEND 与回导 GLB，复核安装座、吊件和 360° 旋转几何净空。
- 实看整体、转轴、吊件和展示使用图；床栏仅摄影，不验证音质、安装或儿童安全。

## H186｜金属咖啡胶囊回收开壳器
- r01，釉绿导架、暖白可分离集渣杯、拉丝黄铜色压杆与浅木掌扣。
- 实际开 BLEND 及回导 GLB 通过，核对 32.84 mm 导向行程、30.98 mm 落料通孔和杯体拆卸净空。
- 目视整体、压头、使用姿态和清洁分拆；仅数字模型，不验证破壳力或回收效果。

## H096｜儿童平衡板
- r01，七层连续弯曲浅白蜡木、两块嵌入软木面和深鼠尾草绿贴地毛毡。
- 实际重开 BLEND 与回导 GLB；复核压合切面、两软木面及 57 个空载接地姿态。
- 验收整体、木层特写和左右倾斜；非承载、年龄或安全验证。

## H482｜多肉吹尘气囊
- r01，约 57 × 48 × 110 mm，陶粉色柔面囊、奶白窄喷嘴与独立后阀。
- 重开 BLEND 回导 GLB，复核中空囊、实际贯通喷管、后阀和分拆净空。
- 目视整体、捏压形态、拆件及近植物展示；仅数字造型，未模拟流量或吹尘效果。

## H269｜双床垫拼缝连接桥
- r01，约 228 × 2,008 × 55 mm，蜂蜜亚麻软面包覆、长 T 形泡棉和底部防滑带。
- 实际重开 BLEND、回导 GLB；核对 2,067 个间隙剖面、布缝和两侧防滑贴合。
- 实看整体、织物与 T 形剖面、双垫就位；床垫仅摄影，不验证承托或睡眠安全。

## H187｜手持电动奶泡器
- r01，暖桃色握柄、浅炭蓝支架和真实金属丝环。
- 重开 BLEND 与回导 GLB，核对 33 圈线圈和开放间隔、取放托架净空及分离的电池槽。
- 实看整体、金属丝近景、使用及开盖展示；仅电器外观，不验证马达或打泡能力。

## H097｜家用泡沫滚轴
- r01，约 313 × 147 × 148 mm，灰绿 EVA 软面及长缓肋纹、深暖棕通孔芯、独立窄端圈。
- 重开 BLEND、回导 GLB；复核长向定位键、双向贯通孔、肋纹和 73 个空载滚动姿态。
- 实看整体、通孔端、肋纹和滚动；没有力学、承载或理疗功效验证。

## H483｜鲜切花保水运输管
- r01，约 37 × 26 × 76 mm；琥珀透明管、雾绿软帽与陶粉护脚和小挂耳。
- 真实重开 BLEND 与回导 GLB；复核封底容器的开口、连续壁厚、软帽通孔和装入净空。
- 目视整体、开盖、穿茎及单枝运输示范；花不出货，未验证密封压力或保鲜时长。

## H188｜抹茶茶筅
- r01，约 62 × 61 × 111 mm；暖黄竹、收束线及双层细齿从竹柄连续生出。
- 实际重开 BLEND 与回导 GLB，复核内外各 56 齿、448 个齿剖面、独立缝隙与中空柄。
- 目视整体、双齿圈、绑线与碗中示范；茶碗只摄影，未测试搅拌效能。

## H270｜落地床幔蚊帐
- r01，约 2,207 × 2,479 × 2,322 mm，浅暖框柱、落地脚垫和亚麻色透织网。
- 实际重开 BLEND 与回导 GLB；直接核实网布真实 RGBA、6 个带 UV 网面、17 个变形网格及双门开合。
- 目视独立、网孔、摆床和闭合实渲；床仅摄影，未验证防虫、承载或安装性能。

## H189｜瓶肩防滴环
- r01，约 55 × 54 × 10 mm，圆润暖铜壳和可从上方换出的羊毛毡环。
- 实际重开 BLEND / 回导 GLB；复核 30.23 mm 贯通孔、装瓶净空及毡槽截面。
- 实看整体、内环近景、瓶肩就位和分拆；瓶为摄影道具，未验证防滴性能。

## H098｜握力器
- r01，约 119 × 132 × 49 mm，白蜡木握套、浅鼠尾草接触带、暖金属轴与连续盘簧。
- 真实重开 BLEND、回导 GLB；复核轴颈、贯通簧尾孔、两握距和 45 个空载姿态。
- 目视整体、开合两态及盘簧近景；不验证握力、弹簧载荷或训练功效。

## H484｜吊盆防滴接盘
- r01，约 189 × 190 × 45 mm，浅陶红接盘与鼠尾草色旋扣托圈，悬挂花盆为摄影道具。
- 重开 BLEND 与回导 GLB；复核连续盆底、1250 余处旋扣入轨与头部捕捉几何。
- 实看整体、卡口、卸盆取盘和装吊盆；未验证承重、长期漏水或通用适配。

## H093｜儿童成长身高尺
- r02，浅桤木背板、奶油实体刻度、雾绿 T 轨、可折叠木制横测板。50–175 cm；保留失败的 r01 记录。
- 实际重开 BLEND 与回导 GLB，126 道刻度及 61 个轨位。以实际可表示坐标比对横测板与读数基准，挡住真实偏差。
- 实看正面、刻度原图近景、滑块高低和折叠态；未验证校准或临床测量。

## H271｜日式被褥烘干机（暖风管）
- r01，暖白机身、浅陶粉提把配 750 mm 真实波纹管和扁织物口。
- 仅制作电器外观。重开 BLEND 与回导 GLB，复核 142 个管腔剖面、连接口和贯通进风槽。
- 实看整体、控制面、出风口和被褥摆位；不验证加热、电气或气流，床褥为道具。

## H190｜抽真空葡萄酒保鲜泵
- r01，浅苔绿泵身、陶铜色横握、石灰色可拆瓶塞。
- 实际重开 BLEND 与回导 GLB；复核 34.74 mm 模拟行程、通路截面及塞孔配合。
- 实看整体、塞头、内部构造和瓶口使用图；未验证负压、密封或保鲜。

## H099｜折叠室内健身车
- r01，约 455 × 724 × 1,012 mm，亚麻浅绿交叉框、暖白壳和淡陶粉坐垫。
- 重开 BLEND 与回导 GLB，复核真实驱动带、锁档孔、主轴和 35 个空载折叠姿态。
- 目视整体、立起与折叠、锁关节和皮带特写；未验证承载、阻力档或运动表现。

## H094｜婴儿游戏健身架
- r02，浅白蜡木曲拱、柔色吊件、轻薄绗缝垫；原缺陷 r01 保留。
- 实际重开 BLEND 与回导 GLB；端盖重新三角化并验证面积，四脚共面，三吊件空载运动各检查 41 个姿态。
- 实看整体、正面、吊件、摆动与榫接；仅数字模型，不验证婴儿安全、承重或实物装配。

## H485｜育苗保温垫
- r01，约 583 × 252 × 18 mm，柔陶粉垫面、浅绿封边和独立状态外壳。
- 实际重开 BLEND 与回导 GLB；复核双表皮、垫片厚度、圆角封边及窗口盲座。
- 目视整体、边缘、底面和育苗盘示范；仅电器外观，无热力或电气功能。

## H272｜膝上早餐折叠床盘（自带可翻腿）
- r01，白桦围框、奶油浅盘，双侧提孔与独立可折双腿。
- 实际重开 BLEND、回导 GLB；复核翻腿轴、衬套两侧间隙及撑脚姿态。
- 实看整体、收折、床上使用与铰链细节；床和餐具只摄影，不验证真实承载。

## H486｜植物屈枝压条球
- r01，约 98 × 69 × 92 mm，琥珀半透前壳、浅绿后壳与独立陶粉卡扣。
- 实际重开 BLEND、回导 GLB；复核铰轴配合、侧卡滑键、分半棱边和枝条贯通口。
- 目视整体、打开、卡口和示范枝；仅数字模型，未模拟或验证生根和保湿。

## H377｜可折叠式清洁区域警示架
- r02，约 292 × 365 × 560 mm；赭橙翻折架、镂空提孔和深棕英文提示板；r01 原档留存。
- 实际重开 BLEND、回导 GLB；以精确同位点处理法线接缝，同时保留闭合、朝向和面积门槛；复核 21 个折态。
- 实看整体、铰链及收折携提；仅数字几何，不声称符合实际安全标准。

## H192｜两件式调酒摇壶
- r01，约 94 × 94 × 250 mm 的套合姿态，深苔绿大杯、暖铜小杯，钢色内壁。
- 实际重开 BLEND 与回导 GLB；复核两只真开口杯、17.01 mm 叠合、卷边和加厚杯底。
- 实看整体、接缝、套件分开和两杯展示；未验证摇动密封或实际装液量。

## H100｜瑜伽砖
- r01，约 229 × 150 × 96 mm；蜜色分层压制软木、细橄榄夹带和实几何圆斜棱。
- 实际重开 BLEND 与回导 GLB，核对 5 个闭合软木层、4 个接合面、6 个着地面及 3 种静置高度。
- 实看三种立放和原图纹理、圆角；仅数字模型，未验证承载或健康效果。

## H487｜鸟食悬挂喂食器
- r01，约 273 × 195 × 223 mm，杉木色围托、浅鼠尾草顶篷和可分离陶红衬盘。
- 实际重开 BLEND 与回导 GLB；复核吊环、敞面取食入口和衬盘 144 个贯通孔。
- 实看整体、可抽衬盘、停栖外圈及展示图；食物仅示意，不验证承重、挡雨或动物反应。

## H378｜双头纱窗压绳安装轮
- r02，约 248 × 33 × 36 mm；暖橙木柄、黑绿凹凸双轮和黄铜轴。原候选夹持壁轨与 A118 重复，不计数。
- 实际重开 BLEND、回导 GLB；复核 23 独立闭合件、两种轮廓、轴孔与轮转几何。
- 实看整体、开槽轮、预整形轮和窗框试片；仅几何展示，不验证安装兼容或耐久。

## H193｜弹簧隔冰滤器
- r01，暖金属冲压圆面、真泄流口、独立曲线弹簧和樱桃木手柄细节。
- 重开 BLEND、回导 GLB；复核 62 圈弹簧、61 个圈间空隙与 8 个贯通开口。
- 实看整体、开口近景、底面及倒饮演示；杯和液体仅示范，不验证过滤或流量。

## H274｜孕期侧卧支撑楔垫
- r01，约 261 × 321 × 111 mm，燕麦暖棕针织罩、柔边渐高泡棉和可辨拉链。
- 实际重开 BLEND 与回导 GLB，复核渐高曲面、侧凹、外罩与芯体贴合及拉链几何。
- 实看整体、轮廓、空置床面与原图拉链近景；仅数字造型，无孕期、睡眠或医疗建议。

## H488｜小型气泡水平尺
- r01，约 128 × 21 × 42 mm，雾橄榄壳、拉丝暖铜基准面及两支相互垂直的透明液管。
- 实际重开 BLEND 与回导 GLB；复核 162 条真实负体积气泡截线、观察窗和正交基准面。
- 实看整体、原图近景辨认气泡与束线、直立及倾斜图；未验证校准或测量精度。

## H194｜鸡尾酒捣棒
- r01，高约 245 mm，油润樱桃木长握柄与雾绿五瓣可拆软头。
- 实际重开 BLEND 与回导 GLB；复核五条贯通径向排液槽、卡接防转及可拆净空。
- 实看整体、五瓣底、入高杯和分拆；杯内道具不出货，不验证操作力或玻璃适配。

## H382｜蒸汽清洁器（蒸汽壶和软管喷头）
- r01，约 394 × 326 × 251 mm，杏仁色圆壳、深陶底、酒棕织管和燕麦刷毛。
- 实际重开 BLEND、回导 GLB；复核独立把手、盲顶口、软管外观和 944 根刷丝。
- 实看整体、喷头和开启顶盖，冷态电器外观；无加热、压力、通汽或清洁效能。

## H275｜床上纸书翻页架（搬送预夹单页）
- r01，柔雾蓝托座、暖木书面托架和单页夹；功能是搬送一张预夹纸，不是静态撑书或压页。
- 实际重开 BLEND 与回导 GLB，复核 168° 真转臂、30 个姿态与实体纸夹位置。
- 实看入夹、转过书脊、落到对侧和扣夹特写；书和单叶仅摄影，无自动分纸或电子控制。

## H400｜皂头再压模（收集余皂压饼）
- r01，鼠尾草色拱架、桤木横握、钢椭圆压模和独立暖陶接杯。
- 实际重开 BLEND 与回导 GLB；复核 8 个贯通排液孔、13 个螺杆姿态和 31.15 mm 几何行程。
- 实看整体、装皂、下压与推出；皂碎和压饼是示范，不验证压力、卫生或再制效果。

## H489｜内六角扳手组
- r01，约 155 × 96 × 65 mm，浅绿收纳座、蜜枫木底与七种钢制 L 形六面扳手；全套只计一个品类。
- 重开 BLEND 与回导 GLB；复核六角实面、贯通收纳孔和抽取余量。
- 实看成组、取放、端头和装入示例；木样仅摄影，不验证扭矩或第三方兼容。

## H195｜气泡水打气机
- r01，浅百里香绿立座、燕麦杯台、半透明开口瓶与独立后盖。
- 实际重开 BLEND 与回导 GLB，复核滴水孔、可倾瓶座、压柄装配位和空背仓。
- 实看整体、端部、瓶座倾出、背面和示范姿态；无气瓶、供气路径或功能，气泡仅示意。

## H379｜地毯拍（回环编条弹性拍面）
- r02，约 266 × 739 × 35 mm，回环藤条、橄榄束线、暖木杆与挂环；留存 r01。
- 重开 BLEND、回导 GLB，两格式有向闭合、6 个真实编织交叉和 6 条插柄藤尾。
- 目视整体、藤条交叉、柄接口与地毯比例示范；不验证抗冲击或清洁效果。

## H383｜吸尘器窄缝吸头（狭缝通道）
- r01，约 256 × 45 × 45 mm；橄榄色扁嘴、可辨圆接口、软口和暖陶箍。
- 实际重开 BLEND、回导 GLB；验证圆到窄缝的贯通喉道、两侧真孔和接口止肩。
- 实看整体、狭缝、圆接口和家具缝演示；未验证气流、清洁率或第三方适配。

## H399｜台盆下渗漏承接托盘
- r01，约 550 × 459 × 37 mm，淡苔绿连续浅盘和独立杏棕前取观察杯。
- 实际重开 BLEND、回导 GLB；复核有坡底面、闭合外缘，三个前导口及取杯时主盘完整。
- 实看整体、台盆柜内、前杯近景及观察姿态；不验证实物防漏，柜和管件只是布景。

## H490｜棘轮套筒扳手
- r01，约 174 × 58 × 30 mm，淡鞍红握柄、暖镍杆和双独立套筒。
- 实际重开 BLEND 与回导 GLB；复核 30 个不对称棘齿、双棘爪和真方孔、六角盲腔。
- 目视整件、棘轮、套筒孔和示范使用；不验证扭矩、弹簧或工具承载。

## H380｜地毯清洗抽吸机（清污双箱与透明喷吸头）
- r02，约 422 × 496 × 305 mm；苔绿与淡陶色两独立液箱、暖把、长软管和透明宽吸嘴；r01 保留。
- 实际重开 BLEND 与回导 GLB，54 个闭合组，复核脱箱、独立内腔、真实狭槽和管接。
- 实看整体、透明喷吸头及分离双箱；仅数字造型，不验证水路、抽吸清洁或电气功能。

## H191｜苏打饮料分层倒入勺
- r02，约 265 mm 长，暖金属长 U 形导槽、接液瓣、凸面缓流端与樱桃木拇指片；r01 保留。
- 实际重开 BLEND、回导 GLB，修复旧端盖面向，保持正体积，核实 91 个真实流槽截面及连续落差。
- 实看整体、入口、出端和杯内分层布景；不验证液体分层或流速。

## H277｜可移动婴儿摇篮（弯木摇脚）
- r01，约 877 × 608 × 626 mm；浅白蜡椭圆围栏、双弯木脚与亚麻色透织壁。
- 重开 BLEND 与回导 GLB，复查双真实网面 RGBA、弯木接地及盆内空间。
- 实看空置整体、空内盆、摇脚与织边近景；仅数字外观，无婴儿睡眠、承载或装配安全声明。

## H196｜可调厚度手摇刨冰机
- r01，杏陶手摇外壳与弓形后架、透明空罩、温砂色承接碗。
- 重开 BLEND 与回导 GLB；复核出料孔、空碗通路和两个不同开口的几何档位。
- 目视整体、调节、装填与展示；只数字外观，无可用刀刃，不验证刨削、防护或实际档位。

## H384｜排水管手摇疏通器（钢索卷筒）
- r01，约 469 × 202 × 202 mm，陶红卷筒、暗茶罩与偏轴黄铜手柄。
- 实际重开 BLEND、回导 GLB；复核卷筒空腔、实际盘绕钢索、开口导套及曲柄姿态。
- 实看整体、卷筒、曲柄与圆钝展示前端；数字模型，不验证疏通效果或管道兼容。

## H278｜床脚高度垫块
- r01，暖枫木基座、陶粉可取增高段、独立软窝；单件组件只计同一个品类。
- 实际重开 BLEND、回导 GLB；复核两层实底窝、一组 45.31 mm 几何高度差及嵌合。
- 实看整体、床脚示范、拆分及低档；床只摄影，不验证承重、安装或适配。

## H197｜冷饮吸管
- r01，约 211 mm，茶琥珀透明材质、一体弯管、连续浅棱和圆口。
- 实际重开 BLEND 与回导 GLB；复核两端开口及 6.08 mm 最小贯通内径，955 处弯管路径。
- 实看整体、开口原图和杯内示范；杯仅摄影，不验证食品等级、流速或强度。

## H491｜橡胶榔头
- r01，约 259 × 109 × 52 mm，暖白蜡柄、煤苔绿头箍和两端燕麦色平橡胶头。
- 实际重开 BLEND 与回导 GLB，复核圆角软面、柄孔和可分离端帽。
- 目视整体、双圆面、端帽卡合及木样旁示范；仅数字造型，不验证冲击或材质性能。

## H273｜双人床隔被支撑抬架（离足撑起被面）
- r02，暖灰金属横梁、浅燕麦底托及双高度立柱；原 r01 保留。
- 实际重开 BLEND、回导 GLB。改查真实连续闭合截面与跨梁叠接，另核对几何升降和抬被姿态。
- 实看整体、高低位和被面接触；被和床仅道具，未验证现实安装、承载或安全。

## H381｜手推扫毯机（轮驱横向滚刷）
- r02，暖橄榄外壳、软木手握、燕麦色独立翻转集屑盘；保留旧 r01。
- 重开 BLEND 与回导 GLB，62 个闭合组，通过实际轮与滚刷邻接、双翻盘及 2,310 根刷毛检查。
- 实看整体、轮刷底部与开盘，未验证实际传动力、清洁效能或材料强度。

## H291｜行李箱轮罩（适配轮缘固定）
- r01，约 22 × 59 × 59 mm，浅陶硅胶色轮罩、双内扣唇和暖赭剥离提片；独立件非更换轮。
- 实际重开 BLEND 与回导 GLB；核对连续壁厚、双唇、轮轴开通和 73 个空载位置。
- 实看离体、装试轮、对照和扣唇特写；轮与箱都只摄影，不验证耐久或真实适配。

## H198｜带龙头大容量自助饮料桶
- 验收版本：r01；主生成脚本：h198_pear_orchard_beverage_dispenser.py。淡绿透璃罐、暖胡桃支座与香槟铜侧阀。
- 实际重开 BLEND、回导 GLB；约 6.25 L 是几何内腔体积，另查空罐、侧阀、宽口与开关净空。
- 实看整体、龙头、可提盖与放杯示范；不验证流量、水密、额定容量或承重。

## H279｜亚麻床裙（遮床框的独立围片）
- 验收版本：r01；主生成脚本：h279_soil_oat_tailored_linen_bed_skirt.py。燕麦暖褐绗边、独立三边围片、足端返回角。
- 重开 BLEND 与回导 GLB；复核实体褶、双线、床垫下承托缝与两侧叠角。
- 实看整体、床面组合、叠角和织纹近景；床架与床垫仅示范。

## H492｜细木工手拧夹具
- 验收版本：r01；主生成脚本：h492_fable_twin_spindle_wood_handscrew.py。蜜枫木夹颚与可独立调角双螺杆。
- 实际重开 BLEND、回导 GLB；复核两组螺纹贯通、关节轴和独立开合角。
- 目视整体、关节、斜夹和工作台示范；不验证载荷或实用夹力。

## H199｜玻璃杯倒挂托轨
- 验收版本：r01；主生成脚本：h199_dusk_saddle_stemware_rail.py。暖香槟钢双唇、胡桃支座和软后挡。
- 实际重开 BLEND 与回导 GLB；复核喇叭形入轨、杯脚通道、4 个安装孔和承托边。
- 实看整体、双唇和两杯倒挂；柜板和杯仅摄影，不验证承重或真实安装。

## H387｜家用抛光机（偏心软盘与握柄）
- 验收版本：r01；主生成脚本：h387_malt_orbit_furniture_polisher.py。麦芽色壳、浅苔绿扶处、独立柔软圆盘。
- 实际重开 BLEND、回导 GLB；复核真实握孔、独立盘支架及 2,710 组软绒。
- 实看整体、底绒近景、分盘和握区；不含工作动力部件，不验证运转或抛光效果。

## H493｜桌边夹装台虎钳
- 验收版本：r01；主生成脚本：h493_moss_bench_clamp_vise.py。苔灰钳体、暖铜旋柄、麦色钳口片。
- 实际重开 BLEND 与回导 GLB；复核桌边 C 夹、独立双导轨夹持和旋转座。
- 实看整体、桌边、开合姿态和工作示范；仅数字造型，不验证安装或承力。

## H200｜杯口糖盐蘸边器
- 验收版本：r01；主生成脚本：h200_citrus_hour_rim_coating_station.py。胡桃木三叶座、粉盐槽、雾绿糖槽及可提湿圈。
- 重开 BLEND、回导 GLB；复核环槽、三真实贯孔、可分仓盘及湿圈取出净空。
- 实看整体、蘸边示范、凹槽近景及取出；杯与料只摄影，不验证食材接触或实际蘸附效果。

## H388｜家具移动滑垫（抬起后分散重压）
- 验收版本：r01；主生成脚本：h388_corkwake_furniture_moving_skid.py。橄榄软承托、宽滑底和陶粉提环，区别于固定脚贴。
- 实际重开 BLEND 与回导 GLB；核对两端翘底、承托面和开口提环。
- 实看整体、底面和示范脚；只展示可取下的滑垫，不验证承重、摩擦或家具适配。

## H276｜床垫下睡眠感应垫（扁平传感带）
- 验收版本：r02；主生成脚本：h276_night_fern_under_mattress_sensor_mat.py。暖炭薄织带、缝口、线缆和独立外盒；原 r01 保留。
- 实际重开 BLEND 与回导 GLB；复核显式三角化薄层、真实叠接余量、封边和插口几何。
- 实看整体、薄带层叠、线缆与床垫截面；仅数字外观，无监测、电气、医疗或安装验证。

## H297｜旅行用证件贴身腰包
- 验收版本：r01；主生成脚本：h297_bay_linen_underclothes_document_belt.py。苔绿薄仓、燕麦贴身衬和柔软腰带。
- 实际重开 BLEND、回导 GLB；复核真实 120 拉链齿、扣窝、袋底两侧和薄层内部空间。
- 实看整体、开口、匿名空白片和穿戴示范；照片无真实证件数据，不声称防盗、贴身安全或实物负载。

## H389｜散热器夹缝除尘刷（弯曲细长刷芯）
- 验收版本：r01；主生成脚本：h389_flueleaf_radiator_fin_brush.py。暖木柄、弯细杆和对向极薄线状纤维。
- 真实重开 BLEND 与回导 GLB，14 闭合组和 3,976 根刷丝；实际扁刷厚约 3.69 mm。
- 实看整体、薄刷侧和夹缝示意；夹缝样件只摄影，不验证实际散热器适配、热环境或清洁。

## H394｜扫帚除发齿梳（刮毛固齿）
- 验收版本：r01；主生成脚本：h394_alder_still_broom_bristle_comb.py。暖青铜 11 个圆齿、桤木掌柄和真挂孔。
- 实际重开 BLEND、回导 GLB；复核齿间与 150 条梳毛通路。
- 实看整体、圆齿与模拟扫帚头；不出货扫帚样件，不验证清毛效率。

## H494｜棘轮束带器
- 验收版本：r01；主生成脚本：h494_reed_band_ratchet_web_keeper.py。苔绿与暖陶配色、无挂钩织带回环。
- 实际重开 BLEND、回导 GLB；复核 48 真实棘齿、双轮槽、四独立棘爪和织带折层。
- 实看整体、齿、卷槽与束盒示意；不验证承载、保持力或施工用途。

## H298｜旅行鞋袋（鞋底隔层）
- 验收版本：r01；主生成脚本：h298_cedar_fold_dual_sole_shoe_bag.py。陶红织罩、燕麦缝边、正反独立拉链和全幅隔层。
- 实际重开 BLEND、回导 GLB；复核各仓开口、隔板及 480 个真实拉链齿。
- 实看整体、两侧独立开启、隔层分拆与缝纹；鞋为布景，不验证防污、耐用或尺寸适配。

## H396｜垃圾袋分配盒（穿孔抽拉成卷袋）
- 验收版本：r01；主生成脚本：h396_quiet_supply_roll_bag_dispenser.py。鼠尾草箱、可取燕麦前片、卷袋托弧。
- 实际重开 BLEND、回导 GLB；复核卷座、抽拉口和 19 个实际穿孔。
- 实看整体、穿孔、抽拉及补货；装箱卷袋不另计一类，不验证撕裂力或规格适配。

## H281｜行李绑带
- 验收版本：r01；主生成脚本：h281_gorse_wake_cam_luggage_strap.py。淡陶连续织带绕箱、独立鼠尾草压扣。
- 实际重开 BLEND 与回导 GLB；复核全圈穿绕、真实压唇、开口与收纳环。
- 实看整体、扣近景、绕箱及开扣；箱体只摄影，不验证真实载荷或运输表现。

## H390｜手持垃圾拾物钳（远端连杆夹爪）
- 验收版本：r01；主生成脚本：h390_peel_finch_litter_grabber.py。暖铜长杆、橄榄连杆、浅陶软爪。
- 实际重开 BLEND 与回导 GLB；复核真轴孔、独立双连杆及 25 个夹爪姿态。
- 目视整体、远端开合与抓纸示例；纸仅摄影，不验证夹力、承重或实际操作安全。

## H391｜通风风管积尘清扫软轴
- 验收版本：r01；主生成脚本：h391_aster_bend_duct_brush.py。暖樱握、橄榄柔性长杆、可分段接头及环状软毛刷。
- 实际重开 BLEND、回导 GLB；复核 3,220 根刷毛、连续曲段及可拆圆形连接口。
- 实看整体、环刷近景、分段和半管示范；半管仅摄影，不验证实际设备或清洁效能。
