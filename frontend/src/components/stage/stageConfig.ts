export type CharacterRole = "hero" | "side-a" | "side-b";

export type CharacterConfig = {
  role: CharacterRole;
  ariaLabel: string;
  charColor: string;
  cssVars: Record<string, string>;
};

export const stageCharacters: CharacterConfig[] = [
  {
    role: "hero",
    ariaLabel: "主角角色",
    charColor: "#60a5fa",
    cssVars: {
      "--x": "52%",
      "--y": "58%",
      "--scale": "1.06",
      "--z": "3",
      "--depth": "1.25",
      "--floatAmp": "10px",
      "--floatDur": "6.6s",
      "--floatDelay": "-0.9s",
      "--pulseDelay": "-0.6s",
      "--charShadow": "0 26px 54px rgba(2,6,23,.55)"
    }
  },
  {
    role: "side-a",
    ariaLabel: "配角角色 A",
    charColor: "#a78bfa",
    cssVars: {
      "--x": "66%",
      "--y": "30%",
      "--scale": "0.86",
      "--z": "2",
      "--depth": "0.95",
      "--floatAmp": "12px",
      "--floatDur": "5.9s",
      "--floatDelay": "-1.7s",
      "--pulseDelay": "-1.8s",
      "--charShadow": "0 20px 44px rgba(2,6,23,.46)"
    }
  },
  {
    role: "side-b",
    ariaLabel: "配角角色 B",
    charColor: "#34d399",
    cssVars: {
      "--x": "28%",
      "--y": "68%",
      "--scale": "0.92",
      "--z": "1",
      "--fx": "saturate(.92) blur(.25px)",
      "--depth": "0.75",
      "--floatAmp": "14px",
      "--floatDur": "5.4s",
      "--floatDelay": "-2.1s",
      "--pulseDelay": "-2.7s",
      "--charShadow": "0 18px 40px rgba(2,6,23,.40)"
    }
  }
];

export const eyeTrackingConfig = {
  followEase: 0.10,
  sensitivity: 0.14,
  pupilMargin: 8
};

export const blinkConfig = {
  minDelayMs: 1800,
  maxDelayMs: 5200,
  closeMs: 160
};

