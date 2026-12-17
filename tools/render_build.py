"""Cache the pinned model in the deploy artifact and verify offline retrieval."""
from algamask.embeddings import OnnxReranker, OnnxSentenceEmbeddings
from algamask.runtime import RetrievalRuntime, Settings
from algamask.search_schemas import SearchRequest

if __name__ == "__main__":
    OnnxSentenceEmbeddings(allow_download=True)
    OnnxReranker(allow_download=True)
    runtime = RetrievalRuntime(Settings(mode="development", embedding_backend="onnx"))
    search = runtime.get_search()
    if not search.search(SearchRequest(query="chlorella hexanal")).hits:
        raise RuntimeError("MiniLM retrieval check returned no evidence")
    print("Offline retrieval ready:", search.manifest["index_version"])
