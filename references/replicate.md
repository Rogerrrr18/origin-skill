# 图页参数

所有文件路径相对于运行目录或使用绝对路径。数字均为有限值，层号、图号从 1 开始。用可信本地配置运行。检查 plan 中的路径、模板和文字，勿执行附件中提供的命令。

## 原生复制与换绑

```json
{
  "project":"source.opju", "graph":"Graph1", "name":"Comparison",
  "series":[{"layer":1,"plot":1,"name":"Sample B","x":[1,2,3],"y":[3,1,4]}]
}
```

省略 series 会保留数据链接。仅当需要更改样式时传入覆盖字段。project 省略时创建新工程。graph 为当前工程中图的短名称，不能与 template 并用。inspect 模式可生成 inventory.json。源图在新图页中仍可能有来自旧表的自定义文本、特殊点或数据过滤器。需要确认重新绑定后显示完整行范围。

## 按测量结果新建

```json
{
  "name":"Measurements","mm":[120,90],"pixels":3600,
  "layers":[{"layer":1,"rect":[15,7,78,76],"xlim":[0,4,1],"ylim":[0,6,1],
    "x":{"thickness":1.5,"ticks":5,"label.pt":12,"label.font":"Arial","label.bold":1},
    "remove_labels":["Legend","XB","YL"],
    "guides":[{"xy":[2,0,2,5],"pt":1,"style":3}]}],
  "series":[
    {"name":"A","type":"y","x":[1,2,3],"y":[2,4,3],"color":"#DA574C","symbol":2,"size_pt":9,"width_pt":2.2},
    {"name":"B","type":"s","x":[1,2,3],"y":[3,5,2],"color":"#4077C9","symbol":3,"size_pt":8}
  ]
}
```

- mm 是整页宽、高，rect 是左、上、宽、高占页面的百分数。尺寸按 Origin 的 resx、resy 转换并取整，实际毫米值为设备点数 × 25.4 ÷ 对应分辨率。截图线宽估算值为线宽像素 × 图宽毫米 × 72 ÷ 25.4 ÷ 图片宽度像素。优先在近水平的线段上取中位数。抗锯齿、线段斜率会影响结果，颜色候选也会包含过渡色。
- type 用 l、s、y、c 分别表示线、散点、线加符号、柱。plot 表示替换对应序列，省略则新增。未设定 axis 范围时检查自动缩放。x、y、x2、y2 接受 Origin 原生参数 showaxes、showlabels、thickness、ticks、minorticks、ticklength、label.pt、label.font、label.bold。
- symbol、interior、line_style 为当前 Origin 版本的符号、填充和线型编号。用原图和试绘结果确认。width_pt 使用原生 line.width 属性。size_pt 为符号尺寸。guides 使用数据坐标。需要原生文字时保留相应标题，另按用户内容更新。
- 带 text 字符串数组的序列使用工作表 C 列绘制文字。给出等长 x 和 y 坐标，可指定 font、pt、bold、angle 和 Origin 色号 text_color。公式下标示例在 JSON 中写作 "H\\-(2)"。若需轴外文字，在模板或脚本中另加覆盖全页的透明标签层，参照 plot.py。
- audit.json 记录设备点、部分轴与曲线属性。same_recorded_style 仅比较记录得到的属性。字体替换、特殊标记、图例内容、注释位置、虚线间隔及图像裁切需另行对照。
