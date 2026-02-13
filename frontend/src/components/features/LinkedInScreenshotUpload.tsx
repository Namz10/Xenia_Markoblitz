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

interface LinkedInScreenshotUploadProps {
    /** Called with extracted LinkedIn text when OCR succeeds */
    onTextExtracted: (text: string) => void
    /** Whether the component is disabled (e.g. during generation) */
    disabled?: boolean
    /** API base URL */
    apiBase?: string
}

type UploadState = "idle" | "dragging" | "uploading" | "success" | "error"

export const LinkedInScreenshotUpload = ({
    onTextExtracted,
    disabled = false,
    apiBase = "http://localhost:8000",
}: LinkedInScreenshotUploadProps) => {
    const [state, setState] = useState<UploadState>("idle")
    const [preview, setPreview] = useState<string | null>(null)
    const [extractedText, setExtractedText] = useState("")
    const [errorMsg, setErrorMsg] = useState("")
    const fileInputRef = useRef<HTMLInputElement>(null)

    const processFile = useCallback(async (file: File) => {
        // Validate
        const allowed = ["image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp", "image/tiff"]
        if (!allowed.includes(file.type)) {
            setState("error")
            setErrorMsg(`Unsupported format: ${file.type}`)
            return
        }

        // Show preview
        const reader = new FileReader()
        reader.onload = (e) => setPreview(e.target?.result as string)
        reader.readAsDataURL(file)

        // Upload
        setState("uploading")
        setErrorMsg("")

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

            if (data.success && data.extracted_text) {
                setState("success")
                setExtractedText(data.extracted_text)
                onTextExtracted(data.extracted_text)
            } else {
                setState("error")
                setErrorMsg(data.message || "OCR could not extract text from this image")
            }
        } catch (err) {
            setState("error")
            setErrorMsg(err instanceof Error ? err.message : "Upload failed")
        }
    }, [apiBase, onTextExtracted])

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setState("idle")
        if (disabled) return

        const file = e.dataTransfer.files?.[0]
        if (file) processFile(file)
    }, [disabled, processFile])

    const handleDragOver = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (!disabled) setState("dragging")
    }, [disabled])

    const handleDragLeave = useCallback((e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setState("idle")
    }, [])

    const handlePaste = useCallback((e: React.ClipboardEvent) => {
        if (disabled) return
        const items = e.clipboardData?.items
        if (!items) return

        for (const item of Array.from(items)) {
            if (item.type.startsWith("image/")) {
                const file = item.getAsFile()
                if (file) {
                    e.preventDefault()
                    processFile(file)
                    return
                }
            }
        }
    }, [disabled, processFile])

    const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (file) processFile(file)
    }, [processFile])

    const handleClear = () => {
        setState("idle")
        setPreview(null)
        setExtractedText("")
        setErrorMsg("")
        if (fileInputRef.current) fileInputRef.current.value = ""
    }

    const borderColor = {
        idle: "border-white/[0.06]",
        dragging: "border-blue-500/40",
        uploading: "border-amber-500/30",
        success: "border-emerald-500/30",
        error: "border-red-500/30",
    }[state]

    return (
        <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onPaste={handlePaste}
            tabIndex={0}
            className={`
                relative rounded-xl overflow-hidden transition-colors duration-200
                bg-white/[0.02] border ${borderColor}
                ${disabled ? "opacity-40 pointer-events-none" : "cursor-pointer"}
                ${state === "dragging" ? "bg-blue-500/[0.04]" : ""}
                focus:outline-none focus:border-white/[0.15]
            `}
        >
            <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/jpg,image/webp,image/bmp,image/tiff"
                onChange={handleFileSelect}
                className="hidden"
                disabled={disabled}
            />

            <AnimatePresence mode="wait">
                {/* ── IDLE / DRAG STATE ── */}
                {(state === "idle" || state === "dragging") && !preview && (
                    <motion.div
                        key="idle"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={() => fileInputRef.current?.click()}
                        className="flex items-center gap-3 px-4 py-3"
                    >
                        <div className="p-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
                            <ImagePlus className="h-4 w-4 text-neutral-400" />
                        </div>
                        <div className="flex-1 min-w-0">
                            <span className="text-[12px] font-mono text-neutral-400 block">
                                {state === "dragging"
                                    ? "Drop screenshot here..."
                                    : "LinkedIn Screenshot"}
                            </span>
                            <span className="text-[10px] font-mono text-neutral-600 block mt-0.5">
                                Drop, paste (Ctrl+V), or click to upload
                            </span>
                        </div>
                        <Upload className="h-3.5 w-3.5 text-neutral-600" />
                    </motion.div>
                )}

                {/* ── UPLOADING STATE ── */}
                {state === "uploading" && (
                    <motion.div
                        key="uploading"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="flex items-center gap-3 px-4 py-3"
                    >
                        <div className="p-2 rounded-lg bg-amber-500/[0.06] border border-amber-500/[0.15]">
                            <Loader2 className="h-4 w-4 text-amber-400 animate-spin" />
                        </div>
                        <div className="flex-1 min-w-0">
                            <span className="text-[12px] font-mono text-amber-400 block">
                                Running OCR extraction...
                            </span>
                            <span className="text-[10px] font-mono text-neutral-600 block mt-0.5">
                                Preprocessing → Tesseract → Cleaning
                            </span>
                        </div>
                        {preview && (
                            <img
                                src={preview}
                                alt="Preview"
                                className="h-10 w-10 rounded object-cover border border-white/[0.08] shrink-0"
                            />
                        )}
                    </motion.div>
                )}

                {/* ── SUCCESS STATE ── */}
                {state === "success" && (
                    <motion.div
                        key="success"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="px-4 py-3"
                    >
                        <div className="flex items-center gap-3">
                            <div className="p-2 rounded-lg bg-emerald-500/[0.06] border border-emerald-500/[0.15]">
                                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                            </div>
                            <div className="flex-1 min-w-0">
                                <span className="text-[12px] font-mono text-emerald-400 block">
                                    OCR Complete — {extractedText.length} chars extracted
                                </span>
                                <span className="text-[10px] font-mono text-neutral-600 block mt-0.5">
                                    Text injected into LinkedIn intel corpus
                                </span>
                            </div>
                            {preview && (
                                <img
                                    src={preview}
                                    alt="Uploaded"
                                    className="h-10 w-10 rounded object-cover border border-white/[0.08] shrink-0"
                                />
                            )}
                            <button
                                onClick={(e) => { e.stopPropagation(); handleClear() }}
                                className="p-1.5 rounded-md hover:bg-white/[0.06]"
                                style={{ transition: "background 0.15s" }}
                            >
                                <X className="h-3 w-3 text-neutral-500" />
                            </button>
                        </div>
                        {/* Collapsed text preview */}
                        <div className="mt-2 pl-11 max-h-[60px] overflow-y-auto no-scrollbar">
                            <p className="text-[11px] font-mono text-neutral-500 leading-relaxed line-clamp-3">
                                {extractedText}
                            </p>
                        </div>
                    </motion.div>
                )}

                {/* ── ERROR STATE ── */}
                {state === "error" && (
                    <motion.div
                        key="error"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="flex items-center gap-3 px-4 py-3"
                    >
                        <div className="p-2 rounded-lg bg-red-500/[0.06] border border-red-500/[0.15]">
                            <AlertCircle className="h-4 w-4 text-red-400" />
                        </div>
                        <div className="flex-1 min-w-0">
                            <span className="text-[12px] font-mono text-red-400 block">
                                OCR Failed
                            </span>
                            <span className="text-[10px] font-mono text-neutral-600 block mt-0.5">
                                {errorMsg}
                            </span>
                        </div>
                        <button
                            onClick={(e) => { e.stopPropagation(); handleClear() }}
                            className="p-1.5 rounded-md hover:bg-white/[0.06] shrink-0"
                            style={{ transition: "background 0.15s" }}
                        >
                            <X className="h-3 w-3 text-neutral-500" />
                        </button>
                    </motion.div>
                )}

                {/* ── IDLE WITH PREVIEW (file selected but not yet an active state) ── */}
                {state === "idle" && preview && (
                    <motion.div
                        key="idle-preview"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={() => fileInputRef.current?.click()}
                        className="flex items-center gap-3 px-4 py-3"
                    >
                        <div className="p-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
                            <ImagePlus className="h-4 w-4 text-neutral-400" />
                        </div>
                        <span className="text-[12px] font-mono text-neutral-400 flex-1">
                            Screenshot attached — click to replace
                        </span>
                        <img
                            src={preview}
                            alt="Preview"
                            className="h-10 w-10 rounded object-cover border border-white/[0.08] shrink-0"
                        />
                        <button
                            onClick={(e) => { e.stopPropagation(); handleClear() }}
                            className="p-1.5 rounded-md hover:bg-white/[0.06]"
                            style={{ transition: "background 0.15s" }}
                        >
                            <X className="h-3 w-3 text-neutral-500" />
                        </button>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
