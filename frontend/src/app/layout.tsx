import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'ArogyaVaani AI - Voice Healthcare Navigation',
  description:
    'Voice-first multilingual healthcare navigation assistant powered by Agentic RAG, LangGraph, Google ADK, Gemini AI, and Sarvam AI.',
  manifest: '/manifest.json',
  icons: {
    icon: '/icon.svg',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased bg-white text-black selection:bg-black selection:text-white">
        {children}
      </body>
    </html>
  );
}
