# 素材和工具来源

| 用途 | 来源与作者 | 授权 |
|---|---|---|
| 表层肌肉网格，用于原型的法线贴图 | [Z-Anatomy — The libre 3D atlas of anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy)，Gauthier Kervyn 及项目贡献者 | [CC BY-SA 4.0](https://github.com/Z-Anatomy/Models-of-human-anatomy/blob/master/License.txt)。 |
| Z-Anatomy 所用的上游解剖数据 | BodyParts3D，© The Database Center for Life Science（DBCLS），原始模型作者 Kousaku Okubo | [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/) 为本次使用的 Z-Anatomy 源包要求保留的署名。BodyParts3D 官方归档现行直供版本另标为 [CC BY 4.0](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html)。 |
| 人台的基础网格、体型与表情变形、默认骨架及绑定权重 | [MPFB 2.0.18](https://github.com/makehumancommunity/mpfb2/tree/v2.0.18)，MakeHuman Community，维护者 Joel Palmius | [CC0 1.0 Universal](https://github.com/makehumancommunity/mpfb2/blob/v2.0.18/LICENSE.md)，覆盖这些核心资产及由其生成的素材。允许随 App 分发原型渲染。 |
| Blender 扩展，用于重建人台 | [MPFB](https://extensions.blender.org/add-ons/mpfb/)，MakeHuman Community、Joel Palmius | 扩展代码为 GPL-3.0-or-later，由 Blender 单独加载。 |
| 建模和渲染工具 | [Blender 4.5 LTS](https://www.blender.org/releases/4-5/)，Blender Foundation 及贡献者 | [GNU GPL](https://www.blender.org/about/license/)，软件授权和产生的画面分开。 |
| GIF 编码工具 | [FFmpeg](https://ffmpeg.org/) 贡献者，本机使用 [Gyan 构建](https://www.gyan.dev/ffmpeg/builds/) | 本机 full build 由 `ffmpeg -L` 确认为 GPL-3.0-or-later。 |

本原型将 Z-Anatomy 的表层肌肉按肌群和肢段重新配准，投影到 MPFB 人台表面，并烘焙成切线空间法线贴图。**该贴图、含该贴图的人体工程和衍生渲染（PNG、GIF）按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 分发**。再次分发时应随素材保留来源、改动说明及授权。

杠铃、卧推凳、材质、灯光、肌群分区和动作曲线为本原型制作，姿势按卧推动作理解独立编排。工程没有使用 Gym Visual 素材。上表中的 Blender、MPFB 插件和 FFmpeg 是本地制作工具。
