import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        nexus: {
          bg: "#08080D",
          secondary: "#10101A",
          card: "#151521",
          primary: "#A855F7",
          purple: "#7C3AED",
          highlight: "#C084FC",
          text: "#F5F3FF",
          muted: "#9693A7",
          border: "#29263A",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        glass: "0 8px 32px rgba(0, 0, 0, 0.45)",
        neon: "0 0 20px rgba(168, 85, 247, 0.18)",
      },
    },
  },
  plugins: [],
};

export default config;
