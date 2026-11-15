"use client";

import { useEffect, useState } from "react";
import { Copy, Download } from "lucide-react";
import { Button, Modal, Spinner } from "@/components/ui";
import { siteHeader } from "@/lib/current-site";
import { BASE } from "./lib";
import type { LocalLocation } from "./types";

type Format = "svg" | "png";

async function fetchQr(locationId: string, format: Format): Promise<Blob> {
  const res = await fetch(`${BASE}/locations/${locationId}/review-qr?format=${format}`, {
    headers: { ...siteHeader() },
  });
  if (!res.ok) {
    const payload = await res.json().catch(() => ({}));
    throw new Error(payload?.error?.message ?? `Could not make the QR code (${res.status})`);
  }
  return res.blob();
}

export function ReviewQr({ location, onClose }: { location: LocalLocation; onClose: () => void }) {
  const [src, setSrc] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let url: string | null = null;
    let live = true;
    fetchQr(location.id, "svg")
      .then((blob) => {
        if (!live) return;
        url = URL.createObjectURL(blob);
        setSrc(url);
      })
      .catch((e) => live && setError(e instanceof Error ? e.message : "Could not make the QR code"));
    return () => {
      live = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [location.id]);

  async function download(format: Format) {
    try {
      const blob = await fetchQr(location.id, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${location.title.replace(/[^\w-]+/g, "-").toLowerCase()}-review-qr.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not download the QR code");
    }
  }

  async function copy() {
    if (!location.reviewLink) return;
    await navigator.clipboard.writeText(location.reviewLink);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  }

  return (
    <Modal open onClose={onClose} title="Ask customers for a review">
      <div className="space-y-4">
        <p className="text-sm text-sub">
          When customers scan this code, it opens the &ldquo;Write a review&rdquo; box for {location.title} on Google. You can print it on a
          counter card, a receipt, a flyer or a thank-you note.
        </p>
        {error ? (
          <p className="text-sm text-bad">{error}</p>
        ) : !src ? (
          <Spinner className="py-10" />
        ) : (
          <div className="flex justify-center rounded-lg border border-edge bg-white p-4">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={src} alt={`QR code to review ${location.title} on Google`} className="h-56 w-56" />
          </div>
        )}
        {location.reviewLink && (
          <div className="flex items-center gap-2 rounded-md border border-edge bg-panel2 px-3 py-2">
            <span className="min-w-0 flex-1 truncate text-xs text-sub">{location.reviewLink}</span>
            <Button size="sm" variant="ghost" onClick={() => void copy()}>
              <Copy size={12} /> {copied ? "Copied" : "Copy link"}
            </Button>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Button size="sm" variant="outline" disabled={!src} onClick={() => void download("svg")}>
            <Download size={13} /> SVG for print
          </Button>
          <Button size="sm" disabled={!src} onClick={() => void download("png")}>
            <Download size={13} /> PNG
          </Button>
        </div>
      </div>
    </Modal>
  );
}
