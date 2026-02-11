import { motion } from "framer-motion"
import { Target, MessageCircle, Database, Settings } from "lucide-react"
import { cn } from "@/lib/utils"

const menuItems = [
    { id: "target", label: "GENERATE", icon: Target },
    { id: "comms", label: "MESSAGES", icon: MessageCircle },
    { id: "memory", label: "MEMORY", icon: Database },
    { id: "config", label: "CONFIG", icon: Settings },
]

export const Sidebar = ({ activeTab, onTabChange }: { activeTab: string, onTabChange: (id: string) => void }) => {
    return (
        <motion.header
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.4, 0, 0.2, 1] }}
            className="fixed top-0 left-0 right-0 z-[60] pointer-events-none"
        >
            <div className="flex items-center justify-between px-6 py-3 pointer-events-auto">
                {/* Logo — left */}
                <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono font-bold text-white tracking-tight">VOID</span>
                    <span className="text-[11px] font-mono text-neutral-600 tracking-tight">REACH</span>
                </div>

                {/* Navigation — center */}
                <nav className="flex items-center gap-1">
                    {menuItems.map((item) => {
                        const Icon = item.icon
                        const isActive = activeTab === item.id
                        return (
                            <button
                                key={item.id}
                                onClick={() => onTabChange(item.id)}
                                className={cn(
                                    "flex items-center gap-2 px-3 py-1.5 rounded-full text-[10px] font-mono tracking-[0.12em]",
                                    isActive
                                        ? "text-black bg-white"
                                        : "text-neutral-500 hover:text-white"
                                )}
                                style={{ transition: 'color 0s, background 0s' }}
                            >
                                <Icon className="h-3 w-3" />
                                {item.label}
                            </button>
                        )
                    })}
                </nav>

                {/* Status — right */}
                <div className="flex items-center gap-2">
                    <div className="w-[4px] h-[4px] rounded-full bg-emerald-500/80" />
                    <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-600 uppercase">LLAMA 3.1 ONLINE</span>
                </div>
            </div>
        </motion.header>
    )
}
