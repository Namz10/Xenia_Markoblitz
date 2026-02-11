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
        background: "#050505",
        foreground: "#FFFFFF",
        primary: {
          DEFAULT: "#FFFFFF",
          foreground: "#050505",
        },
        secondary: {
          DEFAULT: "#525252",
          foreground: "#FFFFFF",
        },
        accent: {
          DEFAULT: "#E0F2FE",
          foreground: "#050505",
        },
        muted: {
          DEFAULT: "#0F0F0F",
          foreground: "#737373",
        },
        card: {
          DEFAULT: "#080808",
          foreground: "#FFFFFF",
        },
        border: "rgba(255, 255, 255, 0.1)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      letterSpacing: {
        tighter: "-0.05em",
        widest: "0.25em",
      },
    },
  },
  plugins: [],
}
