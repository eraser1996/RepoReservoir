import type { Metadata } from "next";
import { IBM_Plex_Mono, Inter } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";

const displayFont = Inter({
    subsets: ["latin"],
    variable: "--font-display",
    weight: ["400", "500", "600", "700"],
});

const bodyFont = IBM_Plex_Mono({
    subsets: ["latin"],
    variable: "--font-body",
    weight: ["400", "500", "600"],
});

export const metadata: Metadata = {
    title: "ReservoirAI Dashboard",
    description: "Cross-repo duplicate and capability detection dashboard.",
};

export default function RootLayout({
    children,
}: Readonly<{ children: React.ReactNode }>): React.JSX.Element {
    return (
        <html lang="en" data-theme="light">
            <body
                className={`${displayFont.variable} ${bodyFont.variable} font-[var(--font-body)]`}>
                <ThemeProvider>{children}</ThemeProvider>
            </body>
        </html>
    );
}
