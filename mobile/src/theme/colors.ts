export interface ThemeColors {
  background: string;
  surface: string;
  surfaceAlt: string;
  border: string;
  text: string;
  textSecondary: string;
  primary: string;
  primarySoft: string;
  onPrimary: string;
  success: string;
  successSoft: string;
  danger: string;
  dangerSoft: string;
  warning: string;
  warningSoft: string;
}

export const lightColors: ThemeColors = {
  background: "#F4F7F9",
  surface: "#FFFFFF",
  surfaceAlt: "#EEF3F7",
  border: "#D8E2EA",
  text: "#0F172A",
  textSecondary: "#475569",
  primary: "#0F766E",
  primarySoft: "#CCFBF1",
  onPrimary: "#FFFFFF",
  success: "#15803D",
  successSoft: "#DCFCE7",
  danger: "#B91C1C",
  dangerSoft: "#FEE2E2",
  warning: "#B45309",
  warningSoft: "#FEF3C7",
};

export const darkColors: ThemeColors = {
  background: "#0B1218",
  surface: "#141E26",
  surfaceAlt: "#1C2935",
  border: "#2A3A4A",
  text: "#F1F5F9",
  textSecondary: "#94A3B8",
  primary: "#14B8A6",
  primarySoft: "#134E4A",
  onPrimary: "#042F2E",
  success: "#22C55E",
  successSoft: "#14532D",
  danger: "#F87171",
  dangerSoft: "#7F1D1D",
  warning: "#FBBF24",
  warningSoft: "#78350F",
};
