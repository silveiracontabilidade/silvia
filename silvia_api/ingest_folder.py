from pathlib import Path
import dotenv
import os, sys, argparse

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT))

# carrega .env manualmente
dotenv.load_dotenv(ROOT / ".env")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "silvia.settings")

# garante import dos módulos do projeto
ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT))

# usa as mesmas configs do Django (carrega .env em settings)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'silvia.settings')

from django.conf import settings
from core.vectorstore import VectorStore
from core.parsers import extract_pdf_text, chunk_text
from core.openai_client import embed_texts


def ingest_dir(input_dir: Path, patterns=('*.pdf',), model: str | None = None):
    vs = VectorStore(settings.VECTOR_DIR)
    total_chunks = 0

    for pattern in patterns:
        for path in sorted(input_dir.rglob(pattern)):
            print(f'→ Lendo {path.name}...')
            if path.suffix.lower() == '.pdf':
                text = extract_pdf_text(str(path))
            else:
                text = path.read_text(encoding='utf-8', errors='ignore')

            chunks = chunk_text(text)
            if not chunks:
                print('  (sem texto extraído, ignorado)')
                continue

            embs = embed_texts(chunks, model=model or settings.OPENAI_EMBED_MODEL)
            metas = [{'source': path.name, 'chunk_id': i} for i, _ in enumerate(chunks)]
            vs.add(chunks, metas, embs)

            print(f'  +{len(chunks)} chunks')
            total_chunks += len(chunks)

    print(f'\n✓ Concluído. Chunks adicionados: {total_chunks}. VectorStore: {settings.VECTOR_DIR}')


def main():
    ap = argparse.ArgumentParser(
        description='Ingest PDFs/TXT de uma pasta para o VectorStore da SilvIA.'
    )
    ap.add_argument('--dir', '-d', required=True, help='Pasta com os arquivos')
    ap.add_argument('--model', '-m', default=None,
                    help='Modelo de embedding (opcional; padrão vem do settings/.env)')
    ap.add_argument('--include-txt', action='store_true',
                    help='Também ingerir .txt (além de .pdf)')
    args = ap.parse_args()

    input_dir = Path(args.dir).expanduser().resolve()
    if not input_dir.exists():
        print(f'Pasta não encontrada: {input_dir}', file=sys.stderr)
        sys.exit(1)

    patterns = ('*.pdf', '*.txt') if args.include_txt else ('*.pdf',)
    ingest_dir(input_dir, patterns=patterns, model=args.model)


if __name__ == '__main__':
    main()
