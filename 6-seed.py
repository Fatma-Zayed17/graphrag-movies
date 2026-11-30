"""Load the movie graph into Neo4j and create the vector index."""
import json
from config import driver, embed, EMBED_DIM, INDEX_NAME

with open("data/movies.json", encoding="utf-8") as f:
    movies = json.load(f)

with driver.session() as s:
    for q in [
        "CREATE CONSTRAINT movie_title IF NOT EXISTS FOR (m:Movie) REQUIRE m.title IS UNIQUE",
        "CREATE CONSTRAINT actor_name IF NOT EXISTS FOR (a:Actor) REQUIRE a.name IS UNIQUE",
        "CREATE CONSTRAINT director_name IF NOT EXISTS FOR (d:Director) REQUIRE d.name IS UNIQUE",
        "CREATE CONSTRAINT genre_name IF NOT EXISTS FOR (g:Genre) REQUIRE g.name IS UNIQUE",
    ]:
        s.run(q)

    for m in movies:
        vec = embed(f"{m['title']}: {m['plot']}")
        s.run(
            """
            MERGE (mv:Movie {title: $title})
            SET mv.year = $year, mv.plot = $plot
            WITH mv
            CALL db.create.setNodeVectorProperty(mv, 'embedding', $vec)
            MERGE (d:Director {name: $director})
            MERGE (d)-[:DIRECTED]->(mv)
            WITH mv
            UNWIND $actors AS an
              MERGE (a:Actor {name: an})
              MERGE (a)-[:ACTED_IN]->(mv)
            WITH DISTINCT mv
            UNWIND $genres AS gn
              MERGE (g:Genre {name: gn})
              MERGE (mv)-[:IN_GENRE]->(g)
            """,
            title=m["title"], year=m["year"], plot=m["plot"], vec=vec,
            director=m["director"], actors=m["actors"], genres=m["genres"],
        )
        print("loaded:", m["title"])

    s.run(
        f"""
        CREATE VECTOR INDEX {INDEX_NAME} IF NOT EXISTS
        FOR (m:Movie) ON m.embedding
        OPTIONS {{indexConfig: {{`vector.dimensions`: {EMBED_DIM},
                                `vector.similarity_function`: 'cosine'}}}}
        """
    )
    s.run("CALL db.awaitIndexes(60)")
print("Done ✅")
