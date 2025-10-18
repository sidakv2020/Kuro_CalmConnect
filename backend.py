import os
import logging
from typing import List, Optional
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.schema import Document
from presidio_analyzer import AnalyzerEngine, RecognizerResult
import chromadb
import io
from pypdf import PdfReader
from docx import Document as DocxDocument

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class CalmConnectBackend:
    """
    CalmConnect Backend using LangChain for document processing and QA
    """
    
    def __init__(self, openai_api_key: str):
        """
        Initialize the CalmConnect backend
        
        Args:
            openai_api_key (str): OpenAI API key for LLM and embeddings
        """
        self.openai_api_key = openai_api_key
        self.llm = None
        self.embeddings = None
        self.vectorstore = None
        self.private_vectorstore = None  # Separate store for private documents
        self.qa_chain = None
        self.private_qa_chain = None
        self.pii_analyzer = AnalyzerEngine()
        
        # Data files to load
        self.data_files = ['data/data.txt', 'data/data2.txt']
        
        # Track private documents
        self.private_documents = {}
        
        # Initialize components
        self._initialize_llm()
        self._initialize_embeddings()
        self._load_and_process_documents()
        self._setup_qa_chain()
        self._setup_private_vectorstore()
        
        logger.info("CalmConnect backend initialized successfully")
    
    def _initialize_llm(self):
        """Initialize the OpenAI LLM"""
        try:
            self.llm = ChatOpenAI(
                api_key=self.openai_api_key,
                model_name="gpt-3.5-turbo",
                temperature=0.7,
                max_tokens=500
            )
            logger.info("OpenAI LLM initialized")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            raise

    def generate_assessment_recommendations(self, depression_score: int, anxiety_score: int, 
                                          depression_level: str, anxiety_level: str) -> str:
        """Generate AI-powered personalized recommendations based on assessment scores"""
        try:
            # Create a detailed prompt for assessment recommendations
            assessment_prompt = f"""
            You are a compassionate mental health AI assistant. Based on the following mental health assessment results, provide personalized, actionable recommendations and insights.

            Assessment Results:
            - Depression Score: {depression_score}/27 (Level: {depression_level})
            - Anxiety Score: {anxiety_score}/21 (Level: {anxiety_level})

            Please provide:
            1. A brief, empathetic interpretation of these scores
            2. 3-5 specific, actionable recommendations tailored to these scores
            3. Lifestyle suggestions (exercise, sleep, nutrition, mindfulness)
            4. When to seek professional help
            5. Immediate coping strategies if scores are concerning

            Guidelines:
            - Be empathetic and non-judgmental
            - Provide practical, actionable advice
            - Include both immediate and long-term strategies
            - Emphasize that this is not a diagnosis
            - Be encouraging and hopeful
            - If scores indicate severe symptoms, emphasize seeking professional help

            Format your response in clear sections with appropriate headings and bullet points.
            """

            # Generate recommendations using the LLM
            response = self.llm.invoke(assessment_prompt)
            
            # Extract the content from the response
            if hasattr(response, 'content'):
                recommendations = response.content
            else:
                recommendations = str(response)
            
            logger.info(f"Generated assessment recommendations for depression: {depression_level}, anxiety: {anxiety_level}")
            return recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate assessment recommendations: {e}")
            # Return fallback recommendations
            return self._get_fallback_recommendations(depression_score, anxiety_score, depression_level, anxiety_level)
    
    def _get_fallback_recommendations(self, depression_score: int, anxiety_score: int, 
                                    depression_level: str, anxiety_level: str) -> str:
        """Provide fallback recommendations if AI generation fails"""
        recommendations = f"""
        ## 🎯 Your Personalized Recommendations

        ### 📊 Assessment Summary
        - **Depression Level**: {depression_level.title()} ({depression_score}/27)
        - **Anxiety Level**: {anxiety_level.title()} ({anxiety_score}/21)

        ### 💡 Immediate Actions
        """
        
        if depression_score >= 15 or anxiety_score >= 15:
            recommendations += """
        - **🚨 Priority**: Consider scheduling an appointment with a mental health professional
        - **Crisis Support**: If you're having thoughts of self-harm, contact 988 (Suicide & Crisis Lifeline) immediately
        """
        
        recommendations += """
        ### 🌟 Daily Wellness Strategies
        - **Exercise**: Aim for 20-30 minutes of physical activity daily (walking, yoga, dancing)
        - **Sleep Hygiene**: Maintain consistent sleep schedule (7-9 hours nightly)
        - **Mindfulness**: Practice 5-10 minutes of meditation or deep breathing daily
        - **Social Connection**: Reach out to friends, family, or support groups
        - **Nutrition**: Focus on balanced meals and limit caffeine/alcohol

        ### 🎯 Coping Techniques
        - **Journaling**: Write down thoughts and feelings for 10 minutes daily
        - **Grounding**: Use 5-4-3-2-1 technique (5 things you see, 4 you touch, etc.)
        - **Progressive Muscle Relaxation**: Tense and release muscle groups
        - **Breathing Exercises**: Practice 4-7-8 breathing technique

        ### 📞 Professional Support
        - Consider therapy (CBT, DBT, or counseling)
        - Speak with your primary care physician
        - Explore support groups in your area
        - Consider mental health apps as supplementary tools

        Remember: These scores are a snapshot of how you're feeling recently. With proper support and self-care, symptoms can improve. You're taking a positive step by completing this assessment.
        """
        
        return recommendations
    
    def _initialize_embeddings(self):
        """Initialize OpenAI embeddings"""
        try:
            self.embeddings = OpenAIEmbeddings(
                api_key=self.openai_api_key,
                model="text-embedding-ada-002"
            )
            logger.info("OpenAI embeddings initialized")
        except Exception as e:
            logger.error(f"Failed to initialize embeddings: {e}")
            raise
    
    def _load_and_process_documents(self):
        """Load and process documents into vector store"""
        try:
            documents = []
            
            # Load documents from files
            for file_path in self.data_files:
                if os.path.exists(file_path):
                    loader = TextLoader(file_path, encoding='utf-8')
                    file_docs = loader.load()
                    
                    # Add metadata
                    for doc in file_docs:
                        doc.metadata['source'] = file_path
                    
                    documents.extend(file_docs)
                    logger.info(f"Loaded documents from {file_path}")
                else:
                    logger.warning(f"File not found: {file_path}")
            
            if not documents:
                raise FileNotFoundError("No documents found to load")
            
            # Split documents into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len,
                separators=["\n\n", "\n", ". ", " ", ""]
            )
            
            split_docs = text_splitter.split_documents(documents)
            logger.info(f"Split documents into {len(split_docs)} chunks")
            
            # Create vector store
            self.vectorstore = Chroma.from_documents(
                documents=split_docs,
                embedding=self.embeddings,
                persist_directory="./chroma_db"
            )
            
            logger.info("Vector store created successfully")
            
        except Exception as e:
            logger.error(f"Failed to load and process documents: {e}")
            raise
    
    def _setup_qa_chain(self):
        """Setup the QA chain with custom prompt"""
        try:
            # Custom prompt template for mental health support
            prompt_template = """
            You are CalmConnect, a compassionate AI assistant specializing in mental health support. 
            Use the following context to provide helpful, empathetic, and evidence-based responses.
            
            Context: {context}
            
            Human: {question}
            
            Guidelines for your response:
            1. Be empathetic and supportive
            2. Provide practical, actionable advice when appropriate
            3. Encourage professional help when necessary
            4. Use the context information to inform your response
            5. If you don't know something, say so honestly
            6. Always remind users that this is not a substitute for professional medical advice
            
            CalmConnect:"""
            
            PROMPT = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Create retrieval QA chain
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(
                    search_type="similarity",
                    search_kwargs={"k": 5}
                ),
                chain_type_kwargs={"prompt": PROMPT},
                return_source_documents=True
            )
            
            logger.info("QA chain setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup QA chain: {e}")
            raise
    
    def detect_pii(self, text: str) -> tuple[bool, List[str]]:
        """
        Detect PII in the input text
        
        Args:
            text (str): Input text to analyze
            
        Returns:
            tuple: (has_pii, list_of_detected_entities)
        """
        try:
            results: List[RecognizerResult] = self.pii_analyzer.analyze(
                text=text, 
                language='en'
            )
            
            detected_entities = []
            has_pii = False
            
            for result in results:
                if result.score > 0.5:  # Confidence threshold
                    has_pii = True
                    detected_entities.append(result.entity_type)
            
            return has_pii, detected_entities
            
        except Exception as e:
            logger.error(f"PII detection failed: {e}")
            return False, []
    
    def process_query(self, user_input: str, use_private_docs: bool = False) -> str:
        """
        Process user query with PII detection and QA
        
        Args:
            user_input (str): User's question or input
            use_private_docs (bool): Whether to search private documents
            
        Returns:
            str: Response from the system
        """
        try:
            # Check for PII
            has_pii, detected_entities = self.detect_pii(user_input)
            
            if has_pii:
                logger.warning(f"PII detected in input: {detected_entities}")
                return ("I notice your message may contain personal information. "
                       "For your privacy and security, I can't process messages with "
                       "personal details like names, addresses, or phone numbers. "
                       "Please rephrase your question without including personal information.")
            
            # Determine which QA chain to use
            if use_private_docs and self.private_qa_chain is not None:
                # Use private documents QA chain
                result = self.private_qa_chain.invoke({"query": user_input})
                
                # Extract the answer
                answer = result.get("result", "I'm sorry, I couldn't find relevant information in your medical documents.")
                
                # Add medical disclaimer for private documents
                disclaimer = ("\n\n🏥 *Medical Document Analysis: This analysis is based on your uploaded medical reports. "
                             "This information is for reference only and should not replace professional medical advice. "
                             "Please consult with your healthcare provider for medical decisions.*")
                
                return answer + disclaimer
            
            elif use_private_docs and self.private_qa_chain is None:
                return ("No private medical documents have been uploaded yet. Please upload your medical reports "
                       "in the sidebar to ask questions about them.")
            
            else:
                # Use general knowledge QA chain
                result = self.qa_chain.invoke({"query": user_input})
                
                # Extract the answer
                answer = result.get("result", "I'm sorry, I couldn't generate a response.")
                
                # Add general disclaimer
                disclaimer = ("\n\n💡 *Please remember: This information is for educational purposes "
                             "and is not a substitute for professional medical advice. If you're "
                             "experiencing a mental health crisis, please contact a healthcare "
                             "professional or crisis helpline immediately.*")
                
                return answer + disclaimer
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return ("I apologize, but I encountered an error while processing your question. "
                   "Please try again or rephrase your question.")
    
    def query_private_documents(self, user_input: str) -> str:
        """
        Query specifically from private documents
        
        Args:
            user_input (str): User's question
            
        Returns:
            str: Response based on private documents
        """
        return self.process_query(user_input, use_private_docs=True)
    
    def get_similar_documents(self, query: str, k: int = 3) -> List[Document]:
        """
        Get similar documents for a query
        
        Args:
            query (str): Search query
            k (int): Number of documents to return
            
        Returns:
            List[Document]: Similar documents
        """
        try:
            if self.vectorstore:
                return self.vectorstore.similarity_search(query, k=k)
            return []
        except Exception as e:
            logger.error(f"Document similarity search failed: {e}")
            return []
    
    def add_feedback(self, user_input: str, response: str, rating: int, feedback: str = ""):
        """
        Add user feedback (for future improvements)
        
        Args:
            user_input (str): Original user input
            response (str): System response
            rating (int): User rating (1-5)
            feedback (str): Additional feedback text
        """
        try:
            # Log feedback for analysis
            logger.info(f"Feedback received - Rating: {rating}, Input: {user_input[:50]}...")
            
            # In a production system, you would store this in a database
            # For now, we just log it
            
        except Exception as e:
            logger.error(f"Failed to process feedback: {e}")
    
    def get_health_check(self) -> dict:
        """
        Get system health status
        
        Returns:
            dict: Health check information
        """
        return {
            "status": "healthy",
            "vectorstore_initialized": self.vectorstore is not None,
            "private_vectorstore_initialized": self.private_vectorstore is not None,
            "llm_initialized": self.llm is not None,
            "embeddings_initialized": self.embeddings is not None,
            "private_documents_count": len(self.private_documents)
        }
    
    def _setup_private_vectorstore(self):
        """Setup separate vector store for private documents"""
        try:
            # Create a separate ChromaDB collection for private documents
            self.private_vectorstore = Chroma(
                collection_name="private_documents",
                embedding_function=self.embeddings,
                persist_directory="./chroma_db_private"
            )
            logger.info("Private vector store initialized")
        except Exception as e:
            logger.error(f"Failed to initialize private vector store: {e}")
    
    def _extract_text_from_file(self, file_content: bytes, file_type: str, filename: str) -> str:
        """Extract text from uploaded file based on file type"""
        try:
            if file_type == "application/pdf" or filename.endswith('.pdf'):
                # Extract text from PDF
                pdf_file = io.BytesIO(file_content)
                reader = PdfReader(pdf_file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
            
            elif file_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or filename.endswith('.docx'):
                # Extract text from DOCX
                docx_file = io.BytesIO(file_content)
                doc = DocxDocument(docx_file)
                text = ""
                for paragraph in doc.paragraphs:
                    text += paragraph.text + "\n"
                return text
            
            elif file_type == "text/plain" or filename.endswith('.txt'):
                # Extract text from TXT
                return file_content.decode('utf-8')
            
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            logger.error(f"Failed to extract text from {filename}: {e}")
            raise
    
    def add_private_document(self, filename: str, file_content: bytes, file_type: str):
        """Add a private document to the vector store"""
        try:
            # Extract text from the file
            text_content = self._extract_text_from_file(file_content, file_type, filename)
            
            # Check for PII and warn if found
            has_pii, pii_types = self.detect_pii(text_content)
            if has_pii:
                logger.warning(f"PII detected in {filename}: {pii_types}")
            
            # Split the document into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len
            )
            chunks = text_splitter.split_text(text_content)
            
            # Create Document objects with metadata
            documents = []
            for i, chunk in enumerate(chunks):
                doc = Document(
                    page_content=chunk,
                    metadata={
                        "source": filename,
                        "chunk_id": i,
                        "file_type": file_type,
                        "has_pii": has_pii
                    }
                )
                documents.append(doc)
            
            # Add to private vector store
            if self.private_vectorstore is None:
                self._setup_private_vectorstore()
            
            self.private_vectorstore.add_documents(documents)
            
            # Store document info
            self.private_documents[filename] = {
                "chunks": len(chunks),
                "has_pii": has_pii,
                "pii_types": pii_types,
                "file_type": file_type
            }
            
            # Setup private QA chain if not exists
            if self.private_qa_chain is None:
                self._setup_private_qa_chain()
            
            logger.info(f"Successfully added private document: {filename} ({len(chunks)} chunks)")
            
        except Exception as e:
            logger.error(f"Failed to add private document {filename}: {e}")
            raise
    
    def _setup_private_qa_chain(self):
        """Setup QA chain for private documents"""
        try:
            if self.private_vectorstore is None:
                return
                
            # Create a custom prompt for private medical documents
            private_prompt_template = """
            You are a helpful medical assistant analyzing private medical documents. 
            Use the following pieces of context from the user's medical reports to answer their question.
            
            IMPORTANT GUIDELINES:
            - Only use information from the provided medical documents
            - Be accurate and precise with medical information
            - If you cannot find relevant information in the documents, say so clearly
            - Suggest consulting with healthcare professionals for medical advice
            - Maintain patient confidentiality and privacy
            
            Context from medical documents:
            {context}
            
            Question: {question}
            
            Answer based on the medical documents:
            """
            
            private_prompt = PromptTemplate(
                template=private_prompt_template,
                input_variables=["context", "question"]
            )
            
            # Create the QA chain for private documents
            self.private_qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.private_vectorstore.as_retriever(search_kwargs={"k": 3}),
                chain_type_kwargs={"prompt": private_prompt},
                return_source_documents=True
            )
            
            logger.info("Private QA chain setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup private QA chain: {e}")
    
    def remove_private_document(self, filename: str):
        """Remove a private document from the vector store"""
        try:
            if filename in self.private_documents:
                # Note: ChromaDB doesn't have a direct way to delete by metadata
                # In a production system, you'd need to implement proper document deletion
                # For now, we just remove from our tracking
                del self.private_documents[filename]
                logger.info(f"Removed private document: {filename}")
            else:
                logger.warning(f"Document not found: {filename}")
                
        except Exception as e:
            logger.error(f"Failed to remove private document {filename}: {e}")
            raise