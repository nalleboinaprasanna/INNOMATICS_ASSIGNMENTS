from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

from core.llm import get_llm


class MeetingAnalysis(BaseModel):
    title: str = Field(description="Concise and descriptive title for the video/meeting transcript.")
    summary: str = Field(description="Comprehensive professional summary formatted as bullet points.")
    action_items: str = Field(
        description=(
            "Numbered list of action items with task description, owner, and deadline "
            "(write 'Not specified' if missing). If none found, write 'No action items found.'"
        )
    )
    key_decisions: str = Field(
        description="Numbered list of key decisions made. If none found, write 'No key decisions found.'"
    )
    open_questions: str = Field(
        description=(
            "Numbered list of unresolved questions or follow-up topics. "
            "If none found, write 'No open questions found.'"
        )
    )


def analyze_transcript(transcript: str) -> dict:
    """Extract title, summary, action items, key decisions, and open questions in 1 LLM call."""
    llm = get_llm(temperature=0.2).with_structured_output(MeetingAnalysis)
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an expert meeting and video analyst. Analyze the full transcript below "
            "and populate every field accurately and concisely.",
        ),
        ("human", "{text}"),
    ])
    chain = prompt | llm
    result: MeetingAnalysis = chain.invoke({"text": transcript})
    return result.model_dump()


def summarize(transcript: str) -> str:
    llm = get_llm(temperature=0.3)
    chain = (
        RunnablePassthrough()
        | RunnableLambda(lambda x: {"text": x})
        | ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an expert meeting summarizer. Write a comprehensive, professional "
                "summary of this transcript in bullet points.",
            ),
            ("human", "{text}"),
        ])
        | llm
        | StrOutputParser()
    )
    return chain.invoke(transcript)


def generate_title(transcript: str) -> str:
    llm = get_llm(temperature=0.3)
    title_chain = (
        RunnablePassthrough()
        | RunnableLambda(lambda x: {"text": x})
        | ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an expert meeting title generator. Generate a concise and descriptive "
                "title for this meeting transcript.",
            ),
            ("human", "{text}"),
        ])
        | llm
        | StrOutputParser()
    )
    return title_chain.invoke(transcript[:2000])
