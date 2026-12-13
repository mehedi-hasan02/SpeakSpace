import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

import { buildLearnerAudio } from "./learner-audio";
import { API_URL, KOKORO_URL, LEARNER_WAV } from "./paths";

async function isHealthy(url: string): Promise<boolean> {
  try {
    return (await fetch(url)).ok;
  } catch {
    return false;
  }
}

async function expectHealthy(name: string, url: string, hint: string): Promise<void> {
  if (!(await isHealthy(url))) {
    throw new Error(`${name} is not reachable at ${url}. ${hint}`);
  }
}

export default async function globalSetup(): Promise<void> {
  await expectHealthy("The API", `${API_URL}/health`, "Start the stack with docker compose up -d.");
  await expectHealthy("Kokoro", `${KOKORO_URL}/health`, "Start it with ./kokoro/run.sh.");
  await mkdir(path.dirname(LEARNER_WAV), { recursive: true });
  await writeFile(LEARNER_WAV, await buildLearnerAudio(KOKORO_URL));
}
