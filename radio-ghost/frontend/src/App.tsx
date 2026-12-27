import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Radio, Sparkles, History, Settings as SettingsIcon, Trash2, Loader2, Volume2, Zap } from 'lucide-react';
import { api } from './services/api';
import type { Broadcast, StationType } from './types';

const STATIONS: { id: StationType; name: string; frequency: string; tagline: string; accent: string }[] = [
  { id: 'lost-frequency', name: 'The Lost Frequency', frequency: '104.7 FM', tagline: 'Broadcasts from a town that no longer exists', accent: 'from-indigo-950 to-slate-900' },
  { id: 'midnight-archives', name: 'The Midnight Archives', frequency: '88.3 AM', tagline: 'Recordings nobody remembers making', accent: 'from-slate-950 to-violet-950' },
  { id: 'seance-hour', name: 'The Séance Hour', frequency: '66.6 FM', tagline: 'Live call-in show. The dead are holding', accent: 'from-purple-950 to-zinc-900' },
  { id: 'dia-de-los-muertos', name: 'Día de los Muertos Radio', frequency: '91.3 FM', tagline: 'Marigolds on the dial, voices on the wire', accent: 'from-rose-950 to-orange-950' },
  { id: 'haunted-terminal', name: 'The Haunted Terminal', frequency: '404 AM', tagline: 'A broadcast from an abandoned system', accent: 'from-emerald-950 to-black' },
];

const ERAS = ['1920s', '1940s', '1970s', '1980s', 'Present Day', 'Near Future'];
const GENRES = ['supernatural mystery', 'cosmic horror', 'ghost story', 'found footage', 'small-town dread'];

export default function App() {
  const [station, setStation] = useState<StationType>('haunted-terminal');
  const [era, setEra] = useState(ERAS[4]);
  const [genre, setGenre] = useState(GENRES[0]);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [broadcasts, setBroadcasts] = useState<Broadcast[]>([]);
  const [current, setCurrent] = useState<Broadcast | null>(null);
  const [aiOk, setAiOk] = useState<boolean | null>(null);

  const loadHistory = () => {
    api.getBroadcasts().then(b => setBroadcasts(b)).catch(() => setBroadcasts([]));
  };

  useEffect(() => {
    loadHistory();
    api.checkAIStatus().then(s => setAiOk(s.connected)).catch(() => setAiOk(false));
  }, []);

  const generate = async () => {
    setGenerating(true); setError(null); setCurrent(null);
    try {
      const b = await api.generateBroadcast(stationId());
      setCurrent(b);
      loadHistory();
    } catch (e: any) {
      const t = String(e?.message || e);
      setError(t.includes('Failed to fetch') ? 'The AI backend is unreachable — is Ollama running?' : t);
    } finally {
      setGenerating(false);
    }
  };

  const stationId = () => station;
  const meta = STATIONS.find(s => s.id === station)!;

  const remove = async (id: number) => {
    try { await api.deleteBroadcast(id); setBroadcasts(bs => bs.filter(b => b.id !== id)); } catch (e) {}
  };

  return (
    <div className={`min-h-screen bg-gradient-to-b ${meta.accent} text-zinc-100 transition-colors duration-1000`}>
      <div className="max-w-3xl mx-auto px-5 py-10">
        {/* header */}
        <header className="flex items-center justify-between mb-10">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-white/10 border border-white/15 grid place-items-center">
              <Radio className="w-5 h-5 text-red-300" />
            </div>
            <div>
              <h1 className="font-serif text-2xl tracking-wide">Radio Ghost</h1>
              <p className="text-xs text-zinc-400 font-mono">AI-powered haunted broadcasts</p>
            </div>
          </div>
          <div className={`flex items-center gap-2 text-xs font-mono px-3 py-1.5 rounded-full border ${aiOk === null ? 'border-zinc-700 text-zinc-500' : aiOk ? 'border-emerald-800 text-emerald-400' : 'border-red-900 text-red-400'}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${aiOk ? 'bg-emerald-400' : 'bg-red-400'}`} />
            {aiOk === null ? 'checking AI…' : aiOk ? 'AI connected' : 'AI offline (Ollama)'}
          </div>
        </header>

        {/* station dial */}
        <section className="mb-10">
          <h2 className="text-xs uppercase tracking-[0.25em] text-zinc-500 mb-4 font-mono">Tune the dial</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            {STATIONS.map(s => (
              <button key={s.id} onClick={() => setStation(s.id)}
                className={`text-left p-4 rounded-xl border transition-all duration-300 ${station === s.id ? 'border-red-400/60 bg-white/10 scale-[1.02]' : 'border-white/10 bg-white/5 hover:bg-white/10'}`}>
                <div className="flex items-center justify-between">
                  <span className="font-serif text-lg">{s.name}</span>
                  <span className="font-mono text-xs text-red-300">{s.frequency}</span>
                </div>
                <p className="text-xs text-zinc-400 mt-1">{s.tagline}</p>
              </button>
            ))}
          </div>
        </section>

        {/* generator */}
        <section className="mb-10 p-5 rounded-xl bg-black/40 border border-white/10">
          <h2 className="text-xs uppercase tracking-[0.25em] text-zinc-500 mb-4 font-mono">Broadcast parameters</h2>
          <div className="grid sm:grid-cols-3 gap-3 mb-4">
            <label className="text-xs text-zinc-400">Era
              <select value={era} onChange={e => setEra(e.target.value)} className="mt-1 w-full bg-black/50 border border-white/10 rounded-lg px-3 py-2 text-sm text-zinc-200">
                {ERAS.map(e2 => <option key={e2}>{e2}</option>)}
              </select>
            </label>
            <label className="text-xs text-zinc-400">Genre
              <select value={genre} onChange={e => setGenre(e.target.value)} className="mt-1 w-full bg-black/50 border border-white/10 rounded-lg px-3 py-2 text-sm text-zinc-200">
                {GENRES.map(g => <option key={g}>{g}</option>)}
              </select>
            </label>
            <div className="flex items-end">
              <button onClick={generate} disabled={generating}
                className="w-full h-[38px] rounded-lg bg-red-900/80 hover:bg-red-800 border border-red-700/60 font-medium text-sm flex items-center justify-center gap-2 disabled:opacity-50">
                {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                {generating ? 'Summoning…' : 'Generate broadcast'}
              </button>
            </div>
          </div>
          {error && <p className="text-sm text-red-400 bg-red-950/40 border border-red-900/50 rounded-lg px-3 py-2">{error}</p>}
        </section>

        {/* current broadcast */}
        <AnimatePresence>
          {current && (
            <motion.section initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} className="mb-10">
              <h2 className="font-serif text-2xl mb-1">{current.title}</h2>
              <p className="font-mono text-xs text-red-300 mb-4">{current.frequency} · {current.genre} · {current.duration} min</p>
              <div className="space-y-4">
                {current.script.map((seg, i) => (
                  <div key={i} className="p-4 rounded-lg bg-black/40 border border-white/10">
                    <div className="flex items-center gap-2 mb-2 text-xs font-mono text-zinc-400">
                      <Volume2 className="w-3 h-3" /> {seg.speaker} · {seg.emotion}
                    </div>
                    <p className="text-sm leading-relaxed text-zinc-200">{seg.narration}</p>
                  </div>
                ))}
              </div>
            </motion.section>
          )}
        </AnimatePresence>

        {/* history */}
        {broadcasts.length > 0 && (
          <section>
            <h2 className="text-xs uppercase tracking-[0.25em] text-zinc-500 mb-4 font-mono flex items-center gap-2">
              <History className="w-3.5 h-3.5" /> Archive
            </h2>
            <div className="space-y-2">
              {broadcasts.map(b => (
                <div key={b.id} className="flex items-center justify-between p-3 rounded-lg bg-black/30 border border-white/5">
                  <button className="text-left flex-1 min-w-0" onClick={() => { setCurrent(b); window.scrollTo({ top: 0, behavior: 'smooth' }); }}>
                    <div className="text-sm truncate">{b.title}</div>
                    <div className="text-xs text-zinc-500 font-mono">{b.frequency} · {new Date(b.created_at).toLocaleDateString()}</div>
                  </button>
                  <button onClick={() => remove(b.id)} className="text-zinc-600 hover:text-red-400 p-1"><Trash2 className="w-4 h-4" /></button>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
