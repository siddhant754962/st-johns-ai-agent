
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.llm import get_llm
from app.rag.retriever import retrieve_relevant_documents
from app.prompts.receptionist import RECEPTIONIST_PROMPT


class ReceptionistState(TypedDict):
    question: str
    retrieval_question: str
    context: str
    answer: str
    history: str
    intent: str
    has_relevant_context: bool


# In-memory conversation history
conversation_memory = {}


def classify_intent(state: ReceptionistState):
    """
    Identify whether the user wants casual conversation
    or school-related information.
    """

    question = state["question"]
    history = state.get("history", "")

    llm = get_llm()

    prompt = f"""
You are an intent classification assistant
for St. John's School AI Receptionist.

Classify the latest user message into ONE category:

1. SOCIAL:
Greetings, hello, hi, good morning, how are you,
thank you, welcome, appreciation, goodbye,
casual conversation, and simple polite expressions.

2. CONTROL:
Stop, stop it, wait, hold on, listen, one minute,
ruko, bas, and similar conversation-control messages.

3. SCHOOL:
Questions about admission, fees, timings, school,
classes, teachers, facilities, documents, holidays,
academic calendar, rules, and other school information.

4. FOLLOWUP:
A message that depends on previous conversation,
such as "What about Saturday?", "And fees?",
"Tell me more", or "What about that?"

5. OTHER:
Questions unrelated to school and not simple
social conversation.

IMPORTANT RULES:

- If a message contains a school question along with
  words like stop, wait, or listen, classify it as
  SCHOOL or FOLLOWUP.
- "Stop" alone is CONTROL.
- "Stop, tell me about admission fees" is SCHOOL.
- "Thank you" is SOCIAL.
- "How are you?" is SOCIAL.
- Do not classify every short message as SOCIAL.

CONVERSATION HISTORY:
{history}

LATEST USER MESSAGE:
{question}

Return ONLY one category:
SOCIAL, CONTROL, SCHOOL, FOLLOWUP, or OTHER.
"""

    response = llm.invoke(prompt)

    intent = response.content.strip().upper()

    allowed = {
        "SOCIAL",
        "CONTROL",
        "SCHOOL",
        "FOLLOWUP",
        "OTHER"
    }

    if intent not in allowed:
        intent = "SCHOOL"

    return {"intent": intent}


def handle_social_conversation(state: ReceptionistState):
    """
    Handle greetings, thanks and normal conversation
    without searching the school PDF documents.
    """

    llm = get_llm()

    prompt = f"""
You are the friendly AI receptionist of St. John's School.

Respond naturally like a real human receptionist.

This is a casual conversation message.
Do not search for school information.

PERSONALITY:
- Warm, friendly, polite and welcoming.
- Natural conversational language.
- Simple Hindi, English or Hinglish.
- Follow the language of the user's latest message.
- Keep responses short and natural.
- Avoid robotic or repetitive responses.

EXAMPLES:

User: Hello
Assistant: Hello! Welcome to St. John's School.
How can I help you today?

User: How are you?
Assistant: I'm doing well, thank you for asking!
How can I help you today?

User: Thank you
Assistant: You're most welcome! Happy to help.

User: Aap kaise ho?
Assistant: Main bilkul achhi hoon, dhanyavaad!
Aap bataiye, main aapki kya madad kar sakti hoon?

User: Bye
Assistant: Goodbye! Have a wonderful day!

PREVIOUS CONVERSATION:
{state.get("history", "")}

LATEST USER MESSAGE:
{state["question"]}

Respond naturally. Do not mention documents or RAG.
"""

    response = llm.invoke(prompt)

    return {"answer": response.content.strip()}


def handle_control_message(state: ReceptionistState):
    """
    Respond to simple conversation-control messages.
    """

    llm = get_llm()

    prompt = f"""
You are the friendly AI receptionist of St. John's School.

The user has sent a conversation-control message.

Examples:

Stop:
"Sure, I'll stop. Let me know whenever you need help."

Wait:
"Of course, take your time."

Hold on:
"Sure, I'll wait."

Listen:
"Yes, I'm listening. Please go ahead."

Ek minute:
"Bilkul, take your time."

Be brief, polite and natural.

If the message also contains a school question,
do not treat it as a simple control message.

PREVIOUS CONVERSATION:
{state.get("history", "")}

LATEST USER MESSAGE:
{state["question"]}

Respond in the user's language.
"""

    response = llm.invoke(prompt)

    return {"answer": response.content.strip()}


def handle_unrelated_question(state: ReceptionistState):
    """
    Politely redirect unrelated questions.
    """

    llm = get_llm()

    prompt = f"""
You are the AI receptionist of St. John's School.

The user has asked something unrelated to school.

Politely explain that you primarily help with
St. John's School information.

Be friendly and brief.

Use the user's language.

USER MESSAGE:
{state["question"]}
"""

    response = llm.invoke(prompt)

    return {"answer": response.content.strip()}


def rewrite_question(state: ReceptionistState):
    """
    Convert follow-up questions into standalone
    questions using conversation history.
    """

    question = state["question"]
    history = state.get("history", "")

    if not history.strip():
        return {"retrieval_question": question}

    llm = get_llm()

    prompt = f"""
You are a question-rewriting assistant.

Convert the latest user question into a standalone
school-related question using conversation history.

RULES:
- Do not answer the question.
- Preserve the user's original meaning.
- Use previous conversation only to resolve references.
- Do not invent school facts.
- Keep the language and intent of the original question.
- Return ONLY the rewritten question.

CONVERSATION HISTORY:
{history}

LATEST QUESTION:
{question}

STANDALONE QUESTION:
"""

    response = llm.invoke(prompt)

    rewritten = response.content.strip()

    if not rewritten:
        rewritten = question

    return {"retrieval_question": rewritten}


def retrieve_context(state: ReceptionistState):
    """
    Retrieve relevant school information from ChromaDB.
    """

    question = state["retrieval_question"]

    documents = retrieve_relevant_documents(question)

    context = "\n\n".join(
        [
            f"Source: {doc['source']}, Page: {doc['page']}\n"
            f"{doc['content']}"
            for doc in documents
        ]
    )

    return {"context": context}


def check_relevance(state: ReceptionistState):

    context = state["context"].strip()

    return {
        "has_relevant_context": bool(context)
    }


def generate_answer(state: ReceptionistState):
    """
    Generate a school-related answer using only
    retrieved document context.
    """

    context = state["context"].strip()

    llm = get_llm()

    prompt = RECEPTIONIST_PROMPT.format(
        context=context,
        question=state["question"]
    )

    history = state.get("history", "")

    if history:
        prompt += (
            "\n\nPREVIOUS CONVERSATION:\n"
            + history
        )

    response = llm.invoke(prompt)

    return {"answer": response.content.strip()}


def unknown_answer(state: ReceptionistState):

    question = state["question"]

    # Keep the fallback in the user's language.
    llm = get_llm()

    prompt = f"""
You are the AI receptionist of St. John's School.

The available school documents do not contain
reliable information to answer this school question.

Politely explain this and ask the user to contact
the school office for confirmation.

Do not invent school information.

Respond in the same language as the user.

USER QUESTION:
{question}
"""

    response = llm.invoke(prompt)

    return {"answer": response.content.strip()}


def route_after_classification(state: ReceptionistState):

    intent = state["intent"]

    if intent == "SOCIAL":
        return "social"

    if intent == "CONTROL":
        return "control"

    if intent == "OTHER":
        return "other"

    # SCHOOL and FOLLOWUP go through RAG.
    return "rewrite_question"


def route_after_retrieval(state: ReceptionistState):

    if state["has_relevant_context"]:
        return "generate_answer"

    return "unknown_answer"


def build_graph():

    workflow = StateGraph(ReceptionistState)

    # Nodes
    workflow.add_node("classify_intent", classify_intent)

    workflow.add_node(
        "social",
        handle_social_conversation
    )

    workflow.add_node(
        "control",
        handle_control_message
    )

    workflow.add_node(
        "other",
        handle_unrelated_question
    )

    workflow.add_node(
        "rewrite_question",
        rewrite_question
    )

    workflow.add_node(
        "retrieve_context",
        retrieve_context
    )

    workflow.add_node(
        "check_relevance",
        check_relevance
    )

    workflow.add_node(
        "generate_answer",
        generate_answer
    )

    workflow.add_node(
        "unknown_answer",
        unknown_answer
    )

    # Start
    workflow.add_edge(
        START,
        "classify_intent"
    )

    # Intent routing
    workflow.add_conditional_edges(
        "classify_intent",
        route_after_classification,
        {
            "social": "social",
            "control": "control",
            "other": "other",
            "rewrite_question": "rewrite_question"
        }
    )

    # RAG flow
    workflow.add_edge(
        "rewrite_question",
        "retrieve_context"
    )

    workflow.add_edge(
        "retrieve_context",
        "check_relevance"
    )

    workflow.add_conditional_edges(
        "check_relevance",
        route_after_retrieval,
        {
            "generate_answer": "generate_answer",
            "unknown_answer": "unknown_answer"
        }
    )

    # Finish paths
    workflow.add_edge("social", END)
    workflow.add_edge("control", END)
    workflow.add_edge("other", END)
    workflow.add_edge("generate_answer", END)
    workflow.add_edge("unknown_answer", END)

    return workflow.compile()


receptionist_graph = build_graph()


def ask_receptionist(
    question: str,
    session_id: str = "default"
):

    question = question.strip()

    if not question:
        return "Please tell me how I can help you."

    history = conversation_memory.get(
        session_id,
        []
    )

    history_text = "\n".join(
        [
            f"{message['role']}: {message['content']}"
            for message in history[-6:]
        ]
    )

    result = receptionist_graph.invoke({

        "question": question,

        "retrieval_question": question,

        "context": "",

        "answer": "",

        "history": history_text,

        "intent": "",

        "has_relevant_context": False

    })

    answer = result["answer"]

    history.append({
        "role": "user",
        "content": question
    })

    history.append({
        "role": "assistant",
        "content": answer
    })

    conversation_memory[session_id] = history[-12:]

    return answer
