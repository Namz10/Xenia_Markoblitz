import { useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { TargetAcquisition } from '@/components/features/TargetAcquisition'
import { PersonaHUD } from '@/components/features/PersonaHUD'
import { HyperComms } from '@/components/features/HyperComms'
import { DeepMemory } from '@/components/features/DeepMemory'
import { ScrapedDataViewer } from '@/components/features/ScrapedDataViewer'
import { ConfigPanel } from '@/components/features/ConfigPanel'
import { AnimatePresence, motion } from 'framer-motion'
import { MOTION } from '@/lib/motion-config'

function App() {
  const [activeTab, setActiveTab] = useState("target")
  const [scanComplete, setScanComplete] = useState(false)
  const [targetState, setTargetState] = useState({ url: '', stage: 'idle' as 'idle' | 'generating' | 'results' })
  const [personaData, setPersonaData] = useState<any>(null)
  const [outreachData, setOutreachData] = useState<any>(null)
  const [scrapedData, setScrapedData] = useState<any>(null)

  return (
    <div className="min-h-screen font-sans bg-[#050505] relative">
      {/* Top toolbar — floats above everything */}
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />

      <main className="w-full overflow-y-auto relative no-scrollbar">
        <AnimatePresence mode="wait">
          {activeTab === "target" && (
            <motion.div
              layout
              key="target"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: MOTION.duration.ui }}
              className="min-h-screen"
              style={{ pointerEvents: 'none' }}
            >
              <div style={{ pointerEvents: 'auto' }}>
                <TargetAcquisition
                  onScanComplete={() => setScanComplete(true)}
                  url={targetState.url}
                  stage={targetState.stage}
                  onUrlChange={(url) => setTargetState(prev => ({ ...prev, url }))}
                  onStageChange={(stage) => setTargetState(prev => ({ ...prev, stage }))}
                  onDataReceived={(data) => {
                    setPersonaData(data.persona || data)
                    setOutreachData(data.outreach)
                    setScrapedData(data.persona?.metadata?.platform_sources) // Or use a flattened scrape result
                      // For visualization, we can use the whole data object
                      ; (window as any)._lastPersonaData = data
                  }}
                />

                {scanComplete && (
                  <motion.div
                    initial={{ opacity: 0, y: 40 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6, delay: 0.3, ease: MOTION.ease.premium }}
                    className="px-8 pb-32 space-y-10 relative z-10"
                  >
                    <div className="flex items-center gap-6">
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                      <span className="text-[10px] font-mono tracking-[0.2em] text-blue-400/50 uppercase">
                        Persona Synthesized
                      </span>
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                    </div>
                    <PersonaHUD data={personaData} />

                    <div className="flex items-center gap-6">
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                      <span className="text-[10px] font-mono tracking-[0.2em] text-violet-400/50 uppercase">
                        Scraped Intel
                      </span>
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                    </div>
                    <ScrapedDataViewer data={personaData} />

                    <div className="flex items-center gap-6">
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                      <span className="text-[10px] font-mono tracking-[0.2em] text-emerald-400/50 uppercase">
                        Outreach Variants
                      </span>
                      <div className="h-px flex-1 bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
                    </div>
                    <HyperComms data={outreachData} />
                  </motion.div>
                )}
              </div>
            </motion.div>
          )}

          {activeTab === "comms" && (
            <motion.div
              key="comms"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: MOTION.duration.ui }}
              className="p-8 pt-16 relative min-h-screen"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />
              <div className="absolute top-16 left-8 pointer-events-none select-none z-0">
                <span className="font-black uppercase leading-none" style={{ fontSize: '12vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}>MESSAGES</span>
              </div>
              <div className="max-w-5xl mx-auto space-y-8 relative z-10 pt-[8vh]">
                <span className="text-[10px] font-mono tracking-[0.2em] text-neutral-500 uppercase">Generated outreach variants ready to deploy</span>
                <HyperComms data={outreachData} />
              </div>
            </motion.div>
          )}

          {activeTab === "memory" && (
            <motion.div
              key="memory"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: MOTION.duration.ui }}
              className="p-8 pt-16 relative min-h-screen"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />
              <div className="absolute top-16 left-8 pointer-events-none select-none z-0">
                <span className="font-black uppercase leading-none" style={{ fontSize: '12vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}>MEMORY</span>
              </div>
              <div className="max-w-6xl mx-auto space-y-8 relative z-10 pt-[8vh]">
                <span className="text-[10px] font-mono tracking-[0.2em] text-neutral-500 uppercase">Prospect history and outreach performance</span>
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
              transition={{ duration: MOTION.duration.ui }}
              className="p-8 pt-16 relative min-h-screen"
            >
              <div className="fixed inset-0 bg-grid pointer-events-none opacity-15" />
              <div className="absolute top-16 left-8 pointer-events-none select-none z-0">
                <span className="font-black uppercase leading-none" style={{ fontSize: '12vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em' }}>CONFIG</span>
              </div>
              <div className="max-w-6xl mx-auto space-y-8 relative z-10 pt-[8vh]">
                <span className="text-[10px] font-mono tracking-[0.2em] text-neutral-500 uppercase">Engine configuration and batch operations</span>
                <ConfigPanel />
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  )
}

export default App
