import os
from typing import List
from openai import OpenAI

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

def embed_texts(texts: List[str], model: str = None) -> List[List[float]]:
    model = model or os.getenv('OPENAI_EMBED_MODEL', 'text-embedding-3-small')
    resp = client.embeddings.create(model=model, input=texts)
    return [d.embedding for d in resp.data]

def chat_answer(system_prompt: str, user_prompt: str, model: str = None) -> str:
    model = model or os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
    resp = client.chat.completions.create(
        model=model,
        messages=[
            { 'role': 'system', 'content': system_prompt },
            { 'role': 'user', 'content': user_prompt }
        ],
        temperature=0.2,
    )
    return resp.choices[0].message.content.strip()
