import { AbsoluteFill, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { SAFE_TOP, WIDTH, theme } from "../theme";

const fonts = `
@font-face { font-family: "Bungee"; src: url(${staticFile("fonts/Bungee-Regular.ttf")}); }
@font-face { font-family: "Be Vietnam Pro"; src: url(${staticFile("fonts/BeVietnamPro-Black.ttf")}); }`;

// The wireframe case: each stroke draws itself, one after another.
const PATHS = [
  "M10 5 H90 V155 H10 Z", "M10 30 H90", "M25 50 H75 V90 H25 Z",
  "M25 105 H50 V140 H25 Z", "M60 105 H75 V140 H60 Z",
];

export const Intro: React.FC<{ title: string; subtitle: string }> = ({ title, subtitle }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const rise = (delay: number) => {
    const p = spring({ frame: frame - delay, fps, config: { damping: 16, stiffness: 120 } });
    return { opacity: p, transform: `translateY(${(1 - p) * 60}px)` };
  };
  const drift = interpolate(frame, [0, durationInFrames], [0, 160]);
  const scale = interpolate(frame, [0, durationInFrames], [0.92, 1.05]);
  const size = 340;

  return (
    <AbsoluteFill style={{ background: theme.bg, fontFamily: theme.body, color: theme.text }}>
      <style>{fonts}</style>
      {/* four layers: grid drifting upward, glow, the case, the text */}
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${theme.line}22 2px, transparent 2px), linear-gradient(90deg, ${theme.line}22 2px, transparent 2px)`,
          backgroundSize: "90px 90px",
          backgroundPosition: `0 ${-drift}px`,
        }}
      />
      <AbsoluteFill style={{ background: `radial-gradient(60% 40% at 50% 38%, ${theme.accent}40, transparent 70%)` }} />
      <svg
        width={size} height={size * 1.6} viewBox="0 0 100 160" fill="none"
        stroke={theme.line} strokeWidth={2.5}
        style={{ position: "absolute", left: WIDTH / 2 - size / 2, top: SAFE_TOP + 40, transform: `scale(${scale})`,
          filter: `drop-shadow(0 0 18px ${theme.accent}99)` }}
      >
        {PATHS.map((d, i) => (
          <path key={i} d={d} pathLength={1} strokeDasharray={1}
            strokeDashoffset={interpolate(frame, [i * 4, i * 4 + 22], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
        ))}
        <circle cx="50" cy="18" r="6" pathLength={1} strokeDasharray={1}
          strokeDashoffset={interpolate(frame, [20, 42], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </svg>
      <div style={{ position: "absolute", top: SAFE_TOP + 640, width: WIDTH, textAlign: "center", fontFamily: theme.display,
        fontSize: 130, textShadow: `0 0 30px ${theme.accent}`, ...rise(15) }}>{title}</div>
      <div style={{ position: "absolute", top: SAFE_TOP + 800, width: WIDTH, textAlign: "center", fontFamily: theme.display,
        fontSize: 70, color: theme.accent, ...rise(22) }}>{subtitle}</div>
    </AbsoluteFill>
  );
};
