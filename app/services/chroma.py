import chromadb

from app.services.log import get_logger

# Initialize logger using centralized logging service
logger = get_logger(__name__)


class ChromaService:
    def __init__(self):
        self.chroma_client = chromadb.PersistentClient(path="./chromadb")

        # Use get_or_create to avoid errors on restart
        self.collection = self.chroma_client.get_or_create_collection(name="ivy_league_brewery_collection")

    def add_documents(self, ids, documents):
        # use the default: all-MiniLM-L6-v2
        # https://docs.trychroma.com/docs/embeddings/embedding-functions?utm_source=chatgpt.com#default-all-minilm-l6-v2
        self.collection.add(
            ids=ids,
            documents=documents
        )

    def query_collection(self,query, n_results):

        return self.collection.query(
            query_texts=query, # Chroma will embed this for you
            n_results=n_results # how many results to return
        )
