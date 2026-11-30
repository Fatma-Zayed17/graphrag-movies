# 🎬 GraphRAG Movie Assistant

A chatbot that answers movie questions by combining a **Neo4j knowledge graph**, **vector search**, and an **LLM** (GraphRAG).

## How it works
1. Movies, actors, directors and genres are stored as a graph in Neo4j; plot embeddings sit in a vector index.
2. A router sends each question to one of two paths:
   - **Vector + graph expansion** for semantic questions ("a sci-fi movie about a father and daughter"): vector search finds the movies, then Cypher pulls their cast, director, genres and related movies.
   - **Text2Cypher** for relational questions ("Which movies did DiCaprio and Scorsese make together?"): the LLM writes a read-only Cypher query (write keywords are blocked).
3. The LLM answers only from the retrieved graph context, which reduces hallucination.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env     # fill in Neo4j Aura Free + OpenAI keys
python seed.py           # loads the graph and builds the vector index
streamlit run app.py
```
Quick CLI test: `python graphrag.py "movies like Interstellar"`

## Example questions
- Which movies did Leonardo DiCaprio act in?
- Who directed Shutter Island?
- Suggest a movie about astronauts surviving in space
- Movies Scorsese made with DiCaprio

## Ideas to extend
Load a bigger dataset, add hybrid (keyword + vector) search, add chat memory, deploy on Streamlit Community Cloud.
