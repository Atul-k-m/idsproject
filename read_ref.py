from docx import Document
import sys

try:
    doc = Document('d:/idsm/PID_676(5-4-25).docx')
    print("Document Structure Analysis:")
    for i, para in enumerate(doc.paragraphs):
        if i < 50: # Read first 50 lines to get header/abstract/structure
             print(f"{i}: {para.text}")
except Exception as e:
    print(f"Error reading docx: {e}")
