from pypdf import PdfReader

def chunk_text(text: str, max_chars=1200, overlap=150):
    text = ' '.join(text.split())
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_chars, n)
        # try not to cut mid-sentence
        if end < n:
            dot = text.rfind('.', start, end)
            if dot != -1 and dot - start > 200:
                end = dot + 1
        chunks.append(text[start:end].strip())
        start = max(end - overlap, end)
    return [c for c in chunks if c]

def extract_pdf_text(path: str) -> str:
    reader = PdfReader(path)
    texts = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or '')
        except Exception:
            continue
    return '\n'.join(texts)
