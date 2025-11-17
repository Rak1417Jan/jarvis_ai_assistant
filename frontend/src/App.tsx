import React, { useState, useEffect, useRef } from 'react';
import { Room } from 'livekit-client';
import { useNavigate } from 'react-router-dom';
import { useVoiceAssistant } from './hooks/useVoiceAssistant';
import { Button, Container, TextField, Typography, Box } from '@mui/material';
import MicIcon from '@mui/icons-material/Mic';
import MicOffIcon from '@mui/icons-material/MicOff';

const App = () => {
  const [roomName, setRoomName] = useState('voice-assistant-room');
  const [userName, setUserName] = useState(`user-${Math.floor(Math.random() * 1000)}`);
  const [isConnected, setIsConnected] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [conversation, setConversation] = useState<Array<{role: string, content: string}>>([]);
  
  const { 
    connectToRoom, 
    disconnectFromRoom, 
    startListening, 
    stopListening,
    response,
    isProcessing
  } = useVoiceAssistant();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [conversation]);

  useEffect(() => {
    if (response) {
      setConversation(prev => [...prev, { role: 'assistant', content: response }]);
    }
  }, [response]);

  const handleConnect = async () => {
    try {
      await connectToRoom(roomName, userName);
      setIsConnected(true);
    } catch (error) {
      console.error('Failed to connect:', error);
      alert('Failed to connect to the voice assistant. Please try again.');
    }
  };

  const handleDisconnect = () => {
    stopListening();
    disconnectFromRoom();
    setIsConnected(false);
    setIsListening(false);
  };

  const toggleListening = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening((transcript) => {
        setConversation(prev => [...prev, { role: 'user', content: transcript }]);
      });
    }
    setIsListening(!isListening);
  };

  return (
    <Container maxWidth="md" sx={{ py: 4 }}>
      <Typography variant="h4" component="h1" gutterBottom>
        Voice Assistant
      </Typography>
      
      {!isConnected ? (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 400, margin: '0 auto' }}>
          <TextField
            label="Room Name"
            value={roomName}
            onChange={(e) => setRoomName(e.target.value)}
            fullWidth
          />
          <TextField
            label="Your Name"
            value={userName}
            onChange={(e) => setUserName(e.target.value)}
            fullWidth
          />
          <Button 
            variant="contained" 
            color="primary" 
            onClick={handleConnect}
            disabled={!roomName || !userName}
          >
            Connect
          </Button>
        </Box>
      ) : (
        <>
          <Box sx={{ 
            backgroundColor: '#f5f5f5', 
            borderRadius: 2, 
            p: 2, 
            mb: 2,
            height: '60vh',
            overflowY: 'auto'
          }}>
            {conversation.map((msg, index) => (
              <Box 
                key={index} 
                sx={{ 
                  textAlign: msg.role === 'user' ? 'right' : 'left',
                  mb: 1
                }}
              >
                <Box 
                  sx={{
                    display: 'inline-block',
                    p: 1.5,
                    borderRadius: 2,
                    backgroundColor: msg.role === 'user' ? '#e3f2fd' : '#f1f1f1',
                    maxWidth: '80%',
                    textAlign: 'left'
                  }}
                >
                  <Typography variant="body1">{msg.content}</Typography>
                </Box>
              </Box>
            ))}
            {isProcessing && (
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, p: 1 }}>
                <Box sx={{ 
                  width: 8, 
                  height: 8, 
                  borderRadius: '50%', 
                  backgroundColor: '#666',
                  animation: 'pulse 1.5s infinite',
                  '@keyframes pulse': {
                    '0%': { opacity: 0.3 },
                    '50%': { opacity: 1 },
                    '100%': { opacity: 0.3 },
                  }
                }} />
                <Typography variant="body2" color="textSecondary">
                  Assistant is thinking...
                </Typography>
              </Box>
            )}
            <div ref={messagesEndRef} />
          </Box>
          
          <Box sx={{ display: 'flex', justifyContent: 'center', gap: 2 }}>
            <Button
              variant="contained"
              color={isListening ? 'secondary' : 'primary'}
              startIcon={isListening ? <MicOffIcon /> : <MicIcon />}
              onClick={toggleListening}
              disabled={isProcessing}
              sx={{ borderRadius: '50%', width: 64, height: 64 }}
            />
            <Button 
              variant="outlined" 
              color="error" 
              onClick={handleDisconnect}
            >
              Disconnect
            </Button>
          </Box>
        </>
      )}
    </Container>
  );
};

export default App;
