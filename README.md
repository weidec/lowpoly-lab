# LowPoly Lab · 游戏低模资产生成器

**不是提示词生成器 —— 输入一句话，直接输出真实的 GLB / OBJ 网格文件。**

LowPoly Lab 是一个本地运行、零第三方依赖的游戏 3D 资产生成工作台：用中文或英文描述一个游戏道具/场景物件，内置的确定性程序化配方会实际构建顶点、三角面、法线、顶点色与材质，并同时导出 glTF 2.0 二进制（`.glb`）、Wavefront `.obj` + `.mtl` 和机器可读的 `manifest.json`。

![LowPoly Lab 工作台截图：冰晶矿簇模型与配方库](docs/screenshots/app-full.png)

`Python 3.10+` · `仅标准库` · `10 套配方` · `5 套配色` · `3 档细节/LOD` · `seed 可复现` · `MIT`

## 为什么是它

- **真实几何，不是元数据**：每次生成约 200–2,400 个三角面（视配方和细节档位而定），GLB 内含 `POSITION` / `NORMAL` / `COLOR_0` / 索引 / PBR 材质，可直接作为低模资产导入支持 glTF 2.0 的引擎或工具。
- **完全本地、无 API Key**：Python 标准库 HTTP 服务 + 原生 JS/CSS/WebGL 单页应用；不下载字体、不请求 CDN、不联网。`pip install` 为空。
- **可复现的变体**：同一个 `seed` 永远产出完全相同的字节；换一个种子会改变轮廓、倾斜、排布与细节。
- **所见即所得**：浏览器预览器**直接解析接口返回的 GLB**（读取 JSON/BIN 块、accessor、索引与材质）并用 WebGL 渲染，而不是使用另一份仅供展示的数据。
- **面向游戏工作流**：可下载 `.glb`、`.obj`、`.mtl`、`.json`，或把相邻 3 个种子打包成 `.zip`。manifest 记录三角面数、导出顶点数、包围盒、建议碰撞体、材质/配色、标签、提示词、种子和解析依据。

## 快速开始

环境要求：**Python 3.10+**（不需要安装任何包）与一个支持 WebGL 的现代浏览器。命令行生成不需要浏览器。

### Web 工作台

Windows 双击 [`start.cmd`](start.cmd)，macOS / Linux 运行 [`start.sh`](start.sh)，或者：

```bash
python -m lowpolylab.server
```

服务只绑定 `127.0.0.1`，默认地址 **http://127.0.0.1:8899/**，启动后会自动打开浏览器；加 `--no-browser` 可关闭自动打开，端口被占用时用 `--port 8900` 覆盖。Windows 启动脚本会依次尝试 `python` 和 `py -3`。

![LowPoly Lab 首屏截图：生成后的冰晶矿簇与统计/下载区](docs/screenshots/app.png)

工作台支持：

- 自然语言提示词（中文 / English）+ 一键示例 + 10 个配方预设入口；
- `seed` 输入与随机骰子、5 套配色、3 档细节（低模 / 标准 / 精细）、`0.5–2.0` 整体尺寸滑杆；
- WebGL 实时预览：拖拽旋转、滚轮/双指缩放、自动旋转开关、双击或按钮重置视角；
- 三角面、导出顶点、包围尺寸、材质数、建议碰撞体等统计；
- 单独下载 GLB / OBJ / MTL / manifest JSON，以及 3 个连续种子的 ZIP 合集；
- 可分享的 URL 参数：`?prompt=...&seed=7&recipe=sword&palette=ember&detail=medium&size=1`（参数都可省略，缺省即自动解析）。

### 命令行（无头模式）

```bash
python -m lowpolylab "一把刻着符文的余烬短剑" --seed 7 --out out/
```

会在 `out/` 中生成（默认自动推断为 `sword` + `ember` + `medium`）：

```text
sword_ember_medium_s07.glb
sword_ember_medium_s07.obj
sword_ember_medium_s07.mtl
sword_ember_medium_s07.json
```

更多用法：

```bash
# 查看全部配方、配色、细节档位
python -m lowpolylab --list

# 强制指定配方 / 配色 / 细节 / 尺寸 / 资产名
python -m lowpolylab "a tiny mushroom" --seed 3 --recipe turret --palette royal \
  --detail high --size 1.5 --name my_turret --out out/

# 只要 manifest JSON（仍会写出四个文件）
python -m lowpolylab "苔藓巨石" --seed 12 --out out/ --json

# 把相邻 3 个种子（7、8、9）打包成 ZIP，内含每个变体的 GLB+OBJ+MTL+JSON
python -m lowpolylab "一座冰晶矿簇" --seed 7 --out out/ --pack 3
```

示例提示词：

| 提示词 | 解析配方 | 解析配色 |
|---|---|---|
| 一座散发寒光的冰晶矿簇，六棱晶柱从苔藓岩基上长出 | `crystal_cluster` | 霜境冰川 `frost` |
| 一棵森语松树，层叠的针叶树冠与粗壮板根 | `pine_tree` | 森语苔原 `verdant` |
| 长满苔藓的远古巨石，旁边有草丛和几粒发光矿石 | `mossy_rock` | 森语苔原 `verdant` |
| 一丛荧光魔法蘑菇，伞盖有斑点，菌褶发出微光 | `mushroom` | 秘紫奥术 `arcane` |
| 一把刻着符文的余烬短剑，金色展翼护手与发光剑脊 | `sword` | 余烬熔炉 `ember` |
| 一面橡木圆盾，红蓝纹章环，金属包边与中央金色盾脐 | `shield` | 赤金王庭 `royal` |
| 一只皇家宝箱，橡木板与金色包边，正面有锁孔和发光宝石 | `chest` | 赤金王庭 `royal` |
| 一只橡木酒桶，四道铁箍和铆钉，正面装着黄铜龙头 | `barrel` | 余烬熔炉 `ember`（默认） |
| 一瓶荧光魔法药水，圆肚玻璃瓶装着发光液体，软木塞和符文标签 | `potion` | 秘紫奥术 `arcane` |
| 一座自动哨戒炮塔，蓝色装甲和双联炮管，独眼传感器发着光 | `turret` | 霜境冰川 `frost` |

英文关键词同样可用，例如 `a glowing blue crystal cluster`、`an ember runic shortsword`、`a huge, highly detailed sentry turret`、`tiny simple mushroom`。

## 配方（10 套）

| # | 配方 ID | 名称 | 默认配色 | 主要结构 | 建议碰撞体 | 三角面 low / medium / high |
|---:|---|---|---|---|---|---|
| 01 | `crystal_cluster` | 水晶矿簇 | arcane | 苔藓岩基 + 主晶 + 副晶环 + 发光碎晶 | box | 336 / 506 / 750 |
| 02 | `pine_tree` | 层叠松树 | verdant | 板根 + 扭转树干 + 锯齿裙边针叶层 + 苔石 | box | 326 / 488 / 692 |
| 03 | `mossy_rock` | 苔藓巨石 | verdant | 5 块异形岩体 + 苔藓面 + 矿晶 + 草簇 | convex | 212 / 414 / 842 |
| 04 | `mushroom` | 荧光蘑菇 | arcane | 3–4 朵蘑菇 + 发光菌褶 + 凸起斑点 + 孢子 + 草簇 | sphere | 848 / 1,528 / 2,356 |
| 05 | `sword` | 符文短剑 | ember | 菱形剑身 + 双面发光符文 + 展翼护手 + 缠环握柄 + 宝石柄头 | box | 630 / 782 / 1,054 |
| 06 | `shield` | 纹章圆盾 | royal | 凸面拼板盾身 + 彩绘环 + 铁包边 + 铆钉 + 盾脐 + 背面握把 | box | 916 / 1,180 / 1,604 |
| 07 | `chest` | 皇家宝箱 | royal | 木板箱体 + 拱盖 + 金属包带 + 锁孔 + 后铰链 + 侧提环 | box | 1,006 / 1,126 / 1,514 |
| 08 | `barrel` | 橡木酒桶 | ember | 鼓腹木桶 + 四道闭合铁箍 + 铆钉 + 顶板 + 黄铜龙头 | box | 852 / 1,028 / 1,328 |
| 09 | `potion` | 荧光魔药 | arcane | 杯垫 + 圆肚玻璃瓶 + 药液面 + 气泡 + 软木塞 + 麻绳 + 符文吊牌 | box | 936 / 1,160 / 1,404 |
| 10 | `turret` | 哨戒炮塔 | frost | 四足底座 + 旋转柱 + 装甲炮头 + 独眼 + 双联炮管 + 天线/电源包 | box | 1,768 / 1,964 / 2,244 |

所有配方都接受 `seed`、`palette`、`detail`（`low` / `medium` / `high`）与 `size`（`0.5–2.0`）。尺寸会等比缩放网格与包围盒，细节档位改变分段/环带/装饰数量，配色通过 10 个语义材质角色（`primary`、`secondary`、`accent`、`dark`、`light`、`glow`、`wood`、`stone`、`metal`、`moss`）重新着色，而不是简单覆盖屏幕颜色。

### 配色预设

| ID | 名称 | 主色示意 | 说明 |
|---|---|---|---|
| `arcane` | 秘紫奥术 | `#8b6cf6` `#49cfc9` `#ffd166` `#62f5ff` | 紫水晶、青色辉光与旧金硫磺 |
| `ember` | 余烬熔炉 | `#ef6b35` `#ffc857` `#f4bc4d` `#ff9d3c` | 炽橙、炭黑与烟熏黄铜的锻造感 |
| `frost` | 霜境冰川 | `#62c5f0` `#a3eaf2` `#e9d7a5` `#7af6e3` | 冰蓝、雪白与极光青的冷冽配色 |
| `verdant` | 森语苔原 | `#69b85a` `#a6d65a` `#e9b55b` `#f1e47c` | 松针绿、蜜色黄铜与湿润苔藓 |
| `royal` | 赤金王庭 | `#c83e50` `#3f70b2` `#f4c353` `#ffb55a` | 绯红、皇家蓝与灿烂鎏金 |

## 示例输出

[`examples/`](examples/) 中已提交 10 个配方在 `seed=7`、`medium` 细节下的真实输出（每个 4 个文件）以及一个 3 种子 ZIP 合集。可点击 [`examples/README.md`](examples/README.md) 查看文件索引与统计。

一些直观入口（`examples/` 相对路径）：

- 水晶矿簇：[`crystal_cluster_frost_medium_s07.glb`](examples/crystal_cluster_frost_medium_s07.glb) · [`.obj`](examples/crystal_cluster_frost_medium_s07.obj) · [`.json`](examples/crystal_cluster_frost_medium_s07.json)
- 符文短剑：[`sword_ember_medium_s07.glb`](examples/sword_ember_medium_s07.glb) · [`.json`](examples/sword_ember_medium_s07.json)
- 哨戒炮塔：[`turret_frost_medium_s07.glb`](examples/turret_frost_medium_s07.glb) · [`.json`](examples/turret_frost_medium_s07.json)
- 3 种子合集：[`lowpoly_pack_crystal_cluster_frost_medium_s07x3.zip`](examples/lowpoly_pack_crystal_cluster_frost_medium_s07x3.zip)

重新生成全部示例（只依赖本仓库和 Python 标准库）：

```bash
python scripts/build_examples.py
```

## 输出格式

### GLB（glTF 2.0 二进制）

由标准库 `struct` + `json` 手写：

- 12 字节文件头（magic `glTF`、version `2`、总长度）与 4 字节对齐的 JSON / BIN 块；
- 每个语义材质角色一个 primitive，`mode=4`（TRIANGLES），带 `POSITION`、`NORMAL`、`COLOR_0` 与索引 accessor（每材质顶点数 ≤ 65,535 时用 `UNSIGNED_SHORT`，否则 `UNSIGNED_INT`）；
- 平面法线（每个面独立朝向），`COLOR_0` 存储按朝向预烘焙的明暗系数（线性乘数，范围 0.62–1.0），与材质颜色相乘后形成清晰切面；
- `pbrMetallicRoughness` 材质（baseColor / metallic / roughness），发光角色带 `emissiveFactor`，材质 `doubleSided: true`；
- 场景、节点、mesh、accessor 的 min/max、bufferView target 均按 glTF 2.0 结构输出。

### OBJ + MTL

- `v` 为共享位置，`vn` 为去重后的平面法线，`f a//n b//n c//n` 使用有效的一基索引；
- `mtllib` 指向同目录同名 `.mtl`，按材质角色分组 `g` / `usemtl`；
- MTL 含 `Kd`、`Ks`、`Ns`、`Pm`、`d`、`illum`，发光角色额外带 `Ke`。

### manifest.json

```json
{
  "schema": "lowpolylab.asset/1",
  "id": "crystal_cluster_frost_medium_s07",
  "generator": { "name": "LowPoly Lab", "version": "1.0.0", "mode": "local-procedural" },
  "recipe": "crystal_cluster",
  "prompt": "一座散发寒光的冰晶矿簇……",
  "seed": 7,
  "palette": { "id": "frost", "name": "霜境冰川", "colors": { "primary": "#62c5f0" } },
  "options": { "detail": "medium", "lod": 1, "size": 1.0 },
  "stats": { "triangles": 506, "vertices": 1518, "materials": 7 },
  "bounds": { "min": [0, 0, 0], "max": [0, 0, 0], "dimensions": [0, 0, 0] },
  "collider": { "type": "box", "center": [0, 0, 0], "size": [0, 0, 0] },
  "materials": [],
  "tags": [],
  "files": { "glb": "…….glb", "obj": "…….obj", "mtl": "…….mtl", "manifest": "…….json" }
}
```

`stats.vertices` 是 **GLB 中实际导出的顶点总数**（按材质与平面法线拆分后），不是去重后的位置数；`stats.positions` 另有去重位置数量。`bounds` 以最终缩放后的网格为准，最低点 Y 归零，方便直接放在地面上。`collider` 是建议类型与包围参数（`box` / `sphere` / `convex` 及说明），并非已烘焙的物理碰撞体。

## 提示词解析

[`lowpolylab/prompt.py`](lowpolylab/prompt.py) 是一个本地、可解释、确定性的关键词/意图解析器，不调用任何模型：

- 10 个配方各有关键词表（中文子串 + 英文词边界/简单复数匹配）与权重，取总分最高者；
- 5 套配色有独立关键词表；若提示词没有配色线索，使用该配方的默认配色；
- 细节线索（如「极简 / 精细 / low poly / highly detailed」）映射到 `low` / `medium` / `high`；
- 尺寸线索（如「迷你 / 巨大 / tiny / huge」）映射到 `0.72` / `1.4`（其余为 `1.0`）；
- 无法识别配方时回退到 `crystal_cluster` 并在 `intent.notes` 中说明；多个配方分数接近时会记录次选；
- 显式参数（Web 控件或 CLI `--recipe` / `--palette` / `--detail` / `--size`）始终覆盖解析结果。

返回的 `intent` 包含命中关键词、各配方/配色分数、置信度与说明。可查看 [`tests/test_prompt.py`](tests/test_prompt.py) 的全部中英文用例。

## 架构

```text
lowpolylab/
├─ mesh.py            # 网格构建器：矩阵栈、三角形校验、lathe/ico/box/torus/arch、法线与明暗
├─ palettes.py        # 5 套配色 × 10 个语义材质角色 + PBR 参数
├─ prompt.py          # 本地中英文关键词/意图解析
├─ recipes/           # 10 个独立配方（每个都只使用 mesh.py 的几何工具）
├─ exporters.py       # GLB（struct/json）、OBJ、MTL、parse_glb 回读
├─ generator.py       # prompt → intent → recipe → Mesh → 文件与 manifest
├─ pack.py            # 多 seed ZIP 合集
├─ cli.py             # python -m lowpolylab
├─ server.py          # ThreadingHTTPServer，仅绑定 127.0.0.1
└─ web/               # index.html + styles.css + app.js + favicon.svg（原生、无构建）
tests/                # unittest：网格、导出、配方、解析、HTTP API、CLI
examples/             # 10 个配方的真实 GLB/OBJ/MTL/JSON + 3 种子 ZIP
docs/screenshots/     # 无头 Chrome 实际渲染截图
scripts/build_examples.py
```

HTTP API 一览（均为 JSON，除 `/api/pack` 返回 ZIP 二进制）：

| 方法与路径 | 作用 |
|---|---|
| `GET /api/health` | 服务健康检查与版本 |
| `GET /api/recipes` | 配方、配色、细节档位、快捷提示词与参数范围 |
| `POST /api/parse` | 只解析提示词，返回 intent |
| `POST /api/generate` | 生成并返回 manifest + intent + GLB(base64) + OBJ + MTL + manifest 文本 |
| `POST /api/pack` | 生成 1–5 个连续种子的 ZIP（默认 3） |

`/api/generate` 请求体：`{"prompt": "...", "seed": 7, "recipe": "auto|...", "palette": "auto|...", "detail": "low|medium|high", "size": 1.0}`；省略 `recipe` / `palette` 即自动。请求体上限 64 KB，服务只监听回环地址并设置 `X-Content-Type-Options`、`X-Frame-Options: DENY` 等响应头。

## 测试

在仓库根目录运行：

```bash
python -m unittest discover -s tests -v
```

测试覆盖（最终一次运行：**34 个测试全部通过**）：

- **网格基础**：闭合基本体带符号体积为正（外法线绕序）、退化/NaN 三角形拒绝、矩阵变换栈、顶点去重、落地归一化；
- **每个配方 × 三档细节**：顶点有限、无退化三角形、索引范围、法线单位长度、材质数、统计与 manifest 一致；
- **确定性与变体**：同 seed 的 GLB/OBJ/manifest 字节一致，不同 seed 的 GLB 不同；detail 三角面数单调增加；size 等比缩放包围盒与碰撞建议；
- **导出**：GLB 头/块/对齐/长度/accessor 边界、二进制回读、索引有效、法线/颜色有限、材质与 manifest 一致；OBJ 面数/索引、MTL 材质名；manifest 必需字段与落地；
- **解析器**：中英文配方与配色用例、细节/尺寸线索、显式覆盖、回退与输入校验、全部配方示例提示词；
- **HTTP API**：健康检查、目录、静态资源、解析/生成/打包、ZIP 内 3 个 seed 的 14 个条目、错误码与安全响应头、回环绑定；
- **CLI**：真实子进程生成四类文件、`--json`、`--list`、强制参数、`--pack`、错误退出码。

这些测试不依赖浏览器或第三方包；它们校验网格与文件结构，但不等同于在每个引擎/DCC 工具里做导入测试。

## 已知限制（诚实说明）

- 这是**风格化程序化低模生成器**：从 10 个手工设计的参数化配方中生成几何，不是神经文本到 3D，也不是任意物体生成器。提示词解析基于本地关键词/意图评分，超出词表的描述会回退到默认配方并在 `intent.notes` 中告知。
- 不生成贴图、UV 展开、骨骼绑定、蒙皮权重、动画或 LOD 自动减面；`detail` 是配方参数档位，不是自动网格简化器。
- `collider` 只是按包围盒/包围球给出的碰撞形状建议（`convex` 会提示从可见网格或减面代理生成凸包），未在物理引擎中烘焙验证。
- OBJ/MTL 不携带顶点色（这是格式惯例）；需要切面明暗系数请优先使用 GLB。
- GLB 由仓库内的解析器与单元测试验证结构；未对所有第三方 glTF 查看器、游戏引擎或 DCC 工具做逐一集成测试。
- 不支持透明混合（药水采用不透明风格化发光液体），没有纹理/图片依赖。
- 浏览器预览依赖 WebGL；不可用时界面会明确提示，生成与文件下载仍由服务端正常工作。

## 贡献与许可证

新增配方只需在 `lowpolylab/recipes/` 中添加一个导出 `RECIPE` 与 `build(ctx)` 的模块并注册到 `recipes/__init__.py`，再补充关键词、测试与示例即可。欢迎提交更多配方、配色和导出器。

本项目采用 [MIT License](LICENSE)，版权声明为 **2026 LowPoly Lab contributors**。所有截图来自本仓库应用的真实运行，示例文件由 `scripts/build_examples.py` 程序化生成。

---

**建议的 GitHub About 描述：** 本地运行的游戏低模 3D 资产生成器：一句中文/英文描述，直接生成可下载的 GLB、OBJ/MTL 与 manifest.json；Python 标准库 + 原生 WebGL 预览，零第三方依赖。

**建议 Topics：** `low-poly`, `procedural-generation`, `3d-assets`, `gltf`, `glb`, `game-development`, `python`, `webgl`, `vanilla-js`, `three-d-models`


---

<!-- series-index -->
## 同系列：7 个方向，7 个独立仓库

这是「AI 工具 · 7 个方向」系列之一。每个方向拆成独立项目，可以单独下载、运行、反馈：

- [创作 · BrandLoom](https://github.com/weidec/brandloom) — 本地品牌视觉生成工作台
- [营销 · RankLens](https://github.com/weidec/ranklens) — 本地 SEO / GEO 内容审计
- [广告 · AdLoom](https://github.com/weidec/adloom) — 付费投放预算与实验作战室
- [短视频 · ClipWright](https://github.com/weidec/clipwright) — 本地 9:16 短视频剪辑台
- [Agent 智能体 · AgentLoom](https://github.com/weidec/agentloom) — 通用本地 Agent Harness
- **游戏 · LowPoly Lab**（本仓库）— 游戏低模 3D 资产生成器
- [3D · MeshMint](https://github.com/weidec/meshmint) — 文本 / 图片 → 真实 3D 模型

每个仓库都有自己的 README、测试、许可证与可下载产物；没有把 21 个小工具揉进一个平台。
