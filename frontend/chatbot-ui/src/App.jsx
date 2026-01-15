import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const App = () => {
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [isChatActive, setIsChatActive] = useState(true);
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const chatContainerRef = useRef(null);

  // chat automatically scrolls down to show the new message
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [chatHistory]);

  useEffect(() => {
    if (!conversationId) {
      setConversationId(Date.now().toString());
    }
  }, [conversationId]);

  useEffect(() => {
  // Show welcome message when component first loads
  if (chatHistory.length === 0) {
    setChatHistory([
      {
        sender: 'ai',
        text: "Hi! Welcome to Study Buddy 👋 How are you feeling today on a scale of 1-5? (1 = struggling, 5 = great)"
      }
    ]);
  }
}, []);

  const sendMessage = async (event) => {
    event.preventDefault();

    if (message.trim() === '') return;

    setLoading(true);
    setChatHistory((prevHistory) => [
      ...prevHistory,
      { sender: 'user', text: message },
    ]);

    try {

      const now = new Date();
      const currentTime = now.toLocaleTimeString('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
      });
      const response = await fetch(`https://ai-study-buddy-krck.onrender.com/chat/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message,
          conversation_id: conversationId, // Send the conversation_id with the message
          current_time: currentTime,
        }),
      });

      if (!response.ok) {
        throw new Error('Error with API request');
      }

      const data = await response.json();
      setChatHistory((prevHistory) => [
        ...prevHistory,
        { sender: 'ai', text: data.response },
      ]);
      setMessage('');
    } catch (error) {
      console.error('Error:', error);
      setLoading(false);
    } finally {
      setLoading(false);
    }
  };

    const formatMessage = (text) => {
    
    const hasSchedule = text.includes('→') || text.includes('PM') || text.includes('AM');
    
    if (!hasSchedule) {
      return text;
    }

    const lines = text.split('\n');
    
    return (
      <div className="schedule-message">
        {lines.map((line, idx) => {
          const trimmedLine = line.trim();
          
          if (trimmedLine === '') {
            return <div key={idx} className="schedule-spacer"></div>;
          }
          
          if (trimmedLine.match(/[🍅☕🔥]/)) {
            return (
              <div key={idx} className="schedule-block">
                {trimmedLine}
              </div>
            );
          }
          
          return (
            <div key={idx} className="schedule-text">
              {trimmedLine}
            </div>
          );
        })}
      </div>
    );
  };

    return (
      <div className="app-root">
        <div className="chat-card">
        <div className="chat-header">
          <h1 className="chat-title">Study Buddy</h1>
        </div>
            <div
          ref={chatContainerRef}
          className="chat-messages"
        >
          {chatHistory.map((msg, index) => (
            <div
              key={index}
              className={`message-row ${msg.sender === 'user' ? 'message-row-user' : 'message-row-ai'}`}
            >
              <div className={`message-bubble ${msg.sender === 'user' ? 'bubble-user' : 'bubble-ai'}`}>
                {formatMessage(msg.text)}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message-row message-row-ai">
              <div className="message-bubble bubble-ai bubble-loading">
                AI is typing...
              </div>
            </div>
          )}
        </div>
            {isChatActive && (
          <form onSubmit={sendMessage} className="chat-input-row">
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="chat-input"
              placeholder="Type your message..."
            />
            <button
              type="submit"
              className="chat-send-button"
              disabled={loading || !message.trim()}
            >
              Send
            </button>
          </form>
        )}
      </div>
    </div>
  );
};


export default App;