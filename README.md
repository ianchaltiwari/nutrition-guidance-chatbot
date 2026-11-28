# Nutrition Guidance Chatbot

## About the Project

The Nutrition Guidance Chatbot is a Retrieval-Augmented Generation (RAG) based application that provides general nutrition information using a predefined nutrition knowledge base.

It uses semantic search to retrieve relevant information and the Google Gemini API to generate easy-to-understand responses based on the retrieved content.

## Features

- Provides general nutrition guidance.
- Uses RAG architecture for context-based responses.
- Retrieves relevant information using Hugging Face embeddings.
- Stores and searches information using ChromaDB.
- Supports adding, updating, and deleting nutrition text files.
- Displays the sources used to generate answers.
- Stores previous conversations using SQLite.
- Handles API errors such as quota limits and server unavailability.

## Technologies Used

- Python 3.11
- Streamlit
- LangChain
- Google Gemini API
- Hugging Face Sentence Transformers
- ChromaDB
- SQLite
- Python-dotenv

## Project Structure

```text
nutrition_chatbot/
│
├── data/
│   ├── nutrition_basics.txt
│   ├── proteins.txt
│   ├── carbohydrates.txt
│   ├── fats.txt
│   ├── vitamins_minerals.txt
│   └── hydration.txt
│
├── screenshots/
│   ├── 01_home_page.png
│   ├── 02_successful_qa.png
│   ├── 03_out_of_scope.png
│   └── 04_chat_history.png
│
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ianchaltiwari/nutrition-guidance-chatbot.git
cd nutrition-guidance-chatbot
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Gemini API Key

Create a `.env` file in the project folder and add:

```env
GEMINI_API_KEY=your_api_key_here
```

Replace `your_api_key_here` with your own Gemini API key.

**Important:** Never upload your `.env` file or share your API key publicly.

### 6. Run the Application

```bash
python -m streamlit run app.py --server.fileWatcherType none
```

The application will open in your web browser.

## How It Works

1. Nutrition information is loaded from text files.
2. The text is divided into smaller chunks.
3. Hugging Face generates embeddings for the chunks.
4. ChromaDB stores the embeddings and related metadata.
5. The user's question is used to retrieve relevant information through similarity search.
6. Retrieved context is sent to the Gemini API.
7. Gemini generates a response based on the available context.
8. The answer and its sources are displayed in Streamlit.
9. Conversation history is stored in SQLite.

## Screenshots

### Home Page
![Home Page](screenshots/01_home_page.png)

### Successful Question and Answer
![Successful Q&A](screenshots/02_successful_qa.png)

### Out-of-Scope Question
![Out-of-Scope Response](screenshots/03_out_of_scope.png)

### Chat History
![Chat History](screenshots/04_chat_history.png)

## Limitations

- Responses depend on the information available in the knowledge base.
- Gemini API availability and usage quotas may affect response generation.
- The chatbot provides general educational information and does not replace professional medical advice.

## Author

Developed as an MCA academic project.
