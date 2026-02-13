import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { ChevronDown, ChevronRight, ExternalLink } from "lucide-react"
import { SCRAPED_DATA } from "@/lib/dummy-data"

type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue }

const JsonNode = ({ keyName, value, depth = 0, defaultOpen = false }: {
    keyName: string
    value: JsonValue
    depth?: number
    defaultOpen?: boolean
}) => {
    const [open, setOpen] = useState(defaultOpen || depth < 1)
    const isObject = typeof value === 'object' && value !== null && !Array.isArray(value)
    const isArray = Array.isArray(value)
    const isExpandable = isObject || isArray

    if (!isExpandable) {
        return (
            <div className="flex items-baseline gap-2 py-0.5" style={{ paddingLeft: `${depth * 16}px` }}>
                <span className="text-[11px] font-mono text-neutral-500">{keyName}:</span>
                <span className={`text-[11px] font-mono ${typeof value === 'string' ? 'text-emerald-400/70' :
                    typeof value === 'number' ? 'text-blue-400/70' :
                        typeof value === 'boolean' ? 'text-amber-400/70' :
                            'text-neutral-600'
                    }`}>
                    {typeof value === 'string' ? `"${value}"` : String(value)}
                </span>
            </div>
        )
    }

    const entries = isArray
        ? (value as JsonValue[]).map((v, i) => [String(i), v] as [string, JsonValue])
        : Object.entries(value as Record<string, JsonValue>)

    const previewText = isArray ? `[${entries.length}]` : `{${entries.length}}`

    return (
        <div>
            <button
                onClick={() => setOpen(!open)}
                className="flex items-center gap-1 py-0.5 w-full text-left group"
                style={{ paddingLeft: `${depth * 16}px`, transition: 'none' }}
            >
                {open
                    ? <ChevronDown className="h-2.5 w-2.5 text-neutral-600 shrink-0" />
                    : <ChevronRight className="h-2.5 w-2.5 text-neutral-700 shrink-0" />
                }
                <span className="text-[11px] font-mono text-neutral-400 group-hover:text-neutral-300">{keyName}</span>
                <span className="text-[10px] font-mono text-neutral-700 ml-1">{previewText}</span>
            </button>
            <AnimatePresence>
                {open && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.2 }}
                        className="overflow-hidden"
                    >
                        {entries.map(([k, v]) => (
                            <JsonNode key={k} keyName={k} value={v} depth={depth + 1} />
                        ))}
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}

export const ScrapedDataViewer = ({ data }: { data?: any }) => {
    const [viewMode, setViewMode] = useState<'tree' | 'raw'>('tree')

    const displayData = data || SCRAPED_DATA

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="space-y-4"
        >
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 uppercase block">Raw Scraped Data</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent mt-1.5" />
                </div>
                <div className="flex items-center gap-1">
                    <div className="inline-flex items-center rounded-full bg-black/50 border border-white/[0.08] p-[2px]">
                        {(['tree', 'raw'] as const).map((mode) => (
                            <button
                                key={mode}
                                onClick={() => setViewMode(mode)}
                                className="relative px-3 py-1"
                                style={{ transition: 'none' }}
                            >
                                {viewMode === mode && (
                                    <motion.div
                                        layoutId="view-mode-pill"
                                        className="absolute inset-0 bg-white/[0.08] rounded-full"
                                        transition={{ type: "spring", stiffness: 400, damping: 30 }}
                                    />
                                )}
                                <span className={`text-[9px] font-mono tracking-[0.15em] uppercase relative z-10 ${viewMode === mode ? 'text-neutral-300' : 'text-neutral-600'
                                    }`}>
                                    {mode}
                                </span>
                            </button>
                        ))}
                    </div>
                </div>
            </div>

            {/* Source info bar */}
            <div className="flex items-center gap-4 text-[9px] font-mono text-neutral-600">
                <div className="flex items-center gap-1.5">
                    <div className="w-1.5 h-1.5 rounded-full bg-emerald-500/60" />
                    <span className="uppercase tracking-[0.15em]">Source: {SCRAPED_DATA.source}</span>
                </div>
                <span>·</span>
                <span className="tracking-[0.1em]">Fetched: {new Date(SCRAPED_DATA.fetchedAt).toLocaleString()}</span>
                {SCRAPED_DATA.additionalSources.twitter && (
                    <>
                        <span>·</span>
                        <span className="tracking-[0.1em]">+ Twitter, GitHub</span>
                    </>
                )}
            </div>

            {/* Content */}
            <div
                className="rounded-xl border border-white/[0.06] overflow-hidden"
                style={{
                    background: 'rgba(8,8,10,0.6)',
                }}
            >
                {viewMode === 'tree' ? (
                    <div className="p-4 max-h-[400px] overflow-y-auto no-scrollbar">
                        {Object.entries(displayData).map(([key, value]) => (
                            <JsonNode
                                key={key}
                                keyName={key}
                                value={value as JsonValue}
                                defaultOpen={key === 'profile'}
                            />
                        ))}
                    </div>
                ) : (
                    <div className="p-4 max-h-[400px] overflow-y-auto no-scrollbar">
                        <pre className="text-[10px] font-mono text-neutral-500 leading-relaxed whitespace-pre-wrap break-words">
                            {JSON.stringify(displayData, null, 2)}
                        </pre>
                    </div>
                )}
            </div>
        </motion.div>
    )
}
