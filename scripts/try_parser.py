import sys
from pathlib import Path

from app.ingestion.tools.parser import PdfParser

path = Path(sys.argv[1])
page_no = int(sys.argv[2])

pages = PdfParser().parse(path)
page = pages[page_no - 1]

print(f"{path.stem}: {len(pages)} pages")
print(f"page {page.page_no}, title: {page.title}")
print("-" * 60)
print(page.text)
