import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';
const BEDROCK_ENDPOINT = `${API_BASE_URL}/bedrock/chat`;

export interface BedrockMessage {
  role: 'user' | 'assistant';
  content: string;
}

export const bedrockService = {
  async sendMessage(message: string, sessionId: string): Promise<string> {
    try {
      const response = await axios.post(BEDROCK_ENDPOINT, {
        message,
        sessionId,
      }, {
        headers: {
          'Content-Type': 'application/json',
        },
        timeout: 60000, // 60 second timeout
      });

      return response.data.response || 'No response from agent';
    } catch (error) {
      console.error('Error invoking Bedrock Agent:', error);
      
      if (axios.isAxiosError(error)) {
        const errorMessage = error.response?.data?.error || error.message;
        throw new Error(`Failed to get response from AI: ${errorMessage}`);
      }
      
      throw new Error(`Failed to get response from AI: ${error instanceof Error ? error.message : 'Unknown error'}`);
    }
  },

  isConfigured(): boolean {
    // Always return true since we're using the backend proxy
    return true;
  },
};
