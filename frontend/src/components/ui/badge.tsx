import * as React from "react"
import { cn } from "@/lib/utils"

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
    variant?: "default" | "secondary" | "success" | "destructive" | "outline"
}

function Badge({ className, variant = "default", ...props }: BadgeProps) {
    return (
        <div
            className={cn(
                "inline-flex items-center rounded-md border px-2 py-0.5 text-[10px] font-mono uppercase tracking-widest transition-colors",
                {
                    "border-white/10 bg-white/5 text-neutral-300":
                        variant === "default",
                    "border-white/5 bg-white/[0.02] text-neutral-500":
                        variant === "secondary",
                    "border-emerald-500/20 bg-emerald-500/10 text-emerald-400":
                        variant === "success",
                    "border-red-500/20 bg-red-500/10 text-red-400":
                        variant === "destructive",
                    "border-white/10 bg-transparent text-neutral-400":
                        variant === "outline",
                },
                className
            )}
            {...props}
        />
    )
}

export { Badge }
