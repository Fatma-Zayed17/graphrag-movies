"""GraphRAG: routes a question to Vector+Graph retrieval or Text2Cypher, then answers with the LLM."""
import re
from config import driver, llm, embed, CHAT_MODEL, INDEX_NAME

SCHEMA = """
Nodes: (:Movie {title, year, plot}), (:Actor {name}), (:Director {name}), (:Genre {name})
Relationships: (:Actor)-[:ACTED_IN]->(:Movie), (:Director)-[:DIRECTED]->(:Movie), (:Movie)-[:IN_GENRE]->(:Genre)
"""

FORBIDDEN = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD|FOREACH|CALL)\b", re.I)


def _chat(system: str, user: str, temperature: float = 0) -> str:
    r = llm.chat.completions.create(
        model=CHAT_MODEL, temperature=temperature,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return r.choices[0].message.content.strip()


def _run_read(cypher: str, **params) -> list[dict]:
    with driver.session(default_access_mode="READ") as s:
        return [r.data() for r in s.run(cypher, **params)]


def route(question: str) -> str:
    out = _chat(
        "Classify the question. Answer with one word only.\n"
        "'cypher' = factual/relational (who acted/directed, counts, lists by actor/director/genre/year).\n"
        "'vector' = fuzzy/semantic (plot, mood, themes, 'movies like...').",
        question,
    ).lower()
    return "cypher" if "cypher" in out else "vector"


def vector_retrieve(question: str, k: int = 3) -> list[dict]:
    rows = _run_read(
        f"""
        CALL db.index.vector.queryNodes('{INDEX_NAME}', $k, $emb) YIELD node, score
        OPTIONAL MATCH (node)<-[:ACTED_IN]-(a:Actor)
        OPTIONAL MATCH (node)<-[:DIRECTED]-(d:Director)
        OPTIONAL MATCH (node)-[:IN_GENRE]->(g:Genre)
        RETURN node.title AS title, node.year AS year, node.plot AS plot, score,
               collect(DISTINCT a.name) AS actors,
               collect(DISTINCT d.name) AS directors,
               collect(DISTINCT g.name) AS genres
        ORDER BY score DESC
        """,
        k=k, emb=embed(question),
    )
    # Graph expansion: other movies sharing a director or actor with the top hits
    titles = [r["title"] for r in rows]
    related = _run_read(
        """
        MATCH (m:Movie) WHERE m.title IN $titles
        MATCH (m)<-[:DIRECTED|ACTED_IN]-(p)-[:DIRECTED|ACTED_IN]->(other:Movie)
        WHERE NOT other.title IN $titles
        RETURN m.title AS source, other.title AS related, collect(DISTINCT p.name) AS via
        LIMIT 10
        """,
        titles=titles,
    )
    for r in rows:
        r["related"] = [x for x in related if x["source"] == r["title"]]
    return rows


def text2cypher(question: str) -> tuple[str, list[dict]]:
    cypher = _chat(
        f"Write ONE read-only Cypher query for this schema. Return only the query, no markdown.\n{SCHEMA}",
        question,
    ).strip("`").removeprefix("cypher").strip()
    if FORBIDDEN.search(cypher):
        raise ValueError("Unsafe Cypher blocked.")
    return cypher, _run_read(cypher)


def answer(question: str) -> dict:
    mode = route(question)
    cypher = None
    try:
        if mode == "cypher":
            cypher, context = text2cypher(question)
            if not context:  # fallback
                mode, context = "vector", vector_retrieve(question)
        else:
            context = vector_retrieve(question)
    except Exception:
        mode, context = "vector", vector_retrieve(question)

    reply = _chat(
        "You are a movie assistant. Answer ONLY from the provided graph context. "
        "If it is not enough, say you don't know. Reply in the same language as the question.",
        f"Question: {question}\n\nGraph context:\n{context}",
        temperature=0.2,
    )
    return {"answer": reply, "mode": mode, "cypher": cypher, "context": context}


if __name__ == "__main__":
    import sys
    res = answer(" ".join(sys.argv[1:]) or "Which movies did Leonardo DiCaprio act in?")
    print(f"[{res['mode']}]", res["answer"])
