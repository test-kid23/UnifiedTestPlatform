import type { ThemeConfig } from "antd";

export const themeConfig: ThemeConfig = {
  token: {
    colorPrimary: "#6C5CE7",
    colorSuccess: "#52C41A",
    colorWarning: "#FA8C16",
    colorError: "#FF4D4F",
    borderRadius: 6,
    colorBgLayout: "#f5f5f8",
  },
  components: {
    Layout: {
      siderBg: "#1A1A2E",
      triggerBg: "#141428",
      triggerColor: "#8B8BA7",
    },
    Menu: {
      darkItemBg: "#1A1A2E",
      darkItemSelectedBg: "linear-gradient(135deg, #6C5CE7, #5A4BD1)",
      darkItemColor: "#8B8BA7",
      darkItemSelectedColor: "#FFFFFF",
    },
  },
};
