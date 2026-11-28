import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import { abs } from './api';

let current: ReturnType<typeof createAudioPlayer> | null = null;

/** Play a backend audio URL (Edge TTS mp3). */
export async function playUrl(url?: string | null) {
  const u = abs(url);
  if (!u) return;
  try {
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
    current?.release();
    current = createAudioPlayer(u);
    current.play();
  } catch {}
}
