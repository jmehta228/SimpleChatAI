# SimpleChatAI (No Tools)

A lightweight chat agent that answers coding + general tech questions directly in chat.
Includes a Streamlit GUI.

## Quickstart (GUI)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run chat_gui.py
```

## Notes
- Uses `gemini-2.5-flash` by default; switch to `gemini-2.5-pro` for deeper reasoning.
- Maintains multi-turn history locally for the current session.
- No function-calling/tools: pure conversation for coding + general questions.
