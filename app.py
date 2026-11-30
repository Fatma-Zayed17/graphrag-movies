import streamlit as st
from graphrag import answer

st.set_page_config(page_title="GraphRAG Movie Assistant", page_icon="🎬")
st.title("🎬 GraphRAG Movie Assistant")
st.caption("Neo4j knowledge graph + vector search + OpenAI")

if "history" not in st.session_state:
    st.session_state.history = []

for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if q := st.chat_input("اسأل عن فيلم... Ask about a movie"):
    st.session_state.history.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant"):
        with st.spinner("Searching the graph..."):
            res = answer(q)
        st.markdown(res["answer"])
        with st.expander(f"How I got this ({res['mode']} mode)"):
            if res["cypher"]:
                st.code(res["cypher"], language="cypher")
            st.json(res["context"])
    st.session_state.history.append({"role": "assistant", "content": res["answer"]})
