"""streamlit run ui.py"""
import streamlit as st

from ctxsearch.engine import Engine


@st.cache_resource
def engine() -> Engine:
    return Engine()


st.title("Context Search")
info = engine().stats()
st.caption(f"{info['backend']} · {info['embed_model']} · "
           f"{info['documents']} documents · {info['chunks']} chunks")

if st.sidebar.button("Re-ingest docs folder"):
    st.sidebar.json(engine().ingest())

query = st.text_input("Ask something about your documents")
k = st.slider("Results", 1, 20, 5)

if query:
    for hit in engine().search(query, k):
        with st.expander(f"{hit['score']:.3f} · {hit['path']} (chunk {hit['chunk']})"):
            st.write(hit["text"])
