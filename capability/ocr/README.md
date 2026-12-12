# Otter OCR 能力包

`neuro.official/ocr` **1.3.1** 是供 Otter 贴图使用的 Windows x64 可选能力。`apps/ocr-host/` 实现独立进程、命令、剪贴板请求和覆盖层协议；`crates/loom_ocr/` 实现本地 OCR 引擎。清单、schema 和测试夹具随源码维护。Otter 客户端不在本仓。

源码来自 Loom `e1f393fc3affa96c8744e398b3163ab947544113`。`loom_protocol` 依赖固定到同一 Git 提交；首次构建需要获取该依赖，但无需在旁边放置 Loom 或 Otter 工作树。包版本以 `capability.manifest.json` 为准，不是 Rust crate 的版本。

## 识别与复制

使用支持新命令的 Otter 和已授权的新版插件时，可在贴图的 `Ctrl+E → OCR → Recognize without copying` 中先查看识别结果。该命令没有 `hook.clipboard.write` 权限，不会自动复制；仍会更新贴图上的文字和条码附件，**不等于不保存识别信息**。原 `Ctrl+4` 仍会识别并复制文字。旧插件没有此菜单项，Otter 不会用复制命令替代它。

两个入口共用同一个引擎。识别和扫码共用一次图片解码；指定局部识别时仍按全图扫描条码。默认截图识别不建立方向分类会话，但仍读取并保留有界的方向模型字节，首次需要判向时才初始化该会话。

首次识别仍在用户发起请求后加载。多核模式下只并行创建检测与主识别会话，不并行运行两次推理。关闭空闲会话的算子线程自旋，保持原模型、图像尺寸、阈值和质量档位。设置 `LOOM_OCR_THREADS=1` 时串行创建；辅助线程无法启动时记录原因并串行创建，不忽略模型加载失败。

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

## 独立验证模型包

在本机 C 盘普通目录中平铺 `resources.lock` 列出的四个 ONNX 文件及两个 DLL，不使用符号链接或目录联接。准备好构建依赖后，在本目录运行：

```powershell
cargo build --locked --offline -p loom_ocr --example measure_baseline
.\verify-standalone.ps1 -Resources 'C:\path\to\ocr-resources' -Runs 3
```

省略 `-Resources` 时使用本目录下的 `resources\ocr`。测发行构建时同时给构建命令加 `--release`，给脚本加 `-BuildProfile release`。脚本校验六个文件的 SHA-256，每轮启动一个新进程，使用同一 Auto 引擎对内嵌的 `test_1.png`（678×108，两个文字块）识别两次。两次尺寸、全文和按顺序排列的块文本都匹配金标才通过；不验证框位置、旋转图片或其他图片的准确率。输出 JSON 不含识别原文。

- `coldOcrMs` 包含解码、模型加载及首次推理，不能再加上 `modelLoadMs`。分项为 `decodeUs`（微秒）、`modelLoadMs`（含主会话初始化）和 `firstInferenceMs`。旧版探针只把模型路径检查和空引擎构造计作加载，比较总耗时时应将旧版的加载和首次识别相加。
- `warmOcrMs` 是同进程复用引擎的第二次识别，包含再次解码。对比性能应使用同一构建档、资源、线程和负载；单张图的调试构建耗时不能证明正式版提速。

验证过程不要求运行 Loom，也不调用剪贴板。它只验证独立资源和同源引擎，**不是 Otter 脱离 Loom 直接使用 OCR 的产品入口**，不覆盖扫码、插件激活、进程通信或桌面交互。菜单和命令变更需要重新构建、签名、安装并授权能力包。

## 商店包布局

发布时使用全新的临时目录：根部只放 `capability.manifest.json` 和 `schemas/`，将已构建的 `loom-ocr-host.exe` 放到 `runtime/`，六个校验通过的文件与本仓 `resources/ocr/README.txt` 放到 `runtime/resources/ocr/`。不要直接对源码目录打包。

使用 Loom SDK 的 `loom-plugin sign`、`validate --trust-store` 和 `pack` 签名、验证、生成包与校验文件。发布身份为清单声明的 `neuro.official`，必须使用已获授权的仓外密钥。提交源码不等于已签名或上架商店。
