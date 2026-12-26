"use client";

import { Nunito } from "next/font/google";
import { cn } from "@/lib/utils";

const nunito = Nunito({
  subsets: ["latin"],
  weight: ["800", "900"],
  style: ["italic"],
});

type LandingBrandTone = "default" | "onDark";

type LandingBrandProps = {
  variant?: "header" | "hero" | "footer";
  tone?: LandingBrandTone;
  showTagline?: boolean;
  className?: string;
};

const INK = "#4C1D95";
const INK_ON_DARK = "#DDD6FE";
const NODE_FILL = "#C4B5FD";
const NODE_FILL_ON_DARK = "#EDE9FE";

type Point = { x: number; y: number };

function shortenToward(from: Point, to: Point, distance: number): Point {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const length = Math.hypot(dx, dy) || 1;
  return {
    x: from.x + (dx / length) * distance,
    y: from.y + (dy / length) * distance,
  };
}

function NetworkMark({
  className,
  tone = "default",
}: {
  className?: string;
  tone?: LandingBrandTone;
}) {
  const stroke = tone === "onDark" ? INK_ON_DARK : INK;
  const fill = tone === "onDark" ? NODE_FILL_ON_DARK : NODE_FILL;

  const left = { x: 20, y: 36 };
  const top = { x: 50, y: 16 };
  const bottom = { x: 50, y: 56 };
  const radius = 10.5;
  const ring = 3.8;
  const inset = radius - 0.4;

  const connectors: Array<[Point, Point]> = [
    [left, top],
    [left, bottom],
    [top, bottom],
  ];

  return (
    <svg
      viewBox="0 0 70 72"
      className={className}
      aria-hidden
      focusable="false"
    >
      {connectors.map(([from, to]) => {
        const start = shortenToward(from, to, inset);
        const end = shortenToward(to, from, inset);
        return (
          <line
            key={`${from.x}-${from.y}-${to.x}-${to.y}`}
            x1={start.x}
            y1={start.y}
            x2={end.x}
            y2={end.y}
            stroke={stroke}
            strokeWidth="5.6"
            strokeLinecap="round"
          />
        );
      })}
      {[left, top, bottom].map((node) => (
        <circle
          key={`${node.x}-${node.y}`}
          cx={node.x}
          cy={node.y}
          r={radius}
          fill={fill}
          stroke={stroke}
          strokeWidth={ring}
        />
      ))}
    </svg>
  );
}

function Wordmark({
  tone,
  stacked,
  stackedSize = "hero",
}: {
  tone: LandingBrandTone;
  stacked: boolean;
  stackedSize?: "hero" | "footer";
}) {
  const color = tone === "onDark" ? "text-violet-100" : "text-[#4C1D95]";

  if (stacked) {
    const lineClass =
      stackedSize === "footer"
        ? "text-[1.65rem] leading-none"
        : "text-[2.75rem] leading-[0.9] sm:text-6xl lg:text-7xl";

    return (
      <span
        className={cn(
          nunito.className,
          "flex flex-col items-start font-black italic tracking-[-0.04em]",
          color,
        )}
      >
        <span className={lineClass}>BIGG</span>
        <span className={cn(lineClass, stackedSize === "hero" ? "mt-1" : "mt-0.5")}>
          CARE AI
        </span>
      </span>
    );
  }

  return (
    <span
      className={cn(
        nunito.className,
        "whitespace-nowrap font-black italic leading-none tracking-[-0.03em]",
        color,
      )}
    >
      BIGG CARE AI
    </span>
  );
}

export function LandingBrand({
  variant = "header",
  tone = "default",
  showTagline = false,
  className,
}: LandingBrandProps) {
  const isHero = variant === "hero";
  const isFooter = variant === "footer";
  const markSize = isHero
    ? "h-[5.25rem] w-[5.25rem] sm:h-24 sm:w-24 lg:h-28 lg:w-28"
    : isFooter
      ? "h-[3.25rem] w-[3.25rem]"
      : "h-9 w-9 lg:h-10 lg:w-10";
  const nameSize = "text-sm sm:text-base lg:text-lg";

  const lockup = (
    <div
      className={cn(
        "flex",
        isHero ? "items-center justify-center gap-2 sm:gap-3" : "items-center shrink-0 gap-2.5",
        className,
      )}
      aria-label="BIGG CARE AI"
    >
      {isHero ? (
        <>
          <Wordmark tone={tone} stacked />
          <NetworkMark className={cn("shrink-0", markSize)} tone={tone} />
        </>
      ) : isFooter ? (
        <>
          <NetworkMark className={cn("shrink-0", markSize)} tone={tone} />
          <Wordmark tone={tone} stacked stackedSize="footer" />
        </>
      ) : (
        <>
          <NetworkMark className={cn("shrink-0", markSize)} tone={tone} />
          <span className={nameSize}>
            <Wordmark tone={tone} stacked={false} />
          </span>
        </>
      )}
    </div>
  );

  if (isHero) {
    return <h1 className="mb-6 flex justify-center">{lockup}</h1>;
  }

  return (
    <div className="shrink-0 text-left">
      {lockup}
      {showTagline ? (
        <p
          className={cn(
            "mt-2 text-xs font-medium tracking-wide",
            tone === "onDark" ? "text-slate-300" : "text-slate-500 dark:text-slate-400",
          )}
        >
          Better Healthcare. Connected
        </p>
      ) : null}
    </div>
  );
}
