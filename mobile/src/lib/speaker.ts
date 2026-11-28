import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import { abs } from './api';

let current: ReturnType<typeof createAudioPlayer> | null = null;

/** Play a backend audio URL (Edge TTS mp3). onEnd fires when it finishes or is replaced/stopped. */
export async function playUrl(url?: string | null, onEnd?: () => void) {
  const u = abs(url);
  if (!u) return;
  try {
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
    stopAudio();
    const pl = createAudioPlayer(u);
    current = pl;
    if (onEnd) {
      pl.addListener('playbackStatusUpdate', (st: any) => { if (st?.didJustFinish) onEnd(); });
    }
    pl.play();
  } catch {
    onEnd?.();
  }
}

export function stopAudio() {
  try { current?.pause(); current?.release(); } catch {}
  current = null;
}
