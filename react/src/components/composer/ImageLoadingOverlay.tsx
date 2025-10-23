"use client";

import { cn } from "@/lib/utils";
import { AnimatePresence, motion } from "motion/react";

interface ImageLoadingOverlayProps {
    isVisible: boolean;
    progress?: number;
    mode?: "3d" | "dark" | "creative";
    className?: string;
}

export default function ImageLoadingOverlay({
    isVisible,
    progress = 0,
    mode = "3d",
    className,
}: ImageLoadingOverlayProps) {
    return (
        <AnimatePresence>
            {isVisible && (
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className={cn(
                        "absolute inset-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur-sm",
                        "flex flex-col items-center justify-center z-50 rounded-2xl",
                        className,
                    )}
                >
                    {/* Simple Loader */}
                    <div className="relative mb-6">
                        <motion.div
                            className="w-12 h-12 border-3 border-slate-200 dark:border-slate-700 border-t-purple-500 rounded-full"
                            animate={{ rotate: 360 }}
                            transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                        />
                    </div>

                    {/* Simple Loading Message */}
                    <div className="text-center">
                        <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
                            Generating Image...
                        </h3>
                        <p className="text-sm text-slate-600 dark:text-slate-300">
                            Please wait
                        </p>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
}
