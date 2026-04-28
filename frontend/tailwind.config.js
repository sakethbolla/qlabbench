/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      colors: {
        bench: {
          bg: "#0b0d10",
          panel: "#13171c",
          border: "#1f262e",
          accent: "#7dd3fc",
          warn: "#fbbf24",
          ok: "#86efac",
        },
      },
    },
  },
  plugins: [],
};
