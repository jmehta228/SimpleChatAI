# SimpleChatAI

A lightweight **AI chat agent** built with **Streamlit** and **MySQLWorkbench** that supports persistent conversations, login/registration, and a clean user interface.  
This project demonstrates how to integrate a conversational AI model with memory storage, user authentication, and a Streamlit-based frontend.

---

## 🚀 Features
- **User Authentication**  
  - Registration and login system using MySQLWorkbench  
  - Secure password hashing  
  - Session-based user management  

- **Conversation Management**  
  - Persistent chat history stored in MySQLWorkbench (`conversations` + `messages` tables)  
  - Sidebar to select or create conversations  
  - Timestamped message storage with role labels (`user`, `assistant`)  

- **Interactive Streamlit UI**  
  - Clean chat interface with assistant and user roles  
  - Sidebar for conversation switching  
  - Simple and responsive design  

- **Memory & Database Layer**  
  - SQLite backend with schema:  
    - `conversations (id, name, created_ts)`  
    - `messages (id, convo_id, ts, role, text)`  
  - Optimized with indexes for efficient retrieval  

---

## 📂 Project Structure
simple-chat-ai/
├─ chat_gui.py # Streamlit app entry point
├─ db_memory.py # SQLite conversation storage
├─ auth.py # User login & registration
├─ requirements.txt # Python dependencies
├─ .env.example # Example env vars
└─ README.md # Project documentation

---

## ⚙️ Tech Stack
- **Frontend** → Streamlit  
- **Backend** → Python  
- **Database** → SQLite  
- **Authentication** → Custom login/registration with password hashing  
