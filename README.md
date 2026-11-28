# staff-presence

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

长横线提取 → 小角度倾斜校正 → 五线间距与共同覆盖范围校验 → 排除六线/横格扩展 → 表格交叉线检查 → 返回区域。
同时扫描整图和局部纵向窗口，处理谱表只占图片部分宽度的情况。

第一版面向印刷谱、扫描图、轻度倾斜照片和空白五线谱纸。严重透视、书页弯曲、遮挡、低分辨率、手写谱仍需专项验证。
不能从少量样例外推整体准确率。真实乐谱样本只在用户本机使用，不提交原始文件到 Git。

详见 [开发设计](docs/design.md)、[第一版实测](docs/evaluation-v0.1.md) 与 `outputs/` 中本机评估结果。

该仓库的五线判定也不等于谱表完整定位。照片、裁剪图可能只定位到部分谱线，某些谱表会漏框；图片内找到可靠的一组五线结构即可判“有”。

## 开发记录

GitHub 仓库：https://github.com/PHE-yeji/staff-presence

`main` 保存项目基线，开发使用 `codex/` 分支。后续修改通过提交、推送和 Pull Request 保留变更原因、测试结果与代码历史。仓库自动运行 Windows/Linux、Python 3.11/3.12 测试及构建。
