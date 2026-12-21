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
