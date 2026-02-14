import { useState, useRef, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { ImagePlus, X, Loader2, CheckCircle2, AlertCircle, Upload } from "lucide-react"

/**
 * LinkedInScreenshotUpload — drag-and-drop / paste / click-to-upload component
 * for LinkedIn profile screenshots.
 *
 * Sends the image to POST /upload-screenshot, receives OCR-extracted text,
 * and calls onTextExtracted so the parent can inject it into the pipeline.
 */

interface OCRResult {
    type: "headline" | "experience"
    text: string
    raw_text: string
    image_path?: string
}

interface UploadItem {
    id: string
    file: File
    preview: string
    status: "uploading" | "success" | "error"
    error?: string
    extractedText?: string
    rawText?: string
    type: "headline" | "experience"
}

interface LinkedInScreenshotUploadProps {
    /** Called with the list of extracted results when updates occur */
    onScreenshotsUpdated: (results: OCRResult[]) => void
    /** Whether the component is disabled */
    disabled?: boolean
    /** API base URL */
    apiBase?: string
}

export const LinkedInScreenshotUpload = ({
    onScreenshotsUpdated,
    disabled = false,
    apiBase = "http://localhost:8000",
}: LinkedInScreenshotUploadProps) => {
    const [uploads, setUploads] = useState<UploadItem[]>([])
    const fileInputRef = useRef<HTMLInputElement>(null)

    const updateResults = useCallback((items: UploadItem[]) => {
        const results: OCRResult[] = items
            .filter(item => item.status === "success" && item.extractedText)
            .map(item => ({
                type: item.type,
                text: item.extractedText!,
                raw_text: item.rawText || item.extractedText!,
            }))
        onScreenshotsUpdated(results)
    }, [onScreenshotsUpdated])

    const uploadFile = async (id: string, file: File) => {
        try {
            const formData = new FormData()
            formData.append("file", file)

            const response = await fetch(`${apiBase}/upload-screenshot`, {
                method: "POST",
                body: formData,
            })

            if (!response.ok) {
                const err = await response.json()
                throw new Error(err.detail || "Upload failed")
            }

            const data = await response.json()

            if (data.success) {
                setUploads(prev => {
                    const next = prev.map(item =>
                        item.id === id
                            ? { ...item, status: "success" as const, extractedText: data.ocr_result?.cleaned || data.extracted_text, rawText: data.ocr_result?.raw_text || data.extracted_text }
                            : item
                    )
                    updateResults(next)
                    return next
                })
            } else {
                throw new Error(data.message || "OCR failed")
            }
        } catch (err) {
            setUploads(prev => prev.map(item =>
                item.id === id
                    ? { ...item, status: "error" as const, error: err instanceof Error ? err.message : "Error" }
                    : item
            ))
        }
    }

    const processFiles = useCallback((files: FileList | File[]) => {
        const newItems: UploadItem[] = Array.from(files).map(file => {
            const id = Math.random().toString(36).substr(2, 9)
            const preview = URL.createObjectURL(file)

            // Auto-detect type if possible or default to headline for first, experience for others?
            // For now, default to headline
            return {
                id,
                file,
                preview,
                status: "uploading",
                type: "headline"
            }
        })

        setUploads(prev => [...prev, ...newItems])
        newItems.forEach(item => uploadFile(item.id, item.file))
    }, [apiBase])

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        if (disabled) return
        if (e.dataTransfer.files) processFiles(e.dataTransfer.files)
    }

    const handlePaste = (e: React.ClipboardEvent) => {
        if (disabled) return
        const items = e.clipboardData?.items
        const files: File[] = []
        for (const item of Array.from(items || [])) {
            if (item.type.startsWith("image/")) {
                const file = item.getAsFile()
                if (file) files.push(file)
            }
        }
        if (files.length > 0) processFiles(files)
    }

    const removeItem = (id: string) => {
        setUploads(prev => {
            const next = prev.filter(item => item.id !== id)
            updateResults(next)
            return next
        })
    }

    const toggleType = (id: string) => {
        setUploads(prev => {
            const next = prev.map(item =>
                item.id === id
                    ? { ...item, type: item.type === "headline" ? "experience" : ("headline" as const) }
                    : item
            )
            updateResults(next)
            return next
        })
    }

    return (
        <div
            onDrop={handleDrop}
            onDragOver={e => e.preventDefault()}
            onPaste={handlePaste}
            className={`space-y-4 ${disabled ? "opacity-50 pointer-events-none" : ""}`}
        >
            {/* Upload Area */}
            <div
                onClick={() => fileInputRef.current?.click()}
                className="group relative rounded-2xl border-2 border-dashed border-white/[0.08] bg-white/[0.02] hover:bg-white/[0.04] hover:border-white/[0.15] transition-all cursor-pointer p-8 text-center"
                style={{
                    boxShadow: 'inset 0 0 40px rgba(255,255,255,0.01)'
                }}
            >
                <div className="absolute inset-0 bg-gradient-to-b from-white/[0.02] to-transparent opacity-0 group-hover:opacity-100 transition-opacity rounded-2xl" />

                <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    accept="image/*"
                    className="hidden"
                    onChange={e => e.target.files && processFiles(e.target.files)}
                />

                <div className="flex flex-col items-center gap-3 relative z-10">
                    <div className="p-4 rounded-full bg-white/[0.05] border border-white/[0.1] group-hover:scale-110 group-hover:border-white/[0.2] group-hover:shadow-[0_0_20px_rgba(255,255,255,0.05)] transition-all duration-300">
                        <Upload className="h-6 w-6 text-neutral-400 group-hover:text-white" />
                    </div>
                    <div className="space-y-1.5">
                        <p className="text-base font-mono font-medium text-white/90">Click or Drag LinkedIn Screenshots</p>
                        <p className="text-[11px] font-mono text-neutral-500 uppercase tracking-[0.2em]">Capture Headline, About, or Experience sections</p>
                    </div>
                </div>
            </div>

            {/* Upload List */}
            <div className="grid grid-cols-1 gap-3">
                <AnimatePresence>
                    {uploads.map((item) => (
                        <motion.div
                            key={item.id}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, scale: 0.95 }}
                            className="flex items-center gap-4 p-4 rounded-2xl bg-white/[0.03] border border-white/[0.08] hover:border-white/[0.12] transition-colors"
                            style={{
                                backdropFilter: 'blur(10px)',
                                WebkitBackdropFilter: 'blur(10px)',
                            }}
                        >
                            {/* Thumbnail */}
                            <div className="relative h-14 w-14 rounded-xl overflow-hidden border border-white/[0.1] shrink-0 shadow-lg">
                                <img src={item.preview} className="h-full w-full object-cover transition-transform duration-500 hover:scale-110" />
                                {item.status === "uploading" && (
                                    <div className="absolute inset-0 bg-black/60 flex items-center justify-center backdrop-blur-[2px]">
                                        <Loader2 className="h-5 w-5 text-white animate-spin" />
                                    </div>
                                )}
                            </div>

                            {/* Info */}
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center justify-between gap-2 mb-2">
                                    <span className="text-[13px] font-mono text-white/80 truncate font-medium">
                                        {item.file.name}
                                    </span>
                                    <div className="flex items-center gap-2 shrink-0">
                                        {item.status === "success" && <CheckCircle2 className="h-4 w-4 text-emerald-400" />}
                                        {item.status === "error" && <AlertCircle className="h-4 w-4 text-red-400" />}
                                        <button
                                            onClick={() => removeItem(item.id)}
                                            className="p-1.5 rounded-lg hover:bg-white/[0.08] text-neutral-500 hover:text-white transition-colors"
                                        >
                                            <X className="h-4 w-4" />
                                        </button>
                                    </div>
                                </div>

                                <div className="flex items-center gap-4">
                                    {/* Type Toggle */}
                                    <button
                                        onClick={() => toggleType(item.id)}
                                        className={`text-[10px] font-mono tracking-[0.15em] uppercase px-3 py-1 rounded-full border transition-all duration-300 active:scale-95 ${item.type === "headline"
                                                ? "bg-blue-500/10 border-blue-500/30 text-blue-400 hover:bg-blue-500/20 shadow-[0_0_15px_rgba(59,130,246,0.1)]"
                                                : "bg-purple-500/10 border-purple-500/30 text-purple-400 hover:bg-purple-500/20 shadow-[0_0_15px_rgba(168,85,247,0.1)]"
                                            }`}
                                    >
                                        SECTION: {item.type}
                                    </button>

                                    {item.status === "error" && (
                                        <span className="text-[11px] font-mono text-red-400/90 truncate">
                                            {item.error}
                                        </span>
                                    )}
                                    {item.status === "success" && (
                                        <span className="text-[11px] font-mono text-neutral-500 truncate tracking-wide">
                                            {item.extractedText?.length || 0} chars intelligence extracted
                                        </span>
                                    )}
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </AnimatePresence>
            </div>
        </div>
    )
}
