/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#000000", // Pure Black
        foreground: "#FFFFFF", // Pure White
        primary: {
          DEFAULT: "#FFFFFF", // White Primary
          foreground: "#000000",
        },
        secondary: {
          DEFAULT: "#525252", // Neutral 600
          foreground: "#FFFFFF",
        },
        accent: {
          DEFAULT: "#E0F2FE", // Faint Ice Blue (Sky 100)
          foreground: "#000000",
        },
        muted: {
          DEFAULT: "#0F0F0F", // Obsidian
          foreground: "#737373", // Neutral 500
        },
        card: {
          DEFAULT: "#050505",
          foreground: "#FFFFFF",
        },
        border: "rgba(255, 255, 255, 0.1)", // 10% Opacity
      },
      fontFamily: {
        sans: ["Inter", "Geist", "sans-serif"],
        mono: ["JetBrains Mono", "Geist Mono", "monospace"],
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      animation: {
        "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
      letterSpacing: {
        widest: '0.25em', // Boost tracking-widest
      }
    },
  },
  plugins: [],
}
