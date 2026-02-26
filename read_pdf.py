import sys
try:
    from pypdf import PdfReader
    reader = PdfReader("d:/idsm/3 (1) (2).pdf")
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    print(text[:2000]) # Print first 2000 chars
except ImportError:
    print("pypdf not found")
except Exception as e:
    print(f"Error: {e}")
