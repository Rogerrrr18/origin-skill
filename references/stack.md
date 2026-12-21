# 堆叠图和 H₂-TPR 预设

## 执行

脚本在本技能目录的 scripts 中。以下 PowerShell 示例中 $sc 指向该目录，$files 是按选定顺序排列的完整文件路径数组。在本次任务独立的临时工作目录运行。所有输入 JSON 用 UTF-8 编码。

```powershell
$env:PYTHONUTF8='1'
python "$sc/tpr.py" spec.json @files
# 需要 Excel 时按下面的运行时说明准备好 $node 和依赖
Copy-Item -LiteralPath "$sc/excel.mjs" -Destination ./excel.mjs
& $node --max-old-space-size=8192 ./excel.mjs spec.json data.xlsx
python "$sc/plot.py" spec.json figures
```

每步检查退出码。只做用户需要的步骤。figures 必须是新目录。已有图重新制作时使用新版本目录。需要 Excel 时使用 Spreadsheets 技能，按其说明获取 bundled Node 及 node_modules，令 $node 指向 node.exe，在临时工作目录建 node_modules 目录联接。检查预览和工作簿，最终只复制需要的 xlsx、opju、png、pdf。不要把测试数据、预览、JSON 或 inspect 文件放在交付目录中。

## H₂-TPR 预设

仅对符合条件的制表符分隔 SAT 文件运行 tpr.py，需 scipy。确认 TCD Signal、Temperature、Time，1 Hz 采样、向上出峰、首次达到 800 °C 截止及量级与预设相符。脚本保留原始点序和时间，包括重复秒与恒温段。逐样核对文件头质量、时间和信号方向。若存在非 UTF-8 中文字段，按实际编码解码再核验。文件头时间与逐点时间不符时保留并说明。

预设以 7 点中位数替换差值大于 1 的孤立点，仅用于处理列。Savitzky–Golay 101 点三阶平滑后用 AsLS 二阶差分扣基线，λ=10⁸，p=0.01，15 次迭代，前 45 和末 25 点权重固定为 2。按各自主峰归一化，寻峰间距至少 95 点，突出度阈值取 0.45 与极差的 6% 的较大值。复查处理前后峰形、平台峰、边界与尖点。弱信号、温程或采样条件不匹配时改用原信号模式或按实验调整临时脚本，并同步修改 Excel 方法说明。不要为贴近参考图凭空加峰，避免给不确定的峰强行标温。用户要求仅画原始数据时跳过该预设。

## 通用 XY 数据

从用户提供的表格或文本提取每条曲线各自的实测 XY，按需直接生成如下结构，跳过 tpr.py。不同技术分别确定单位、横轴方向与处理要求。保留采集顺序，避免跨缺失段连线。不要把 TPR 的参数套给其他测量。

```json
{"xlim":[0,10,2],"xlabel":"Time (s)","ylabel":"Intensity (a.u.)","samples":[{"name":"A","x":[0,5,10],"y":[1,3,1]},{"name":"B","x":[0,5,10],"y":[2,4,2]}]}
```

xlim 为起点、终点、步长。倒序轴在导出后核查方向与刻度。每条曲线可选 source、十六进制 color、label_x。默认只输出等比例平移图 SameScale。需要归一化图时另给顶层 shape_label、peak_suffix 和每个样品的 shape 数组（主峰为 1）、peaks（从 0 开始的点索引，可空）。用 dx 字典按索引字符串微调峰温文字的横向偏移。若要求保留小数或标注其他物理量，修改 plot.py 中的峰值格式。通用 Excel 汇总和数据表记录传入的数值，涉及额外处理时另保留原始列及处理说明。

## Origin 文字修复与验收

- 保留 Origin 原生曲线。scripts 中的 plot.py 用 Labels 工作簿保存可编辑文字。A、B 列为位置，C 列为文字。SamplesNorm 和 SamplesScale 存样品名，PeakLabels 存峰温，XAxis、YNorm、YScale 存轴标题。第一层使用实测坐标，第二层用 0–100 页面坐标放置轴标题。
- 若 Origin 2024 普通文本出现上横线，沿用 labdata 和 addlbl 的微小散点加数据标签方案。保留 -j 延迟替换、Arial、下标转义 H\-(2) 及纵轴旋转。无需修改系统语言或覆盖软件。编辑文字时改对应表 C 列。峰位引导线与标签是静态标记，改数据后重算并同步更新。
- plot.py 保存后会重新打开工程并核对 X 和各条平移曲线。再检查两种导出格式，确认线条、虚线、文字、下标、边界、颜色、峰温和样品对应关系。标签过密时调整字号、偏移、纵向间隔或画布，检查小样品数与特殊范围。交付时说明归一化及基线选择、质量差异与未标定限制，区分峰形比较和绝对定量。
