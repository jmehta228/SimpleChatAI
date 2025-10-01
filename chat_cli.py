# import os
# from dotenv import load_dotenv
# from google import genai
# from google.genai import types

# from db_memory import (
#     init_db, get_or_create_conversation, load_messages, save_message
# )

# load_dotenv()
# api_key = os.getenv("GEMINI_API_KEY")
# if not api_key:
#     raise SystemExit("Set GEMINI_API_KEY in .env")

# client = genai.Client(api_key=api_key)
# MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# system_instruction = (
#     "You are a helpful technical assistant. "
#     "Answer clearly and concisely, with code blocks when relevant. "
#     "If the question is ambiguous, state assumptions briefly and proceed."
# )

# init_db()
# convo_name = os.getenv("CONVO_NAME", "default")
# convo_id = get_or_create_conversation(convo_name)

# history = []  # list[types.Content]
# for role, text in load_messages(convo_id):
#     if role == "user":
#         history.append(types.UserContent(text))
#     else:
#         # assistant message
#         history.append(types.ModelContent([types.Part.from_text(text)]))

# print(f"Simple Gemini Chat. Conversation: '{convo_name}'. Type 'exit' to quit.\n")
# # print("Simple Gemini Chat (no tools). Type 'exit' to quit.\n")
# while True:
#     user = input("You: ").strip()
#     if user.lower() in {"exit", "quit"}:
#         break
#     history.append(types.UserContent(user))
#     resp = client.models.generate_content(
#         model=MODEL,
#         contents=history,
#         config=types.GenerateContentConfig(
#             system_instruction=system_instruction
#         ),
#     )
#     text = resp.text or "(no text)"
#     print("\nAssistant:\n" + text + "\n")
#     # Save assistant message to history for multi-turn context
#     history.append(resp.candidates[0].content)
#     save_message(convo_id, "assistant", text)
