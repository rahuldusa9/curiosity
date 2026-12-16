import type { DesignSpec, PaletteId } from "@/schemas/content";

export interface PaletteTokens {
  surface: string;
  elevated: string;
  ink: string;
  muted: string;
  accent1: string;
  accent2: string;
  accentSoft1: string;
  accentSoft2: string;
  hairline: string;
  isDark: boolean;
}

export const EDITORIAL_PALETTES: Record<PaletteId, PaletteTokens> = {
  ivory_charcoal: {
    surface: "#F2ECE1",
    elevated: "#E6DEC8",
    ink: "#171717",
    muted: "#544E46",
    accent1: "#B45309",
    accent2: "#0F766E",
    accentSoft1: "rgba(180, 83, 9, 0.12)",
    accentSoft2: "rgba(15, 118, 110, 0.12)",
    hairline: "#DDD3C0",
    isDark: false,
  },
  ivory_forest: {
    surface: "#E6EFE2",
    elevated: "#D7E4D1",
    ink: "#132419",
    muted: "#42594A",
    accent1: "#1B683F",
    accent2: "#9A4D1C",
    accentSoft1: "rgba(27, 104, 63, 0.12)",
    accentSoft2: "rgba(154, 77, 28, 0.12)",
    hairline: "#C9D8C3",
    isDark: false,
  },
  deep_teal_mint: {
    surface: "#0B2226",
    elevated: "#123136",
    ink: "#F2FBF9",
    muted: "#A7C7C2",
    accent1: "#4FD1C5",
    accent2: "#F6AD55",
    accentSoft1: "rgba(79, 209, 197, 0.13)",
    accentSoft2: "rgba(246, 173, 85, 0.13)",
    hairline: "#1E464C",
    isDark: true,
  },
  midnight_navy: {
    surface: "#0D172B",
    elevated: "#162440",
    ink: "#F4F7FB",
    muted: "#A5B6D4",
    accent1: "#60A5FA",
    accent2: "#F59E0B",
    accentSoft1: "rgba(96, 165, 250, 0.14)",
    accentSoft2: "rgba(245, 158, 11, 0.14)",
    hairline: "#223456",
    isDark: true,
  },
  sage_forest: {
    surface: "#DFEBE0",
    elevated: "#CFE0D1",
    ink: "#142418",
    muted: "#425A48",
    accent1: "#1F6342",
    accent2: "#2B6CB0",
    accentSoft1: "rgba(31, 99, 66, 0.12)",
    accentSoft2: "rgba(43, 108, 176, 0.12)",
    hairline: "#BDD2C0",
    isDark: false,
  },
  burgundy_cream: {
    surface: "#F3E5E2",
    elevated: "#E8D3CE",
    ink: "#261217",
    muted: "#65444C",
    accent1: "#881337",
    accent2: "#B45309",
    accentSoft1: "rgba(136, 19, 55, 0.10)",
    accentSoft2: "rgba(180, 83, 9, 0.10)",
    hairline: "#DCC4BE",
    isDark: false,
  },
  amber_umber: {
    surface: "#F5E9D3",
    elevated: "#EAD9B8",
    ink: "#261A0E",
    muted: "#634C36",
    accent1: "#A84A06",
    accent2: "#1D4ED8",
    accentSoft1: "rgba(168, 74, 6, 0.12)",
    accentSoft2: "rgba(29, 78, 216, 0.10)",
    hairline: "#DECAA6",
    isDark: false,
  },
  indigo_lavender: {
    surface: "#E9E9F7",
    elevated: "#DADAF0",
    ink: "#1A1936",
    muted: "#4F4D76",
    accent1: "#4338CA",
    accent2: "#0D9488",
    accentSoft1: "rgba(67, 56, 202, 0.12)",
    accentSoft2: "rgba(13, 148, 136, 0.12)",
    hairline: "#CACAE4",
    isDark: false,
  },
  graphite_cyan: {
    surface: "#14181F",
    elevated: "#1E242E",
    ink: "#F1F5F9",
    muted: "#94A3B8",
    accent1: "#22D3EE",
    accent2: "#FB923C",
    accentSoft1: "rgba(34, 211, 238, 0.12)",
    accentSoft2: "rgba(251, 146, 60, 0.12)",
    hairline: "#2D3542",
    isDark: true,
  },
};

export function resolvePalette(paletteId: string | undefined): PaletteTokens {
  if (paletteId && paletteId in EDITORIAL_PALETTES) {
    return EDITORIAL_PALETTES[paletteId as PaletteId];
  }
  return EDITORIAL_PALETTES.ivory_charcoal;
}

export function resolveHeadingSizeClass(
  scale: DesignSpec["heading_scale"],
  headingLength: number
): string {
  // Automatically step down overly large heading scales for long titles so nothing clips
  if (headingLength > 58 && (scale === "display" || scale === "large")) {
    return "text-[clamp(1.375rem,3.2vw,1.9rem)] leading-[1.18] tracking-[-0.02em]";
  }
  switch (scale) {
    case "display":
      return "text-[clamp(1.95rem,5vw,3.15rem)] leading-[1.08] tracking-[-0.03em]";
    case "large":
      return "text-[clamp(1.65rem,4.2vw,2.45rem)] leading-[1.12] tracking-[-0.025em]";
    case "medium":
      return "text-[clamp(1.375rem,3.2vw,1.9rem)] leading-[1.18] tracking-[-0.02em]";
    case "small":
      return "text-[clamp(1.15rem,2.4vw,1.45rem)] leading-[1.24] tracking-[-0.015em]";
    default:
      return "text-[clamp(1.375rem,3.2vw,1.9rem)] leading-[1.18] tracking-[-0.02em]";
  }
}

export function resolveDensityGap(density: DesignSpec["density"]): string {
  switch (density) {
    case "airy":
      return "gap-6 md:gap-8";
    case "compact":
      return "gap-3.5 md:gap-4";
    case "balanced":
    default:
      return "gap-5 md:gap-6";
  }
}
