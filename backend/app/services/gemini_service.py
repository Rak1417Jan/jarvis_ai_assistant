import google.generativeai as genai
import speech_recognition as sr
from typing import List, Dict, Any, Optional
import json
import io
import wave
import numpy as np
import asyncio
import logging
from app.config import settings

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        # Fixed: Use correct model name
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        self.recognizer = sr.Recognizer()
        self.chat = None
        self.memory = []
    
    def start_chat(self, system_prompt: str = None):
        """Initialize a new chat session with optional system prompt"""
        if system_prompt:
            self.chat = self.model.start_chat(history=[])
            self.chat.send_message(system_prompt)
        else:
            self.chat = self.model.start_chat(history=[])
    
    async def generate_response(self, user_input: str) -> str:
        """Generate a response using Gemini"""
        if not self.chat:
            self.start_chat()
        
        try:
            response = await self.chat.send_message_async(user_input)
            return response.text
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I'm sorry, I encountered an error processing your request."
    
    def add_to_memory(self, role: str, content: str):
        """Add a message to the conversation memory"""
        self.memory.append({"role": role, "content": content})
        # Keep only the last 10 messages to manage context length
        if len(self.memory) > 10:
            self.memory = self.memory[-10:]
    
    def get_chat_history(self) -> List[Dict[str, str]]:
        """Get the conversation history"""
        return self.memory
    
    def clear_memory(self):
        """Clear the conversation memory"""
        self.memory = []
        self.chat = None
    
    async def transcribe_audio(self, audio_data: bytes) -> Optional[str]:
        """Transcribe audio data to text using Google's Speech Recognition"""
        try:
            # Convert raw audio data to AudioData
            audio = sr.AudioData(audio_data, sample_rate=16000, sample_width=2)
            
            # Use Google Web Speech API to recognize the audio
            text = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.recognizer.recognize_google(audio)
            )
            return text
        except sr.UnknownValueError:
            logger.error("Google Speech Recognition could not understand audio")
        except sr.RequestError as e:
            logger.error(f"Could not request results from Google Speech Recognition service; {e}")
        except Exception as e:
            logger.error(f"Error transcribing audio: {str(e)}")
        
        return None