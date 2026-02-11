---
name: ms-office-manipulator
description: "Create and edit Word, Excel, PowerPoint files with Python. Use when automating Office document generation."
---

# MS Office Manipulator

Edit Word, Excel, PowerPoint files using Python.

## Word (python-docx)

### Create Document
```python
from docx import Document
from docx.shared import Inches, Pt

doc = Document()
doc.add_heading('Title', 0)
doc.add_paragraph('Body text here.')
doc.add_picture('image.png', width=Inches(4))
doc.save('output.docx')
```

### Modify Existing
```python
doc = Document('template.docx')
for para in doc.paragraphs:
    if 'PLACEHOLDER' in para.text:
        para.text = para.text.replace('PLACEHOLDER', 'Actual Value')
doc.save('filled.docx')
```

## Excel (openpyxl)

### Create Spreadsheet
```python
from openpyxl import Workbook

wb = Workbook()
ws = wb.active
ws['A1'] = 'Header'
ws.append([1, 2, 3])
wb.save('output.xlsx')
```

### Formulas
```python
ws['D1'] = '=SUM(A1:C1)'
ws['E1'] = '=AVERAGE(A1:C1)'
```

### Charts
```python
from openpyxl.chart import BarChart, Reference

chart = BarChart()
data = Reference(ws, min_col=1, max_col=3, min_row=1, max_row=10)
chart.add_data(data)
ws.add_chart(chart, 'E5')
```

## PowerPoint (python-pptx)

### Create Presentation
```python
from pptx import Presentation
from pptx.util import Inches

prs = Presentation()
slide_layout = prs.slide_layouts[1]  # Title + Content
slide = prs.slides.add_slide(slide_layout)

title = slide.shapes.title
title.text = "Slide Title"

content = slide.placeholders[1]
content.text = "Bullet point 1\nBullet point 2"

prs.save('output.pptx')
```

### Add Image
```python
slide.shapes.add_picture('image.png', Inches(1), Inches(2), width=Inches(5))
```

## Best Practices

- Always create `_backup` before modifying
- Validate file paths
- Handle encoding issues
- Close files properly
