# Project memory retrieval

Run `python eval/benchmark.py` from the checkout. The benchmark uses 18
synthetic guidance records and 40 labeled queries, including four that
require two records. It runs offline without reading a user database.

- **none** supplies no context. **keyword** uses the original substring
  matching and stable ties. **hybrid** adds BM25 term relevance to cosine
  similarity over sparse character trigrams and drops zero-score matches.
  The built-in vectors handle spelling variation but cannot infer general
  semantic equivalence.
- Recall@3 averages the fraction of required records found per query.
  The all-evidence proxy counts queries with every required record in the
  first three. Neither measures whether an agent completed the task.
- Context cost estimates one token per four UTF-8 bytes of rendered records.
  It excludes the fixed header and prompt. Latency measures ranking and
  selection, including vector construction, without database I/O.

These are small, authored regression fixtures. Larger independent tasks
and measured agent outcomes are needed before drawing product conclusions.

## Using hybrid ranking

```python
bundle = memory.read(conn, config, project, query="SQLite locks",
                     retrieval="hybrid", limit=3)
```

Only the project's current applied records are eligible in hybrid mode.
Pins always take priority, even when their count exceeds the requested
limit. The existing byte cap still applies. A blank query preserves
snapshot ordering within the pinned and unpinned groups. The default
keyword mode retains the existing working-checkpoint handoff.

A trusted Python caller can supply `embed=local_encoder`, a function
taking one string and returning a fixed-length sequence of floats.
It receives the query and each active record's text and conditions.
Use an offline encoder to keep project content local. No model is
downloaded or invoked by default.
