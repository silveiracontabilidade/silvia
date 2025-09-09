import os, json
from pathlib import Path
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.conf import settings
from django.shortcuts import render

from .vectorstore import VectorStore
from .parsers import extract_pdf_text, chunk_text
from .openai_client import embed_texts, chat_answer


def health(request):
    return JsonResponse({'status': 'ok', 'app': 'SilvIA Django API'})


@csrf_exempt
def ingest_view(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    files = request.FILES.getlist('files')
    if not files:
        return HttpResponseBadRequest('Nenhum arquivo enviado. Use campo "files".')

    vs = VectorStore(settings.VECTOR_DIR)
    added = 0

    for f in files:
        suffix = Path(f.name).suffix.lower()
        if suffix == '.pdf':
            tmp_path = Path(settings.BASE_DIR) / ('tmp_' + f.name)
            with open(tmp_path, 'wb') as out:
                for chunk in f.chunks():
                    out.write(chunk)
            text = extract_pdf_text(str(tmp_path))
            tmp_path.unlink(missing_ok=True)
        else:
            text = f.read().decode('utf-8', errors='ignore')

        chunks = chunk_text(text)
        metas = [{'source': f.name, 'chunk_id': i} for i, _ in enumerate(chunks)]
        embs = embed_texts(chunks, model=settings.OPENAI_EMBED_MODEL)
        vs.add(chunks, metas, embs)
        added += len(chunks)

    return JsonResponse({'ok': True, 'chunks_adicionados': added})

@csrf_exempt
@require_POST
def ask_view(request):
    """endpoint principal consumido pelo frontend (/api/ask)"""

    # Detecta se é multipart (arquivos) ou JSON
    if request.content_type and request.content_type.startswith("multipart/"):
        body = request.POST
        files = request.FILES.getlist("files")
    else:
        try:
            body = json.loads(request.body.decode("utf-8"))
        except Exception:
            return HttpResponseBadRequest("JSON inválido")
        files = []

    question = body.get("question") or body.get("q")
    top_k = int(body.get("top_k", 5))
    if not question:
        return HttpResponseBadRequest('Campo "question" é obrigatório.')

    # Busca no VectorStore permanente
    vs = VectorStore(settings.VECTOR_DIR)
    q_emb = embed_texts([question], model=settings.OPENAI_EMBED_MODEL)[0]
    hits = vs.search(q_emb, top_k=top_k)

    context_parts, sources = [], []
    for i, h in enumerate(hits, start=1):
        context_parts.append(f"[{i}] {h['text']}")
        s = h["metadata"].get("source", "desconhecido")
        sources.append({"id": i, "source": s, "score": round(h["score"], 4)})

    # --- incluir contexto dos arquivos enviados na hora ---
    if files:
        for f in files:
            suffix = Path(f.name).suffix.lower()
            if suffix == ".pdf":
                tmp_path = Path(settings.BASE_DIR) / ("tmp_" + f.name)
                with open(tmp_path, "wb") as out:
                    for chunk in f.chunks():
                        out.write(chunk)
                text = extract_pdf_text(str(tmp_path))
                tmp_path.unlink(missing_ok=True)
            else:
                text = f.read().decode("utf-8", errors="ignore")

            chunks = chunk_text(text)
            for c in chunks:
                # limita tamanho de cada chunk p/ não estourar tokens
                context_parts.append(f"[extra] {c[:800]}...")
            sources.append({"id": "extra", "source": f.name, "score": 1.0})

    context = (
        "\n\n".join(context_parts) if context_parts else "Nenhum contexto encontrado."
    )

    # Prompt base
    system_prompt = (
        "Você é a SilvIA, assistente interna da Silveira Contabilidade. "
        "Responda com base no contexto e, se necessário, explique de forma clara e objetiva."
    )
    sp_path = Path(settings.SYSTEM_PROMPT_PATH)
    if sp_path.exists():
        try:
            system_prompt = sp_path.read_text(encoding="utf-8")
        except Exception:
            pass

    user_prompt = (
        f"Pergunta: {question}\n\n"
        f"Contexto (trechos relevantes):\n{context}\n\n"
        "Instruções: Cite a fonte entre colchetes como [1], [2] quando usar um trecho."
    )

    answer = chat_answer(system_prompt, user_prompt, model=settings.OPENAI_MODEL)
    return JsonResponse({"answer": answer, "sources": sources})


# @csrf_exempt
# @require_POST
# def ask_view(request):
#     """endpoint principal consumido pelo frontend (/api/ask)"""
#     try:
#         body = json.loads(request.body.decode('utf-8'))
#     except Exception:
#         return HttpResponseBadRequest('JSON inválido')

#     question = body.get('question') or body.get('q')
#     top_k = int(body.get('top_k', 5))
#     if not question:
#         return HttpResponseBadRequest('Campo "question" é obrigatório.')

#     vs = VectorStore(settings.VECTOR_DIR)
#     q_emb = embed_texts([question], model=settings.OPENAI_EMBED_MODEL)[0]
#     hits = vs.search(q_emb, top_k=top_k)

#     context_parts = []
#     sources = []
#     for i, h in enumerate(hits, start=1):
#         context_parts.append(f"[{i}] {h['text']}")
#         s = h['metadata'].get('source', 'desconhecido')
#         sources.append({'id': i, 'source': s, 'score': round(h['score'], 4)})

#     context = "\n\n".join(context_parts) if context_parts else "Nenhum contexto encontrado."

#     system_prompt = (
#         "Você é a SilvIA, assistente interna da Silveira Contabilidade. "
#         "Responda com base no contexto e, se necessário, explique de forma clara e objetiva."
#     )
#     sp_path = Path(settings.SYSTEM_PROMPT_PATH)
#     if sp_path.exists():
#         try:
#             system_prompt = sp_path.read_text(encoding='utf-8')
#         except Exception:
#             pass

#     user_prompt = (
#         f"Pergunta: {question}\n\n"
#         f"Contexto (trechos relevantes):\n{context}\n\n"
#         "Instruções: Cite a fonte entre colchetes como [1], [2] quando usar um trecho."
#     )

#     answer = chat_answer(system_prompt, user_prompt, model=settings.OPENAI_MODEL)
#     return JsonResponse({'answer': answer, 'sources': sources})


# === views para renderizar o frontend ===

@ensure_csrf_cookie
def chat_page(request):
    return render(request, 'silvia/chat.html')

