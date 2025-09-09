import os, json, uuid
from pathlib import Path
import numpy as np

class VectorStore:
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.meta_path = self.base_dir / 'index.json'
        self.emb_path = self.base_dir / 'embeddings.npy'
        self.texts = []
        self.meta = []
        self.emb = None
        self._load()

    def _load(self):
        if self.meta_path.exists():
            data = json.loads(self.meta_path.read_text(encoding='utf-8'))
            self.texts = data.get('texts', [])
            self.meta = data.get('meta', [])
        if self.emb_path.exists():
            self.emb = np.load(self.emb_path)
        else:
            self.emb = np.empty((0, 1536), dtype=np.float32)

    def _save(self):
        self.meta_path.write_text(json.dumps({'texts': self.texts, 'meta': self.meta}, ensure_ascii=False, indent=2), encoding='utf-8')
        np.save(self.emb_path, self.emb)

    def add(self, texts, metadatas, embeddings):
        import numpy as np
        if not texts:
            return
        self.texts.extend(texts)
        self.meta.extend(metadatas)
        arr = np.array(embeddings, dtype=np.float32)
        if self.emb.size == 0:
            self.emb = arr
        else:
            self.emb = np.vstack([self.emb, arr])
        self._save()

    def search(self, query_emb, top_k=5):
        import numpy as np
        if self.emb.size == 0:
            return []
        A = self.emb
        q = np.array(query_emb, dtype=np.float32)
        A_norm = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-12)
        q_norm = q / (np.linalg.norm(q) + 1e-12)
        sims = A_norm @ q_norm
        idx = np.argsort(-sims)[:top_k]
        results = []
        for i in idx:
            results.append({
                'text': self.texts[int(i)],
                'metadata': self.meta[int(i)],
                'score': float(sims[int(i)]),
            })
        return results
