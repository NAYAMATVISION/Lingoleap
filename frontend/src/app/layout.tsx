import type { Metadata, Viewport } from "next";
// Self-hosted Nunito, so builds need no request to Google Fonts.
import "@fontsource/nunito/600.css";
import "@fontsource/nunito/800.css";
import "@fontsource/nunito/900.css";
import "@/styles/tokens.css";
import { Providers } from "./providers";

export const metadata: Metadata = { title: "LingoLeap", description: "Learn Spanish in short lessons.", manifest: "/manifest.webmanifest", icons: { icon: "/icons/icon-192.png", apple: "/icons/icon-192.png" } };
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#58CC02" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
