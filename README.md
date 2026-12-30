# 拾光照片墙

使用 Windows 版、Android 版或离线网页把一年的照片拼成年份海报，或导出带音乐的 MP4。图片处理、视频编码、城市估算都在本机完成。默认年份为 2026，可以改为其他四位年份。

## 下载

**[下载离线网页版（单个 HTML，约 18 MB）](https://github.com/caaat18/Shiguang-PhotoWall/releases/latest/download/Shiguang-PhotoWall-Web.html)**

下载后用新版 Chrome 或 Edge 打开，无需安装或联网。Windows 已测试，Mac 和手机尚未实机验证，iPhone 文件预览可能无法运行。网页视频格式取决于浏览器。保存的 .sgweb 工程包含原图，分享软件只需发送 HTML。

**[下载 Android 8.0 及以上版本（APK）](https://github.com/caaat18/Shiguang-PhotoWall/releases/latest/download/Shiguang-PhotoWall-Android.apk)**　·　[手机使用说明](android/README.md)

**[下载 Windows x64 免安装版（ZIP）](https://github.com/caaat18/Shiguang-PhotoWall/releases/latest/download/Shiguang-PhotoWall-Windows-x64.zip)**　·　[查看所有版本](https://github.com/caaat18/Shiguang-PhotoWall/releases)

解压整个压缩包，双击 `拾光照片墙.exe` 即可运行，无需安装 Python。GitHub 自动生成的 Source code 压缩包仅供开发者使用。

## 使用

手动切换到「满版拼图 · 叠加年份」时默认显示模板数字。在「文字」里输入自定义标题，或改用马善政书法、站酷快乐、龙藏手写。标题和署名可独立调整字体、颜色和不透明度。竖排和双行年份可调上下、左右留白。

Windows 保存后可打开所在文件夹。Android 10 及以上优先写入系统相册。iPhone 网页版生成后，点「存入相册 / 分享」，再选择「存储图像」或「存储视频」。若系统未提供保存选项，请点「下载」。详见[网页使用说明](web/使用说明.txt)。

两侧间距按单侧占画布宽度的比例设置，范围 2%～12%，新工程默认 8%。选择 4% 可恢复原模板间距。调整间距会重新排版。

「时间回溯」默认在画面四个区域随机交替出场，每次预览或导出会重新抽取顺序，也可以切回拍摄时间。

运行 Windows 发行包中的 `拾光照片墙.exe`，拖入照片或文件夹，选一套排版。拖动两张照片可交换位置，双击调整画面，右键锁定或替换。详细操作见 [使用说明](使用说明.txt)。

- 支持 JPG、JPEG、PNG 和 WebP，建议导入 60～100 张。默认不裁剪、不重复，比例微调上限为 20%。
- 提供 15 种排版、数字内外拼图、横向与纵向渐变、数字材质和统一调色。
- 可选年度统计栏，读取 EXIF、镜头、焦段和 GPS。城市取自附近的离线数据点，缺少信息时显示横线。
- PNG、JPG 支持批量导出三套方案。视频提供 14 种动画和横竖屏，最高 4K。
- Windows 版新增「色阶九宫格 · 叠加年份」排版：一张 16∶9 或 4∶3 横图，所有照片按冷蓝到暖红自动排序，均衡铺成九组后在上面叠加大字年份。照片可多可少，不要求固定张数；只等比裁切、不改色，此模式导出单张静态图。

Windows 工程文件和自动保存记录会引用本地文件路径。迁移工程时请一并保留原图和背景音乐。

## 从源码运行

在 Windows x64 上使用 Python 3.12。以下 PowerShell 命令从仓库根目录执行。首次安装依赖需要联网。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## 测试和打包

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe check_layout.py
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm 拾光照片墙.spec
```

排版测试使用临时生成的四角标记图片，覆盖全部 15 种模式。自检会读取 WebP，生成一张 JPG 和一段短视频，并检查城市数据库。测试素材会自动清理。

单文件程序生成在 `dist/拾光照片墙.exe`。分享时将它与 `使用说明.txt`、`THIRD_PARTY_NOTICES.txt`、`fonts/` 中的三份字体许可 放入同一个目录。可执行文件和构建缓存已在 `.gitignore` 中排除。

## 代码结构

| 文件 | 用途 |
| --- | --- |
| `web/` | 离线网页源码，在仓库根目录运行 `python web/build.py` 生成单文件 HTML |
| `board.py` | 画布比例、满版拼图、年份排版 |
| `android/` | Android 源码和 APK 构建脚本 |
| `main.py` | Windows 界面、编辑、工程和批量导出 |
| `wall.py` | 年份轮廓、排版、颜色排序、补边和渲染 |
| `studio.py` | 数字材质、调色、摄影数据和信息栏 |
| `motion.py` | 动画、音频分析和 MP4 编码 |
| `cities.json` | 离线城市名称与经纬度 |

## 第三方组件

三套内置中文字体按 SIL Open Font License 1.1 分发。详见[字体来源和许可证](fonts/README.md)。

城市数据由 [GeoNames](https://www.geonames.org/) 提供，使用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。项目通过 geonamescache 提取了城市名称、经纬度和部分中文别名。详见 [第三方声明](THIRD_PARTY_NOTICES.txt)。
