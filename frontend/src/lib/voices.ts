const FEMALE_VOICES = new Set([
  "Zephyr",
  "Kore",
  "Leda",
  "Aoede",
  "Callirrhoe",
  "Autonoe",
  "Despina",
  "Erinome",
  "Laomedeia",
  "Achernar",
  "Gacrux",
  "Pulcherrima",
  "Vindemiatrix",
  "Sulafat",
]);

export type VoiceOption = {
  value: string;
  label: string;
  disabled: boolean;
};

export function voiceGender(voice: string): "female" | "male" {
  return FEMALE_VOICES.has(voice) ? "female" : "male";
}

export function voiceOptions(voices: string[], takenByOthers: string[]): VoiceOption[] {
  const taken = new Set(takenByOthers);
  return [...voices]
    .sort((a, b) => voiceGender(a).localeCompare(voiceGender(b)) || a.localeCompare(b))
    .map((voice) => ({
      value: voice,
      label: `${voice} (${voiceGender(voice)}${taken.has(voice) ? ", in use" : ""})`,
      disabled: taken.has(voice),
    }));
}
