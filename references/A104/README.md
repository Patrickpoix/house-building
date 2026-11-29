# A104 · 暖白釉面陶水壶

为 S003 餐桌设计，使用时盛水，台面陈列时露出壶口和壶柄。目标尺寸约 0.18–0.20 × 0.13 × 0.18 m，壶口约 0.09 m，釉面微斑、单向捏嘴、贯通式 D 形单柄和无釉圈足。尺寸为设计值，待模型实测。

三张原图均由 Codex 内置 `image_gen.imagegen` 生成，工具未回传模型 ID。正视由侧斜原图派生，平视侧图由两张原图派生。已并排看过捏嘴、收颈、鼓腹、单柄双接头、贯通握孔和窄圈足。平视侧图口沿略平、下腹略饱满，内部开口以抬高的正视和侧斜图辅助核对。优先将正视和平视侧图放入对应图位，内部深度、背侧和壶柄背部接头需回导检查。

- [侧斜图](side-three-quarter.png)
- [壶嘴正视](front.png)
- [平视左侧](left-profile.png)

2026-11-28 在 Codex 内置浏览器以正面、左侧原图生成一次。H3.5 Preview、Standard、2K PBR，去光开启，目标 120,000 三角面。AI 补全和 3D 增强在单图设置显示开启，多视图设置隐藏该项，任务侧应用状态待复核。报价及实扣均为 35 积分，余额由 4,335 降至 4,300。任务 `9a7064f7-f0ec-4bd1-904a-77aae0ebf112`，网页预览 118,134 面，已发起 2K GLB 导出。待回导核对壶内腔、贯通握孔和两处接合。

Studio 第二次以 `house-A104-tripo-original` 导出也提示成功，浏览器下载记录显示中断，本机两个已用下载目录都未找到文件。后续从同一任务取原件，避免重新生成及再次扣费。

从内置浏览器资产页再次尝试，仅选中陶壶并批量导出 GLB。两个常用下载目录仍无原件，页面余额为 4,300。

正式入库款直接以这三张原图为造型依据，在 Blender 建模并打包自制 2K PBR。模型尺寸 0.192 × 0.133 × 0.180 m，保留捏嘴、连续内腔、露胎圈足和贯通 D 形握把。已独立追加 BLEND、回导 GLB，并查看餐桌近景。

2026-11-29 从同一项目详情页成功导出并归档 [原始 GLB](../../tripo/outputs/A104/tripo-original.glb)。候选的结构及实际贴图见 [回导检查](../../tripo/outputs/A104/QUALITY_REVIEW.md)。正式款沿用可编辑的 Blender 陶胎与釉面，累计实扣仍为 35。

## 实际提示

### 侧斜图

> Create a single clean product photography reference for image-to-3D. One original small everyday stoneware water pitcher for a quiet oak-and-linen residential dining room. Pure seamless white background with diffuse bright neutral lighting. Show exactly one pitcher, centered, entirely visible, no additional items, no lettering, no logo. Low-distortion long lens, side three-quarter view looking down about 18 degrees so the actual open hollow interior, single gently pinched pouring lip on the left and large completely open D-shaped handle on the right are all visible. The handle has exactly two integrated joins, both clearly visible. Round gently tapered belly (around 13 cm diameter), flat stable foot, short open mouth (around 9 cm diameter), 18 cm total height and 20 cm overall span including handle and spout. Ceramic wall is about 4 mm thick at the lip, creamy warm ivory satin glaze, understated small olive-gray kiln speckle. An unglazed narrow warm gray clay foot ring at the bottom. Medium product scale, wide white margin. Keep coherent real ceramic construction. No lid, no duplicate handle or false spout, no contents, no strong reflections or high-contrast cast shadow.

### 壶嘴正视（附侧斜原图）

> Create a second image of exactly the attached same ceramic pitcher as a 3D modeling reference. Rotate ONLY the same object 90 degrees about its vertical axis from the mostly side image: camera now looking straight into the pinched spout end, with the single D handle directly behind the vessel and naturally occluded by the body. The spout lies centered and projects forward, open rim and interior still visible because camera elevated 18 degrees. Do not change the silhouette height, tapered round belly, foot ring, mouth size, warm ivory satin glaze with subtle kiln speckle, wall thickness, or spout height. Precisely one object. Orthographic-like product photograph on seamless white, diffuse neutral illumination, complete visible silhouette with white margin. No text or other objects.

### 平视左侧（附侧斜图、正视图）

> Use image 1 as the original identity reference (elevated lateral view) and image 2 as the matching spout-end identity reference. Produce one clean image-to-3D reference of the exact same individual ivory stoneware pitcher, straight lateral orthographic profile, camera at the midpoint of the pitcher with horizontal optical axis and perpendicular to the spout-and-handle plane. Put the single short pinched spout on picture left and the single D handle on picture right, both fully visible in profile. No roll, no tilt, no perspective distortion, no view of the bottom. Preserve the height-to-body-width ratio, the low round belly, smoothly tapering shoulder, short slightly flared neck, narrow unglazed gray-brown foot band, low warm ivory satin glaze with subtle fine kiln speckles, the heights and curvature of the two handle joins, and the unmistakably empty single D-shaped grip opening. Preserve a thin open ceramic rim; at horizontal camera height the image should naturally show almost none of the interior. Design height 18 cm, body diameter about 13 cm. One object, centered with generous white margins, pure seamless white background and nearly shadowless diffuse neutral lighting. No change to the design, no additional object, no text, no grid.
