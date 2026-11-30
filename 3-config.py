import os
from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI

load_dotenv()

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
EMBED_DIM = 1536
INDEX_NAME = "moviePlots"

driver = GraphDatabase.driver(
    os.environ["NEO4J_URI"],
    auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
)
llm = OpenAI()  # reads OPENAI_API_KEY


def embed(text: str) -> list[float]:
    return llm.embeddings.create(model=EMBED_MODEL, input=text).data[0].embedding
