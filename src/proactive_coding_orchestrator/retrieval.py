"""Local, per-query ranking for small reviewed project snapshots."""
from collections import Counter
from math import hypot, isfinite, log
import re


def _terms(text):
    return re.findall(r'[^\W_]+', text.casefold())


def _vector(text, embed):
    if embed is None:
        # Sparse character features handle identifiers, typos and inflections offline.
        features = Counter()
        for word in _terms(text):
            padded = '^' + word + '$'
            features.update(padded[i:i+3] for i in range(len(word)))
    else:
        features = dict(enumerate(map(float, embed(text))))
    norm = hypot(*features.values())
    if not isfinite(norm):
        raise ValueError('nonfinite embedding')
    return {key: value / norm for key, value in features.items()} if norm else {}


def _hybrid(query, texts, embed):
    terms = sorted(set(_terms(query)))
    corpus = [Counter(_terms(text)) for text in texts]
    average = sum(doc.total() for doc in corpus) / len(corpus) or 1
    frequencies = Counter(term for doc in corpus for term in doc)
    idf = {t: log((len(corpus) + 1) / (frequencies[t] + .5)) for t in terms}
    target = _vector(query, embed)
    scores = []
    for doc, text in zip(corpus, texts):
        # BM25 (k1=1.2, b=0.75) and cosine similarity.
        penalty = 1.2 * (.25 + .75 * doc.total() / average)
        bm25 = sum(idf[t] * doc[t] * 2.2 / (doc[t] + penalty) for t in terms)
        vector = _vector(text, embed)
        if embed and target and vector and len(target) != len(vector):
            raise ValueError('embedding dimensions differ')
        cosine = sum(value * vector.get(key, 0) for key, value in target.items())
        scores.append(bm25 + max(0, cosine))
    return scores


def rank(records, query, retrieval='keyword', embed=None):
    """Return (record, eligible) pairs in stable priority order."""
    texts = [(r['text'] + ' ' + r['conditions']).strip() for r in records]
    hybrid = retrieval == 'hybrid' and bool(query)
    if hybrid and texts:
        scores = _hybrid(query, texts, embed)
    else:
        terms = set(re.findall(r'\w{2,}', query.casefold()))
        scores = [sum(term in text for term in terms) for text in map(str.casefold, texts)]
    order = sorted(zip(records, scores), key=lambda pair: (pair[0]['pinned'], pair[1]), reverse=True)
    return [(r, r['pinned'] or not hybrid or score > 0) for r, score in order]
