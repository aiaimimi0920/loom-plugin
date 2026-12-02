# loom-plugin

独立于 Loom 桌面端和 daemon 的插件源码仓库。一个目录对应一个可独立开发和发布的包：

| 目录 | 清单 | 目前的插件 |
|---|---|---|
| `art/<名称>/` | `manifest.json` | 股票面板、图片搜索、混合、压缩、组合工作流、色彩迁移、去背景演示，以及 Stock Card / Device Dashboard / Project Form 三个 Surface 示例 |
| `mcp/<名称>/` | `mcp.server.json` | `stock-api`、`image-search`：独立运行的行情与图片搜索工具 |
| `capability/<名称>/` | `capability.manifest.json` | [OCR](capability/ocr/README.md)、[文字翻译](capability/text-translation/README.md)：Otter 可选能力 |

目录名不是发布身份；依赖以清单里的 publisher、包 ID 和版本为准。股票面板依赖 `neuro.official/stock-api` 的 `2.9.0` 版，MCP 可以单独使用。首批源码来自 Loom `e1f393fc3affa96c8744e398b3163ab947544113`。仓内保留固定的第三方依赖、补丁、来源摘要和许可证，第三方文件仍适用其各自许可证。

## 开发与分发

在仓库根目录运行以下离线测试，不需要运行中的 Loom 服务或行情账号：

```powershell
node --test mcp/stock-api/runtime/stock-api-entry.test.js
node tests/stock-monitor-surface.mjs
```

从仓库根目录构建股票插件或其余示例（输出目录须不存在）：

```powershell
python scripts/build_stock.py --output out/stock-local
python scripts/build_examples.py --output out/optional-examples
```

股票构建使用 `--node <node.exe>` 指定与清单哈希一致的 Node 运行时。正式签名使用仓外密钥。构建不会自动上传。图片搜索 Art 依赖 `neuro.official/neuro-image-search`；混合压缩工作流依赖 Image Blend 和 Image Compress 两个子包。应先安装依赖再安装上层 Art。测试示例可以选装，不代表已经上架。

仓库维护源码和构建工具；生成的 ZIP、SHA-256、下载的运行时及发布私钥均不进入 Git。插件产物经验证后单独交付商店，不随 Loom 桌面版发包。源码中的 PowerShell 统一为 UTF-8 无 BOM；打包阶段负责 Windows PowerShell 5.1 所需的运行时编码。

**上架不是打包的一部分。** 当前股票清单保留既有 `neuro.official` 身份。Loom 自托管商店的 `/publish` 要求平台注册的 publisher 和有效签名；不要只改清单的一侧来绕过校验。上架前须确认目标商店、发布身份、依赖绑定和签名密钥，密钥仅由发布环境提供。
