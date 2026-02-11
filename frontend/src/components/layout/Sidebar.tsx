import { useState } from "react"
import { motion } from "framer-motion"
import {
    Target,
    MessageCircle,
    Database,
    Settings,
    ChevronLeft,
    ChevronRight,
} from "lucide-react"
import { cn } from "@/lib/utils"

const menuItems = [
    { id: "target", label: "Generate", icon: Target },
    { id: "comms", label: "Messages", icon: MessageCircle },
    { id: "memory", label: "Memory", icon: Database },
    { id: "config", label: "Config", icon: Settings },
]

export const Sidebar = ({ activeTab, onTabChange }: { activeTab: string, onTabChange: (id: string) => void }) => {
    const [collapsed, setCollapsed] = useState(false)

    return (
        <motion.aside
            animate={{ width: collapsed ? 56 : 200 }}
            transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
            className="h-screen flex flex-col z-50 sticky top-0 bg-transparent"
            style={{ '--sidebar-w': collapsed ? '56px' : '200px' } as React.CSSProperties}
        >
            {/* Gradient fade divider — right edge */}
            <div className="absolute right-0 top-0 bottom-0 w-px z-10">
                <div className="h-full w-full bg-gradient-to-b from-transparent via-white/[0.06] to-transparent" />
            </div>

            {/* Logo */}
            <div className="h-14 flex items-center justify-between px-4">
                {!collapsed && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="flex items-center gap-2.5"
                    >
                        <div className="h-7 w-7 rounded-sm bg-white flex items-center justify-center">
                            <span className="text-[#050505] font-bold text-xs">V</span>
                        </div>
                        <div>
                            <span className="font-semibold text-white tracking-tight text-[13px]">VoidReach</span>
                            <div className="text-[7px] font-mono tracking-[0.3em] text-neutral-700 uppercase">OUTREACH</div>
                        </div>
                    </motion.div>
                )}

                {collapsed && (
                    <div className="h-7 w-7 mx-auto rounded-sm bg-white flex items-center justify-center">
                        <span className="text-[#050505] font-bold text-xs">V</span>
                    </div>
                )}
            </div>

            {/* Nav */}
            <nav className="flex-1 py-6 px-2 space-y-0.5">
                {menuItems.map((item) => {
                    const Icon = item.icon
                    const isActive = activeTab === item.id
                    return (
                        <button
                            key={item.id}
                            onClick={() => onTabChange(item.id)}
                            className={cn(
                                "w-full flex items-center gap-3 px-3 py-2 rounded-sm text-xs relative group",
                                isActive
                                    ? "text-white"
                                    : "text-neutral-600 hover:text-neutral-400",
                                collapsed && "justify-center px-0"
                            )}
                            style={{ transition: 'none' }}
                        >
                            {isActive && (
                                <motion.div
                                    layoutId="sidebar-active"
                                    className="absolute left-0 top-1/2 -translate-y-1/2 w-[1.5px] h-4 bg-white/60 rounded-full"
                                    transition={{ type: "spring", stiffness: 500, damping: 30 }}
                                />
                            )}

                            <Icon className={cn(
                                "h-3.5 w-3.5",
                                isActive ? "text-white" : "text-neutral-600 group-hover:text-neutral-400"
                            )} />

                            {!collapsed && (
                                <span className="font-mono text-[10px] uppercase tracking-[0.15em]">{item.label}</span>
                            )}
                        </button>
                    )
                })}
            </nav>

            {/* Status — ultra minimal */}
            <div className={cn("px-4 pb-3", collapsed && "px-2")}>
                <div className="flex items-center gap-1.5">
                    <div className="w-1 h-1 rounded-full bg-emerald-500/60" />
                    {!collapsed && (
                        <span className="text-[8px] font-mono tracking-[0.2em] text-neutral-700 uppercase">ONLINE</span>
                    )}
                </div>
            </div>

            {/* Collapse */}
            <div className="px-3 pb-4">
                <button
                    onClick={() => setCollapsed(!collapsed)}
                    className="w-full flex items-center justify-center p-1.5 rounded-sm text-neutral-700 hover:text-neutral-500"
                    style={{ transition: 'none' }}
                >
                    {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
                </button>
            </div>
        </motion.aside>
    )
}
