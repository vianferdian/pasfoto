export interface SizePreset {
  id: string;
  label: string;
  widthMm: number;
  heightMm: number;
}

export interface ColorPreset {
  label: string;
  hex: string;
}

export const SIZE_PRESETS: SizePreset[] = [
  { id: "2x3", label: "2 × 3 cm", widthMm: 20, heightMm: 30 },
  { id: "3x4", label: "3 × 4 cm", widthMm: 30, heightMm: 40 },
  { id: "4x6", label: "4 × 6 cm", widthMm: 40, heightMm: 60 },
];

export const COLOR_PRESETS: ColorPreset[] = [
  { label: "Merah (#AE0101)", hex: "#AE0101" },
  { label: "Merah Crimson", hex: "#DC143C" },
  { label: "Merah Terang", hex: "#FF0000" },
  { label: "Biru", hex: "#0000FF" },
  { label: "Putih", hex: "#FFFFFF" },
  { label: "Abu-abu", hex: "#808080" },
];

export function mmToPx(mm: number, dpi: number): number {
  if (mm <= 0 || dpi <= 0) return 0;
  return Math.round((mm / 25.4) * dpi);
}

export function formatCmLabel(mm: number): string {
  const cm = mm / 10;
  if (Math.abs(cm - Math.round(cm)) < 1e-6) {
    return String(Math.round(cm));
  }
  return cm.toFixed(2).replace(/\.?0+$/, "");
}

export function previewFilename(
  widthMm: number,
  heightMm: number,
  bgColor: string,
  format: "jpg" | "png"
): string {
  const w = formatCmLabel(widthMm);
  const h = formatCmLabel(heightMm);
  const cleanHex = bgColor.replace("#", "").toUpperCase();
  return `pasfoto_${w}x${h}cm_${cleanHex}.${format}`;
}

export function outputFilenameFromOriginal(
  originalName: string | undefined,
  format: "jpg" | "png"
): string {
  if (!originalName) return `pasfoto.${format}`;
  const dotIdx = originalName.lastIndexOf(".");
  const stem = dotIdx > 0 ? originalName.slice(0, dotIdx) : originalName;
  return `${stem}.${format}`;
}

export function isValidHexColor(value: string): boolean {
  return /^#[0-9A-Fa-f]{6}$/.test(value.trim());
}
