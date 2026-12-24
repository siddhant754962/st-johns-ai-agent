
import os
import io
import hashlib
import streamlit as st

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

from app.agents.graph import ask_receptionist

load_dotenv()

# Configuration
VOICE_ID = "2lLgWMtK52t50e2eLKAk"

st.set_page_config(
    page_title="St. John's School AI Receptionist",
    page_icon="🏫",
    layout="centered"
)

# ElevenLabs client
api_key = os.getenv("ELEVENLABS_API_KEY")
client = ElevenLabs(api_key=api_key) if api_key else None

# Session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "session_id" not in st.session_state:
    st.session_state.session_id = "streamlit_parent_001"

if "last_audio_hash" not in st.session_state:
    st.session_state.last_audio_hash = None


def generate_voice(answer):
    audio = client.text_to_speech.convert(
        text=answer,
        voice_id=VOICE_ID,
        model_id="eleven_flash_v2_5",
        output_format="mp3_44100_128"
    )

    audio_buffer = io.BytesIO()

    for chunk in audio:
        audio_buffer.write(chunk)

    return audio_buffer.getvalue()


# Header
st.title("🏫 St. John's School")
st.subheader("AI Receptionist")

st.caption(
    "Your virtual school assistant | Hindi • English • Hinglish"
)

if not client:
    st.warning("ELEVENLABS_API_KEY is missing in your .env file.")

# Sidebar
with st.sidebar:
    st.title("⚙️ Settings")

    st.success("LangGraph RAG Connected")

    if client:
        st.success("ElevenLabs Connected")

    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_audio_hash = None
        st.session_state.session_id = (
            "streamlit_parent_" + str(id(st.session_state))
        )
        st.rerun()

    st.divider()
    st.caption("Powered by LangGraph, Groq, ChromaDB and ElevenLabs.")


# Two interfaces
chat_tab, voice_tab = st.tabs(["💬 Text Chat", "🎤 Voice Assistant"])


# --------------------------------
# TEXT CHAT
# --------------------------------

with chat_tab:

    st.subheader("Chat with School Receptionist")

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask your school-related question...")

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner("Thinking..."):

                try:
                    answer = ask_receptionist(
                        question,
                        session_id=st.session_state.session_id
                    )

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as error:
                    st.error("Something went wrong. Please try again.")
                    print(f"Chat error: {error}")


# --------------------------------
# VOICE ASSISTANT
# --------------------------------

with voice_tab:

    st.subheader("Talk to St. John's School AI")

    st.write("Record your question using your microphone.")

    audio = st.audio_input("🎤 Record your question")

    if audio:

        audio_bytes = audio.getvalue()

        st.audio(audio_bytes, format="audio/wav")

        audio_hash = hashlib.sha256(audio_bytes).hexdigest()

        if st.button("🚀 Process Voice Question", type="primary"):

            if not client:
                st.error("ElevenLabs API key is missing.")

            elif audio_hash == st.session_state.last_audio_hash:
                st.warning("This recording has already been processed.")

            else:

                st.session_state.last_audio_hash = audio_hash

                try:
                    # Speech to text
                    with st.spinner("🎧 Understanding your voice..."):

                        transcription = client.speech_to_text.convert(
                            file=io.BytesIO(audio_bytes),
                            model_id="scribe_v2"
                        )

                        question = transcription.text.strip()

                    if not question:
                        st.warning("No speech detected. Please try again.")

                    else:

                        st.success("Speech recognized!")

                        st.write("**You said:**")
                        st.info(question)

                        st.session_state.messages.append({
                            "role": "user",
                            "content": question
                        })

                        # LangGraph RAG
                        with st.spinner("🤖 Generating school-related answer..."):

                            answer = ask_receptionist(
                                question,
                                session_id=st.session_state.session_id
                            )

                        st.write("**AI Receptionist:**")
                        st.markdown(answer)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": answer
                        })

                        # Text to speech
                        with st.spinner("🔊 Generating voice response..."):

                            voice_audio = generate_voice(answer)

                        st.success("Voice response generated!")

                        st.audio(
                            voice_audio,
                            format="audio/mpeg"
                        )

                except Exception as error:
                    st.error("Voice processing failed. Please try again.")
                    print(f"Voice error: {error}")
