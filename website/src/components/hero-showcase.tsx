"use client";

import { useEffect, useState } from "react";
import type { ReactNode } from "react";

const ROTATE_MS = 5000;

export function HeroShowcase({ slides }: { slides: { label: string; content: ReactNode }[] }) {
  const [active, setActive] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => setActive((i) => (i + 1) % slides.length), ROTATE_MS);
    return () => clearTimeout(timer);
  }, [active, slides.length]);

  return (
    <div className="min-w-0">
      <div className="-mx-10 -mb-14 -mt-10 overflow-hidden px-10 pb-14 pt-10">
        <div
          className="flex items-center transition-transform duration-700 ease-in-out motion-reduce:transition-none"
          style={{ transform: `translateX(calc(-${active * 100}% - ${active * 4}rem))`, gap: "4rem" }}
        >
          {slides.map((slide, i) => (
            <div key={slide.label} aria-hidden={i !== active} className="w-full shrink-0">
              {slide.content}
            </div>
          ))}
        </div>
      </div>
      <div className="mt-5 flex justify-center gap-2.5">
        {slides.map((slide, i) => (
          <button
            key={slide.label}
            type="button"
            onClick={() => setActive(i)}
            aria-label={`Show ${slide.label}`}
            aria-current={i === active}
            className={`size-2.5 rounded-full border-[1.5px] transition-colors ${i === active ? "border-accent bg-accent" : "border-edge2 bg-transparent hover:border-sub"}`}
          />
        ))}
      </div>
    </div>
  );
}
