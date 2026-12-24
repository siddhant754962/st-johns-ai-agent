
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agents.graph import ask_receptionist


app = FastAPI(
    title="St. John's School AI Receptionist",
    description="Hindi and English AI receptionist powered by LangGraph RAG.",
    version="1.0.0"
)


# Development CORS configuration.
# We will restrict origins when integrating with the website.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)



class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=100)



class ChatResponse(BaseModel):
    answer: str


@app.get("/")
def home():
    return {
        "message": "St. John's School AI Receptionist API is running!"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        answer = ask_receptionist(
    request.question,
    request.session_id
)

        return ChatResponse(answer=answer)

    except Exception as error:
        print(f"Chat error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Sorry, something went wrong. Please try again."
        )
