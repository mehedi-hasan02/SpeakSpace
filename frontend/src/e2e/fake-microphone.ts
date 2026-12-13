import type { BrowserContext } from "@playwright/test";

const LEARNER_AUDIO_PATH = "/__e2e__/learner.wav";

export async function useLearnerAudioAsMicrophone(
  context: BrowserContext,
  wavPath: string,
): Promise<void> {
  await context.route(`**${LEARNER_AUDIO_PATH}`, (route) =>
    route.fulfill({ path: wavPath, contentType: "audio/wav" }),
  );
  await context.addInitScript((audioPath: string) => {
    const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (constraints) => {
      if (!constraints?.audio || constraints.video) {
        return original(constraints);
      }
      const audio = new AudioContext();
      await audio.resume();
      const destination = audio.createMediaStreamDestination();
      const response = await fetch(audioPath);
      const source = audio.createBufferSource();
      source.buffer = await audio.decodeAudioData(await response.arrayBuffer());
      source.connect(destination);
      source.start();
      return destination.stream;
    };
  }, LEARNER_AUDIO_PATH);
}
