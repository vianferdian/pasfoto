import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PasFoto Studio — Pembuat Pas Foto Otomatis Self-Hosted",
  description:
    "Buat pas foto otomatis dari foto biasa: hapus background, luruskan wajah tanpa AI generatif, ganti warna, dan ekspor 3x4 cm 300 DPI.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" suppressHydrationWarning>
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
