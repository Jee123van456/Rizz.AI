import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17212b",
        muted: "#71808d",
        line: "#e7ebef",
        canvas: "#f6f8f9",
        accent: "#0f9f79",
      },
      boxShadow: { card: "0 8px 30px rgba(23, 33, 43, 0.04)" },
    },
  },
  plugins: [],
};

export default config;
