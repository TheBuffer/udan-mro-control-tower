import { useState, useRef, useEffect } from 'react';
import { bedrockService } from '../services/bedrock';
import './AICopilotChat.css';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

export default function AICopilotChat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: 'Hello! I\'m your UDAN MRO Maintenance Assistant. I can help you with:\n\n• Aircraft status and health checks\n• Component diagnosis and ATA codes\n• Degradation predictions and RUL estimates\n• Dispatch recommendations\n• Maintenance log generation\n\nWhat would you like to know?',
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session-${Date.now()}`);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      // Check if Bedrock is configured
      if (!bedrockService.isConfigured()) {
        throw new Error('Bedrock Agent proxy not available. Please ensure the backend API is deployed.');
      }

      // Send message to Bedrock Agent
      const response = await bedrockService.sendMessage(input, sessionId);

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Sorry, I encountered an error: ${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease ensure the backend API is deployed and accessible.`,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const suggestedQueries = [
    'What is the status of VT-PPS?',
    'Show me aircraft with high risk scores',
    'Generate maintenance log for VT-PPS',
    'Which aircraft need maintenance?',
  ];

  const handleSuggestedQuery = (query: string) => {
    setInput(query);
  };

  return (
    <div className="ai-copilot-chat">
      <div className="chat-header">
        <div className="header-content">
          <div className="ai-icon">🔧</div>
          <div>
            <h3>Maintenance Assistant</h3>
            <p className="status">
              <span className="status-dot"></span>
              {bedrockService.isConfigured() ? 'Online' : 'Not Configured'}
            </p>
          </div>
        </div>
      </div>

      <div className="chat-messages">
        {messages.map((message) => (
          <div key={message.id} className={`message ${message.role}`}>
            <div className="message-content">
              <div className="message-text">{message.content}</div>
              <div className="message-time">
                {message.timestamp.toLocaleTimeString([], { 
                  hour: '2-digit', 
                  minute: '2-digit' 
                })}
              </div>
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="message assistant">
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {messages.length === 1 && (
        <div className="suggested-queries">
          <p className="suggested-label">Try asking:</p>
          {suggestedQueries.map((query, index) => (
            <button
              key={index}
              className="suggested-query"
              onClick={() => handleSuggestedQuery(query)}
            >
              {query}
            </button>
          ))}
        </div>
      )}

      <div className="chat-input-container">
        <textarea
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about aircraft status, maintenance, or dispatch..."
          rows={2}
          disabled={isLoading}
        />
        <button
          className="send-button"
          onClick={handleSend}
          disabled={!input.trim() || isLoading}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
      </div>
    </div>
  );
}
