# Otter 文字翻译能力包

`neuro.official/text-translation` **0.2.37** 为 Windows x64 按需启动的可选插件。用户安装并授权后，它通过宿主的 `ocr-text.v1` 上下文取得贴图文字，通过 `model-broker.v1` 请求翻译，并在贴图上显示结果。获取图片中的文字须有可用的 OCR 来源。模型选择、访问凭证、网络调用和权限决策归宿主，不随插件源码或商店包分发。

源码来自 Loom `e1f393fc3affa96c8744e398b3163ab947544113`。`apps/text-translation-host/` 包含命令处理、进程协议、布局、覆盖层和测试。能力版本以本目录的 `capability.manifest.json` 为准；Rust crate 的版本不是商店版本。`loom_protocol` 固定到同一 Git 提交，不要求 Loom 或 Otter 工作树位于本机。

## 构建与验证

从本目录运行：

```powershell
cargo test --locked --workspace
cargo build --locked --release -p loom-text-translation-host
```

使用 Loom Plugin SDK 的 `sdk/capability/fake_host.py` 可以再验证子进程真实 stdio 协议。该测试使用模拟模型回复，不会向真实模型发送文本：

```powershell
python "$env:LOOM_PLUGIN_SDK/sdk/capability/fake_host.py" --expected-text-utf8-hex e4bda0e5a5bd --target-language zh-CN --expected-translated true --command-id neuro.official/text-translation.translate --working-directory . (Resolve-Path target/release/loom-text-translation-host.exe)
```

## 商店包

在空的暂存目录中放入 `capability.manifest.json`、`schemas/translate-input.v1.schema.json`、`schemas/translate-output.v1.schema.json` 和编译后的 `runtime/loom-text-translation-host.exe`。用 SDK 的 `loom-plugin sign`、`validate --trust-store` 和 `pack` 签名、验证、生成 `text-translation.zip` 及 SHA-256。发布使用清单声明的 `neuro.official` 身份和已获授权的仓外私钥；不要直接打包源码目录。构建和测试不会上架、预装或启用插件。
