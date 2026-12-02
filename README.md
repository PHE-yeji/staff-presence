# staff-presence

本分支为尚未合并的检测实验，当前重点是学生作业图片与平面旋转。最新方法和结果见 [真实手写照片与局部方向评测](docs/evaluation-local-direction.md)，此前的全方向搜索见 [作业图片与旋转评测](docs/evaluation-homework-rotation.md)。此前低对比度重试使固定原有用例从 271/298 提升到 277/298，网格上下文修正使专项生成用例从 80/96 提升到 96/96；仍有低分辨率漏检和部分网格歧义。历史对照见 [网格上下文报告](docs/evaluation-grid-context.md)、[横线中心修正报告](docs/evaluation-grid-anchor.md)、[低对比度重试报告](docs/evaluation-low-contrast-fallback.md)、[灰度第六线报告](docs/evaluation-sixth-line.md) 与 [灰度提取实验](docs/evaluation-gray-experimental.md)。

输入图片，判断是否存在五线谱，并定位谱表。不转写音符、节奏或歌词。

当前重点用途是检查学生上传的作业图片是否包含五线谱纸。无需识别谱号或手写音符，空白五线谱本也算“有”；这个结果只能检查纸面结构，不能证明学生完成了作业。新增全方向旋转重试及专项验证见 [作业图片与旋转评测](docs/evaluation-homework-rotation.md)。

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
默认配置覆盖 0–360° 平面旋转方向：完成原有 0/90° 搜索和低对比度重试后，仍无确定结果时再搜索 45/135° 方向，各自估计约 ±25° 残余倾斜。对角线阶段只用粗旋转图估角，最终从原灰度图一次变换到扩展画布，减少薄线损失和边框裁切；区域坐标仍回映原图。自行减小 `max_skew_degrees` 可能留下方向空档。
完整搜索仍无确定结果时，再从内容区域的六个局部窗口估计方向，恢复同一页上方向不同的五线组。重试仍从工作源图一次生成，并沿用第六线、网格和原图坐标核验；只调整横向扫描窗口，保留完整纵向上下文。成功的原有搜索结果保持优先。
同时扫描整图和局部纵向窗口；无候选时再扫描更窄的局部窗口。先做灰度横向开运算，再计算谱线阈值，减少深色音符吞掉浅色谱线的情况；网格和符头从原二值图读取，必要时补查完整灰度纵线。小于 900 像素长边的未命中图片会做 2×/3× 最近邻重采样重试，保留输入中的间断，绝对容差同时换算；这不能恢复原图中已丢失的谱线信息。

当前版本面向印刷谱、扫描图、倾斜照片和空白五线谱纸。严重透视、书页弯曲、遮挡、低分辨率、手写谱仍需专项验证。
旋转方向覆盖不等于任意相机俯仰角均能识别。已加入两张用户提供的真实手写作业照片及其旋转视图，见 [实拍评测](docs/evaluation-local-direction.md)；生成的笔迹、阴影和透视测试仍用于开发回归。这些相关视图不能代替更多独立实拍样本。对角线及局部方向重试会增加部分阴性图片的耗时。
不能从少量样例外推整体准确率。真实乐谱样本只在用户本机使用，不提交原始文件到 Git。

详见 [开发设计](docs/design.md)、[第一版实测](docs/evaluation-v0.1.md)、[v0.2 鲁棒性测试](docs/evaluation-v0.2.md) 与 `outputs/` 中本机评估结果。

该仓库的五线判定也不等于谱表完整定位。照片、裁剪图可能只定位到部分谱线，某些谱表会漏框；图片内找到可靠的一组五线结构即可判“有”。

作业系统可将 `present` 作为“纸面包含五线谱”条件通过，`absent` 提示上传清楚的五线谱作业照片，`uncertain` 转人工复核或要求重拍，`error` 提示重新上传。不要把后两种状态直接放行，也不要用本检测器判断音符对错或作业完成度。

输入尺寸要求为长边至少 48、短边至少 12 像素，允许高度不足 48 像素的单行谱；尺寸合格不保证谱线仍保有足够清晰度。后续优化和新增公开样例见 [批量谱线匹配与短条输入测试](docs/evaluation-vectorization-and-strips.md)。

本分支还核对每条候选线在灰度图中相对上下间隙的覆盖证据，并补查二值化可能丢失的相邻第六线。该核对容忍原像素中的稀疏缺口和量化位置偏差，图像边缘只取可用的背景，并在必要时继续局部窗口重试。部分网格仍有歧义；工程检查和开发集不能保证任意图片无误判。

JSON 的 `rotation_correction_degrees`、`polarity_inverted`、`sampling_magnification` 记录所采用的预处理。`spacing_pixels` 与所有区域坐标都使用原图尺度。
`rotation_correction_degrees` 是采用的粗旋转方向，`deskew_degrees` 是该视图下估计的残余倾斜；二者不表示相机的三维姿态。
采用局部方向重试时，另输出 `local_direction_correction_degrees`；`deskew_degrees` 包含该附加校正，最终残余角仍受 `max_skew_degrees` 限制。

完整首轮未检出时，再用缓存图像降低灰度谱线提取阈值重试。仅当采用重试结果时输出 `grayscale_threshold_offset: 8`；缺少此字段表示采用首轮证据。纯色等极低对比度输入可提前结束，普通阴性图片重试可能增加耗时。当前测试通过不代表精确定位全部谱线，也不代表音符、谱号或歌词转写正确。

同一图片中，已发现的完整边框网格可为后续局部重试保留歧义，避免裁掉边框后被当作确定五线谱；不同位置的独立谱表仍可确认存在。继承歧义的区域会使用 `five_lines_with_grid_context` 原因值。专项复测可运行 `python scripts/evaluate_grid_views.py --out outputs/grid-views`。

对角线候选额外在未旋转的灰度图上检查相邻第六线，每个固定偏移单独核验覆盖率，防止浅横线丢失或把参差短笔画拼接成长线。边框检查保留有限端点余量；疑似符头需在谱线之间有横向膨大且连接独立符干，才可解除网格歧义。表格、横格、六线谱和离散文字仍作为阴性或不确定控制。
细纵线在旋转图里断开时，会从原灰度图补查固定方向的纵线覆盖，包含亚像素偏移，并保留有完整端点的网格上下文。较严格的网格防误放也可能使带边框的真实小谱图或靠近独立竖线的谱纸返回 `uncertain`，应交人工复核。

## 扩展评估

生成固定作业场景的每 15° 旋转评测，或逐度检查生成笔迹：

```powershell
python scripts/evaluate_homework.py --out outputs/homework-views
python scripts/evaluate_homework.py --types pen --angle-step 1 --out outputs/homework-360
```

`--manifest` 可读取本地 `cases` 清单，每项包含 `name`、`image`、`acceptable_statuses`，可选 `image_sha256`；实际学生照片应保留在本地独立验证。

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
