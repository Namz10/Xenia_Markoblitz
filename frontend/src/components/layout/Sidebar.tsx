import { useState, useRef, useCallback } from "react"
import { motion, useMotionValue, useTransform } from "framer-motion"
import { Target, MessageCircle, Database, Settings } from "lucide-react"
import { MOTION } from "@/lib/motion-config"

const menuItems = [
    { id: "target", label: "GENERATE", icon: Target },
    { id: "comms", label: "MESSAGES", icon: MessageCircle },
    { id: "memory", label: "MEMORY", icon: Database },
    { id: "config", label: "CONFIG", icon: Settings },
]

export const Sidebar = ({ activeTab, onTabChange }: { activeTab: string, onTabChange: (id: string) => void }) => {
    const dockRef = useRef<HTMLDivElement>(null)
    const mouseX = useMotionValue(0.5)
    const mouseY = useMotionValue(0.5)

    const handleMouseMove = useCallback((e: React.MouseEvent) => {
        if (dockRef.current) {
            const rect = dockRef.current.getBoundingClientRect()
            mouseX.set((e.clientX - rect.left) / rect.width)
            mouseY.set((e.clientY - rect.top) / rect.height)
        }
    }, [])

    const spotlightBg = useTransform(
        [mouseX, mouseY],
        ([x, y]: number[]) =>
            `radial-gradient(200px circle at ${(x as number) * 100}% ${(y as number) * 100}%, rgba(255,255,255,0.06), transparent 60%)`
    )

    return (
        <motion.header
            initial={{ opacity: 0, y: -14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: MOTION.duration.macro, ease: MOTION.ease.premium }}
            className="fixed top-4 left-1/2 -translate-x-1/2 z-[60]"
        >
            {/* Glass Command Deck */}
            <motion.div
                ref={dockRef}
                onMouseMove={handleMouseMove}
                className="relative flex items-center gap-6 px-8 py-3 rounded-2xl border border-white/[0.1] overflow-hidden"
                style={{
                    background: 'rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(40px)',
                    WebkitBackdropFilter: 'blur(40px)',
                    boxShadow: 'inset 0 1px 0 0 rgba(255,255,255,0.1), 0 4px 24px rgba(0,0,0,0.4), 0 0 60px rgba(200,200,220,0.04)',
                }}
            >
                {/* Hover spotlight layer */}
                <motion.div
                    className="absolute inset-0 pointer-events-none rounded-2xl"
                    style={{ background: spotlightBg }}
                />

                {/* Logo */}
                <button
                    onClick={() => onTabChange('target')}
                    className="flex items-center gap-1.5 pr-4 border-r border-white/[0.08] hover:opacity-80"
                    style={{ transition: 'opacity 0.2s' }}
                >
                    <span className="text-xs font-mono font-bold text-white tracking-tight">VOID</span>
                    <span className="text-xs font-mono text-blue-400/80 tracking-tight">REACH</span>
                </button>

                {/* Navigation pills */}
                <nav className="flex items-center gap-1">
                    {menuItems.map((item) => {
                        const Icon = item.icon
                        const isActive = activeTab === item.id
                        return (
                            <button
                                key={item.id}
                                onClick={() => onTabChange(item.id)}
                                className="relative flex items-center gap-2 px-4 py-2 rounded-xl"
                                style={{ transition: 'none' }}
                            >
                                {isActive && (
                                    <motion.div
                                        layoutId="nav-pill"
                                        className="absolute inset-0 bg-white rounded-xl shadow-lg"
                                        transition={MOTION.spring.nav}
                                    />
                                )}
                                <Icon className={`h-3.5 w-3.5 relative z-10 ${isActive ? 'text-black' : 'text-neutral-500'}`} />
                                <span className={`text-xs font-mono uppercase tracking-widest relative z-10 ${isActive ? 'text-black font-semibold' : 'text-neutral-500'}`}>
                                    {item.label}
                                </span>
                            </button>
                        )
                    })}
                </nav>

                {/* Status */}
                <div className="flex items-center gap-2 pl-4 border-l border-white/[0.08]">
                    <div className="w-[5px] h-[5px] rounded-full bg-emerald-500 animate-pulse-slow" />
                    <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-400 uppercase">ONLINE</span>
                </div>
            </motion.div>
        </motion.header>
    )
}
