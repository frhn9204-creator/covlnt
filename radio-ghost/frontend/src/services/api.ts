import { Broadcast, Settings, AIStatus } from '../types';

const API_BASE = 'http://localhost:8000/api';

export const api = {
  // AI endpoints
  async checkAIStatus(): Promise<AIStatus> {
    const response = await fetch(`${API_BASE}/ai/status`);
    if (!response.ok) throw new Error('Failed to check AI status');
    return response.json();
  },

  async getAIModels(): Promise<string[]> {
    const response = await fetch(`${API_BASE}/ai/models`);
    if (!response.ok) throw new Error('Failed to get AI models');
    const data = await response.json();
    return data.models;
  },

  // Broadcast endpoints
  async generateBroadcast(stationId: string): Promise<Broadcast> {
    const response = await fetch(`${API_BASE}/broadcast/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        station_id: stationId,
        era: '1920s',
        genre: 'supernatural mystery',
        language: 'English',
        duration_minutes: 3,
        horror_intensity: 3
      })
    });

    if (!response.ok) throw new Error('Failed to generate broadcast');
    return response.json();
  },

  async getBroadcasts(): Promise<Broadcast[]> {
    const response = await fetch(`${API_BASE}/broadcast`);
    if (!response.ok) throw new Error('Failed to get broadcasts');
    return response.json();
  },

  async deleteBroadcast(id: number): Promise<void> {
    const response = await fetch(`${API_BASE}/broadcast/${id}`, {
      method: 'DELETE',
    });
    if (!response.ok) throw new Error('Failed to delete broadcast');
  },

  // Settings endpoints
  async getSettings(): Promise<Settings> {
    const response = await fetch(`${API_BASE}/settings`);
    if (!response.ok) throw new Error('Failed to get settings');
    return response.json();
  },

  async updateSettings(settings: Partial<Settings>): Promise<Settings> {
    const response = await fetch(`${API_BASE}/settings`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(settings)
    });

    if (!response.ok) throw new Error('Failed to update settings');
    return response.json();
  }
};