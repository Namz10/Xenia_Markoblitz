import { useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { TargetAcquisition } from '@/components/features/TargetAcquisition'
import { PersonaHUD } from '@/components/features/PersonaHUD'
import { HyperComms } from '@/components/features/HyperComms'
import { DeepMemory } from '@/components/features/DeepMemory'
import { AnimatePresence, motion } from 'framer-motion'
import { Settings } from 'lucide-react'

function App() {
  const [activeTab, setActiveTab] = useState("target")
  const [scanComplete, setScanComplete] = useState(false)

  return (
    <div className="flex h-screen overflow-hidden font-sans bg-[#050505]">
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />

      <main className="flex-1 overflow-y-auto relative no-scrollbar">
        <AnimatePresence mode="wait">
          {activeTab === "target" && (
            <motion.div
              key="target"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.4 }}
            >
              <TargetAcquisition onScanComplete={() => setScanComplete(true)} />

              {scanComplete && (
                <motion.div
                  initial={{ opacity: 0, y: 40 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.6, delay: 0.3, ease: [0.4, 0, 0.2, 1] }}
                  className="px-8 pb-32 space-y-10 relative z-10"
                >
                  {/* Section divider — faint gradient line + micro label */}
                  <div className="flex items-center gap-6">
                    <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-700 uppercase">
                      Persona Synthesized
                    </span>
                    <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                  </div>

                  <PersonaHUD />

                  {/* Another divider */}
                  <div className="flex items-center gap-6">
                    <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-700 uppercase">
                      Outreach Variants
                    </span>
                    <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                  </div>

                  <HyperComms />
                </motion.div>
              )}
            </motion.div>
          )}

          {activeTab === "comms" && (
            <motion.div
              key="comms"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
              className="p-8 relative min-h-screen"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />

              {/* Watermark */}
              <div className="absolute top-8 left-8 pointer-events-none select-none z-0">
                <span
                  className="font-black uppercase leading-none"
                  style={{ fontSize: '12vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}
                >
                  MESSAGES
                </span>
              </div>

              <div className="max-w-5xl mx-auto space-y-8 relative z-10 pt-[10vh]">
                <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 uppercase">
                  Generated outreach variants ready to deploy
                </span>
                <HyperComms />
              </div>
            </motion.div>
          )}

          {activeTab === "memory" && (
            <motion.div
              key="memory"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
              className="p-8 relative min-h-screen"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />

              {/* Watermark */}
              <div className="absolute top-8 left-8 pointer-events-none select-none z-0">
                <span
                  className="font-black uppercase leading-none"
                  style={{ fontSize: '12vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}
                >
                  MEMORY
                </span>
              </div>

              <div className="max-w-6xl mx-auto space-y-8 relative z-10 pt-[10vh]">
                <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 uppercase">
                  Prospect history and outreach performance
                </span>
                <DeepMemory />
              </div>
            </motion.div>
          )}

          {activeTab === "config" && (
            <motion.div
              key="config"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3 }}
              className="p-8 flex items-center justify-center min-h-screen relative"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />

              {/* Watermark */}
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-0">
                <span
                  className="font-black uppercase leading-none"
                  style={{ fontSize: '15vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}
                >
                  CONFIG
                </span>
              </div>

              <div className="text-center space-y-4 relative z-10">
                <div className="inline-flex items-center justify-center w-12 h-12 rounded-sm border border-white/[0.06]">
                  <Settings className="h-4 w-4 text-neutral-600" />
                </div>
                <p className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 uppercase">
                  LLM settings • API keys • Channels
                </p>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  )
}

export default App
