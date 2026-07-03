import { cn } from "@/lib/utils"

type Tone = "green" | "gray" | "blue" | "yellow" | "red" | "indigo"

const toneMap: Record<Tone, string> = {
  green: "border-signal-green/40 text-signal-green shadow-[0_0_10px_-2px] shadow-signal-green/40",
  gray: "border-muted-foreground/40 text-muted-foreground",
  blue: "border-signal-blue/40 text-signal-blue shadow-[0_0_10px_-2px] shadow-signal-blue/40",
  yellow: "border-signal-yellow/50 text-signal-yellow shadow-[0_0_10px_-2px] shadow-signal-yellow/40",
  red: "border-signal-red/50 text-signal-red shadow-[0_0_10px_-2px] shadow-signal-red/40",
  indigo: "border-signal-indigo/50 text-signal-indigo shadow-[0_0_10px_-2px] shadow-signal-indigo/40",
}

const dotMap: Record<Tone, string> = {
  green: "bg-signal-green",
  gray: "bg-muted-foreground",
  blue: "bg-signal-blue",
  yellow: "bg-signal-yellow",
  red: "bg-signal-red",
  indigo: "bg-signal-indigo",
}

export function StatusRing({
  tone,
  label,
  pulse = false,
  className,
}: {
  tone: Tone
  label: string
  pulse?: boolean
  className?: string
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border bg-transparent px-2 py-0.5",
        "font-mono text-[10px] font-bold uppercase tracking-[0.12em]",
        toneMap[tone],
        pulse && "animate-pulse",
        className,
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", dotMap[tone])} />
      {label}
    </span>
  )
}
