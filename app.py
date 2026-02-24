import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
import os
import PyPDF2
import io

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

st.set_page_config(page_title="PDF Chatbot", page_icon="📄", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
    
    * { font-family: 'Inter', sans-serif; }
    
    .main { background-color: #0f0f0f; }
    
    .stApp { background-color: #0f0f0f; }
    
    .hero {
        text-align: center;
        padding: 60px 0 40px 0;
    }
    
    .hero h1 {
        font-size: 48px;
        font-weight: 600;
        color: #ffffff;
        margin-bottom: 12px;
        letter-spacing: -1px;
    }
    
    .hero p {
        font-size: 18px;
        color: #888888;
        font-weight: 300;
    }
    
    .upload-box {
        background: #1a1a1a;
        border: 1px solid #2a2a2a;
        border-radius: 16px;
        padding: 30px;
        margin-bottom: 20px;
    }
    
    .chat-box {
        background: #1a1a1a;
        border: 1px solid #2a2a2a;
        border-radius: 16px;
        padding: 30px;
        min-height: 500px;
    }
    
    .user-message {
        background: #2a2a2a;
        border-radius: 12px;
        padding: 14px 18px;
        margin: 10px 0;
        color: #ffffff;
        font-size: 15px;
        text-align: right;
    }
    
    .ai-message {
        background: #1e3a2f;
        border: 1px solid #2a5a3f;
        border-radius: 12px;
        padding: 14px 18px;
        margin: 10px 0;
        color: #e0e0e0;
        font-size: 15px;
    }
    
    .section-label {
        font-size: 12px;
        font-weight: 500;
        color: #555555;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 12px;
    }
    
    .success-pill {
        background: #1e3a2f;
        border: 1px solid #2a5a3f;
        color: #4ade80;
        padding: 8px 16px;
        border-radius: 20px;
        font-size: 13px;
        display: inline-block;
        margin-bottom: 16px;
    }
    
    div[data-testid="stFileUploader"] {
        background: #222222;
        border: 1px dashed #333333;
        border-radius: 12px;
        padding: 10px;
    }
    
    div[data-testid="stTextInput"] input {
        background: #222222 !important;
        border: 1px solid #333333 !important;
        border-radius: 10px !important;
        color: #ffffff !important;
        padding: 14px !important;
        font-size: 15px !important;
    }
    
    div[data-testid="stButton"] button {
        background: #ffffff !important;
        color: #000000 !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 500 !important;
        font-size: 15px !important;
        padding: 12px !important;
        width: 100% !important;
    }
    
    div[data-testid="stButton"] button:hover {
        background: #e0e0e0 !important;
    }
    
    .empty-state {
        text-align: center;
        padding: 80px 20px;
        color: #444444;
    }
    
    .empty-state h3 {
        font-size: 20px;
        color: #555555;
        font-weight: 400;
        margin-bottom: 8px;
    }
    
    .empty-state p {
        font-size: 14px;
        color: #444444;
    }
    
    hr { border-color: #2a2a2a !important; }
    
    .stExpander {
        background: #222222 !important;
        border: 1px solid #2a2a2a !important;
        border-radius: 10px !important;
    }
</style>
""", unsafe_allow_html=True)


def extract_text_from_pdf(uploaded_file):
    reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text.strip()

def split_text(text, chunk_size=2000):
    words = text.split()
    chunks = []
    current_chunk = []
    current_size = 0
    for word in words:
        current_chunk.append(word)
        current_size += len(word)
        if current_size >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_size = 0
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks

def find_relevant_chunks(question, chunks, max_chunks=3):
    question_words = set(question.lower().split())
    scored_chunks = []
    for chunk in chunks:
        chunk_words = set(chunk.lower().split())
        score = len(question_words.intersection(chunk_words))
        scored_chunks.append((score, chunk))
    scored_chunks.sort(reverse=True)
    return [chunk for score, chunk in scored_chunks[:max_chunks]]

def chat_with_pdf(question, chunks, chat_history):
    relevant_chunks = find_relevant_chunks(question, chunks)
    context = "\n\n".join(relevant_chunks)
    messages = [
        {
            "role": "system",
            "content": f"""You are a helpful assistant that answers questions based on the provided PDF document.
Use the following context from the PDF to answer the user's question.
If the answer is not in the context, say so honestly.

CONTEXT FROM PDF:
{context}"""
        }
    ]
    for msg in chat_history:
        messages.append(msg)
    messages.append({"role": "user", "content": question})
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        max_tokens=1000
    )
    return response.choices[0].message.content


# Hero Section
st.markdown("""
<div class="hero">
    <h1>📄 PDF Chatbot</h1>
    <p>Upload any PDF and have a conversation with it using AI</p>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

col1, col2 = st.columns([1, 1.6], gap="large")

with col1:
    st.markdown('<div class="upload-box">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Your Document</div>', unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader("", type=["pdf"], label_visibility="collapsed")
    
    if uploaded_file:
        if "pdf_chunks" not in st.session_state or st.session_state.get("last_pdf") != uploaded_file.name:
            with st.spinner("Reading PDF..."):
                uploaded_file.seek(0)
                text = extract_text_from_pdf(uploaded_file)
                st.session_state.pdf_chunks = split_text(text)
                st.session_state.last_pdf = uploaded_file.name
                st.session_state.pdf_chat_history = []
                st.session_state.pdf_text = text

        st.markdown(f'<div class="success-pill">✓ {uploaded_file.name}</div>', unsafe_allow_html=True)
        st.markdown(f'<p style="color:#555;font-size:13px;">{len(st.session_state.pdf_chunks)} sections indexed</p>', unsafe_allow_html=True)

        with st.expander("Preview extracted text"):
            st.markdown(f'<p style="color:#888;font-size:13px;">{st.session_state.pdf_text[:800]}...</p>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="chat-box">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Conversation</div>', unsafe_allow_html=True)

    if "pdf_chunks" in st.session_state:
        if "pdf_chat_history" not in st.session_state:
            st.session_state.pdf_chat_history = []

        if not st.session_state.pdf_chat_history:
            st.markdown("""
            <div class="empty-state">
                <h3>Ready to answer your questions</h3>
                <p>Ask anything about your document below</p>
            </div>
            """, unsafe_allow_html=True)

        for message in st.session_state.pdf_chat_history:
            if message["role"] == "user":
                st.markdown(f'<div class="user-message">👤 {message["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="ai-message">🤖 {message["content"]}</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        question = st.text_input("", placeholder="Ask a question about your PDF...", key="pdf_question", label_visibility="collapsed")

        col_send, col_clear = st.columns([3, 1])
        with col_send:
            if st.button("Send →", type="primary", use_container_width=True):
                if question:
                    with st.spinner(""):
                        answer = chat_with_pdf(question, st.session_state.pdf_chunks, st.session_state.pdf_chat_history)
                        st.session_state.pdf_chat_history.append({"role": "user", "content": question})
                        st.session_state.pdf_chat_history.append({"role": "assistant", "content": answer})
                        st.rerun()
        with col_clear:
            if st.button("Clear", use_container_width=True):
                st.session_state.pdf_chat_history = []
                st.rerun()

    else:
        st.markdown("""
        <div class="empty-state">
            <h3>No document uploaded</h3>
            <p>Upload a PDF on the left to get started</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)