
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


# Load API settings from the project's .env file
load_dotenv()


def get_llm():
    api_key = os.getenv("OPENROUTER_API_KEY")
    model_name = os.getenv("MODEL_NAME", "openai/gpt-4o-mini")

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is missing. "
            "Please check your .env file."
        )

    llm = ChatOpenAI(
        model=model_name,
        openai_api_key=api_key,
        openai_api_base="https://openrouter.ai/api/v1",
        temperature=0.2,
    )

    return llm
