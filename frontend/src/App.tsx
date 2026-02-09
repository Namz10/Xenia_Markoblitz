import { useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { TargetAcquisition } from '@/components/features/TargetAcquisition'
import { PersonaHUD } from '@/components/features/PersonaHUD'
import { HyperComms } from '@/components/features/HyperComms'
import { DeepMemory } from '@/components/features/DeepMemory'
import { AnimatePresence, motion } from 'framer-motion'
import { Settings, Zap } from 'lucide-react'

function App() {
  const [activeTab, setActiveTab] = useState("target")
  const [scanComplete, setScanComplete] = useState(false)

  return (
    <div className="flex h-screen overflow-hidden font-sans bg-black">
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />

      <main className="flex-1 overflow-y-auto relative no-scrollbar">
        <AnimatePresence mode="wait">
          {activeTab === "target" && (
            <motion.div
              key="target"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <TargetAcquisition onScanComplete={() => setScanComplete(true)} />

              {scanComplete && (
                <motion.div
                  initial={{ opacity: 0, y: 40 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: 0.2 }}
                  className="p-6 space-y-8 relative z-10"
                >
                  <div className="flex items-center gap-4">
                    <div className="h-px bg-gradient-to-r from-transparent via-primary/30 to-transparent flex-1" />
                    <span className="text-xs font-mono text-primary/50 uppercase tracking-[0.2em] text-glow flex items-center gap-2">
                      <Zap className="h-3 w-3" />
                      Persona Synthesized
                    </span>
                    <div className="h-px bg-gradient-to-r from-transparent via-primary/30 to-transparent flex-1" />
                  </div>

                  <PersonaHUD />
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
              className="p-8 relative"
            >
              <div className="fixed inset-0 bg-stars pointer-events-none" />
              <div className="fixed inset-0 bg-nebula pointer-events-none" />

              <div className="max-w-7xl mx-auto space-y-8 relative z-10">
                <div>
                  <h1 className="text-2xl font-light tracking-[0.2em] uppercase text-foreground text-glow-strong mb-2">
                    Message Library
                  </h1>
                  <p className="text-secondary text-sm">
                    Generated outreach variants ready to deploy
                  </p>
                </div>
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
              className="p-8 relative"
            >
              <div className="fixed inset-0 bg-stars pointer-events-none" />
              <div className="fixed inset-0 bg-nebula pointer-events-none" />

              <div className="max-w-6xl mx-auto space-y-8 relative z-10">
                <div>
                  <h1 className="text-2xl font-light tracking-[0.2em] uppercase text-foreground text-glow-strong mb-2">
                    Knowledge Base
                  </h1>
                  <p className="text-secondary text-sm">
                    Prospect history and outreach performance
                  </p>
                </div>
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
              className="p-8 flex items-center justify-center min-h-[60vh] relative"
            >
              <div className="fixed inset-0 bg-stars pointer-events-none" />
              <div className="fixed inset-0 bg-nebula pointer-events-none" />

              <div className="text-center space-y-4 relative z-10">
                <div className="inline-flex items-center justify-center w-16 h-16 rounded-xl glass glow-cyan">
                  <Settings className="h-6 w-6 text-primary" />
                </div>
                <h2 className="text-xl font-light tracking-[0.15em] uppercase text-foreground text-glow-strong">
                  System Configuration
                </h2>
                <p className="text-secondary text-sm max-w-sm">
                  LLM settings, API keys, channel configurations, and preferences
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
