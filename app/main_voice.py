
import os
import httpx

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from app.agents.graph import ask_receptionist

load_dotenv()

app = FastAPI(
    title="St John's Live AI Voice Receptionist"
)

API_KEY = os.getenv("ELEVENLABS_API_KEY")

VOICE_ID = "2lLgWMtK52t50e2eLKAk"

if not API_KEY:
    raise ValueError("ELEVENLABS_API_KEY missing in .env")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def live_voice_page():

    return FileResponse(
        Path("app/ui/live_voice.html")
    )


@app.get("/health")
def health():

    return {"status": "healthy"}


@app.get("/voice-token")
async def create_voice_token():

    try:

        async with httpx.AsyncClient(timeout=20) as http:

            response = await http.post(
                "https://api.elevenlabs.io/v1/single-use-token/realtime_scribe",
                headers={
                    "xi-api-key": API_KEY
                }
            )

            response.raise_for_status()

            return response.json()

    except Exception as error:

        print("Token error:", error)

        raise HTTPException(
            status_code=500,
            detail="Could not create voice session."
        )


@app.get("/speak")
def speak(text: str):

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty."
        )

    if len(text) > 5000:
        raise HTTPException(
            status_code=400,
            detail="Text is too long."
        )

    try:

        audio = __import__(
            "elevenlabs"
        )

        from elevenlabs.client import ElevenLabs

        client = ElevenLabs(api_key=API_KEY)

        audio_stream = client.text_to_speech.convert(
            text=text,
            voice_id=VOICE_ID,
            model_id="eleven_flash_v2_5",
            output_format="mp3_44100_128"
        )

        def generate_audio():

            for chunk in audio_stream:
                yield chunk

        return StreamingResponse(
            generate_audio(),
            media_type="audio/mpeg",
            headers={
                "Cache-Control": "no-store"
            }
        )

    except Exception as error:

        print("TTS error:", error)

        raise HTTPException(
            status_code=500,
            detail="Voice generation failed."
        )
