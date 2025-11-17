from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn
import asyncio
import logging
import json
import os
from typing import Dict

from app.config import settings
from app.services.livekit_service import LiveKitService
from app.services.gemini_service import GeminiService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Voice Assistant API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
livekit_service = LiveKitService()
gemini_service = GeminiService()

# Models
class JoinRoomRequest(BaseModel):
    room_name: str
    participant_name: str

class ChatMessage(BaseModel):
    message: str

# Routes
@app.get("/")
async def root():
    return {"message": "Voice Assistant API is running"}

@app.post("/join-room")
async def join_room(request: JoinRoomRequest):
    try:
        await livekit_service.connect(request.room_name, request.participant_name)
        return {"status": "success", "message": f"Joined room {request.room_name} as {request.participant_name}"}
    except Exception as e:
        logger.error(f"Error joining room: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Update the WebSocket endpoint in main.py
@app.websocket("/ws/assistant")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection established")
    
    try:
        # Initialize a new chat session
        gemini_service.start_chat("You are a helpful AI assistant. Keep your responses concise and natural for voice.")
        
        while True:
            # Receive data from the client
            data = await websocket.receive()
            
            # Handle binary audio data
            if 'bytes' in data:
                audio_data = data['bytes']
                logger.info(f"Received {len(audio_data)} bytes of audio data")
                
                try:
                    # Transcribe audio to text
                    text = await gemini_service.transcribe_audio(audio_data)
                    if text:
                        logger.info(f"Transcribed text: {text}")
                        
                        # Get response from Gemini
                        response = await gemini_service.generate_response(text)
                        logger.info(f"Generated response: {response}")
                        
                        # Send the response back as text
                        await websocket.send_text(json.dumps({
                            "type": "response", 
                            "text": response,
                            "is_audio": False,
                            "original_text": text
                        }))
                    else:
                        logger.warning("Could not transcribe audio")
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "message": "Could not transcribe audio. Please try again."
                        }))
                
                except Exception as e:
                    logger.error(f"Error processing audio: {str(e)}", exc_info=True)
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": f"Error processing audio: {str(e)}"
                    }))
            
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        await websocket.send_text(json.dumps({"type": "error", "message": "Invalid JSON format"}))
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))
    finally:
        await websocket.close()

@app.post("/chat")
async def chat(message: ChatMessage):
    try:
        # Add user message to memory
        gemini_service.add_to_memory("user", message.message)
        
        # Get response from Gemini
        response = await gemini_service.generate_response(message.message)
        
        # Add assistant response to memory
        gemini_service.add_to_memory("assistant", response)
        
        return {"response": response}
    except Exception as e:
        logger.error(f"Error in chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
