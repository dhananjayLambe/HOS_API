import { cn } from "@/lib/utils";

type BrandLockupProps = {
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
  tone?: "default" | "onDark";
  className?: string;
};

const sizeStyles = {
  sm: {
    mark: "h-8 w-8 rounded-lg",
    glyph: 16,
    name: "text-[15px]",
    badge: "px-1 py-0.5 text-[9px]",
  },
  md: {
    mark: "h-10 w-10 rounded-xl",
    glyph: 20,
    name: "text-xl",
    badge: "px-1.5 py-0.5 text-[10px]",
  },
  lg: {
    mark: "h-12 w-12 rounded-xl",
    glyph: 22,
    name: "text-2xl sm:text-3xl",
    badge: "px-1.5 py-0.5 text-xs",
  },
} as const;

export function BrandLockup({
  size = "md",
  showTagline = false,
  tone = "default",
  className,
}: BrandLockupProps) {
  const styles = sizeStyles[size];
  const onDark = tone === "onDark";

  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <BrandMark className={styles.mark} glyphSize={styles.glyph} />
      <div className="min-w-0 text-left">
        <div
          className={cn(
            "flex items-center gap-1.5 font-semibold leading-none tracking-tight",
            styles.name,
            onDark ? "text-white" : "text-slate-900 dark:text-white",
          )}
        >
          <span className="whitespace-nowrap">Bigg Care</span>
          <span
            className={cn(
              "rounded-md font-bold tracking-wide",
              styles.badge,
              onDark
                ? "bg-white/15 text-white"
                : "bg-purple-600/10 text-purple-700 dark:bg-purple-400/15 dark:text-purple-300",
            )}
          >
            AI
          </span>
        </div>
        {showTagline ? (
          <p
            className={cn(
              "mt-1 text-xs font-medium tracking-wide",
              onDark ? "text-slate-300" : "text-slate-500 dark:text-slate-400",
            )}
          >
            Better Healthcare. Connected
          </p>
        ) : null}
      </div>
    </div>
  );
}

export function BrandWordmark({ className }: { className?: string }) {
  return (
    <h1
      className={cn(
        "mb-6 flex items-center justify-center gap-3 font-semibold leading-none tracking-tight text-slate-900 dark:text-white sm:gap-4",
        className,
      )}
    >
      <span className="text-5xl sm:text-6xl lg:text-7xl">Bigg Care</span>
      <span className="rounded-xl bg-purple-600/10 px-3 py-1.5 text-2xl font-bold tracking-wide text-purple-700 sm:px-4 sm:py-2 sm:text-3xl lg:text-4xl dark:bg-purple-400/15 dark:text-purple-300">
        AI
      </span>
    </h1>
  );
}

export function BrandMark({
  className,
  glyphSize = 22,
}: {
  className?: string;
  glyphSize?: number;
}) {
  return (
    <div
      className={cn(
        "flex shrink-0 items-center justify-center bg-gradient-to-br from-purple-600 to-violet-600 shadow-md",
        className,
      )}
      aria-hidden
    >
      <BrandGlyph size={glyphSize} />
    </div>
  );
}

function BrandGlyph({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden>
      <path
        d="M3.5 12h3.2l2.1-5.2 3.6 10.4 2.1-5.2H20.5"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
