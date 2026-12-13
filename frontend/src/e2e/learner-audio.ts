export const SAMPLE_RATE = 24000;

export const LEARNER_LINES = [
  "Hi everyone, I am Rahim. I works as a backend developer in a small software company.",
  "Right now we is building a payment service, and the hardest part for me is the testing.",
  "I think my team should write more tests, but we don't have enough time before every release.",
  "In the future I want to learn more about system design, because it is very interesting for me.",
];

export const OPENING_SILENCE_SECONDS = 15;
export const SILENCE_AFTER_LINE_SECONDS = 17;

export function silence(seconds: number, sampleRate = SAMPLE_RATE): Buffer {
  return Buffer.alloc(Math.round(seconds * sampleRate) * 2);
}

export function wavFromPcm(pcm: Buffer, sampleRate = SAMPLE_RATE): Buffer {
  const header = Buffer.alloc(44);
  header.write("RIFF", 0);
  header.writeUInt32LE(36 + pcm.length, 4);
  header.write("WAVE", 8);
  header.write("fmt ", 12);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(1, 22);
  header.writeUInt32LE(sampleRate, 24);
  header.writeUInt32LE(sampleRate * 2, 28);
  header.writeUInt16LE(2, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([header, pcm]);
}

async function speak(kokoroUrl: string, text: string): Promise<Buffer> {
  const response = await fetch(`${kokoroUrl}/v1/audio/speech`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input: text, voice: "bm_george", response_format: "pcm" }),
  });
  if (!response.ok) {
    throw new Error(`Kokoro returned ${response.status} for a learner line.`);
  }
  return Buffer.from(await response.arrayBuffer());
}

export async function buildLearnerAudio(kokoroUrl: string): Promise<Buffer> {
  const parts = [silence(OPENING_SILENCE_SECONDS)];
  for (const line of LEARNER_LINES) {
    parts.push(await speak(kokoroUrl, line), silence(SILENCE_AFTER_LINE_SECONDS));
  }
  return wavFromPcm(Buffer.concat(parts));
}
