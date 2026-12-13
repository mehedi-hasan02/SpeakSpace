import path from "node:path";

export const LEARNER_WAV = path.resolve(process.cwd(), "test-results", "e2e-learner.wav");
export const KOKORO_URL = process.env.E2E_KOKORO_URL ?? "http://127.0.0.1:8880";
export const API_URL = process.env.E2E_API_URL ?? "http://localhost:8001/api/v1";
