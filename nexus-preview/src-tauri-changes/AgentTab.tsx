// nexus-preview/src-tauri-changes/AgentTab.tsx
// Proposed React Component for NEXUS Desktop App Frontend

import React, { useState } from 'react';
import { invoke } from '@tauri-apps/api/tauri';

interface Message {
  sender: 'user' | 'overseer';
  text: string;
  timestamp: string;
}

export const AgentTab: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      sender: 'overseer',
      text: 'Hello! I am your OpenClaw Overseer. Monitoring `nexus.db` tasks, news, and calendar.',
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMsg: Message = {
      sender: 'user',
      text: input,
      timestamp: new Date().toLocaleTimeString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      // Calls Tauri Rust backend command `send_agent_task`
      const replyText = await invoke<string>('send_agent_task', { prompt: userMsg.text });
      setMessages((prev) => [
        ...prev,
        {
          sender: 'overseer',
          text: replyText,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          sender: 'overseer',
          text: `Error connecting to Overseer: ${err}`,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full p-6 bg-zinc-950 text-zinc-100 font-sans">
      <div className="flex items-center justify-between pb-4 border-b border-zinc-800">
        <div>
          <h2 className="text-xl font-bold text-purple-400">🤖 Agent Overseer</h2>
          <p className="text-xs text-zinc-400">Connected to OpenClaw A2A Gateway</p>
        </div>
        <span className="px-3 py-1 text-xs bg-emerald-950 text-emerald-400 border border-emerald-800 rounded-full">
          Live Sync Active
        </span>
      </div>

      <div className="flex-1 overflow-y-auto my-4 space-y-4">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`p-4 rounded-xl max-w-xl text-sm ${
              m.sender === 'user'
                ? 'ml-auto bg-purple-600 text-white'
                : 'bg-zinc-900 border border-zinc-800 text-zinc-200'
            }`}
          >
            <div className="text-[10px] text-zinc-400 mb-1">
              {m.sender === 'user' ? 'Consumer' : 'Overseer Agent'} · {m.timestamp}
            </div>
            <div>{m.text}</div>
          </div>
        ))}
      </div>

      <div className="flex gap-2 pt-2 border-t border-zinc-800">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Ask Overseer Agent to review tasks or plan work..."
          className="flex-1 px-4 py-2 bg-zinc-900 border border-zinc-800 rounded-lg focus:outline-none focus:border-purple-500 text-sm"
        />
        <button
          onClick={handleSend}
          disabled={loading}
          className="px-5 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-semibold text-sm transition"
        >
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
};
