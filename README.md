# staff-presence

本分支为灰度谱线提取实验，尚未合并。低对比度重试使固定原有用例从 271/298 提升到 277/298；最新修正了倾斜网格的谱线碎片误判，并保留完整视图发现的局部网格歧义，专项生成用例从 80/96 提升到 96/96，原有分类无退步。仍有 21 个低分辨率漏检和部分网格歧义。当前对照见 [网格上下文报告](docs/evaluation-grid-context.md)、[横线中心修正报告](docs/evaluation-grid-anchor.md) 和 [低对比度重试报告](docs/evaluation-low-contrast-fallback.md)，此前结果见 [灰度第六线报告](docs/evaluation-sixth-line.md)、[灰度对比核验](docs/evaluation-line-contrast.md) 和 [灰度提取实验](docs/evaluation-gray-experimental.md)。

输入图片，判断是否存在五线谱，并定位谱表。不转写音符、节奏或歌词。

这是独立开发的 CPU 图像几何检测器，暂不需要模型权重、GPU 或网络服务。
空白五线谱纸也算“有”。表格与带小节线的空白谱纸可能视觉相同，这类情况返回“不确定”。

## 安装与使用

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\staff-presence "C:\path\score.png" --overlay outputs\score-overlay.png --json outputs\result.json
```

支持 PNG、JPEG 等 Pillow 能解码的单帧图片。PDF 需要先渲染成图片，多页 TIFF 需要逐页导出。

```python
from staff_presence import detect

result = detect("score.png")
print(result.status, result.has_staff)
print(result.to_dict())
```

批量检测：

```powershell
staff-presence page1.png page2.jpg --json outputs\batch.json
staff-presence --input-dir samples --recursive --json outputs\batch.json
python -m pytest
```

## 输出约定

| status | has_staff | 含义 |
| --- | --- | --- |
| present | true | 检测到符合条件的五线谱几何结构 |
| absent | false | 没有找到满足条件的谱表；不保证所有拍摄条件下均无漏检 |
| uncertain | null | 存在五线结构，但与表格等图形混淆 |
| error | null | 图片无法读取、尺寸异常等处理错误，不能当作无谱 |

`regions` 含原图坐标的矩形、四角多边形、五条线位置及诊断指标。
坐标以应用 EXIF 方向后的图片为准。透明背景先合成为白色。
`line_support` 等指标是几何诊断量，不是经过校准的模型概率。
任一输入错误时 CLI 退出码为 2；其余情况为 0，具体识别结论读取 JSON。

## 方法与边界

背景明暗归一化 → 倾斜校正 → 灰度长横线提取与二值化 → 五线间距与共同覆盖范围校验 → 排除六线/横格扩展 → 表格交叉线检查 → 返回区域。
支持约 ±25° 倾斜；首轮未检测到可靠谱表时重试 90° 方向，坐标仍映射回输入图片。
同时扫描整图和局部纵向窗口；无候选时再扫描更窄的局部窗口。先做灰度横向开运算，再计算谱线阈值，减少深色音符吞掉浅色谱线的情况；网格和符头从原二值图读取，必要时补查完整灰度纵线。小于 900 像素长边的未命中图片会做 2×/3× 最近邻重采样重试，保留输入中的间断，绝对容差同时换算；这不能恢复原图中已丢失的谱线信息。

当前版本面向印刷谱、扫描图、倾斜照片和空白五线谱纸。严重透视、书页弯曲、遮挡、低分辨率、手写谱仍需专项验证。
不能从少量样例外推整体准确率。真实乐谱样本只在用户本机使用，不提交原始文件到 Git。

详见 [开发设计](docs/design.md)、[第一版实测](docs/evaluation-v0.1.md)、[v0.2 鲁棒性测试](docs/evaluation-v0.2.md) 与 `outputs/` 中本机评估结果。

该仓库的五线判定也不等于谱表完整定位。照片、裁剪图可能只定位到部分谱线，某些谱表会漏框；图片内找到可靠的一组五线结构即可判“有”。

输入尺寸要求为长边至少 48、短边至少 12 像素，允许高度不足 48 像素的单行谱；尺寸合格不保证谱线仍保有足够清晰度。后续优化和新增公开样例见 [批量谱线匹配与短条输入测试](docs/evaluation-vectorization-and-strips.md)。

本分支还核对每条候选线在灰度图中相对上下间隙的覆盖证据，并补查二值化可能丢失的相邻第六线。该核对容忍原像素中的稀疏缺口和量化位置偏差，图像边缘只取可用的背景，并在必要时继续局部窗口重试。部分网格仍有歧义；工程检查和开发集不能保证任意图片无误判。

JSON 的 `rotation_correction_degrees`、`polarity_inverted`、`sampling_magnification` 记录所采用的预处理。`spacing_pixels` 与所有区域坐标都使用原图尺度。

完整首轮未检出时，再用缓存图像降低灰度谱线提取阈值重试。仅当采用重试结果时输出 `grayscale_threshold_offset: 8`；缺少此字段表示采用首轮证据。纯色等极低对比度输入可提前结束，普通阴性图片重试可能增加耗时。当前测试通过不代表精确定位全部谱线，也不代表音符、谱号或歌词转写正确。

同一图片中，已发现的完整边框网格可为后续局部重试保留歧义，避免裁掉边框后被当作确定五线谱；不同位置的独立谱表仍可确认存在。继承歧义的区域会使用 `five_lines_with_grid_context` 原因值。专项复测可运行 `python scripts/evaluate_grid_views.py --out outputs/grid-views`。

## 扩展评估

公开非乐谱控制样本的来源与 SHA-256 固定在 `datasets/public-controls.json`。使用 Poppler 渲染公共文档样本：

```powershell
python scripts/prepare_public_controls.py --out outputs/public-controls
python scripts/evaluate_local.py outputs/public-controls/manifest.json --out outputs/public-evaluation
python scripts/evaluate_public_views.py --manifest outputs/public-controls/manifest.json --out outputs/public-views
python scripts/evaluate_robustness.py outputs/local-manifest-v1.json --public-controls outputs/public-controls --out outputs/robustness
```

`local-manifest-v1.json` 是本机私有清单，不随仓库分发。清单包含 `cases` 数组，每项为 `name`、`image`、`kind`、`acceptable_statuses`；`kind` 以 `user_score` 开头的条目会进入正样本变换评估。公开样本源文件哈希变化时，下载脚本会停止，需重新查看内容并确认标签。

外部简谱行图的固定来源与哈希见 `datasets/public-jianpu-controls.json`。使用同一下载脚本的 `--sources` 参数准备，再交给 `evaluate_public_views.py`；这些是 16 张预先查看的渲染图，旋转/缩图等视图不能当成独立来源，也不能代替实拍简谱测试。原始图片不提交到 Git。

`datasets/public-guitar-mixed-controls.json` 另含 7 张预先查看的五线谱/TAB 混合练习图片。它们是 3 个练习的渲染/人工降质版本，统一作为含五线谱的正样本，不作为纯六线谱阴性或实拍验证。

## 开发记录

GitHub 仓库：https://github.com/PHE-yeji/staff-presence

`main` 保存项目基线，开发使用 `codex/` 分支。后续修改通过提交、推送和 Pull Request 保留变更原因、测试结果与代码历史。仓库自动运行 Windows/Linux、Python 3.11/3.12 测试及构建。
