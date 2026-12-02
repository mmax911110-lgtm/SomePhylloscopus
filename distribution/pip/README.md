# SomePhylloscopus · pip 启动器

适用于 64 位 Windows 10/11 和 Python 3.11 及以上。v0.2.1 增加 `pip` 安装入口，沿用 v0.2.0 的桌面程序和模型。照片识别需要兼容的 NVIDIA 显卡和驱动。

```powershell
py -m pip install --upgrade "https://github.com/mmax911110-lgtm/SomePhylloscopus/releases/download/v0.2.1/somephylloscopus-0.2.1-py3-none-any.whl"
py -m somephylloscopus
```

`pip` 安装启动器。首次运行从 GitHub Releases 获取完整运行库、模型和离线资料，下载约 5.75 GiB。启动器校验分件和完整 ZIP 后自动解压并打开 GUI。建议为安装预留至少 20 GB，中断后用同一条命令继续。之后运行同一条命令即可打开已安装的版本，识别和离线图鉴都可以在本地使用。

之前通过 `pip` 安装过 v0.2.0 时，用同一个安装目录启动即可。启动器复用原有文件及档案，只更新应用的版本号。

默认安装到 `%LOCALAPPDATA%\SomePhylloscopus`。也可以选盘或使用已有的完整 ZIP。

```powershell
py -m somephylloscopus --install-dir 'E:\SomePhylloscopus'
py -m somephylloscopus --install-dir 'E:\SomePhylloscopus' --archive 'E:\SomePhylloscopus-v0.2.0-Windows-NVIDIA.zip'
```

指定目录后，后续启动沿用同一个 `--install-dir`。`--install-only` 解压安装后退出。已安装的桌面程序与本地档案保存在独立目录，卸载 `pip` 启动器后仍可打开目录中的 `柳莺识别.exe`。

打包采用 PyPA 示例项目的 `pyproject.toml` 和命令入口格式。续传、分件校验与运行库来自现有 v0.2.0 发布包。 [PyPA 示例项目](https://github.com/pypa/sampleproject) · [v0.2.0 发布](https://github.com/mmax911110-lgtm/SomePhylloscopus/releases/tag/v0.2.0)
