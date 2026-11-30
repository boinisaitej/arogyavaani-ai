/**
 * 16kHz Mono PCM WAV recorder with automatic end-of-utterance detection
 * and configurable idle timeout (default 40s silence -> auto turn off)
 * for Sarvam AI Saaras STT compatibility across modern browsers.
 */
export interface WavRecordingSession {
  stop: (emitIfSpoken?: boolean) => void;
}

export interface WavRecorderOptions {
  silenceAfterSpeechMs?: number;
  idleTimeoutMs?: number;
  maxUtteranceMs?: number;
  onTick?: (info: {
    spokeOnce: boolean;
    remainingIdleSeconds: number;
    elapsedSeconds: number;
  }) => void;
  onTimeout?: () => void;
  onSpeechDetected?: () => void;
}

function encodeWav(samples: Float32Array, sampleRate: number): Blob {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);

  const writeStr = (offset: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(offset + i, s.charCodeAt(i));
  };

  writeStr(0, 'RIFF');
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, 'data');
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i++) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
    offset += 2;
  }

  return new Blob([view], { type: 'audio/wav' });
}

function downsampleBuffer(input: Float32Array, inRate: number, outRate: number): Float32Array {
  if (outRate >= inRate) return input;
  const ratio = inRate / outRate;
  const newLen = Math.round(input.length / ratio);
  const result = new Float32Array(newLen);
  let offsetResult = 0;
  let offsetBuffer = 0;
  while (offsetResult < result.length) {
    const nextOffsetBuffer = Math.round((offsetResult + 1) * ratio);
    let accum = 0;
    let count = 0;
    for (let i = offsetBuffer; i < nextOffsetBuffer && i < input.length; i++) {
      accum += input[i];
      count++;
    }
    result[offsetResult] = count > 0 ? accum / count : 0;
    offsetResult++;
    offsetBuffer = nextOffsetBuffer;
  }
  return result;
}

export async function startWavRecorder(
  onComplete: (wavBlob: Blob) => void,
  onError: (msg: string) => void,
  options?: WavRecorderOptions
): Promise<WavRecordingSession | null> {
  if (!navigator.mediaDevices?.getUserMedia) {
    onError('Microphone access is not supported in this browser.');
    return null;
  }

  const silenceAfterSpeechMs = options?.silenceAfterSpeechMs ?? 2000;
  const idleTimeoutMs = options?.idleTimeoutMs ?? 40000;
  const maxUtteranceMs = options?.maxUtteranceMs ?? 40000;

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    const audioCtx = new AudioCtx();
    const source = audioCtx.createMediaStreamSource(stream);
    const processor = audioCtx.createScriptProcessor(4096, 1, 1);

    const chunks: Float32Array[] = [];
    const startedAt = Date.now();
    let lastVoiceAt = 0;
    let spokeOnce = false;
    let lastTickSec = -1;
    let finished = false;

    const finalize = (reason: 'complete' | 'timeout' | 'manual', emitIfSpoken = true) => {
      if (finished) return;
      finished = true;
      processor.disconnect();
      source.disconnect();
      stream.getTracks().forEach((t) => t.stop());
      const inputRate = audioCtx.sampleRate;
      audioCtx.close().catch(() => {});

      if (reason === 'timeout') {
        options?.onTimeout?.();
        return;
      }
      if (reason === 'manual' && (!emitIfSpoken || !spokeOnce)) {
        return;
      }

      const totalLen = chunks.reduce((acc, c) => acc + c.length, 0);
      if (totalLen === 0) return;
      const merged = new Float32Array(totalLen);
      let pos = 0;
      for (const c of chunks) {
        merged.set(c, pos);
        pos += c.length;
      }
      const downsampled = downsampleBuffer(merged, inputRate, 16000);
      onComplete(encodeWav(downsampled, 16000));
    };

    processor.onaudioprocess = (e) => {
      if (finished) return;
      const now = Date.now();
      const data = e.inputBuffer.getChannelData(0);
      chunks.push(new Float32Array(data));

      let sum = 0;
      for (let i = 0; i < data.length; i++) sum += data[i] * data[i];
      const rms = Math.sqrt(sum / data.length);

      if (rms > 0.012) {
        if (!spokeOnce) {
          options?.onSpeechDetected?.();
        }
        spokeOnce = true;
        lastVoiceAt = now;
      }

      const elapsedMs = now - startedAt;
      const remainingIdleSeconds = Math.max(0, Math.ceil((idleTimeoutMs - elapsedMs) / 1000));
      const elapsedSec = Math.floor(elapsedMs / 1000);

      if (elapsedSec !== lastTickSec) {
        lastTickSec = elapsedSec;
        options?.onTick?.({ spokeOnce, remainingIdleSeconds, elapsedSeconds: elapsedSec });
      }

      if (!spokeOnce) {
        if (elapsedMs >= idleTimeoutMs) {
          finalize('timeout', false);
        }
      } else {
        if (now - lastVoiceAt >= silenceAfterSpeechMs || elapsedMs >= maxUtteranceMs) {
          finalize('complete', true);
        }
      }
    };

    source.connect(processor);
    processor.connect(audioCtx.destination);

    return { stop: (emitIfSpoken = false) => finalize('manual', emitIfSpoken) };
  } catch {
    onError('Microphone permission denied. Allow mic access or type below.');
    return null;
  }
}
