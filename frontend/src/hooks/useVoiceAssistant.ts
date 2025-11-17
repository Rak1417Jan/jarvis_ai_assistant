import { useState, useCallback, useRef, useEffect } from 'react';
import { Room, RemoteTrack, RoomEvent, RemoteParticipant } from 'livekit-client';

type OnTranscriptCallback = (text: string) => void;

export const useVoiceAssistant = () => {
  const [room, setRoom] = useState<Room | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [response, setResponse] = useState<string>('');
  const onTranscriptRef = useRef<OnTranscriptCallback | null>(null);
  const recognitionRef = useRef<any | null>(null);

  const connectToRoom = useCallback(async (roomName: string, participantName: string) => {
    try {
      const res = await fetch('http://localhost:8000/join-room', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          room_name: roomName,
          participant_name: participantName,
        }),
      });

      if (!res.ok) {
        throw new Error('Failed to join room');
      }

      const newRoom = new Room();

      newRoom
        .on(RoomEvent.TrackSubscribed, (track: RemoteTrack, publication, participant: RemoteParticipant) => {
          console.log('Track subscribed:', track.kind);
        })
        .on(RoomEvent.TrackUnsubscribed, (track: RemoteTrack, publication, participant: RemoteParticipant) => {
          console.log('Track unsubscribed:', track.kind);
        });

      setRoom(newRoom);
      setIsConnected(true);
      return newRoom;
    } catch (error) {
      console.error('Failed to connect to room:', error);
      throw error;
    }
  }, []);

  const disconnectFromRoom = useCallback(async () => {
    if (room) {
      await room.disconnect();
      setRoom(null);
      setIsConnected(false);
    }
  }, [room]);

  const startListening = useCallback((onTranscript: OnTranscriptCallback) => {
    const SpeechRecognitionImpl = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognitionImpl) {
      console.error('Web Speech API is not supported in this browser');
      return;
    }

    onTranscriptRef.current = onTranscript;
    const recognition: any = new SpeechRecognitionImpl();
    recognitionRef.current = recognition;

    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onresult = async (event: any) => {
      const transcript = Array.from(event.results as any)
        .map((result: any) => result[0].transcript)
        .join(' ');

      if (onTranscriptRef.current) {
        onTranscriptRef.current(transcript);
      }

      setIsProcessing(true);

      try {
        const res = await fetch('http://localhost:8000/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ message: transcript }),
        });

        if (!res.ok) {
          throw new Error('Failed to get response from assistant');
        }

        const data = await res.json();
        const assistantResponse: string = data.response;
        setResponse(assistantResponse);

        if ('speechSynthesis' in window) {
          const utterance = new SpeechSynthesisUtterance(assistantResponse);
          window.speechSynthesis.speak(utterance);
        }
      } catch (error) {
        console.error('Error communicating with assistant:', error);
      } finally {
        setIsProcessing(false);
      }
    };

    recognition.onerror = (event: any) => {
      console.error('Speech recognition error:', event.error);
    };

    (recognition as any).onend = () => {
      recognitionRef.current = null;
    };

    recognition.start();
  }, []);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (room && isConnected) {
        room.disconnect();
      }
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, [room, isConnected]);

  return {
    connectToRoom,
    disconnectFromRoom,
    startListening,
    stopListening,
    isConnected,
    isProcessing,
    response,
  };
};