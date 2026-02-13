"use client"

import { useEffect, useRef } from "react"
import createGlobe from "cobe"
import { cn } from "@/lib/utils"

const GLOBE_CONFIG = {
    width: 800,
    height: 800,
    onRender: () => { },
    devicePixelRatio: 2,
    phi: 0,
    theta: 0.3,
    dark: 1,
    diffuse: 0.4,
    mapSamples: 16000,
    mapBrightness: 6,
    baseColor: [0.1, 0.2, 0.3] as [number, number, number],
    markerColor: [56 / 255, 189 / 255, 248 / 255] as [number, number, number],
    glowColor: [0.1, 0.3, 0.5] as [number, number, number],
    markers: [
        { location: [14.5995, 120.9842] as [number, number], size: 0.03 },
        { location: [19.076, 72.8777] as [number, number], size: 0.1 },
        { location: [23.8103, 90.4125] as [number, number], size: 0.05 },
        { location: [30.0444, 31.2357] as [number, number], size: 0.07 },
        { location: [39.9042, 116.4074] as [number, number], size: 0.08 },
        { location: [-23.5505, -46.6333] as [number, number], size: 0.1 },
        { location: [19.4326, -99.1332] as [number, number], size: 0.1 },
        { location: [40.7128, -74.006] as [number, number], size: 0.1 },
        { location: [34.6937, 135.5022] as [number, number], size: 0.05 },
        { location: [41.0082, 28.9784] as [number, number], size: 0.06 },
    ],
}

export function Globe({ className }: { className?: string }) {
    let phi = 0
    let width = 0
    const canvasRef = useRef<HTMLCanvasElement>(null)
    const pointerInteracting = useRef<number | null>(null)
    const rotationRef = useRef(0)

    const updatePointerInteraction = (value: number | null) => {
        pointerInteracting.current = value
        if (canvasRef.current) {
            canvasRef.current.style.cursor = value !== null ? "grabbing" : "grab"
        }
    }

    const updateMovement = (clientX: number) => {
        if (pointerInteracting.current !== null) {
            const delta = clientX - pointerInteracting.current
            rotationRef.current += delta / 1400
        }
    }

    useEffect(() => {
        const onResize = () => {
            if (canvasRef.current) {
                width = canvasRef.current.offsetWidth
            }
        }

        window.addEventListener("resize", onResize)
        onResize()

        const globe = createGlobe(canvasRef.current!, {
            ...GLOBE_CONFIG,
            width: width * 2,
            height: width * 2,
            onRender: (state) => {
                if (!pointerInteracting.current) phi += 0.003
                state.phi = phi + rotationRef.current
                state.width = width * 2
                state.height = width * 2
            },
        })

        setTimeout(() => {
            if (canvasRef.current) {
                canvasRef.current.style.opacity = "1"
            }
        }, 0)

        return () => {
            globe.destroy()
            window.removeEventListener("resize", onResize)
        }
    }, [])

    return (
        <div className={cn("mx-auto aspect-[1/1] w-full max-w-[600px]", className)}>
            <canvas
                className="size-full opacity-0 transition-opacity duration-500"
                ref={canvasRef}
                onPointerDown={(e) => {
                    pointerInteracting.current = e.clientX
                    updatePointerInteraction(e.clientX)
                }}
                onPointerUp={() => updatePointerInteraction(null)}
                onPointerOut={() => updatePointerInteraction(null)}
                onMouseMove={(e) => updateMovement(e.clientX)}
                onTouchMove={(e) => e.touches[0] && updateMovement(e.touches[0].clientX)}
            />
        </div>
    )
}
