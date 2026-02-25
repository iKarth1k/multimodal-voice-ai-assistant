# Voice AI Assistant

A powerful, Django-based conversational AI agent featuring voice-in/voice-out capabilities. This system orchestrates local models and APIs to handle multilingual text and voice interactions efficiently.

## Core Architecture
- **Web Framework**: Django
- **Speech-To-Text (STT)**: ElevenLabs API (Scribe v1)
- **Language Model (LLM)**: Locally hosted Qwen2 1.5B
- **Text-To-Speech (TTS)**: Locally hosted Coqui XTTS-v2
- **Workflow Engine**: LangGraph (`StateGraph`)

## Key Features
- **Multilingual Support**: Supports responding in English (default), Malayalam, Tamil, and Hindi.
- **Voice Pipeline**: Converts user voice input to text, processes intention through an LLM, and synthesizes a vocal response.
- **Text Pipeline**: Allows for direct text chatting while still offering audio vocalizations of the assistant's responses.
- **Contextual Conversational Memory**: Remembers up to the last 20 messages per session.

## Setup & Installation

### Prerequisites
- Python 3.10+
- CUDA toolkit (for optimal PyTorch and model inference speeds)

### Installation
1. Ensure you are in the project root directory.
2. Run the environment setup script to handle the Python virtual environment and dependencies:
   ```cmd
   setup_env.bat
   ```
   *Note: Ensure `elevenlabs` is installed in your python environment if not present in your requirements.txt by running `pip install elevenlabs`.*

### Environment Variables
Copy `.env.example` to `.env` and fill in the paths and credentials:
```env
ELEVENLABS_API_KEY=your_key_here
QWEN2_MODEL_PATH=D:\project Models\qwen2_1.5b
XTTS_REFERENCE_AUDIO=reference_audio/reference.wav
SECRET_KEY=your_django_secret
DEBUG=True
```

### Running the Application
Activate the virtual environment and start the Django server:
```cmd
call venv\Scripts\activate.bat
python manage.py runserver
```
Navigate to `http://127.0.0.1:8000/` to interact with the web interface.
