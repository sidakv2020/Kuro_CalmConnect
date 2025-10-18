import streamlit as st
import os
from dotenv import load_dotenv
from backend import CalmConnectBackend
import time

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="CalmConnect - Mental Health Support",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #4A90E2;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 3rem;
    }
    .sidebar-content {
        background-color: #f5f5f5;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .stChatMessage {
        margin-bottom: 1rem;
    }
    .chat-container {
        max-height: 600px;
        overflow-y: auto;
        padding: 1rem;
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        background-color: #fafafa;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'backend' not in st.session_state:
        st.session_state.backend = None
    if 'api_key_valid' not in st.session_state:
        st.session_state.api_key_valid = False
    if 'uploaded_files' not in st.session_state:
        st.session_state.uploaded_files = []
    if 'private_docs_loaded' not in st.session_state:
        st.session_state.private_docs_loaded = False
    if 'query_mode' not in st.session_state:
        st.session_state.query_mode = "General Knowledge"
    if 'show_assessment' not in st.session_state:
        st.session_state.show_assessment = False
    if 'assessment_responses' not in st.session_state:
        st.session_state.assessment_responses = {}
    if 'assessment_completed' not in st.session_state:
        st.session_state.assessment_completed = False
    if 'assessment_history' not in st.session_state:
        st.session_state.assessment_history = []

def validate_api_key(api_key):
    """Validate OpenAI API key format"""
    return api_key and api_key.startswith('sk-') and len(api_key) > 20

def show_mental_health_assessment():
    """Display the mental health assessment questionnaire"""
    st.markdown("## 🧠 Mental Health Assessment")
    st.markdown("*This assessment combines elements from PHQ-9 (depression) and GAD-7 (anxiety) screening tools.*")
    st.markdown("**Please answer honestly based on how you've been feeling over the past 2 weeks.**")
    
    # Assessment questions (PHQ-9 + GAD-7 style)
    questions = [
        {
            "id": "interest",
            "text": "Little interest or pleasure in doing things",
            "category": "depression"
        },
        {
            "id": "depressed",
            "text": "Feeling down, depressed, or hopeless",
            "category": "depression"
        },
        {
            "id": "sleep",
            "text": "Trouble falling or staying asleep, or sleeping too much",
            "category": "depression"
        },
        {
            "id": "energy",
            "text": "Feeling tired or having little energy",
            "category": "depression"
        },
        {
            "id": "appetite",
            "text": "Poor appetite or overeating",
            "category": "depression"
        },
        {
            "id": "self_worth",
            "text": "Feeling bad about yourself or that you are a failure",
            "category": "depression"
        },
        {
            "id": "concentration",
            "text": "Trouble concentrating on things, such as reading or watching TV",
            "category": "depression"
        },
        {
            "id": "psychomotor",
            "text": "Moving or speaking slowly, or being fidgety/restless",
            "category": "depression"
        },
        {
            "id": "self_harm",
            "text": "Thoughts that you would be better off dead or hurting yourself",
            "category": "depression"
        },
        {
            "id": "nervous",
            "text": "Feeling nervous, anxious, or on edge",
            "category": "anxiety"
        },
        {
            "id": "worry_control",
            "text": "Not being able to stop or control worrying",
            "category": "anxiety"
        },
        {
            "id": "worry_much",
            "text": "Worrying too much about different things",
            "category": "anxiety"
        },
        {
            "id": "trouble_relaxing",
            "text": "Trouble relaxing",
            "category": "anxiety"
        },
        {
            "id": "restless",
            "text": "Being so restless that it's hard to sit still",
            "category": "anxiety"
        },
        {
            "id": "irritable",
            "text": "Becoming easily annoyed or irritable",
            "category": "anxiety"
        },
        {
            "id": "afraid",
            "text": "Feeling afraid as if something awful might happen",
            "category": "anxiety"
        }
    ]
    
    # Response options
    options = [
        "Not at all (0)",
        "Several days (1)", 
        "More than half the days (2)",
        "Nearly every day (3)"
    ]
    
    # Display questions
    with st.form("mental_health_assessment"):
        st.markdown("### Depression Screening (PHQ-9)")
        depression_responses = {}
        for q in questions:
            if q["category"] == "depression":
                response = st.radio(
                    f"**{q['text']}**",
                    options,
                    key=f"q_{q['id']}",
                    horizontal=True
                )
                depression_responses[q['id']] = int(response.split('(')[1].split(')')[0])
        
        st.markdown("### Anxiety Screening (GAD-7)")
        anxiety_responses = {}
        for q in questions:
            if q["category"] == "anxiety":
                response = st.radio(
                    f"**{q['text']}**",
                    options,
                    key=f"q_{q['id']}",
                    horizontal=True
                )
                anxiety_responses[q['id']] = int(response.split('(')[1].split(')')[0])
        
        # Submit button
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            submitted = st.form_submit_button("📊 Get My Assessment Results", use_container_width=True, type="primary")
        
        if submitted:
            # Store responses
            st.session_state.assessment_responses = {
                "depression": depression_responses,
                "anxiety": anxiety_responses
            }
            
            # Add to assessment history
            from datetime import datetime
            assessment_record = {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "depression_score": sum(depression_responses.values()),
                "anxiety_score": sum(anxiety_responses.values()),
                "responses": {
                    "depression": depression_responses,
                    "anxiety": anxiety_responses
                }
            }
            st.session_state.assessment_history.append(assessment_record)
            
            st.session_state.show_assessment = False
            st.session_state.assessment_completed = True
            st.rerun()
    
    # Back button
    if st.button("← Back to Chat", key="back_to_chat"):
        st.session_state.show_assessment = False
        st.rerun()


def show_assessment_results():
    """Display assessment results with AI-powered analysis"""
    st.markdown("## 📊 Your Mental Health Assessment Results")
    
    if not st.session_state.assessment_responses:
        st.error("No assessment data found. Please take the assessment first.")
        return
    
    # Calculate scores
    depression_score = sum(st.session_state.assessment_responses["depression"].values())
    anxiety_score = sum(st.session_state.assessment_responses["anxiety"].values())
    
    # Display scores
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 😔 Depression Score (PHQ-9)")
        st.metric("Score", f"{depression_score}/27")
        
        if depression_score <= 4:
            st.success("**Minimal Depression** - Your responses suggest minimal depressive symptoms.")
            depression_level = "minimal"
        elif depression_score <= 9:
            st.info("**Mild Depression** - Your responses suggest mild depressive symptoms.")
            depression_level = "mild"
        elif depression_score <= 14:
            st.warning("**Moderate Depression** - Your responses suggest moderate depressive symptoms.")
            depression_level = "moderate"
        elif depression_score <= 19:
            st.error("**Moderately Severe Depression** - Your responses suggest moderately severe depressive symptoms.")
            depression_level = "moderately_severe"
        else:
            st.error("**Severe Depression** - Your responses suggest severe depressive symptoms.")
            depression_level = "severe"
    
    with col2:
        st.markdown("### 😰 Anxiety Score (GAD-7)")
        st.metric("Score", f"{anxiety_score}/21")
        
        if anxiety_score <= 4:
            st.success("**Minimal Anxiety** - Your responses suggest minimal anxiety symptoms.")
            anxiety_level = "minimal"
        elif anxiety_score <= 9:
            st.info("**Mild Anxiety** - Your responses suggest mild anxiety symptoms.")
            anxiety_level = "mild"
        elif anxiety_score <= 14:
            st.warning("**Moderate Anxiety** - Your responses suggest moderate anxiety symptoms.")
            anxiety_level = "moderate"
        else:
            st.error("**Severe Anxiety** - Your responses suggest severe anxiety symptoms.")
            anxiety_level = "severe"
    
    st.markdown("---")
    
    # AI-powered personalized recommendations
    st.markdown("### 🤖 AI-Powered Personalized Recommendations")
    
    with st.spinner("Generating personalized recommendations based on your assessment..."):
        try:
            # Get AI recommendations
            backend = st.session_state.backend
            recommendations = backend.generate_assessment_recommendations(
                depression_score, anxiety_score, depression_level, anxiety_level
            )
            
            st.markdown(recommendations)
            
        except Exception as e:
            st.error(f"Error generating recommendations: {str(e)}")
            st.markdown("**General Recommendations:**")
            st.markdown("- Consider speaking with a mental health professional")
            st.markdown("- Practice self-care activities like exercise, meditation, or hobbies")
            st.markdown("- Maintain social connections with friends and family")
            st.markdown("- Ensure adequate sleep and nutrition")
    
    # Important disclaimer
    st.markdown("---")
    st.warning("""
    **⚠️ Important Disclaimer:**
    - This assessment is for informational purposes only and is not a substitute for professional medical advice
    - If you're experiencing thoughts of self-harm, please contact a crisis helpline immediately
    - Consider consulting with a healthcare professional for proper diagnosis and treatment
    - Crisis Hotline: 988 (Suicide & Crisis Lifeline)
    """)


def main():
    initialize_session_state()
    
    # Header
    st.markdown('<h1 class="main-header">🧠 CalmConnect</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Your AI-powered mental health support companion</p>', unsafe_allow_html=True)
    
    # Try to get API key from environment first
    api_key = os.getenv('API_KEY') or os.getenv('OPENAI_API_KEY')
    
    # Sidebar for configuration
    with st.sidebar:
        st.markdown("### 🔧 Configuration")
        
        # Show API key status
        if api_key and validate_api_key(api_key):
            st.success("✅ API key loaded from environment")
            st.session_state.api_key_valid = True
            
            # Initialize backend if not already done
            if st.session_state.backend is None:
                try:
                    with st.spinner("Initializing CalmConnect backend..."):
                        st.session_state.backend = CalmConnectBackend(api_key)
                    st.success("Backend initialized successfully!")
                except Exception as e:
                    st.error(f"Failed to initialize backend: {str(e)}")
                    st.session_state.api_key_valid = False
        else:
            # Fallback to manual input if no valid key in environment
            st.warning("⚠️ No API key found in environment")
            api_key_input = st.text_input(
                "OpenAI API Key",
                type="password",
                help="Enter your OpenAI API key to enable AI responses",
                placeholder="sk-..."
            )
            
            if api_key_input:
                if validate_api_key(api_key_input):
                    st.success("✅ Valid API key format")
                    st.session_state.api_key_valid = True
                    api_key = api_key_input
                    
                    # Initialize backend if not already done
                    if st.session_state.backend is None:
                        try:
                            with st.spinner("Initializing CalmConnect backend..."):
                                st.session_state.backend = CalmConnectBackend(api_key)
                            st.success("Backend initialized successfully!")
                        except Exception as e:
                            st.error(f"Failed to initialize backend: {str(e)}")
                            st.session_state.api_key_valid = False
                else:
                    st.error("❌ Invalid API key format")
                    st.session_state.api_key_valid = False
        
        st.markdown("---")
        
        # Information section
        st.markdown("### ℹ️ About CalmConnect")
        st.markdown("""
        <div class="sidebar-content">
        CalmConnect is an AI-powered mental health support system that:
        
        • 🔍 Searches through mental health resources
        • 🛡️ Protects your privacy with PII detection
        • 💬 Provides supportive responses
        • 📚 Uses evidence-based information
        </div>
        """, unsafe_allow_html=True)
        
        # Clear chat button
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
        
        st.markdown("---")
        
        # Document Upload Section
        st.markdown("### 📄 Upload Medical Reports")
        st.markdown("""
        <div class="sidebar-content">
        Upload your private medical reports to get personalized insights and answers.
        </div>
        """, unsafe_allow_html=True)
        
        uploaded_files = st.file_uploader(
            "Choose files",
            type=['pdf', 'txt', 'docx'],
            accept_multiple_files=True,
            help="Upload PDF, TXT, or DOCX files containing your medical reports"
        )
        
        if uploaded_files:
            # Process new uploads
            new_files = []
            for uploaded_file in uploaded_files:
                if uploaded_file.name not in [f['name'] for f in st.session_state.uploaded_files]:
                    new_files.append({
                        'name': uploaded_file.name,
                        'content': uploaded_file.read(),
                        'type': uploaded_file.type
                    })
            
            if new_files:
                st.session_state.uploaded_files.extend(new_files)
                
                # Process documents if backend is available
                if st.session_state.backend and st.session_state.api_key_valid:
                    with st.spinner("Processing uploaded documents..."):
                        try:
                            for file_info in new_files:
                                st.session_state.backend.add_private_document(
                                    filename=file_info['name'], 
                                    file_content=file_info['content'], 
                                    file_type=file_info['type']
                                )
                            st.session_state.private_docs_loaded = True
                            st.success(f"✅ Processed {len(new_files)} new document(s)")
                        except Exception as e:
                            st.error(f"Error processing documents: {str(e)}")
        
        # Show uploaded files
        if st.session_state.uploaded_files:
            st.markdown("**📋 Uploaded Files:**")
            for i, file_info in enumerate(st.session_state.uploaded_files):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.text(f"📄 {file_info['name']}")
                with col2:
                    if st.button("🗑️", key=f"delete_{i}", help="Delete file"):
                        # Remove from session state
                        removed_file = st.session_state.uploaded_files.pop(i)
                        # Remove from backend if available
                        if st.session_state.backend:
                            try:
                                st.session_state.backend.remove_private_document(removed_file['name'])
                                st.success(f"Removed {removed_file['name']}")
                            except Exception as e:
                                st.error(f"Error removing document: {str(e)}")
                        st.rerun()
        
        # Document query mode selector
        if st.session_state.private_docs_loaded:
            st.markdown("### 🔍 Query Mode")
            query_mode = st.radio(
                "Choose what to search:",
                ["General Knowledge", "My Medical Documents", "Both"],
                help="Select whether to search general knowledge, your private documents, or both"
            )
            st.session_state.query_mode = query_mode
        
        st.markdown("---")
        
        # Sample questions
        st.markdown("### 💡 Sample Questions")
        sample_questions = [
            "What should I do if I feel anxious?",
            "How can I manage stress?",
            "What are signs of depression?",
            "How can I improve my mental well-being?"
        ]
        
        # Add private document questions if available
        if st.session_state.private_docs_loaded:
            sample_questions.extend([
                "What does my medical report say about my condition?",
                "Summarize my recent test results",
                "What recommendations are in my medical documents?"
            ])
        
        for question in sample_questions:
            if st.button(f"💭 {question}", key=f"sample_{question}", use_container_width=True):
                if st.session_state.api_key_valid:
                    st.session_state.messages.append({"role": "user", "content": question})
                    st.rerun()
    
    # Main chat interface
    if not st.session_state.api_key_valid:
        st.warning("⚠️ Please enter a valid OpenAI API key in the sidebar to start using CalmConnect.")
        st.info("🔑 You can get your API key from: https://platform.openai.com/account/api-keys")
        return

    # Mental Health Assessment Button
    st.markdown("### 🧠 Mental Health Assessment")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("📊 Take Mental Health Assessment", 
                    key="assessment_button", 
                    use_container_width=True,
                    type="primary"):
            st.session_state.show_assessment = True
            st.session_state.assessment_responses = {}
            st.session_state.assessment_completed = False
            st.rerun()
    
    st.markdown("---")
    
    # Show assessment if requested
    if st.session_state.show_assessment and not st.session_state.assessment_completed:
        show_mental_health_assessment()
        return
    
    # Show assessment results if completed
    if st.session_state.assessment_completed:
        show_assessment_results()
        
        # Assessment history and progress tracking
        if len(st.session_state.assessment_history) > 1:
            st.markdown("---")
            st.markdown("### 📈 Assessment Progress")
            
            # Show progress chart
            import pandas as pd
            import matplotlib.pyplot as plt
            
            # Create dataframe from history
            history_data = []
            for record in st.session_state.assessment_history:
                history_data.append({
                    "Date": record["date"],
                    "Depression Score": record["depression_score"],
                    "Anxiety Score": record["anxiety_score"]
                })
            
            df = pd.DataFrame(history_data)
            df["Date"] = pd.to_datetime(df["Date"])
            
            # Display progress chart
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Depression Scores Over Time")
                st.line_chart(df.set_index("Date")["Depression Score"])
            
            with col2:
                st.markdown("#### Anxiety Scores Over Time")
                st.line_chart(df.set_index("Date")["Anxiety Score"])
            
            # Show assessment history table
            with st.expander("📊 View Assessment History"):
                for i, record in enumerate(reversed(st.session_state.assessment_history)):
                    st.markdown(f"**Assessment #{len(st.session_state.assessment_history) - i}** - {record['date']}")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Depression", f"{record['depression_score']}/27")
                    with col2:
                        st.metric("Anxiety", f"{record['anxiety_score']}/21")
                    st.markdown("---")
        
        if st.button("🔄 Take New Assessment", key="new_assessment"):
            st.session_state.show_assessment = True
            st.session_state.assessment_responses = {}
            st.session_state.assessment_completed = False
            st.rerun()
        st.markdown("---")

    # Chat container with better styling
    st.markdown("### 💬 Chat with CalmConnect")
    
    # Create a container for chat messages
    chat_container = st.container()
    
    with chat_container:
        # Display chat messages using Streamlit's native chat message component
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Ask me anything about mental health..."):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate and display assistant response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    # Determine query mode
                    query_mode = st.session_state.get("query_mode", "General Knowledge")
                    
                    if query_mode == "My Medical Documents":
                        # Query only private documents
                        response = st.session_state.backend.query_private_documents(prompt)
                    elif query_mode == "Both":
                        # Try private documents first, then general if no good answer
                        if st.session_state.private_docs_loaded:
                            private_response = st.session_state.backend.query_private_documents(prompt)
                            # If private response is meaningful, use it; otherwise use general
                            if "couldn't find relevant information" not in private_response.lower():
                                response = private_response
                            else:
                                general_response = st.session_state.backend.process_query(prompt, use_private_docs=False)
                                response = f"**From your medical documents:** {private_response}\n\n**General information:** {general_response}"
                        else:
                            response = st.session_state.backend.process_query(prompt, use_private_docs=False)
                    else:
                        # General knowledge only
                        response = st.session_state.backend.process_query(prompt, use_private_docs=False)
                    
                    st.markdown(response)
                    
                    # Add assistant response to chat history
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    
                except Exception as e:
                    error_message = f"I apologize, but I encountered an error: {str(e)}"
                    st.error(error_message)
                    st.session_state.messages.append({"role": "assistant", "content": error_message})
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; font-size: 0.9rem;">
        💙 CalmConnect - Supporting your mental health journey with AI<br>
        <em>Remember: This is not a substitute for professional medical advice.</em>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()