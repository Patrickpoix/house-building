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
