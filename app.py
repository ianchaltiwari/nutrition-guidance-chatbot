
import streamlit as st
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
import sqlite3

# Page Configuration
st.set_page_config(
    page_title="Nutrition Guidance Chatbot",
    page_icon="🥗",
    layout="centered"
)

# SQLite Database Setup
DB_PATH = "chat_history.db"


def initialize_database():
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(chat_history)")
    columns = [column[1] for column in cursor.fetchall()]

    if "source" not in columns:
        cursor.execute(
            "ALTER TABLE chat_history ADD COLUMN source TEXT"
        )

    connection.commit()
    connection.close()



# Save Chat History
def save_chat(question, answer, source):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO chat_history (question, answer, source)
            VALUES (?, ?, ?)
            """,
            (question, answer, source)
        )


# Load Chat History
def load_chat_history():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        chats = connection.execute(
            "SELECT * FROM chat_history ORDER BY id ASC"
        ).fetchall()

    return chats


initialize_database()

# Load API Key
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API key not found. Please check your .env file.")
    st.stop()

# Initialize Gemini
client = genai.Client(api_key=api_key)

# Main Interface
st.title("🥗 Nutrition Guidance Chatbot")

st.caption(
    "Your AI-powered assistant for general nutrition information."
)

st.divider()


# Load Nutrition Knowledge Base
DATA_FOLDER = Path("data")
chunks = []
metadatas = []

chunk_size = 500
overlap = 50

if not DATA_FOLDER.exists():
    st.error("Data folder not found.")
    st.stop()

for file_path in DATA_FOLDER.glob("*.txt"):
    text_content = file_path.read_text(encoding="utf-8")

    start = 0

    while start < len(text_content):
        end = start + chunk_size
        chunk = text_content[start:end]

        if chunk.strip():
            chunks.append(chunk)

            metadatas.append({
                "source": file_path.name
            })

        start += chunk_size - overlap

if not chunks:
    st.warning("No nutrition information found in the data folder.")
    st.stop()


# Convert Text into Embeddings
from langchain_huggingface import HuggingFaceEmbeddings
@st.cache_resource
def load_embedding_model():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

embedding_model = load_embedding_model()




# Store Chunks in ChromaDB
from langchain_chroma import Chroma
import hashlib


def load_vector_store():

    store = Chroma(
        collection_name="nutrition_knowledge",
        embedding_function=embedding_model,
        persist_directory="./chroma_db"
    )

    # Group chunks according to source files
    file_chunks = {}

    for chunk, metadata in zip(chunks, metadatas):
        source = metadata["source"]

        if source not in file_chunks:
            file_chunks[source] = []

        file_chunks[source].append(chunk)

        # Check existing documents
    existing_data = store.get(include=["metadatas"])

    existing_sources = set(
        metadata.get("source")
        for metadata in existing_data["metadatas"]
        if metadata and metadata.get("source")
    )

    # Remove documents whose source files were deleted
    deleted_sources = existing_sources - set(file_chunks.keys())

    for source in deleted_sources:
        store.delete(
            where={"source": source}
        )
    # Add new or updated files
    for source, source_chunks in file_chunks.items():

        file_hash = hashlib.md5(
            "".join(source_chunks).encode("utf-8")
        ).hexdigest()

        existing_hash = None

        if source in existing_sources:
            source_records = store.get(
                where={"source": source},
                include=["metadatas"]
            )

            if source_records["metadatas"]:
                existing_hash = source_records["metadatas"][0].get("file_hash")

        if existing_hash != file_hash:

            if source in existing_sources:
                store.delete(where={"source": source})

            store.add_texts(
                texts=source_chunks,
                metadatas=[
                    {
                        "source": source,
                        "file_hash": file_hash
                    }
                    for _ in source_chunks
                ]
            )

    return store


vector_store = load_vector_store()



# Ask a Nutrition Question
st.subheader("Ask a Nutrition Question")

if "latest_answer" not in st.session_state:
    st.session_state.latest_answer = None

if "latest_sources" not in st.session_state:
    st.session_state.latest_sources = []
user_question = st.text_input(
    "Enter your question",
    placeholder="Example: What are the functions of proteins?"
)

if st.button("Get Answer", use_container_width=True):

    if user_question.strip():

        results = vector_store.similarity_search(
            user_question,
            k=3
        )

        context = "\n\n".join(
            result.page_content for result in results
        )

        # Get Source File Names
        source_files = set()

        for result in results:
            if result.metadata.get("source"):
                source_files.add(
                    Path(result.metadata["source"]).name
                )

        prompt = f"""
You are a nutrition information assistant.
Answer the user's question using the information below.
If the information is insufficient, say so.
Keep the answer simple and easy to understand.

Follow these safety rules:
- Provide only general nutrition information.
- Do not diagnose medical conditions or prescribe treatments.
- Do not recommend restrictive diets or extreme weight-loss methods.
- For personal medical or dietary concerns, suggest consulting a qualified healthcare professional.
- Never invent information that is not supported by the provided context.

Nutrition information:
{context}

User question:
{user_question}
"""

        
        try:
            with st.spinner("Preparing your nutrition guidance..."):

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

            answer = response.text

            if not answer:
                st.warning(
                    "No answer was generated. Please try again."
                )

            else:
                st.session_state.latest_answer = answer
                st.session_state.latest_sources = sorted(source_files)

                save_chat(
                    user_question,
                    answer,
                    ", ".join(source_files)
                )

                st.rerun()

        
        except Exception as error:
            error_message = str(error).lower()

            if "429" in error_message or "resource_exhausted" in error_message:
                st.error(
                    "Gemini API request limit reached. "
                    "Please try again later."
                )

            elif "503" in error_message or "unavailable" in error_message:
                st.error(
                    "Gemini server is temporarily unavailable. "
                    "Please try again after some time."
                )

            elif "connection" in error_message or "timeout" in error_message:
                st.error(
                    "Connection problem. Please check your internet and try again."
                )

            else:
                st.error(
                    "Something went wrong while generating the answer."
                )

            st.caption(f"Technical details: {error}")

    else:
        st.warning("Please enter a question.")


# Display Latest Answer
if st.session_state.latest_answer:

    st.divider()
    st.subheader("Nutrition Guidance")
    st.write(st.session_state.latest_answer)

    if st.session_state.latest_sources:
        st.caption(
            "Sources: " + ", ".join(st.session_state.latest_sources)
        )

# Display Only Latest 5 Conversations in Chat History
chat_history = load_chat_history()

st.divider()

with st.expander("📜 Chat History", expanded=False):

    if chat_history:

        for chat in reversed(chat_history[-5:]):

            st.markdown(f"**You:** {chat['question']}")

            st.markdown(
                f"**Nutrition Guidance:** {chat['answer']}"
            )

            if chat["source"]:
                st.caption(f"Sources: {chat['source']}")

            st.divider()

    else:
        st.info("No previous conversations yet.")

