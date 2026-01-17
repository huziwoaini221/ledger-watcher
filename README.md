# ledger-watcher

**Watcher for 可验证透明日志平台**

Monitors published bundles, verifies integrity, and checks append-only guarantees.

---

## 🎯 功能

- ✅ 下载每日 Proof Bundle
- ✅ 验证文件完整性（SHA256）
- ✅ 检查只追加属性（防篡改）
- ✅ 生成验证报告
- ✅ GitHub Actions 自动监控

---

## 🚀 快速开始

### 本地验证

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 下载指定日期的 bundle
python -m watcher.main download \
  --remote-url https://your-org.github.io/ledger-publisher \
  --date 2026-01-17 \
  --cache-dir ./cache

# 3. 验证 bundle
python -m watcher.main verify \
  --bundle-dir ./cache/proofs/2026-01-17

# 4. 检查 append-only 链
python -m watcher.main check-chain \
  --cache-dir ./cache
```

### Watch 模式（推荐）

```bash
# 自动下载 + 验证最新 bundle
python -m watcher.main watch \
  --remote-url https://your-org.github.io/ledger-publisher \
  --date 2026-01-17 \
  --cache-dir ./cache
```

---

## 📁 目录结构

```
ledger-watcher/
├── watcher/                    # 核心监控逻辑
│   ├── __init__.py
│   ├── downloader.py          # 下载 bundle
│   ├── verifier.py            # 验证完整性
│   ├── append_only_check.py   # 检查只追加
│   └── main.py                # CLI 入口
├── .github/workflows/
│   └── verify.yml            # GitHub Actions
├── cache/                      # 本地缓存
│   └── proofs/
│       └── YYYY-MM-DD/
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## 🔧 核心 API

### watcher.downloader.BundleDownloader

```python
from watcher.downloader import BundleDownloader

downloader = BundleDownloader(
    remote_url="https://your-org.github.io/ledger-publisher",
    cache_dir="./cache"
)

# 下载 bundle
bundle = downloader.download_bundle("2026-01-17")
print(f"Downloaded to {bundle['bundle_dir']}")
```

### watcher.verifier.BundleVerifier

```python
from watcher.verifier import BundleVerifier

verifier = BundleVerifier()

# 验证 bundle
result = verifier.verify_bundle("./cache/proofs/2026-01-17")

if result["success"]:
    print(f"✅ Daily Root: {result['daily_root']}")
    print(f"   Records: {result['total_records']}")
```

### watcher.append_only_check.AppendOnlyChecker

```python
from watcher.append_only_check import AppendOnlyChecker

checker = AppendOnlyChecker(cache_dir="./cache")

# 检查链的完整性
result = checker.check_chain(
    start_date="2026-01-01",
    end_date="2026-01-17"
)

if result["success"]:
    print(f"✅ Verified {result['total_bundles']} bundles")

# 生成报告
report = checker.generate_chain_report()
print(report)
```

---

## 🛡️ 安全特性

### 完整性验证

```python
# 1. 下载时验证每个文件的 SHA256
downloader.download_bundle(date)

# 2. 验证 manifest 中的所有哈希
verifier.verify_bundle(bundle_dir)

# 3. 验证 daily_root.txt 与 manifest 一致
# 4. 验证 checkpoint.json 与 daily_root 一致
```

### 只追加检查

```python
# 检查历史 bundle 是否被篡改
checker.check_chain()

# 检测:
# - 文件哈希变化
# - manifest 重写
# - 历史记录删除/修改
```

---

## 📊 数据流

```
GitHub Pages (ledger-publisher)
    ↓
watcher.downloader
    ↓
cache/proofs/YYYY-MM-DD/
    ├── manifest.json
    ├── checkpoint.json
    ├── daily_root.txt
    ├── core_spec.json
    ├── profile.json
    └── records-*.jsonl
    ↓
watcher.verifier
    ↓
验证结果 (success/failure)
    ↓
watcher.append_only_check
    ↓
链验证报告
```

---

## 🧪 测试

```bash
# 手动验证单个 bundle
python -m watcher.main verify \
  --bundle-dir /tmp/test_dist/proofs/2026-01-17

# 检查链完整性
python -m watcher.main check-chain \
  --cache-dir /tmp/test_dist \
  --output report.txt
```

---

## 📖 文档

- [Core Spec](../ledger-spec/CORE_SPEC.md)
- [Publisher 文档](../ledger-publisher/README.md)
- [完整项目方案](../完整项目方案_修正版.md)

---

## 🤝 贡献

欢迎提交 PR！

1. Fork 本仓库
2. 创建 feature 分支
3. 提交 PR
4. 等待 CI 通过

---

## 📄 许可

待定（项目启动时确定）
