# 官方 Art Node 交付检查表

完成条件：普通用户在 Loom 的 AssetLibrary 点一次安装，缺失依赖按顺序下载、验签和安装；只需显式批准必需的权限、配置自己提供的密钥，即可在 Otter 使用。ZIP 结构通过、隔离运行通过和正式发布须分别记证据。

| 节点 | 当前证据 | 仍需验证或实现 |
|---|---|---|
| 股票盯盘 | `1.7.0` 新增签名 Local Art 入口，保留旧 Surface 和 `stock-api` `2.9.0`。实际 ZIP 已在 Otter QuickJS 通过布局及栅格回归；真实 PowerShell 子进程验证 2,000 行行情输入生成低于 64 KiB 的 Local Art 响应。测试签名实包经 Otter 原生 QuickJS 与 Loom TLS Device 会话连续运行 6 分 11 秒，票据过期后同一实例继续输出真实报价。真实 TLS 断线后旧窗口不发布，新 Device 会话和新实例可重新取得报价，撤权后再次阻止发布。另有 A/HK/US 自选、历史周期、雪球盘口及北交所 `920` 报价的分项证据。 | 不把报价实测外推到北交所历史、分时或盘口；旧代码须改用当前代码。仍需正式签名包在 Otter 前台盯盘及手动重开；后台用例不代表现有窗口会自动重开。 |
| 图片搜索 | `0.4.4` 要求 MCP `^0.1.1`。用 Brave 的原图字段和同一结果缩略图，不再把来源网页当成图片；两种 MCP 运行时均拒绝重定向。仍按实际交付图片字节的 SHA-256 选择，支持 PNG、JPEG、GIF、BMP。测试签名包已从本地商店自动安装新版独立 MCP；另经回环夹具、隔离 Loom Bridge、隐藏 Otter Application 验证重排仍返回 B，候选消失时保留上一次正式输出。 | 仍需普通用户绑定有 Image Search 权限的真实 Brave Key，在前台选择并接至下游，验证缺钥／无效密钥提示。Otter 目前对节点执行失败显示通用提示；正式版本需要带稳定候选参数支持的 Otter。 |
| 图片压缩 | `0.1.3` 补齐无损 PNG、有损 JPEG、保持透明度和避免输出变大，并回报实际输入、输出和节省字节。测试签名包已通过本地商店安装；Otter 正式结果的「原样保存 Art 结果…」保留原始编码字节，不影响普通保存。 | 前台实选菜单和另存为对话框、正式签名及线上安装未验。 |
| 色彩迁移 | 保留 OkLab 算法。已验证无系统 Python/Node 时使用 Process 框架自带 Python，另有 4 项 HLSL/GLSL 协议回归。与本地商店联调同批的测试签名包已通过 Loom → Otter 原生 D3D11 正式输出联调：强度 0 不改色，强度 100 向独立蓝色参考迁移并保持透明度。 | 在真实桌面调节强度并验证前台 GPU 实时预览；验证线上下载 Process 框架。 |
| 背景去除 | `0.2.0` 已替换白色透明演示，改为使用用户密钥调用 Photoroom 分割、返回透明 PNG。打包、AssetLibrary ZIP 检查器、离线 HTTP 合同和隔离 daemon 的缺钥/配置/授权转发通过。真实 Loom Bridge 与隐藏 Otter Application 已通过回环模拟提供方联调：保留透明和半透明像素，HTTP `403` 后保留上一次正式输出。 | 使用用户许可的测试图片和真实密钥，在实际 Otter 验证 Photoroom 对非白色背景、细边缘和连续透明度的处理，并完成前台和正式上架验收。 |
| 图片 A/B 对比 | `neuro.official/image-ab-compare` `0.2.0` 无需密钥。只声明 `output`，返回一张固定左右各半的 PNG；包级测试验证奇数宽度、尺寸不同及透明区域。测试签名 `0.2.0` 由隔离 Loom 按 `require_trusted` 安装，原生 Otter 拖线接入 B 后只执行一次，验证单一正式输出及实际 A/B 输入像素。Otter `v0.3.5.7` 的私有桌面回归验证横竖线常驻、拖动其中一条时另一条贴边；无须右键。下方双输出证据属于旧版 `0.1.0`。 | 用兼容 Otter 和 `0.2.0` 包在真实桌面验证两条分割线；新版正式签名、上架和一键安装未验证。 |

## 共用安装及发布

- [x] 将构建器的 ZIP 头统一为 DOS regular-file 属性。旧 Python 构建会写 Windows creator 加 Unix 权限，AssetLibrary 用 `ZIP_FILE_TYPE_UNSUPPORTED` 拒绝实包；重打包后五个既有 Art 和 `neuro-image-search` 通过原生检查器。ZIP 结构通过不等于扫描、验证签名或审核通过。
- [x] AssetLibrary 本地增加 `GET /v1/catalog/loom-packages`：按种类和完整 `publisher/id` 查找当前可分发候选，不使用标题或读取 R2。两条发布路径都保存元数据索引，`0017` 回填历史发布中已提取的元数据；未执行线上迁移。查询结果不是签名或发布者信任凭证。
- [x] Loom 增加 Art 依赖安装预检：解包并验签后才读取依赖；要求已钉住的发布者公钥，且不下载、不启动框架、不写安装状态。MCP 的依赖安装入口也在提交前核对实际包的发布者签名、完整 ID 和所选版本。Art/MCP 定向 Nextest 67 项通过，覆盖未签名、未知及撤销密钥、清单篡改、依赖声明无效和选错包，不是商店端到端验收。
- [x] Loom 的 AssetLibrary 安装入口已接通可信 Art → 缺失 MCP → Art。按精确 ID 查找并按 SemVer 选包；签名、ID 或版本不匹配不激活。兼容且可信的已装 MCP 不重复下载；已禁用、损坏或不兼容的不自动覆盖。隔离测试覆盖实签包、安装顺序、失败重试和禁用状态；未访问正式商店。
- [x] Loom 的 AssetLibrary 安装入口已支持递归安装前置 Art。先验签并核对完整 ID 与所选版本，再按依赖顺序安装；父节点锁定子节点版本与摘要，复用可信已装项，拒绝循环以及超过深度或依赖数量上限的声明。
- [x] Loom 已能根据 `metadata.dependencies.capabilities` 下载并验签缺失的能力包，先留在未启用状态，再写入父 Art 的版本和摘要锁；不会自动批准权限或启用。隔离测试覆盖误选包、未知签名、已装版本冲突及撤销密钥，尚未验证线上商店。这六个 Art 没有额外声明不实际使用的能力包。
- [x] 本地补齐官方框架及股票 MCP 的专用分发。Loom Nextest 定向 124 项通过，覆盖全新框架安装、复用、错误身份/版本、未知/撤销签名、禁用、竞争，以及无公钥时禁止官方 Art 降级安装；AssetLibrary 11 项通过，其中实际下载并校对了四个 Windows x64 框架和股票 MCP 候选 ZIP。两侧各自验证，不等于普通账号走线上同一链路。
- [x] 将股票 MCP 的 Windows 入口改为直接启动包内 Node，拦截解释器被替换、删除或额外放入的情况。新候选重新通过两种构建入口、本地 Worker/R2 回读校验和超长安装路径回归。
- [x] Loom Local Art 接通受限 JSON 动作。真实 HTTP 回归使用临时签名的 Art、框架及 MCP 夹具和真实 Windows 管理进程，验证精确绑定、幂等、拒绝跨 Art/图像/需确认调用、动作超时与后续重启、撤销签名后拒绝提交。Loom Local Art 68 项（`583b44d0-fce9-41f8-9c0f-a272b98ac75b`）、安装回归 44 项通过；这不是股票前端或真实行情验收。
- [x] 股票候选启用 `otter.art.v1`，四项受限行情调用走 `art-action`；刷新间隔只在窗口本地修改。正式值输出不再引用旧 Surface 的历史状态；两条构建链在签名前检查组装源码摘要。这一批没有增加 Otter 产品代码。
- [x] 实际 MCP ZIP 直连发现原报价接口返回 `HTTP 502`、旧自选接口也失败。股票候选将报价和自选改为腾讯，按提供方实际结果标注来源，不把抓取时间当成交观察时间。Loom MCP 框架增加有界字符串数组校验，避免 `get_stocks` 调用在宿主被拒绝；定向 35 项通过。重建框架及 daemon 后，从实包安装的隔离烟测通过 6 个 Art 和 2 个 MCP，且断言四只自选的来源；这是旧 Surface 的回环夹具路径，不是 Local Art 前台联调。
- [x] Loom 在「Art → 注册表 → 编辑 → Otter 执行权限」增加通用显式授权入口。权限和服务取自已验签的当前包；用户手动选择配对设备后才授权，固定设备公钥、节点版本及摘要，24 小时、仅在线，可撤销。同一设备 ID 重新配对后不会继承旧授权。真实 HTTP 覆盖预览不写策略、拒绝错误设备或包摘要、拒绝陈旧策略修订、撤销及重新配对；Local Art 定向 Nextest 70 项通过（`7af54d41-404b-47f2-a061-d476a1629886`），桌面类型检查、387 项测试和前端构建通过。未做桌面实点验收。
- [x] Loom/Otter 接通受限 JSON 动作的终态确认：拿到已验回执后回收任务，保留独立防重放记录直至原票据过期，不影响图像输出及需确认任务。Loom 真实 HTTP 与子进程覆盖同一票据连续 40 次行情动作、错误序号、另一会话、重放、撤销及真实子进程超时，Local Art Nextest 71 项通过（`8053c82c-ee78-47aa-b6e3-84ae0b9b86fa`）。Otter 默认工作区与 CI 筛选命中新用例，定向 Nextest 26 项通过（`fda1950a-ae43-4f42-abb6-e9c65561f6c2`）。
- [x] 在线 Local Art 在同一 Device 会话内为只使用 `art-action:` 的窗口后台续期。真实 Otter QuickJS 子进程在测试短票据过期后使用新签名继续执行，保留 JS 状态，不延长原 Live 证明；拒绝续期、断连、撤权、源码变化或凭证签名错误时停止。Loom 真实 HTTP 验证相同绑定和新票据、撤权后不给新票据。Otter Nextest 14 项（`c3c6228e-b0ce-455d-a4f7-4df95671a819`）、Loom Local Art 72 项（`856f2933-cd83-4b56-815a-446845467f33`）通过。24 小时同意不是 24 小时的执行票据；未验前台超过 5 分钟或实际 Device 会话轮换。
- [x] Loom 已实现从发行构建内置公钥为全新配置建立 `neuro.official` 信任。现有 `plugin-trust.json`（含撤销及移除）不覆盖；读取不写权限或信任文件。隔离测试验证正确签名被信任、同名异钥失败、撤销不复活；信任、CLI 和 daemon 定向 53 项通过（`fe49f872-3b14-4d53-9b27-2255ac66f2c9`）。
- [x] 同一批重新构建、隔离测试签名的六个原始 Art ZIP 已通过本地 AssetLibrary Worker/D1/R2 → Loom 联调。实际走目录和包下载，用空注册表验证 3 个框架和 2 个 MCP 先于上层 Art 自动安装、错误摘要与未受信签名被拒、已装依赖不重下且不自动绑定密钥。同批实装后执行了图片压缩、OkLab 色彩迁移和 A/B：验证无损像素及体积、输出 PNG、两个独立端口的原图字节。复现入口为 Loom 的 `scripts/tests/Test-LoomOfficialArtStore.mjs`；本地商店使用合成账号，不是线上或 Otter 前台验收。
- [x] 同批色彩迁移 Art `0.1.4`（ZIP SHA-256 `939185f889e9e40c8bbb35b131bf7326a0e9cb4702068b314190af333bd5d279`）和 Process 框架 `0.1.3` 已在 `require_trusted` 模式安装，使用隔离测试公钥。实际 Loom daemon 返回 HLSL 和 LUT；隐藏的 Otter 原生 Application 通过正式图像端口及 Loom Bridge 执行 D3D11 Shader 并提交 PNG。强度 0 时 RGBA（含透明）与预期完全一致，运行库恰有一条成功的 `loom_hook_v1` 请求，Bridge 确认关闭。复现入口为 Otter 的 `scripts/tests/loom_color_transfer_joint.py`；不计为前台拖动或非零强度视觉验收。
- [x] 同批股票 Art、`stock-api` 和 MCP 框架的原样测试签名包通过隔离 Loom Local Art 实测（Nextest `529a1d29-d696-47de-86e6-23a46a26eaa9`）。验证无密钥绑定、签名权限批准前拒绝、Device 会话用 `stock_refresh` 返回 `SZ000034` 的实际非零价格和 ready 状态、终态确认以及撤权后拒发票据。独立运行同域 65 项回归通过（`c6686594-7411-45eb-b58c-272593c9e3d7`）。本项不是 Otter 前台或连续盯盘验收。
- [x] 同样的三份股票签名包通过 Loom ↔ Otter 原生联调（Nextest `7c213a66-f80b-4199-ba78-d5e1227a794f`，股票和既有服务联调共 2 项）：真实回环 TLS Device 会话，下载并验签的 JS 源码摘要与安装清单一致，首次定时刷新经实际 MCP 返回 `SZ000034`，Otter 原生 QuickJS 生成带股票名称的场景及正式 `quote` 值。撤权后该宿主操作不发布新报价，重新准备也被拒。Loom 脚本输出 `OFFICIAL_STOCK_OTTER_JOINT`；不计为前台长时间盯盘。
- [x] 同批 A/B Art `0.1.0`（ZIP SHA-256 `9e379fd50db08806a0c332e073e354d7234bb744e816cfbb956c60f2b8c01607`）和 Process 框架以 `require_trusted` 装入隔离 Loom。两个尺寸/透明度不同的 PNG 经真实 graph、Bridge 和普通节点执行，Otter 提交 `output` 及 `comparison_image` 并将两份正式像素缓冲绑定给 `image-wipe`，无需测试手工绑定。SQLite 恰有一条成功的 `loom_hook_v1` 请求，Bridge 确认关闭。同一测试 EXE（SHA-256 `299e76c6ce71b1ee16d3bf79ce65f258b38813bc21de8d687528988bb79a63d9`）也重跑色彩迁移通过。复现用 Otter 的 `scripts/tests/loom_color_transfer_joint.py --case ab-compare`；物理桌面菜单及拖动仍未验。
- [x] 图片压缩 Art `0.1.3`（测试签名 ZIP SHA-256 `bef671966bb33b439ec4c255115f67c70615f4c8b8927dfd04fbb3de4acf11cb`）已通过正式 Bridge → 隐藏 Otter Application → 真实菜单结构及共用文件写入器回归。落盘 PNG `3880 → 2798 B`（像素及透明度保持），JPEG `14611 → 2949 B`，与插件按同一输入返回的字节完全一致；两条 `loom_hook_v1` 均成功，Bridge 已确认关闭。Loom 3 项（`2fd3b03b-4b34-4c04-a0f2-b35bad736562`）、Otter 31 项（`8cfa1fd2-7ebc-402a-9efb-d8f022264795`）、插件压缩 5 项通过。复现用 `scripts/tests/loom_color_transfer_joint.py --case compression`；未打开前台另存为对话框。
- [x] 2026-12-08 用 AssetLibrary `scripts/build.mjs` 完整生成 Worker 与带摘要的文本模块，而不是只用 Wrangler dry-run。用 `Test-LoomOfficialArtStore.mjs` 对新版六包重跑：六个均从本地商店安装，图片压缩、色彩迁移、A/B 三个实装包在 Loom 执行成功；重新核对自动依赖、未受信签名、错误摘要、复用和不自动绑定密钥。
- [x] 2026-12-08 用同一 Otter 库测试可执行文件（SHA-256 `3bf06ecfd4bc93b07ba4dfc38225206c22ef8cdec02d7c287a4300154d0f4453`）重跑四项原生联调：色彩强度 0 和 100、压缩、A/B，全部通过。色彩强度 100 使用单独的蓝色参考，暖色像素由 `[255,127,63,128]` 迁移到 `[133,157,247,128]`，三个像素的 alpha 都未改变，原生显示缓冲也转蓝。复现用 Otter 的 `scripts/tests/loom_color_transfer_joint.py --case color-transfer-full`；这不是前台预览验收。
- [x] 2026-12-08 开启 `LOOM_STOCK_TRIAL_SUSTAIN=1`，使用本地商店同批股票 Art、`stock-api`、MCP 框架签名包。Loom/Otter 库测试可执行文件 SHA-256 分别为 `5a809f67f5a94965ef4a665540a0d103f8d7daf8e6ccd57383c3dc7353f296b2`、`f1d7f9228b32ba90151279e87d928ae36f92862d36ef548bb32ea5db627befec`。`OFFICIAL_STOCK_OTTER_JOINT` 记录 371130 ms、5 份正式报价；初始票据过期约 61 秒后，同一原生后台 worker 在新票据下提交并得到 `SZ000034` 的真实报价，撤权后未提交新报价且重新准备被拒。真实 TLS 与行情已验；没有操作前台或轮换 Device 会话。
- [x] 更新 Loom 股票 MCP 包装合同：精确模块清单纳入 `tencent-beijing.js`；实际 stdio + 回环 HTTP 验证 `BJ920047` 的腾讯报价和提供方观察时间、旧代码在腾讯路径被拒、不会多发请求。保留显式 Eastmoney、历史重试/缓存、盘口和帧边界回归。重新构建 6 个未签名 ZIP 后，`Test-LoomSampleArtPackageContract.ps1 -ArtifactRoot` 全部通过。
- [x] 2026-12-08 重新构建完整 AssetLibrary Worker、股票与其余候选测试签名包。`Test-LoomOfficialArtStore.mjs` 从本地商店装完六个节点；包括新图片搜索 `0.4.1`（ZIP SHA-256 `99cf2b1910b23a98cb5445eaa37bad41f5f1d4990b8cf925d2240809297f0ef7`）。使用 Loom daemon 库测试可执行文件 SHA-256 `904cc94fc390eacafb2ff0bdab3c2ee92fa8b04f5dd65652ee70e2bf11366993`，重验 3 框架、2 MCP 按序安装、信任和摘要拒绝，另执行了压缩、色彩迁移和 A/B。股票 Art 与 MCP 重新构建后的 ZIP 摘要与长程测试一致。本项不包含新版图片搜索对 Brave 的真实执行。
- [x] 图片搜索 `0.4.2`（测试签名 ZIP SHA-256 `ccf89993609c6488042e969e4ea3b9c84b750de89984a9c046302a7e047810d8`）通过同一本地商店六包联调。插件 17 项、Loom 六包清单合同、15 项解包运行烟测全部通过；图片搜索既验证内联格式又验证真实回环 HTTP 正文不会因扩展名或声明被误判，背景去除烟测现在验证缺少代理密钥时拒绝。未修改 Otter，也未调用真实 Brave。
- [x] 图片搜索 `0.4.3` 测试签名 ZIP SHA-256 `7d3e10d2151edde948cc06f8132dc1f50a63e4146e36a6d24126a6324d695ca2`。插件 Python 18 项、Loom 六包结构及 15 项解包执行通过。Otter 无裁剪 CI profile 定向 41 项通过（`a45f4b6a-755b-408e-b269-392b2cb07b42`），验证候选身份随一次请求进入 Loom wire、不落配置、无效或重复 ID 不回退为位置。本地商店重新验六包、3 框架、2 MCP 按序安装、信任和 SHA-256 拒绝、复用和不自动绑定密钥；本项没有在商店链执行图片搜索。
- [x] Loom `Test-LoomSampleArtInstallExecution.ps1` 用隔离 daemon 与实际独立 MCP stdio 验证图片搜索 `0.4.3`：A/B 首次返回 A；选择 B 后 Brave 兼容夹具返回 B/A，正式图像内容仍按编码字节返回 B；只剩 A 时返回候选失效错误。夹具核对送往提供方的三笔查询均不含候选 ID。同次烟测通过六个 Art、两个 MCP；图片搜索 Art 与 MCP 是带回环适配的夹具包，不能冒充已签包执行或真实 Brave。
- [x] 同一入口增加 `-OtterImageSearchTestExecutable` 并用真实 Loom Bridge 重跑整组烟测。隐藏 Otter Application 从真实目录识别一次性候选字段。实际提交 `output` 端口：先 A，再经重排得到带透明度的 B；候选消失时执行失败，仍保留 B 的端口像素和提交标识，未发布替代图。6 个 Art 和 2 个 MCP 的整组烟测通过并确认停止 Bridge。Loom EXE SHA-256 `849ce0e30707383c6e13d7e171dc9fa6e32bbca9dc5107b324b9fc88d12c1b71`；Otter 测试 EXE SHA-256 `0ad2649fa74f176512508dccc8a4d8605a4bd7cf39b0c77458de63b567d96274`，另重跑定向 41 项（`48b51647-a748-43b1-ae0e-f9b85104dbf6`）。这是候选提交流程，不是前台鼠标实点、真实 Brave 或原样签名 ZIP 执行。
- [x] 股票三份原样测试签名包已通过独立 Loom 服务端会话轮换验证（Nextest `75b8bc29-61d4-43ee-be38-a249434655a2`）。首笔真实报价确认后，经设备管理接口禁用再启用同一配对设备；旧凭据请求收到 `401 device_session_invalid`。同一设备密钥重新签名取得新会话，无需重复批准 Art，即可用新执行票据在新实例取得并确认 `SZ000034` 的真实报价；最后撤销 Art 同意，新会话也无法再取得执行票据。`OFFICIAL_STOCK_ART` 记录三个 ZIP 摘要及轮换结果；本项走隔离 Loom HTTP，不是 Otter TLS 重连或前台验收。
- [x] 2026-12-08 开启 `LOOM_STOCK_TRIAL_RECONNECT=1`，使用同三份测试签名包。后台 Otter 原生 QuickJS 联调已通过：停掉真实 TLS 监听，旧窗口刷新未发布报价；禁用再启用配对设备后，恢复同一 TLS 地址，旧 Device 凭据的独立请求收到 `401`。同一设备用新会话和新执行票据在新实例取得实际 `SZ000034` 报价，最后撤权通过。`OFFICIAL_STOCK_OTTER_JOINT` 的 `reconnected` 四项均为 `true`。Loom/Otter 库测试可执行文件 SHA-256 分别为 `f73cca41807744e610c6b8f892a2cb6a34baa8f7cdaa76d8aebbc45051f590b9`、`a1e128b4c12efdc20c2222dbea71a84c37f975d198ee4c6ec8503de537378123`；同一 Loom 可执行文件另通过 65 项 Local Art 回归（26 项显式 opt-in 未在该回归批运行）。未操作前台或验证自动重开。
- [x] 图片搜索 `0.4.4` / MCP `0.1.1` 修复 Brave 响应映射：`url` 是来源网页，`properties.url` 是原图，`thumbnail.src` 用于回退；只有网页的条目不返回。新回归在两种旧运行时均因误接收第三个候选失败，修正后 19 项插件 Python 回归通过，验证两种打包入口均停止 302、401 给出密钥提示且不转发提供方原始错误。Loom 六个 Art、两个 MCP 的构建清单合同、解包执行和真实 Bridge/隐藏 Otter 选图均通过；Loom daemon / Otter EXE SHA-256：`da8fb449ffaba4abef2bd451287f5d9a43f848e10245c596b487fa8c83de06d3` / `a1e128b4c12efdc20c2222dbea71a84c37f975d198ee4c6ec8503de537378123`。
- [x] 上述新版图片搜索 Art / MCP 的原样测试签名 ZIP SHA-256：`458c064a588a30499ed6b18e2b158a75307ce6afff9649921f4f7947c46cfd1e` / `a0c823ef438d7ebfb898f78bcac21bf90b178e9b034b34d7c5cf69316f848a77`。用完整构建的 AssetLibrary Worker、隔离 D1/R2 及 Loom EXE `517743d8c6ba800144287a817e1d7fdd90610da78faffbdd5bc4ff7dad5fc723` 重新安装六个节点，验证框架和 MCP 顺序、实际签名及摘要、复用和不绑定密钥。本项不等于已签 ZIP 接通真实 Brave；线上状态未变更。
- [x] 背景去除 `0.2.0` 已经真实 Loom Cloud API、Bridge 和隐藏 Otter Application 验证正式输出。回环夹具收到两笔带合成 Art 作用域密钥的 multipart 图像，上传像素与源一致。首笔 `200` 后输出 alpha 为 `0/117/255`；次笔 `403` 后保留原提交标识及像素。SQLite 有一条成功及一条失败的 `loom_hook_v1` 请求，Bridge 确认关闭。复现用 Otter 的 `scripts/tests/loom_color_transfer_joint.py --case background-removal`；Cloud API 框架是原样测试签名包，Art 是仅替换提供方地址的临时未签名夹具，不计为真实 Photoroom 或前台验收。
- [x] 新增专用运行时发布读回门禁 `production_official_runtime_readback`。在隔离 Worker/D1/R2 上用原样测试签名 ZIP 验证 `process`、`mcp`、`cloud_api`、`workflow` 及 `stock-api` `2.9.0` 的真实下载、摘要、版本、验签和隔离安装；错误摘要及缺少预期条目被拒，原六 Art 和两 MCP 的安装验证仍通过。Loom 测试 EXE SHA-256 `f15eeb89225988ab222a8df13332fdeed8856ebed1d83d61380cbb588fda177e`。同一 EXE 的生产入口在联网前拒绝未登记的公钥，未产生生产发布或验收记录。
- [x] Otter 提供显式 `--case ab-compare-foreground` 手测入口。它不注入输入、不关闭比较窗口的捕获保护；操作者在合成 Pin 实选菜单，左右拖动后各释放一次，入口验证同一比较窗口复用两份正式像素及仅一次 Loom 执行。提供该入口后，Otter 测试 EXE SHA-256 `54ebd3428265dfadad71dbcb2a06299fa199a6f1cd1c400d587021b5ff3cc106` 重跑原生拖动组件回归和原样签名实包 `--case ab-compare`，均通过。前台入口已编译，尚未实点验收。
- [x] AssetLibrary 的目录和详情只在审核记录同时匹配资源 UUID、完整 Art ID 和 ZIP SHA-256 时返回 `official: true`。Loom 不再把包内声明的 `publisherId` 与 `signed` 当作官方标识，仍独立验签。商店和分发 10 项、Loom 桌面定向 21 项通过；用新版隔离 Worker 重跑原样测试签名六包，六个安装及压缩、色彩迁移、A/B 执行通过。正式目录审核记录仍为空，待发布负责人对六个正式签名包审批。
- [x] Loom 商店使用 `publication.id` 区分同一 Art 的不同发布，用发布者限定 ID 显示安装状态。Chromium 定向回归验证仅显示官方时不会换成未审核的发布，其他发布者的同名已装包不挡安装按钮，一键安装发送审核发布的 ID 和 ZIP SHA-256。该浏览器用例使用合成 daemon 响应，不是线上安装。
- [x] 发布负责人已独立核对正式 `neuro.official` 公钥，Loom 候选提交 `9408ed80cb9bf37b4d8efbd9324870439e6d246e` 已登记；同源 SDK 的 `loom-plugin trust official-pin` 输出与候选公钥和指纹一致。拒绝用本地隔离夹具的测试密钥代替。此项不代表 Loom 桌面正式版已发行。
  - 2026-12-08 只读对账：AssetLibrary 的生产部署入口是 SpringBok；平台部署凭据不用于 Art 包签名。在 `AssetLibrary` 和 `aikey` 未找到可核验的正式发布者公钥或已授权的签名入口；Loom 内置登记仍为 `null`。另未查到可用于验收的 Brave Image Search 或 Photoroom 项目凭据。未复制、输出或使用任何凭据。
  - 另核实本机既有翻译能力包和当前用户信任目录：`neuro-official-capability-2` 签过已装翻译包，但 Loom CI 也会用同一个 ID 现场生成不同的测试密钥；本机信任目录另有 `loom-release-20260825`。两个 ID 均未在 `AssetLibrary` 或 `aikey` 找到 Art 发布授权或签名服务记录。本机信任不等于面向全部新用户的发布信任，未将它们写入发行公钥配置。
- [x] 2026-12-08 经用户授权，使用发行 SDK 生成首把 Art 签名密钥 `neuro-official-art-20261208-v1`。公钥原始 32 字节的 SHA-256 为 `c9bd55fc6cc35435c3edda68d8c550ed4a050d014a4069d688ea93c1382dd537`。私钥只在本机 Windows 用户的 ACL 限制目录以 DPAPI 密文保管，已做解密回读；签名用的临时明文文件已回收，未进入仓库、工件或 SpringBok。尚无独立备份或托管接管；正式信任配置需发布负责人确认该公钥后再登记。
- [x] 同一候选的六个 Art、两个 MCP、四个框架 ZIP 均以该密钥签名。用独立 Ed25519 实现逐包重算签名覆盖内容、验签并核对完整身份、版本及 ZIP SHA-256；三组打包合同通过。实际六个 Art 和图片搜索 MCP 原样 ZIP 经过隔离 AssetLibrary 的发布、目录查询和公开下载，读回 SHA-256 全部一致；五份专用工件也通过隔离分发路由验证。结果位于 `linshi/neuro-official-art-candidate-be2427bded1f4d5b8dc6769be7fe69f7` 的 `verified-candidate.json`、`assetlibrary-local-receipt.json` 和 `runtime-readback-input.json`，不是线上发布回执。
- [ ] 使用正式发布环境完成签名与平台审核，先依赖后节点；验证缺失、不兼容、失败、重试和权限分离。最终验收需要普通账号从线上 AssetLibrary 点击安装并在真实 Otter 桌面使用全部六个节点。
  - 2026-12-08 线上只读探测：AssetLibrary 报告 `0.4.21`，现有分发可用，但新 Process 专用下载路由返回 `404`。SpringBok 管理站返回 Cloudflare Access 登录页，未创建更新任务、执行 `0017` 或写 R2；不能从线上旧版本直接完成这批依赖分发。
  - 同日已验证 SpringBok 独立部署 API 可访问原 AssetLibrary 实例并允许更新，管理站登录页不再是部署阻塞。仍需经审查且远端可获取的固定发布提交；部署凭据不用于私有 R2 对象写入，也不代替商店发布账号或独立审核。
  - 发布负责人确认本批使用现有 `/v1/loom/publish` 直接发布流程。该入口仍需真实 AssetLibrary 登录、ZIP 格式校验、摘要校验和幂等键；不改普通工作台的独立审核规则。官方标识另按获准发布的资源 UUID、完整 Art ID 和 ZIP 摘要登记。
  - AssetLibrary `0.4.22` 候选 `ff05b071bd7fbbf9e0ee61c10a35969f9db8b3c0` 本地 452 项通过、1 项跳过；精确提交 CI `47974303836` 的 `verify` 和 `secret_scan` 成功。SpringBok 已生成原实例更新计划并核对原配置，未提交。当前 Wrangler 会话读取该私有 R2 对象返回 `403`；Loom 使用正式公钥进行生产读回，在首个 Process 工件得到 `HTTP 404 asset_library_framework_unavailable`。先通过获准入口写入五份专用工件，再重新生成计划并提交，完成公开读回后才上架。

## 2026-12-08 生产发布回执

- 四个 Windows x64 框架和股票 MCP `2.9.0` 已上传至原 AssetLibrary 私有 R2，对象访问未改为公开。SpringBok 原实例更新任务 `dc-5af655c975f04221929fc3396e9f1b0b` 已部署 `0.4.22`，备份及数据保全通过，独立验证任务 `dc-532e194d792141b4b1e4e90a57552327` 成功。Loom 生产门禁同次从真实线上下载、验签并隔离安装全部五个专用包，1 项通过。
- 使用真实 NAccount 经既有 Loom 发布接口先发布图片搜索 MCP，再发布六个 Art。逐包在公开目录按精确身份查询并重下载，核对七个 ZIP 的 SHA-256。色彩迁移线上已有未签名 `0.1.4` / `0.1.5`，未覆盖或下架旧包；发布 `0.1.6`，仅变更版本和签名，其他包内文件字节不变。新版由原官方密钥签名，并经 Loom SDK 和独立 Ed25519 实现验证。

| 节点或依赖 | 版本 | AssetLibrary 发布 ID |
|---|---|---|
| 股票盯盘 | `1.7.0` | `b10ab341-83a0-4d48-a188-9161e6aecfbc` |
| 图片搜索 | `0.4.4` | `63ca68a5-a20b-4cde-bf38-970c0ef38249` |
| 图片压缩 | `0.1.3` | `3d87e1e1-384a-4a75-882f-4f1a283402f7` |
| 色彩迁移 | `0.1.6` | `ad764c99-9308-4fb2-a55e-944c20aa6163` |
| 背景去除 | `0.2.0` | `a46b3285-f7d5-4f85-8ce9-3a7749c85943` |
| 图片 A/B 对比 | `0.1.0` | `dec71a86-f178-478d-b285-8bc2ba614aa6` |
| 图片搜索 MCP | `0.1.1` | `9408faa7-80c3-4292-80cd-980b5568aaa7` |

生产商店发布、桌面客户端发行、普通新账号全链验收分别记账。上述发布 ID 不表示现有 Loom 发行版已经内置正式公钥，或 Otter 前台已经验收。

补充验证：色彩迁移 `0.1.6` 构建后插件 Python 回归 19 项、Loom 六包清单合同通过。此前股票 MCP Node 回归 13 项、Loom `loom_mcp` Nextest 70 项及 Windows 实包长路径回归（`ffe8f3b1-47a5-4958-93e0-91207b5e27b5`）通过。股票实包原生 QuickJS 回归 `937eabf1-85c6-4f2b-bb0d-047553161f5e` 的服务响应为夹具；另以 `stock-api.zip` 内置 Node 和真实 MCP stdio 验证 `BJ920047` 的腾讯单笔报价、`BJ920123` 与深市、港股、美股的同批返回、提供方观察时间及旧代码拒绝。
