import os
import logging
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
from pydantic import BaseModel
from presidio_analyzer import AnalyzerEngine, RecognizerResult
from typing import List
from sentence_transformers import SentenceTransformer, util
import numpy as np

# loading environment variables
load_dotenv()

# retrieving API key and model name from environment variables
API_KEY = os.getenv('API_KEY')
MODEL_NAME = os.getenv('MODEL_NAME')

# checking if required variables are set
if API_KEY is None:
    raise ValueError("API_KEY must be set in the environment variables.")
if MODEL_NAME is None:
    raise ValueError("MODEL_NAME must be set in the environment variables.")

# setting up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

app = FastAPI()

class Document:
    def __init__(self, source: str, text: str):
        self.source = source
        self.text = text

class SimpleDocumentStore:
    def __init__(self):
        self.documents = []
    
    def add_document(self, source: str, text: str):
        self.documents.append(Document(source, text))
    
    def get_all_documents(self):
        return self.documents
    
    def get_document_by_index(self, index: int):
        return self.documents[index] if 0 <= index < len(self.documents) else None

class DocumentIndexingApp(BaseModel):
    document_store: SimpleDocumentStore = SimpleDocumentStore()
    data_files: list[str] = ['data/data.txt', 'data/data2.txt']
    host: str = "0.0.0.0"
    port: int = 8000
    with_cache: bool = True
    terminate_on_error: bool = False
    model: SentenceTransformer = SentenceTransformer('all-MiniLM-L6-v2')

    class Config:
        arbitrary_types_allowed = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_documents()

    def load_documents(self):
        # loading documents from the specified text files.
        for data_file in self.data_files:
            if os.path.exists(data_file):
                with open(data_file, 'r') as file:
                    for line in file:
                        line = line.strip()
                        if line:  # checking if the line is not empty
                            self.document_store.add_document(source=data_file, text=line)
                logging.info(f"Loaded documents from {data_file}.")
            else:
                logging.error(f"Data file {data_file} does not exist.")
                raise FileNotFoundError(f"Data file {data_file} does not exist.")

    def run(self) -> None:
        logging.info("App is ready to accept requests.")

    def detect_pii(self, text: str) -> bool:
        analyzer = AnalyzerEngine()
        results: List[RecognizerResult] = analyzer.analyze(text=text, language='en')
        return any(result.score > 0.5 for result in results)

    def handle_user_input(self, user_input: str, max_results: int = 5):
        if self.detect_pii(user_input):
            logging.warning("PII detected in input. Input could not be processed.")
            return "I'm sorry, but I can't process sensitive information."
        
        try:
            # getting all document texts from the document store
            document_texts = [doc.text for doc in self.document_store.get_all_documents()]
            if not document_texts:
                return "I'm sorry, couldn't find relevant information!"

            # creating embeddings for user input and documents
            user_embedding = self.model.encode(user_input, convert_to_tensor=True)
            document_embeddings = self.model.encode(document_texts, convert_to_tensor=True)

            # calculating cosine similarity
            cosine_scores = util.pytorch_cos_sim(user_embedding, document_embeddings)[0]
            top_results_idx = np.argsort(cosine_scores.numpy())[-max_results:][::-1]  # getting top five indices

            # preparing the response
            responses = []
            for idx in top_results_idx:
                score = cosine_scores[idx].item()  # Get similarity score
                doc = self.document_store.get_document_by_index(idx)  # Retrieve the document
                responses.append(f"Source: {doc.source}\nContent: {doc.text}")

            return "\n\n".join(responses)
        
        except Exception as e:
            logging.error(f"Error querying document store: {e}")
            return "An error occurred while searching for information."

    
# instantiating the app
document_indexing_app = DocumentIndexingApp()

@app.post("/feedback")
async def feedback(user_id: str, input_text: str, rating: int):
    # storing or processing feedback here
    logging.info(f"User {user_id} rated input '{input_text}' with a score of {rating}.")
    return {"message": "Thank you for your feedback!"}

@app.post("/query")
async def query(input_text: str):
    try:
        response = document_indexing_app.handle_user_input(input_text)
        return {"response": response}
    except Exception as e:
        logging.error(f"Error processing input: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

if __name__ == "__main__":
    document_indexing_app.run()
