import { useState } from "react"
import { motion } from "framer-motion"
import {
    Target,
    MessageCircle,
    Database,
    Settings,
    ChevronLeft,
    ChevronRight,
    Zap,
    Sparkles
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
            animate={{ width: collapsed ? 72 : 220 }}
            transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
            className="h-screen glass border-r border-primary/20 flex flex-col z-50 sticky top-0"
        >
            {/* Logo */}
            <div className="h-16 flex items-center justify-between px-4 border-b border-primary/15">
                {!collapsed && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="flex items-center gap-3"
                    >
                        <div className="h-9 w-9 rounded-xl glass-card flex items-center justify-center glow-cyan relative">
                            <Zap className="h-4 w-4 text-primary" />
                            <Sparkles className="absolute -top-1 -right-1 h-3 w-3 text-primary/60" />
                        </div>
                        <div>
                            <span className="font-medium text-foreground tracking-tight text-glow">VoidReach</span>
                            <div className="text-[9px] text-primary/50 font-mono tracking-wider">AI OUTREACH</div>
                        </div>
                    </motion.div>
                )}

                {collapsed && (
                    <div className="h-9 w-9 mx-auto rounded-xl glass-card flex items-center justify-center glow-cyan">
                        <Zap className="h-4 w-4 text-primary" />
                    </div>
                )}
            </div>

            {/* Status */}
            <div className={cn("p-4 border-b border-primary/15", collapsed && "px-2")}>
                <div className={cn(
                    "flex items-center gap-2 p-2.5 rounded-xl glass-card",
                    collapsed && "justify-center"
                )}>
                    <div className="relative">
                        <div className="h-2 w-2 bg-emerald-400 rounded-full glow-green" />
                        <div className="absolute inset-0 h-2 w-2 bg-emerald-400 rounded-full animate-ping opacity-40" />
                    </div>
                    {!collapsed && (
                        <span className="text-[10px] font-mono text-emerald-400 uppercase tracking-[0.15em]">LLM Online</span>
                    )}
                </div>
            </div>

            {/* Nav */}
            <nav className="flex-1 py-4 px-2 space-y-1">
                {menuItems.map((item) => {
                    const Icon = item.icon
                    const isActive = activeTab === item.id
                    return (
                        <button
                            key={item.id}
                            onClick={() => onTabChange(item.id)}
                            className={cn(
                                "w-full flex items-center gap-3 px-3 py-3 rounded-xl text-sm font-medium transition-all duration-300 relative group",
                                isActive
                                    ? "text-primary glass-card glow-cyan"
                                    : "text-secondary hover:text-foreground hover:bg-primary/5",
                                collapsed && "justify-center px-0"
                            )}
                        >
                            {isActive && (
                                <motion.div
                                    layoutId="sidebar-active"
                                    className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-6 bg-primary rounded-full glow-cyan"
                                    transition={{ type: "spring", stiffness: 500, damping: 30 }}
                                />
                            )}

                            <Icon className={cn(
                                "h-4 w-4 transition-colors",
                                isActive ? "text-primary text-glow" : "text-secondary group-hover:text-foreground"
                            )} />

                            {!collapsed && (
                                <span className="font-mono text-xs uppercase tracking-[0.1em]">{item.label}</span>
                            )}
                        </button>
                    )
                })}
            </nav>

            {/* Collapse */}
            <div className="p-4 border-t border-primary/15">
                <button
                    onClick={() => setCollapsed(!collapsed)}
                    className="w-full flex items-center justify-center gap-2 p-2 rounded-lg text-secondary hover:text-foreground hover:bg-primary/5 transition-all"
                >
                    {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
                    {!collapsed && <span className="text-xs font-mono">Collapse</span>}
                </button>
            </div>
        </motion.aside>
    )
}
