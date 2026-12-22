# 来硬的器材建模与复核

按[手机器材目录](../../android/src/main/assets/gym-catalog.js)中的 97 个功能代码组织 94 项器材。蝴蝶夹胸与反向飞鸟、二头弯举与三头伸展、髋内收与外展分别共用一张卡片。其中 25 项有两种配重机型。125 个在用场景加两种配重特写，另有 4 款无动作匹配的机型只存放在图册备用区和本地归档。全部 131 个场景通过 Blender Python 直接建立网格、支撑、材质、灯光和机位。素材以离线静态 WebP 供客户端显示，手机无需运行 Blender 或加载三维文件。

## 查看成品

- 本地 `build/LaiYingDe-Equipment-Blender.html` 是独立图册，按类别检索，可对比挂片款和插片款、两种机位以及许可实拍。实物产品页和手册仅作为外部链接，图册不会自动访问链接。
- 解压 `build/LaiYingDe-Equipment-Blender.zip` 后，按 `index.csv` 的场景代码查找 `library/<代码>.blend`。可以直接打开任意文件编辑，也可以在 Blender 偏好设置的资产库选项里添加整个 `library` 文件夹。保留其中的 `blender_assets.cats.txt`。各个资产都是独立的集合，可从资产浏览器拖到场景中。
- 场景的主相机为 `Camera | primary`，另一个角度为 `Camera | secondary`。相机、灯光和地面在视口中隐藏，渲染时可用。F12 渲染当前机位。资产集合只含器材本体，集合实例以占地中心和模型的最低点定位。
- `build/LaiYingDe-Equipment-PNG.zip` 中每个场景有两张 896 × 896 的成品图。主图使用场景代码，第二个角度追加 `-side`。
- `build/LaiYingDe-Equipment-Actions.csv` 按动作列出主组合、可替代组合及机型要求。`build/LaiYingDe-Equipment-Index.csv` 按场景列出登记项、功能、握持区数量、对应动作和参考链接。两份归档都包含这两张表。
- 源码与客户端 WebP 在 Git 中维护。可编辑场景、渲染原图、归档文件、日志和每次构建的校验报告保留在本地 `build/`。

## 从源码复现

在完整项目的仓库根目录执行。使用 Blender 4.5 LTS、Python 3.11 或更高版本、带 libwebp 的 FFmpeg、项目使用的 Node.js 24。默认以 Cycles 渲染，尝试使用 OptiX，没有对应设备时使用 CPU。加 `--cpu` 可强制使用 CPU。测试脚本沿用客户端的 Playwright 和 Chrome 环境。

```powershell
# 先对指定场景检查结构、渲染小图
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/build.py -- --audit --out build/gear-study row-plate row-pin
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/build.py -- --draft --samples 5 --size 404 --out build/gear-study row-plate row-pin

# 删除末尾的场景代码即处理完整目录。正式版本必须在独立进程中重新读取
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/build.py --
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/verify.py --
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/travel.py --
python tools/gear-studio/pack.py

# 添加可拖入的资产集合、分类和缩略图，再次检查并测试追加到空场景
node tools/gear-studio/gallery.mjs --groups
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/library.py --
blender -b --factory-startup --python-exit-code 1 --python tools/gear-studio/verify.py -- --library

# 生成图册与两份归档，检查每个视角和实拍
node tools/gear-studio/gallery.mjs --docs
node tools/gear-studio/gallery.mjs --check
node tools/gear-studio/gallery.mjs
node tools/gear-studio/gallery-check.cjs
python tools/gear-studio/deliver.py
```

每个命令成功后再继续。修改单个器材时，可在正式建模与资产生成命令最后指定其代码。正式编码和归档前均需运行不带单项过滤的完整检查。小图和试验使用不同的 `--out`，避免覆盖正式构建的装配报告。修改索引数据后运行 `node tools/gear-studio/gallery.mjs --docs` 更新[复核索引](../../docs/equipment-review.md)。

已有客户端图片时，以下检查无需启动 Blender 或重新编码。

```powershell
python tools/gear-studio/pack.py --check
node tools/gear-studio/gallery.mjs --check
node --test android/src/test/js/gym-review.test.mjs
node android/src/test/js/gear-viewer.cjs
```

## 模块与复核边界

- `models.json` 指定场景代码、器材 ID、配重方式、参考资料、识别要点、机位向量和预期部件。参考图片、厂商模型、商标和贴图未打入资产包。`review.json` 记录逐项修订，`parked` 表示备用。`directory.mjs` 逐一核对动作总表、场地登记和模型三方的关系，未匹配的在用机型或已有匹配的备用机型都会导致构建失败。
- `geometry.py` 提供按米建模的几何和材质。`hardware.py`、`machines.py` 维护复用的垫面、套筒、滚轮、插片塔等组件。动作类别模块只负责装配。`studio.py` 配置灯光、两台正交相机和输出。建模只在独立的后台 Blender 进程中执行，每个场景从空白文件开始。
- `check.py` 在应用修改器后的网格上复查装配。约 2.5 mm 的接触容差用于处理端盖、嵌件和小间隙。检查独立组件数量、落地情况和标记的梁端，悬挂或墙装件单列。`clearance.py` 对杠铃片、配重片、顶片和插销柄做三角面相交检测，排除明确的连接件和嵌件。
- `grips.py` 以 90 毫米长的掌部空间检查直把和特定弧段的握持间隙，装饰圈、握纹和感应片单独处理。`sightlines.py` 对每段沿轴取五点，结合视线遮挡和透视缩短评分，要求至少一个机位达到 0.6。数值用于比较图中的可见性。
- `travel.py` 打开已生成的模型，按器材分别检查活动件与支撑、配重与储片位置、传动方向、吊带或滚垫等高和关键连接。默认结果在 `build/gear-v3/travel.json`。其中 `axis_clearance_mm` 是指定部件组在离散采样点的包围框轴向间隙下界。该值为空时需看网格相交结果，不能解读为间隙为零。
- `verify.py` 重新打开文件并检查部件、材质、外部依赖、装配、机位、边界、裁切、PNG 尺寸和两个角度的摘要。资产库模式额外核对分类、缩略图、集合成员，并将资产单独追加到空场景。
- `pack.py` 按复核结果校对原图的 SHA-256，导出 640 像素大图和 216 像素缩略图。`gallery.mjs` 读取手机目录和原有实拍许可，并核对生成文件摘要。`deliver.py` 对照两套检查结果和实际文件生成清单、校验 ZIP。
- 视觉复核以同类器材的典型结构为准，着重查看人体接触点、支架、握把、脚踏和配重相对位置。静态近似接触和局部相交检查不涵盖全部机械干涉、内部传动、材料强度或完整运动行程。模型用于辅助辨认器材。未经实物测绘或工程验证，请勿用作加工图或安装依据。
