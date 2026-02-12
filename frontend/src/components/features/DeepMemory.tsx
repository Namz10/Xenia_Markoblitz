import { useState } from "react"
import { OUTREACH_HISTORY, CHANNEL_ANALYTICS } from "@/lib/dummy-data"
import { ArrowUpRight, CheckCircle2, XCircle, MinusCircle, Search, Download, BarChart3 } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Cell } from "recharts"

const statusConfig = {
    Success: { icon: CheckCircle2, dotColor: "bg-emerald-500/60", textColor: "text-emerald-500/50" },
    Fail: { icon: XCircle, dotColor: "bg-red-500/60", textColor: "text-red-500/50" },
    "No Reply": { icon: MinusCircle, dotColor: "bg-neutral-600", textColor: "text-neutral-700" },
}

export const DeepMemory = () => {
    const [searchQuery, setSearchQuery] = useState("")
    const [showAnalytics, setShowAnalytics] = useState(false)

    const filteredHistory = OUTREACH_HISTORY.filter(entry =>
        entry.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        entry.company.toLowerCase().includes(searchQuery.toLowerCase()) ||
        entry.industry.toLowerCase().includes(searchQuery.toLowerCase())
    )

    const totalProspects = OUTREACH_HISTORY.length
    const successCount = OUTREACH_HISTORY.filter(e => e.status === "Success").length
    const successRate = Math.round((successCount / totalProspects) * 100)
    const topStrategy = "Technical Deep Dive"

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6"
        >
            {/* Stats Row */}
            <div className="flex items-center gap-8">
                {[
                    { label: "TOTAL PROSPECTS", value: totalProspects },
                    { label: "SUCCESS RATE", value: `${successRate}%` },
                    { label: "TOP STRATEGY", value: topStrategy },
                ].map((stat, i) => (
                    <motion.div
                        key={stat.label}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.08 }}
                        className="flex flex-col"
                    >
                        <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-500">{stat.label}</span>
                        <span className="text-sm font-mono text-white mt-0.5">{stat.value}</span>
                    </motion.div>
                ))}
            </div>

            {/* Search & Actions Bar */}
            <div className="flex items-center gap-3">
                <div className="flex-1 flex items-center gap-2 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3 py-2">
                    <Search className="h-3 w-3 text-neutral-600 shrink-0" />
                    <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Search by name, company, industry..."
                        className="flex-1 bg-transparent text-[12px] font-mono text-white placeholder:text-neutral-600 focus:outline-none"
                    />
                </div>
                <button
                    onClick={() => setShowAnalytics(!showAnalytics)}
                    className={`flex items-center gap-1.5 px-3 py-2 rounded-lg border text-[9px] font-mono tracking-[0.15em] uppercase ${showAnalytics
                        ? 'border-white/[0.12] text-neutral-300 bg-white/[0.04]'
                        : 'border-white/[0.06] text-neutral-600 hover:text-neutral-400'
                        }`}
                    style={{ transition: 'color 0.2s' }}
                >
                    <BarChart3 className="h-3 w-3" />
                    Analytics
                </button>
                <button
                    className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-white/[0.06] text-[9px] font-mono tracking-[0.15em] text-neutral-600 hover:text-neutral-400 uppercase"
                    style={{ transition: 'color 0.2s' }}
                >
                    <Download className="h-3 w-3" />
                    Export
                </button>
            </div>

            {/* Analytics Chart */}
            <AnimatePresence>
                {showAnalytics && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
                        className="overflow-hidden"
                    >
                        <div
                            className="rounded-xl border border-white/[0.06] p-5"
                            style={{ background: 'rgba(8,8,10,0.5)' }}
                        >
                            <span className="text-[10px] font-mono tracking-[0.2em] text-neutral-500 uppercase block mb-4">Channel Reply Rates</span>
                            <div className="h-[160px]">
                                <ResponsiveContainer width="100%" height="100%">
                                    <BarChart data={CHANNEL_ANALYTICS} barSize={20}>
                                        <XAxis
                                            dataKey="channel"
                                            tick={{ fill: 'rgba(255,255,255,0.25)', fontSize: 9, fontFamily: 'monospace' }}
                                            axisLine={false}
                                            tickLine={false}
                                        />
                                        <YAxis
                                            tick={{ fill: 'rgba(255,255,255,0.15)', fontSize: 9, fontFamily: 'monospace' }}
                                            axisLine={false}
                                            tickLine={false}
                                            unit="%"
                                        />
                                        <Bar dataKey="rate" radius={[4, 4, 0, 0]}>
                                            {CHANNEL_ANALYTICS.map((_, index) => (
                                                <Cell
                                                    key={`cell-${index}`}
                                                    fill={`rgba(255,255,255,${0.06 + index * 0.03})`}
                                                />
                                            ))}
                                        </Bar>
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Table */}
            <div className="overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left">
                        <thead>
                            <tr className="border-b border-white/[0.04]">
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Target</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Company</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Industry</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Date</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Channel</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Strategy</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase">Outcome</th>
                                <th className="px-4 py-3 text-[10px] font-mono font-normal tracking-[0.2em] text-neutral-500 uppercase text-right"></th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredHistory.map((entry, index) => {
                                const config = statusConfig[entry.status as keyof typeof statusConfig]
                                const dotColor = config?.dotColor || "bg-neutral-600"
                                const textColor = config?.textColor || "text-neutral-700"

                                return (
                                    <motion.tr
                                        key={entry.id}
                                        initial={{ opacity: 0 }}
                                        animate={{ opacity: 1 }}
                                        transition={{ delay: index * 0.04 }}
                                        className="border-b border-white/[0.02] hover:bg-white/[0.015] group cursor-pointer"
                                        style={{ transition: 'background 0s' }}
                                    >
                                        <td className="px-4 py-3 font-mono text-[12px] text-white">{entry.name}</td>
                                        <td className="px-4 py-3 font-mono text-[12px] text-neutral-500">{entry.company}</td>
                                        <td className="px-4 py-3 font-mono text-[10px] text-neutral-600">{entry.industry}</td>
                                        <td className="px-4 py-3 font-mono text-[11px] text-neutral-500">{entry.date}</td>
                                        <td className="px-4 py-3">
                                            <span className="text-[9px] font-mono text-neutral-600 tracking-[0.1em] uppercase bg-white/[0.03] px-1.5 py-0.5 rounded">
                                                {entry.channel}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3">
                                            <span className="text-[11px] font-mono text-neutral-500 tracking-[0.1em] uppercase">
                                                {entry.strategy}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3">
                                            <div className={`flex items-center gap-1.5 ${textColor}`}>
                                                <div className={`w-1 h-1 rounded-full ${dotColor}`} />
                                                <span className="text-[11px] font-mono uppercase tracking-[0.1em]">{entry.status}</span>
                                            </div>
                                        </td>
                                        <td className="px-4 py-3 text-right">
                                            <button
                                                className="p-1 text-neutral-800 hover:text-neutral-400 opacity-0 group-hover:opacity-100"
                                                style={{ transition: 'none' }}
                                            >
                                                <ArrowUpRight className="h-3 w-3" />
                                            </button>
                                        </td>
                                    </motion.tr>
                                )
                            })}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Results count */}
            <div className="flex justify-between items-center">
                <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-700">
                    {filteredHistory.length} OF {totalProspects} RECORDS
                </span>
            </div>
        </motion.div>
    )
}
