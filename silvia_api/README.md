# SilvIA — Django API (Ingest + Ask)

API simples em Django para usar embeddings da OpenAI e responder perguntas com base em documentos ingestados (PDF, TXT, MD).

## Rotas

- `POST /api/ingest` — `multipart/form-data` com campo `files` (um ou mais arquivos). Extrai texto, fatia em chunks, gera embeddings e salva no vector store local.
- `POST /api/ask` — JSON `{ "question": "sua pergunta", "top_k": 5 }` para buscar contexto e obter resposta da OpenAI. Retorna `answer` e `sources`.

## Como rodar

```bash
cd silvia_api
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r ../requirements.txt

cp .env.example .env
# edite .env e configure OPENAI_API_KEY

python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

## Exemplos

### Ingestão
```bash
curl -X POST http://localhost:8000/api/ingest   -F "files=@/caminho/arquivo1.pdf"   -F "files=@/caminho/arquivo2.txt"
```

### Pergunta
```bash
curl -X POST http://localhost:8000/api/ask   -H "Content-Type: application/json"   -d '{ "question": "onde localizo meu holerite?", "top_k": 5 }'
```

## Estrutura
- `core/vectorstore.py` — armazenamento local (NumPy + JSON) com busca por similaridade (cosine).
- `core/parsers.py` — extração e chunking de texto.
- `core/openai_client.py` — funções para embeddings e chat.
- `core/views.py` — endpoints Django.

## Notas
- Para produção, considere trocar o vector store para FAISS/SQLite com extensão vetorial, ou um serviço gerenciado (pgvector, Pinecone, etc.).
- Ajuste o `SYSTEM_PROMPT_PATH` no `.env` para usar seu prompt de sistema (já incluído `silvia.md` como base).
- Mantenha os PDFs organizados e reingeste após alterações significativas.
