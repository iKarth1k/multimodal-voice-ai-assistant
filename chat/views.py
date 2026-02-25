import os
import json
import uuid
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from services.orchestrator import VoicePipeline
from .models import ChatMessage

# Initialize orchestrator
pipeline = VoicePipeline()

def index(request):
    """Renders the main chat UI"""
    return render(request, "chat/index.html")

@csrf_exempt
def send_text(request):
    """API Endpoint for text messages"""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "")
            session_id = data.get("session_id", "")
            print(f"\n[INFO] Received TEXT message from session: {session_id}")
            
            if not session_id:
                session_id = uuid.uuid4().hex
                
            if not user_message:
                return JsonResponse({"error": "Message is required"}, status=400)
                
            # Log user message
            ChatMessage.objects.create(
                session_id=session_id,
                role="user",
                text_content=user_message
            )
            
            # Process via pipeline
            result = pipeline.process_text(user_message, session_id)
            
            # Log assistant message
            ChatMessage.objects.create(
                session_id=session_id,
                role="assistant",
                text_content=result["response_text"],
                audio_url=result["audio_url"],
                language=result["language"]
            )
            
            return JsonResponse(result)
            
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
            
    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def send_voice(request):
    """API Endpoint for voice messages"""
    if request.method == "POST":
        session_id = request.POST.get("session_id", "")
        if not session_id:
            session_id = uuid.uuid4().hex
            
        print(f"\n[INFO] Received VOICE message from session: {session_id}")
            
        audio_file = request.FILES.get("audio")
        if not audio_file:
            return JsonResponse({"error": "Audio file is required"}, status=400)
            
        try:
            # Save audio temporarily
            input_dir = os.path.join(settings.MEDIA_ROOT, "audio_input")
            os.makedirs(input_dir, exist_ok=True)
            
            temp_path = os.path.join(input_dir, f"{uuid.uuid4().hex}.webm")
            with open(temp_path, "wb+") as destination:
                for chunk in audio_file.chunks():
                    destination.write(chunk)
                    
            print(f"[INFO] Audio file saved temporarily at: {temp_path}. Starting pipeline...")
                    
            # Process via pipeline
            result = pipeline.process_voice(temp_path, session_id)
            
            if "error" in result:
                return JsonResponse(result, status=200)
                
            # Log user message (transcribed text)
            ChatMessage.objects.create(
                session_id=session_id,
                role="user",
                text_content=result["user_text"]
            )
            
            # Log assistant message
            ChatMessage.objects.create(
                session_id=session_id,
                role="assistant",
                text_content=result["response_text"],
                audio_url=result["audio_url"],
                language=result["language"]
            )
            
            return JsonResponse(result)
            
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
            
    return JsonResponse({"error": "Method not allowed"}, status=405)
