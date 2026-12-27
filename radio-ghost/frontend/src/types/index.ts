export type StationType =
  | 'lost-frequency'
  | 'midnight-archives'
  | 'seance-hour'
  | 'dia-de-los-muertos'
  | 'haunted-terminal';

export interface Station {
  id: StationType;
  name: string;
  frequency: string;
  description: string;
  theme: {
    primary: string;
    secondary: string;
    accent: string;
  };
}

export interface BroadcastSegment {
  id: number;
  narration: string;
  speaker: string;
  emotion: string;
  audio_effect: string;
  duration_estimate: number;
}

export interface Broadcast {
  id: number;
  title: string;
  station: StationType;
  frequency: string;
  script: BroadcastSegment[];
  duration: number;
  genre: string;
  completed: boolean;
  story_state: Record<string, any>;
  created_at: string;
}

export interface AIStatus {
  connected: boolean;
  model: string;
  models: string[];
}

export interface Settings {
  ollamaUrl: string;
  selectedModel: string;
  ttsVoice: string;
  playbackSpeed: number;
  narrationVolume: number;
  ambientVolume: number;
  staticIntensity: number;
  darkMode: boolean;
  reducedMotion: boolean;
}