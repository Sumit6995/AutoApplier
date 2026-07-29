/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0b0f14",
          900: "#111821",
          800: "#1a2332",
          700: "#243044",
        },
        accent: {
          DEFAULT: "#3dd6c6",
          dim: "#2a9d8f",
          soft: "#1b3a36",
        },
        warn: "#f4a261",
        danger: "#e76f51",
      },
      fontFamily: {
        display: ["\"Sora\"", "system-ui", "sans-serif"],
        body: ["\"IBM Plex Sans\"", "system-ui", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 40px rgba(61, 214, 198, 0.12)",
      },
    },
  },
  plugins: [],
};
