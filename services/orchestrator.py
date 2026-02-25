from typing import TypedDict, Optional
import re
from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig

from services.stt_service import STTService
from services.llm_service import LLMService
from services.tts_service import TTSService

# Define the State for the graph
class VoiceState(TypedDict):
    session_id: str
    user_text: str
    audio_file_path: Optional[str]
    history: list
    language: str
    response_text: str
    response_audio_text: str
    audio_url: str
    error: Optional[str]

class VoicePipeline:
    def __init__(self):
        self.stt = STTService()
        self.llm = LLMService()
        self.tts = TTSService()
        
        # In-memory session storage: {session_id: {"history": [...], "language": "en"}}
        self.sessions = {}
        
        # Build the LangGraph workflow
        self.workflow = self._build_graph()

    def _get_session(self, session_id: str) -> dict:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "history": [],
                "language": "en" # default
            }
        return self.sessions[session_id]

    def _update_history(self, session_id: str, role: str, content: str):
        session = self._get_session(session_id)
        session["history"].append({"role": role, "content": content})
        # Keep history manageable
        if len(session["history"]) > 20: 
            session["history"] = session["history"][-20:]

    # --- Node Components ---
    
    def _node_stt(self, state: VoiceState) -> VoiceState:
        """Transcribes audio if audio_file_path is provided."""
        if state.get("audio_file_path"):
            print("[PIPELINE] Running STT (Speech-To-Text)...")
            user_text = self.stt.transcribe(state["audio_file_path"])
            
            # Clean up the text
            user_text = user_text.strip()
            print(f"[PIPELINE] STT transcribed text: '{user_text}'")
            
            if not user_text:
                return {**state, "error": "Could not transcribe audio. Please try speaking again."}
                
            # Filter out non-speech sound tags returned by ElevenLabs (e.g., "(noise)", "(sound) (noise)", "*cough*")
            # This regex matches strings composed entirely of items wrapped in (), [], or ** with optional spaces
            if re.match(r"^([\(\[\*].*?[\)\]\*]\s*)+$", user_text):
                print(f"[PIPELINE] Detected non-speech audio tag, aborting LLM.")
                return {**state, "error": "I couldn't hear any speech, just background noise. Please try speaking closer to the microphone."}
                
            return {**state, "user_text": user_text}
        return state

    def _node_llm(self, state: VoiceState) -> VoiceState:
        """Runs the LLM with the provided user text and conversation history."""
        # Check for previous errors
        if state.get("error"):
            return state

        user_text = state.get("user_text", "")
        session_id = state.get("session_id")
        
        # This shouldn't happen, but just in case
        if not user_text:
            return {**state, "error": "Message is required"}

        session = self._get_session(session_id)
        current_language = session["language"]
        history = session["history"]

        print(f"[PIPELINE] Running LLM Inference (Language: {current_language})...")
        # Run model
        llm_response = self.llm.generate(
            user_message=user_text,
            conversation_history=history,
            current_language=current_language
        )

        return {
            **state,
            "response_text": llm_response.get("text", ""),
            "response_audio_text": llm_response.get("audio", ""),
            "language": llm_response.get("language", current_language)
        }

    def _node_tts(self, state: VoiceState) -> VoiceState:
        """Synthesizes the LLM response into an audio file URL."""
        if state.get("error"):
            return state

        session_id = state.get("session_id")
        audio_text = state.get("response_audio_text", "")
        language = state.get("language", "en")
        
        # TTS Synthesis
        audio_url = ""
        if audio_text and audio_text != "I will forward this to our support team.":
            print(f"[PIPELINE] Running TTS Generation (Language: {language})...")
            audio_url = self.tts.synthesize(audio_text, language)
            print("[PIPELINE] TTS Generated successfully.")
        else:
            print("[PIPELINE] Skipping TTS Generation.")

        # Update Session State explicitly in the final node
        session = self._get_session(session_id)
        session["language"] = language
        
        user_text = state.get("user_text", "")
        response_text = state.get("response_text", "")
        
        self._update_history(session_id, "user", user_text)
        self._update_history(session_id, "assistant", f"TEXT:\n{response_text}\nAUDIO:\n{audio_text}")

        return {**state, "audio_url": audio_url}

    def _build_graph(self):
        """Constructs the LangGraph StateGraph."""
        builder = StateGraph(VoiceState)

        # Add Nodes
        builder.add_node("stt", self._node_stt)
        builder.add_node("llm", self._node_llm)
        builder.add_node("tts", self._node_tts)

        # Add Edges
        # We define a conditional entry point: if audio input provided -> stt, else -> llm
        def conditional_entry(state: VoiceState) -> str:
            if state.get("audio_file_path"):
                return "stt"
            return "llm"

        builder.set_conditional_entry_point(
            conditional_entry,
            {
                "stt": "stt",
                "llm": "llm"
            }
        )
        
        builder.add_edge("stt", "llm")
        builder.add_edge("llm", "tts")
        builder.add_edge("tts", END)

        return builder.compile()

    # --- Public API (Maintains the exact same interface for views.py) ---
    
    def process_voice(self, audio_file_path: str, session_id: str) -> dict:
        """
        Full pipeline triggered by voice input
        """
        session = self._get_session(session_id)
        
        initial_state = {
            "session_id": session_id,
            "user_text": "",
            "audio_file_path": audio_file_path,
            "history": session["history"],
            "language": session["language"],
            "response_text": "",
            "response_audio_text": "",
            "audio_url": "",
            "error": None
        }
        
        final_state = self.workflow.invoke(initial_state)
        
        print("[PIPELINE] Voice Pipeline finished.")
        
        if final_state.get("error"):
            return {"error": final_state["error"]}

        return {
            "user_text": final_state["user_text"],
            "response_text": final_state["response_text"],
            "response_audio_text": final_state["response_audio_text"],
            "audio_url": final_state["audio_url"],
            "language": final_state["language"]
        }

    def process_text(self, user_text: str, session_id: str) -> dict:
        """
        Partial pipeline triggered by text input
        """
        session = self._get_session(session_id)
        
        initial_state = {
            "session_id": session_id,
            "user_text": user_text,
            "audio_file_path": None,
            "history": session["history"],
            "language": session["language"],
            "response_text": "",
            "response_audio_text": "",
            "audio_url": "",
            "error": None
        }
        
        final_state = self.workflow.invoke(initial_state)
        
        print("[PIPELINE] Text Pipeline finished.")
        
        if final_state.get("error"):
            return {"error": final_state["error"]}

        return {
            "user_text": final_state["user_text"],
            "response_text": final_state["response_text"],
            "response_audio_text": final_state["response_audio_text"],
            "audio_url": final_state["audio_url"],
            "language": final_state["language"]
        }
