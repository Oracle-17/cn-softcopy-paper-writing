# DOCX 生成技术坑（全部踩过）

## 1. 图片被「压扁」成一条细线（最坑）

**现象**：DOCX 里明明有 13 张图，打开看却是 13 条细线。

**原因**：给图片段落设了固定行距：
```python
p.paragraph_format.line_spacing = Pt(1)   # 固定行距 = 1 磅，Word 裁掉超出的图
```

**改法**：用倍数行距，不要用固定点数：
```python
p.paragraph_format.line_spacing = 1.0
```

**排查方法**：
```python
import zipfile, docx
d = docx.Document("x.docx")
print("inline_shapes:", len(d.inline_shapes))      # 图在不在
z = zipfile.ZipFile("x.docx")
print([n for n in z.namelist() if n.startswith("word/media")])  # 图片文件在不在
```

## 2. 封面元素被挤到第二页

**原因**：通过 `margin-top` / `margin` 堆叠间距时，转换器会把 margin 放大成巨大间距。

**改法**：封面用**无边框表格**布局，行高由内容决定：
```html
<section role="cover">
  <table style="border-collapse:collapse; border:none;">
    <tbody>
      <tr><td style="border:none; height:80px;"></td></tr>
      <tr><td style="border:none; text-align:center; font-size:30pt; font-weight:bold;">标题</td></tr>
      <tr><td style="border:none; text-align:center; font-size:16pt;">副标题</td></tr>
      <tr><td style="border:none; height:60px;"></td></tr>
      <tr><td style="border:none; text-align:center;">文档版本 V1.0</td></tr>
      <tr><td style="border:none; text-align:center;">2026-01-15</td></tr>
    </tbody>
  </table>
</section>
```

## 3. 目录页码是空的 / 对不上

**手填页码流程**（最稳）：
1. 生成 docx（目录先留空）
2. Word 转 PDF
3. 用 `pypdfium2` 逐页搜章节标题，记录页号（**跳过目录页**，目录页本身含所有标题）
4. 写 `toc_pages.json`
5. 重新生成 docx 填页码，再转 PDF

**跳过目录页**是关键：不跳过的话每个标题都匹配到目录页（第 2 页）。

## 4. 清痕（最容易翻车）

Word 文件是 zip，属性在三个 XML 里：

| 文件 | 字段 | 异常值 | 应改为 |
|---|---|---|---|
| `docProps/app.xml` | Application | `Microsoft Macintosh Word` / `Tencent office` | `Microsoft Office Word` |
| | AppVersion | `14.0000`（Office 2010） | `16.0000` |
| | TotalTime | `0` | 合理分钟（如 640） |
| | Pages / Words / Lines | `0` 或 `1` | 实际值 |
| `docProps/core.xml` | dc:creator | `python-docx` | 空 |
| | created | `2013-12-23T23:15:00Z`（python-docx 默认模板） | 实际日期 |
| `docProps/custom.xml` | AIGC 标记 | `{"AIGC":{"Label":"1",...}}` | 清空 |

**改法**：用 zipfile 重写，保留其它条目：
```python
import zipfile, os, re
src, tmp = "a.docx", "a.docx.tmp"
empty = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
         'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"></Properties>')
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "docProps/custom.xml":
            data = empty.encode()
        elif item.filename == "docProps/app.xml":
            data = data.replace(b"Tencent office", b"Microsoft Office Word")
        zout.writestr(item, data)
os.replace(tmp, src)
```

## 5. 文件被 WPS / Word 占用

**现象**：`PermissionError: [Errno 13] Permission denied`。

**原因**：用户正开着文件（Word 或 WPS）。

**处理**：
1. 生成到临时文件名（`_v2.docx` / `_new.docx`）
2. 转 PDF 后，尝试 `rename` 替换正式文件
3. 替换失败就告诉用户「关闭 WPS 后再替换」
4. **不要直接杀用户的 WPS 进程**（可能未保存）

**残留 Word 进程**：自己用 Word COM 打开的进程可能没退出，可以清掉没窗口的 WINWORD：
```powershell
Get-Process WINWORD | Where-Object { $_.MainWindowTitle -eq '' } | ForEach-Object { $_.Kill() }
```

## 6. 页眉 / 页脚分节

- 新建 section 时，页眉默认「链接到前一节」；要独立设置必须先断开：
```python
section.header.is_linked_to_previous = False
section.footer.is_linked_to_previous = False
```
- 封面节：`@page cover { @bottom-center { content: none; } }`
- 正文节：`data-page-restart="1"` 让页码从 1 重新开始

## 7. 目录页码域（XofY）

- `PAGE` 域：当前页；`NUMPAGES` 域：总页数
- 用 `OxmlElement("w:fldChar")` + `w:instrText` 构造
- Word 打开或 `Fields.Update()` 后生效
- 参考文档若是纯数字页码，就只用 PAGE 域

## 8. 正文首行缩进

- python-docx：`paragraph_format.first_line_indent = Pt(24)`（12pt × 2）
- 用 Word 的「首行缩进 2 字符」更规范，但 python-docx 只支持绝对长度

## 9. ASCII 引号（代码里）

生成任何 HTML / JSON / 代码时，字符串里的引号用直引号 `"` `'`，不要用中文引号，否则解析失败。

## 10. 引用文档路径与文件位置

- 生成产物放 `output/<项目名>/`，临时文件用完删掉
- 多版本（不同价格）用文件名后缀区分，如 `_方案A`、`_方案B`
- 水印版另存在 `_水印版.pdf`，不要覆盖原 PDF
