# loom-plugin

独立于 Loom 桌面端和 daemon 的插件源码仓库。一个目录对应一个可独立开发和发布的包：

| 目录 | 清单 | 目前的插件 |
|---|---|---|
| `art/<名称>/` | `manifest.json` | 股票盯盘、图片搜索、图像压缩、色彩迁移、背景去除、图片 A/B 对比 |
| `mcp/<名称>/` | `mcp.server.json` | `stock-api`、`image-search`：独立运行的行情与图片搜索工具 |
| `capability/<名称>/` | `capability.manifest.json` | [OCR](capability/ocr/README.md)、[文字翻译](capability/text-translation/README.md)：Otter 可选能力 |

目录名不是发布身份；依赖以清单里的 publisher、包 ID 和版本为准。股票面板依赖 `neuro.official/stock-api` 的 `2.9.0` 版，MCP 可以单独使用。首批源码来自 Loom `e1f393fc3affa96c8744e398b3163ab947544113`。仓内保留固定的第三方依赖、补丁、来源摘要和许可证，第三方文件仍适用其各自许可证。

## 开发与分发

六个官方 Art Node 的交付与验收见 [官方 Art Node 交付检查表](OFFICIAL_ART_RELEASE_CHECKLIST.md)。

在仓库根目录运行以下离线测试，不需要运行中的 Loom 服务或行情账号：

```powershell
node --test mcp/stock-api/runtime/stock-api-entry.test.js tests/stock-api-beijing.test.cjs
node tests/stock-monitor-surface.mjs
node tests/stock-monitor-otter-dom.mjs C:/Users/Public/Project/Otter
python -B -m unittest discover -s scripts -p "test_*.py" -v
```

从仓库根目录构建股票插件或其余示例（输出目录须不存在）：

```powershell
python scripts/build_stock.py --output out/stock-local
python scripts/build_examples.py --output out/optional-examples
```

股票构建使用 `--node <node.exe>` 指定与清单哈希一致的 Node 运行时。正式签名使用仓外密钥。构建不会自动上传。

## 节点使用

通过支持依赖安装的 Loom 从 AssetLibrary 安装时，框架和 MCP 自动下载并验签；不会自动授予设备权限或配置用户密钥。下列用法适用于支持对应输出协议的 Loom 和 Otter；正式上架状态以交付检查表为准。

股票 `1.7.0` 同时保留原 Surface 入口和 `otter.art.v1` 入口。后者需要显式批准本节点声明的 `art-action:` 行情服务和工作区结果权限。Otter 图表的近期历史受服务字节预算限制，工作区报价包含图表收到的行数及最新最多 8 条行情记录；不会重复写入完整图表数据。

北交所即时报价使用腾讯行情，输入当前 `920` 开头的证券代码，例如 `920047` 或 `BJ920047`。不会把旧代码的占位行情当作当前报价，也不自动猜测新旧代码映射。

图片搜索 `0.4.4` 使用 `neuro.official/neuro-image-search` MCP `^0.1.1`。先在 Loom 为该 MCP 绑定自己拥有 Image Search 访问权限的 `Brave API Key`，再输入关键词并运行节点；从候选缩略图选出的图片可通过 `output` 连到下一节点。关键词会发给 Brave。节点交付 PNG、JPEG、GIF 或 BMP；原图缺失或编码不受支持时，尝试使用同一结果的兼容缩略图，不会把来源网页当成图片。选图需要支持 `candidate` 参数的 Otter。重跑时按图片字节匹配，而不是按位置；原图发生变化或不在当前结果中时，请重新搜索后选择。已有 MCP `0.1.0` 的用户需先在 Loom 更新依赖。

图片压缩不需要密钥。连接图片后，选择无损 PNG，或关闭无损并调节 JPEG 质量；有透明像素的图片不转成 JPEG。运行后右键节点，选择「原样保存 Art 结果…」可保存节点返回的 PNG 或 JPEG 字节；普通保存仍按 Otter 的导出设置重新编码。

色彩迁移不需要密钥。将待处理图片连到 `input`，将提供色调的参考图片连到 `reference`，再调节迁移强度并运行。两张图在本地处理，不需要上传。

背景去除使用 Photoroom。用户需在 Loom 的 Art 管理中绑定自己的 `Photoroom API Key`，然后在 Otter 连接待处理图片。运行会把该图片发送至 Photoroom，并返回透明 PNG；不接受外部图片网址或任意本地路径，也没有离线去白色的回退。

图片 A/B 对比不需要密钥。连接 Image A 和 Image B 后，Art 钉图同时显示横线和竖线。拖横线看上下对比，竖线自动贴右边；拖竖线看左右对比，横线自动贴下边。不用右键切换。正式 `output` 仍是一张固定左右各半的 PNG，拖动只改变预览，不会重跑节点。需要支持双分割线预览的 Otter 和支持命名图像文件输出的 Loom。

仓库维护源码和构建工具；生成的 ZIP、SHA-256、下载的运行时及发布私钥均不进入 Git。插件产物经验证后单独交付商店，不随 Loom 桌面版发包。源码中的 PowerShell 统一为 UTF-8 无 BOM；打包阶段负责 Windows PowerShell 5.1 所需的运行时编码。

**上架不是打包的一部分。** 当前股票清单保留既有 `neuro.official` 身份。Loom 自托管商店的 `/publish` 要求平台注册的 publisher 和有效签名；不要只改清单的一侧来绕过校验。上架前须确认目标商店、发布身份、依赖绑定和签名密钥，密钥仅由发布环境提供。
