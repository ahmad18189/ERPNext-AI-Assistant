/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#141414",
          light: "#1b1b1b",
          card: "#202020",
          elevated: "#262626",
        },
        accent: {
          DEFAULT: "#6e8cff",
          hover: "#7d99ff",
          muted: "#9fb2ff",
          soft: "#3f4f8f",
        },
        border: {
          DEFAULT: "#303030",
          strong: "#3f3f46",
        },
        success: "#10b981",
        warning: "#f59e0b",
        danger: "#ef4444",
      },
    },
  },
  plugins: [],
};
