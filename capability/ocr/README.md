# Otter OCR 能力包

`neuro.official/ocr` **1.3.1** 是供 Otter 贴图使用的 Windows x64 可选能力。`apps/ocr-host/` 实现独立进程、命令、剪贴板请求和覆盖层协议；`crates/loom_ocr/` 实现本地 OCR 引擎。清单、schema 和测试夹具随源码维护。Otter 客户端不在本仓。

源码来自 Loom `e1f393fc3affa96c8744e398b3163ab947544113`。`loom_protocol` 依赖固定到同一 Git 提交；首次构建需要获取该依赖，但无需在旁边放置 Loom 或 Otter 工作树。包版本以 `capability.manifest.json` 为准，不是 Rust crate 的版本。

## 构建和验证

在本目录运行 `cargo build --locked --release -p loom-ocr-host`。模型和 ONNX Runtime DLL 不进插件源码仓；可从 [Loom 迁移前的固定资源版本](https://github.com/aiaimimi0920/Loom/tree/e1f393fc3affa96c8744e398b3163ab947544113/resources/ocr) 取得 `resources.lock` 列出的六个文件。在 Windows PowerShell 中校验资源并运行包含真实图片识别的测试：

```powershell
$env:LOOM_OCR_TEST_RESOURCES = (Resolve-Path 'C:\path\to\ocr-resources').Path
foreach ($line in Get-Content -LiteralPath .\resources.lock) {
    $digest, $name = $line -split '  ', 2
    if ((Get-FileHash -LiteralPath (Join-Path $env:LOOM_OCR_TEST_RESOURCES $name)).Hash -ne $digest) {
        throw "Resource digest mismatch: $name"
    }
}
cargo test --locked --workspace
```

## 商店包布局

发布时使用全新的临时目录：根部只放 `capability.manifest.json` 和 `schemas/`，将已构建的 `loom-ocr-host.exe` 放到 `runtime/`，六个校验通过的文件与本仓 `resources/ocr/README.txt` 放到 `runtime/resources/ocr/`。不要直接对源码目录打包。

使用 Loom SDK 的 `loom-plugin sign`、`validate --trust-store` 和 `pack` 签名、验证、生成包与校验文件。发布身份为清单声明的 `neuro.official`，必须使用已获授权的仓外密钥。提交源码不等于已签名或上架商店。
