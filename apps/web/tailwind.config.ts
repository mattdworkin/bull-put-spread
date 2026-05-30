import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17201c",
        panel: "#f7f8f5",
        line: "#d8ded6",
        pine: "#1e6b52",
        berry: "#a33a4b",
        amber: "#9a6a13",
        cobalt: "#285b9a"
      },
      boxShadow: {
        soft: "0 1px 2px rgba(23, 32, 28, 0.08)"
      }
    }
  },
  plugins: []
};

export default config;

