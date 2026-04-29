import streamlit as st
import os
from dotenv import load_dotenv
from llama_index.core import VectorStoreIndex
from llama_index.readers.file import PDFReader

# ========== ENVIRONMENT SETUP ==========
# Load API keys from .env file and set OpenAI API key for LLM
load_dotenv()
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")

# ========== PAGE CONFIGURATION ==========
# Configure Streamlit page settings (title, icon, layout)
st.set_page_config(
    page_title="Doccro AI",
    page_icon="🔥",
    layout="wide"
)

# Custom CSS for modern chat UI
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

.main { background-color: #0e1117; }
h1 { text-align: center; color: white; }

/* Hide default Streamlit chat avatars and containers */
.stChatMessage { background: transparent !important; border: none !important; padding: 0 !important; }
.stChatMessage [data-testid="chatAvatarIcon-user"],
.stChatMessage [data-testid="chatAvatarIcon-assistant"],
.stChatMessage .stMarkdown { display: none !important; }

/* Chat bubble base */
.chat-bubble {
    font-family: 'Inter', sans-serif;
    font-size: 0.95rem;
    line-height: 1.6;
    padding: 12px 18px;
    border-radius: 18px;
    max-width: 75%;
    min-width: 80px;
    width: fit-content;
    margin: 6px 0;
    word-wrap: break-word;
    animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}

/* User bubble — right aligned, teal accent */
.user-row {
    display: flex;
    justify-content: flex-end;
    padding: 2px 10px;
}
.user-row > div {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
}
.user-bubble {
    background: linear-gradient(135deg, #00897b, #00acc1);
    color: #fff;
    border-radius: 18px 18px 4px 18px;
}

/* AI bubble — left aligned, dark surface */
.ai-row {
    display: flex;
    justify-content: flex-start;
    padding: 2px 10px;
}
.ai-row > div {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
}
.ai-bubble {
    background: #1e1e2e;
    color: #e0e0e0;
    border: 1px solid #2a2a3d;
    border-radius: 18px 18px 18px 4px;
}

/* Sender label */
.sender-label {
    font-family: 'Inter', sans-serif;
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 2px;
    padding: 0 14px;
}
.user-row .sender-label { color: #80cbc4; text-align: right; }
.ai-row .sender-label { color: #7c7c9a; text-align: left; }
</style>
""", unsafe_allow_html=True)


# ========== HELPER FUNCTION ==========
def render_bubble(role, content):
    """Render a single chat bubble as custom HTML to display user and AI messages."""
    if role == "user":
        label, row_cls, bubble_cls = "You", "user-row", "user-bubble"
    else:
        label, row_cls, bubble_cls = "Doccro AI", "ai-row", "ai-bubble"

    safe = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    st.markdown(
        f'<div class="{row_cls}">'
        f'  <div><div class="sender-label">{label}</div>'
        f'  <div class="chat-bubble {bubble_cls}">{safe}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ========== PAGE HEADER ==========
# Display app title and description
st.title("Doccro AI")
st.caption("Upload any PDF and chat with your documents")

# ========== SESSION STATE INITIALIZATION ==========
# Initialize session variables to persist data across page reruns
if "messages" not in st.session_state:
    st.session_state.messages = []  # Store chat history
if "query_engine" not in st.session_state:
    st.session_state.query_engine = None  # Vector search engine for PDF
if "document_uploaded" not in st.session_state:
    st.session_state.document_uploaded = False  # Track if document is loaded
if "uploaded_file_name" not in st.session_state:
    st.session_state.uploaded_file_name = None  # Track current document name

# ========== SIDEBAR - FILE UPLOAD & CONTROLS ==========
with st.sidebar:
    st.header("Upload Document")
    uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

    # Process uploaded PDF: extract text and create searchable index
    if uploaded_file and uploaded_file.name != st.session_state.uploaded_file_name:
        # Save uploaded file locally
        with open(uploaded_file.name, "wb") as f:
            f.write(uploaded_file.getbuffer())

        # Extract text from PDF
        with st.spinner("Reading PDF..."):
            reader = PDFReader()
            documents = reader.load_data(file=uploaded_file.name)

        # Create vector index for semantic search using embeddings
        with st.spinner("Creating AI index..."):
            index = VectorStoreIndex.from_documents(documents)
            st.session_state.query_engine = index.as_query_engine()

        # Update session state to reflect successful upload
        st.session_state.document_uploaded = True
        st.session_state.uploaded_file_name = uploaded_file.name
        st.success("Document Ready!")

    # Button to clear chat history and reset to initial state
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.session_state.query_engine = None
        st.session_state.document_uploaded = False
        st.session_state.uploaded_file_name = None
        st.rerun()

# Show Chat History
for msg in st.session_state.messages:
    render_bubble(msg["role"], msg["content"])

# Chat Input and AI responses
if st.session_state.document_uploaded:
    # Only show chat input if document is uploaded
    user_prompt = st.chat_input("Ask something about your document...")

    if user_prompt:
        # Display user message and add to history
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        render_bubble("user", user_prompt)

        # Query the AI for an answer based on the document
        with st.spinner("Thinking..."):
            response = st.session_state.query_engine.query(user_prompt)
            answer = response.response

        # Display AI response and add to history
        render_bubble("assistant", answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})
else:
    # Prompt user to upload document if none is loaded
    st.info("Upload a PDF from the sidebar to begin.")