"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { Maximize2, Minimize2, X } from "lucide-react";
import { gsap, useGSAP } from "@/components/animate";
import { IconButton } from "@/components/ui";

export const SHEET_MIN = 360;
export const SHEET_DEFAULT = 672;

export function SidePanel({
  open,
  instant = false,
  width,
  onWidthChange,
  maximized,
  onMaximizedChange,
  onOpenChange,
  icon,
  title,
  subtitle,
  closeLabel = "Close chat",
  children,
}: {
  open: boolean;
  instant?: boolean;
  width: number;
  onWidthChange: (width: number) => void;
  maximized: boolean;
  onMaximizedChange: (maximized: boolean) => void;
  onOpenChange: (open: boolean) => void;
  icon: ReactNode;
  title: ReactNode;
  subtitle?: ReactNode;
  closeLabel?: string;
  children: ReactNode;
}) {
  const [closing, setClosing] = useState(false);
  const visible = open || closing;
  const panelRef = useRef<HTMLDivElement>(null);
  const backdropRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ startX: number; startWidth: number; overshoot: number } | null>(null);

  const close = () => {
    if (!open) return;
    setClosing(true);
    onOpenChange(false);
  };

  useGSAP(
    () => {
      if (!panelRef.current) return;
      if (open && instant) {
        gsap.set(panelRef.current, { xPercent: 0, x: 0 });
        gsap.set(backdropRef.current, { opacity: 1 });
      } else if (open) {
        gsap.fromTo(
          panelRef.current,
          { xPercent: 100, x: 0 },
          { xPercent: 0, duration: 0.4, ease: "power3.out" },
        );
        gsap.fromTo(backdropRef.current, { opacity: 0 }, { opacity: 1, duration: 0.25 });
      } else if (closing) {
        gsap.to(panelRef.current, { xPercent: 100, duration: 0.3, ease: "power3.in" });
        gsap.to(backdropRef.current, {
          opacity: 0,
          duration: 0.25,
          onComplete: () => setClosing(false),
        });
      }
    },
    { dependencies: [open, closing] },
  );

  function onHandleDown(e: React.PointerEvent<HTMLDivElement>) {
    e.preventDefault();
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { startX: e.clientX, startWidth: width, overshoot: 0 };
  }
  function onHandleMove(e: React.PointerEvent<HTMLDivElement>) {
    if (!drag.current) return;
    const max = Math.floor(window.innerWidth * 0.85);
    const min = Math.min(SHEET_MIN, max);
    const desired = drag.current.startWidth + (drag.current.startX - e.clientX);
    onWidthChange(Math.min(Math.max(desired, min), max));
    const overshoot = Math.max(0, min - desired);
    drag.current.overshoot = overshoot;
    if (panelRef.current) gsap.set(panelRef.current, { x: overshoot });
  }
  function onHandleUp() {
    if (!drag.current) return;
    const { overshoot } = drag.current;
    drag.current = null;
    if (overshoot > 90) close();
    else if (panelRef.current) {
      gsap.to(panelRef.current, { x: 0, duration: 0.25, ease: "power3.out" });
    }
  }

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopImmediatePropagation();
        setClosing(true);
        onOpenChange(false);
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [open, onOpenChange]);

  if (!visible || typeof document === "undefined") return null;

  return createPortal(
    <div className="fixed inset-0 z-[60]">
      <div
        ref={backdropRef}
        className="absolute inset-0 bg-black/40 backdrop-blur-[2px]"
        onClick={close}
      />
      <div
        ref={panelRef}
        style={maximized ? { width: "100vw" } : { width }}
        className="absolute right-0 top-0 h-full max-w-[85vw] bg-panel border-l border-edge2 flex flex-col will-change-transform"
      >
        {!maximized && (
          <div
            onPointerDown={onHandleDown}
            onPointerMove={onHandleMove}
            onPointerUp={onHandleUp}
            className="absolute left-0 top-0 z-10 h-full w-4 -translate-x-1/2 cursor-col-resize group flex items-center justify-center touch-none"
            aria-hidden
          >
            <div className="h-16 w-1 rounded-full bg-edge2 group-hover:bg-accent transition-colors" />
          </div>
        )}

        <div className="flex items-center gap-2.5 px-5 py-4 border-b border-edge">
          {icon}
          <div className="min-w-0 flex-1">
            <h2 className="font-display text-lg text-ink truncate">{title}</h2>
            {subtitle && <p className="text-xs text-sub truncate">{subtitle}</p>}
          </div>
          <IconButton
            onClick={() => onMaximizedChange(!maximized)}
            aria-label={maximized ? "Restore" : "Maximize"}
            title={maximized ? "Restore" : "Maximize"}
          >
            {maximized ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
          </IconButton>
          <IconButton onClick={close} aria-label={closeLabel}>
            <X size={16} />
          </IconButton>
        </div>

        {children}
      </div>
    </div>,
    document.body,
  );
}
