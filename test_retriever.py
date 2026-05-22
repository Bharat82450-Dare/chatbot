# test_retriever.py
from backend.retriever import Retriever

def main():
    r = Retriever()
    print("index is", "loaded" if r.index is not None else "None")
    print("docs count:", len(r.docs) if hasattr(r, "docs") else "no docs")
    # optionally show first doc id
    if hasattr(r, "docs") and len(r.docs) > 0:
        print("first doc:", r.docs[0].get("doc_id"), "-", r.docs[0].get("title"))

if __name__ == "__main__":
    main()
