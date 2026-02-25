# Voice System Working Flow

The backend logic operates on a state-graph engine backed by **LangGraph**. The Orchestrator (`services/orchestrator.py`) handles the pipeline for text and voice messages passing through consecutive service layers.

## High-Level Architecture

```mermaid
graph TD
    UI[Frontend / Chat View] -->|Audio/Text| API[Django Django API Endpoints]
    API --> PIPELINE[VoicePipeline Orchestrator]
    
    PIPELINE -->|Audio Input| STT[STT Node: ElevenLabs]
    STT -->|Transcribed Text| LLM[LLM Node: Qwen2 1.5B]
    PIPELINE -->|Text Input| LLM

    LLM -->|Text + Audio Scripts| TTS[TTS Node: Coqui XTTS-v2]
    TTS -->|Synthesized Audio File| API
    
    API -->|JSON Response| UI
```

## Request Lifecycle

1. **Input Reception (`chat/views.py`)**:
   - The user's input hits either the `/send_text/` or `/send_voice/` endpoint.
   - If audio is given, it is written to a temporary `.webm` file in `media/audio_input/`.

2. **Orchestrator Initiation (`services/orchestrator.py`)**:
   - The `VoicePipeline` instantiates a `VoiceState` containing `session_id`, `history`, `language`, and the incoming message.

3. **Node 1: STT (Speech-To-Text)**:
   - *Condition*: Skipped if the user sent text directly.
   - Using the `STTService`, the `.webm` is sent to the **ElevenLabs API** (`scribe_v1` model).
   - Any environmental noise without speech (e.g., `(white noise)`) is intercepted and rejected early to avoid LLM hallucinations.

4. **Node 2: LLM (Language Model)**:
   - Powered by **Qwen2 1.5B** running locally via PyTorch/Transformers.
   - System prompts aggressively format the output into two blocks:
     - `TEXT:` - For reading on the UI
     - `AUDIO:` - Slightly simplified for speech generation
   - Automatically maintains the active dialogue language unless the user asks for a switch (English, Hindi, Tamil, Malayalam).

5. **Node 3: TTS (Text-To-Speech)**:
   - Synthesizes the `AUDIO:` output using the **Coqui XTTS-v2** model.
   - Employs a specific reference voice clone (`XTTS_REFERENCE_AUDIO`).
   - The audio file is written into `media/audio_output/` and a relative URL is returned.

6. **Response Delivery**:
   - The final processed values (User text, Assistant Text, Assistant Audio URL, Language) are logged in the SQLite `ChatMessage` model and served back as JSON.
