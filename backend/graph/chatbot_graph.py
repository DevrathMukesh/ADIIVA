# graph/chatbot_graph.py
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage

# ------------------------------
# Gemini LLM Setup
# ------------------------------
import os

_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
_GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not _GEMINI_API_KEY:
    raise RuntimeError("Missing GEMINI_API_KEY in environment")

_llm = ChatGoogleGenerativeAI(model=_GEMINI_MODEL, google_api_key=_GEMINI_API_KEY)

# ------------------------------
# Prompt Template
# ------------------------------
prompt_template = ChatPromptTemplate.from_messages([
    ("system", "You are a kind, patient tutor for children aged 4–8. "
               "Keep replies short, friendly, and easy to understand."),
    MessagesPlaceholder(variable_name="messages")  # LangGraph expects `messages` in state
])

# ------------------------------
# State Graph Definition
# ------------------------------
workflow = StateGraph(state_schema=MessagesState)

async def call_model(state: MessagesState):
    """Invoke LLM with prompt and messages."""
    prompt = prompt_template.invoke(state)
    response = _llm.invoke(prompt)
    return {"messages": [response]}  # Must return list of messages

# Define graph edges and nodes
workflow.add_edge(START, "model")
workflow.add_node("model", call_model)

# ------------------------------
# Memory
# ------------------------------
memory = MemorySaver()
ChatGraph = workflow.compile(checkpointer=memory)  # Export this as ChatGraph
