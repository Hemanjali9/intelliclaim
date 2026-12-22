/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        appBg: "#F8FAFC",
        cardBg: "#FFFFFF",
        softLavender: "#F0EDFF",
        paleBlue: "#EAF3FF",
        mintGreen: "#E8F7F0",
        softPeach: "#FFF1E8",
        lightPink: "#FCEEF3",
        primaryPurple: "#7776C7",
        secondaryTeal: "#69A9A2",
        mainText: "#273044",
        secondaryText: "#788195",
        borderLight: "#E9EAF1",
        success: "#269B70",
        warning: "#D69A37",
        danger: "#D96868",
      },
    },
  },
  plugins: [],
};
