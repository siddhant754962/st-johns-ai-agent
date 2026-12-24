
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# Force Python to load the latest API key from .env
load_dotenv(override=True)


def get_llm():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing in .env"
        )

    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0.2,
        api_key=api_key
    )
