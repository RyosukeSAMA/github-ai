# Pantheon Desktop beta.28 · macOS

**请勿安装 beta.28 的 Mac 下载包。** 原始 DMG 内的应用签名不完整。重新下载相同的文件仍可能提示“已损坏”。请保留能用的版本与现有工作区，等待经过 Apple 公证的安装包。无需关闭系统安全检查。Windows 和 Linux 不受此问题影响。

**Skip the beta.28 Mac downloads.** The original DMG contains an incomplete app signature. Downloading the same file again can reproduce the “damaged” alert. Keep your working version and workspace until a notarized installer is available. Leave macOS security checks enabled. Windows and Linux are unaffected by this issue.

## 在本机从源码构建 / Build locally from source

如果你熟悉终端，可以在 Apple 芯片 Mac 上用下方命令构建本机测试版。需要原生 arm64 的 Python 3.12、Node.js 22.12 或更新的 22.x 版本、npm、Git 和 Xcode 命令行工具。在新的目录中运行，遇到错误请停止。命令会从 GitHub、PyPI 和 npm 等来源下载代码与依赖，不会覆盖“应用程序”目录。请先退出正在运行的 Pantheon。

For developers on Apple Silicon, the commands below create a local test build in a fresh folder. Use native arm64 Python 3.12, Node.js 22.12 or later in the 22.x series, npm, Git and Xcode Command Line Tools. Quit any running Pantheon first. These commands download source and dependencies from GitHub, PyPI, npm and related services. They leave Applications untouched. Stop if any command fails.

```sh
(
  set -e
  git clone --branch v0.5.0-beta.28 --depth 1 https://github.com/RyosukeSAMA/github-ai.git pantheon-beta28-local
  cd pantheon-beta28-local
  test "$(git rev-parse HEAD)" = 1501e0e9ee4914379370d4d6055508c57e34e2db
  python3.12 -m venv .venv
  . .venv/bin/activate
  python -m pip install --require-hashes -r requirements.lock
  python -m pip install -e '.[checks]' pyinstaller==6.22.3
  npm ci --prefix desktop
  python scripts/desktop/build_runtime.py
  npm run build --prefix desktop -- --mac --arm64 --publish never
  codesign --verify --deep --strict dist/desktop/mac-arm64/Pantheon.app
)
```

所有步骤成功后，从 Finder 打开下方路径中的应用。仅供本机构建者使用，请勿把这个构建作为公证版分发。

After all checks pass, open the following app in Finder. This build uses a local signature. It has no Apple notarization and is for use on the build machine only.

`pantheon-beta28-local/dist/desktop/mac-arm64/Pantheon.app`
