# origin skill

用 Codex 在 Windows 上操作 OriginPro，参考已有图页、模板或图片制作可编辑的科研图。支持在已有工程副本中新增图页、换绑数据和核对格式。可选的堆叠图工作流支持 H₂-TPR 数据整理。

## 安装

在 PowerShell 中运行以下命令。请先安装并激活 OriginPro，使用能调用 Origin 的 Python 环境。独立的图像测量工具仅依赖 NumPy 和 Pillow。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
git clone https://github.com/Rogerrrr18/origin-skill.git (Join-Path $base 'skills/origin-skill')
python -m pip install originpro numpy scipy pillow
```

重新打开 Codex 会话，输入以下示例请求。

> 使用 $origin-skill，在我的工程里复制 Graph1，换成新数据。保留原图的线宽、配色、尺寸和标记，另存可编辑工程，导出 PNG 和 PDF。

> 使用 $origin-skill，按这张截图和 XY 数据重建图页。图宽 85 mm，先核对图框和符号，再导出。

## 工作流

- [技能说明](SKILL.md) 和 [图页配置示例](references/replicate.md)
- [堆叠图、SAT 预设及 Excel](references/stack.md)。Excel 辅助脚本使用 Codex 提供的 Node 运行时与 `@oai/artifact-tool`，可跳过。
- 直接运行 `python scripts/replicate.py plan.json review01`。输出目录须为新路径。查看 Result.opju、导出图及 audit.json。仅加载可信本地工程及模板，向外分享前检查工程副本是否含有原始数据。
- 原生复制可以保留对象和数据链接。截图只能估计可见样式，绝对尺寸需要已知尺寸或比例尺。不同字体和 Origin 版本可能导致渲染差异。TPR 预设的参数仅适用于相符的采样条件。

在 Windows 与 OriginPro 2024 上测试。代码按 [MIT](LICENSE) 发布。OriginPro 及其他依赖需单独获取。

## 用合成数据验证

在仓库根目录依次运行，输出目录须尚未存在。每一步都在新工程或副本上运行。

```powershell
python scripts/replicate.py examples/markers.json sample
python scripts/replicate.py examples/duplicate.json duplicate
python scripts/replicate.py examples/rebind.json changed
```

第一步生成带圆点、三角形和垂直虚线的示例。第二步启用 `require_exact`，保存并重开后检查记录的样式和 1600 像素宽的 RGB 渲染。打开 `duplicate/audit.json` 查看 `same_recorded_style`、`same_size` 和 `same_rgb`。测试只覆盖当前设备、字体和导出分辨率。

第三步换绑第一条曲线，其三个 Y 值应为 4、1、4。对照 `changed/reference.png` 与 `changed/Result.png` 检查标记和线条。换绑会保留其他曲线的原数据链接，已有辅助线仍在原位置。

### 写回已有工程

默认只保存副本。确认目标工程已保存并关闭、检查预览后，可在新的输出目录运行相同计划并追加 `--write-back`。仅支持已有的 OPJU。脚本在原文件旁保留带随机后缀的备份，校验内容后替换原文件。操作期间请避免并发编辑。工程副本、备份、审计报告和图片均可能包含原始数据，请勿把实验输出提交到公共仓库。
