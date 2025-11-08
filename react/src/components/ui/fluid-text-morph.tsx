import React, { useState, useEffect } from "react";
import { motion, AnimatePresence } from "motion/react";
import { cn } from "@/lib/utils";

// Props interface
interface FluidTextMorphProps {
    wordPairs: [string, string][];
    className?: string;
    // Allows for custom animation props to be passed
    animationProps?: {
        initialColor?: string;
        animateColor?: string;
        exitColor?: string;
    };
}

// Reusable component logic
export function FluidTextMorph({
    wordPairs,
    className,
    animationProps = {},
}: FluidTextMorphProps) {
    const [index, setIndex] = useState(0);
    const [word, setWord] = useState(wordPairs[index][0]);

    // Default colors are now CSS variables for theming
    const {
        initialColor = "hsl(var(--primary))",
        animateColor = "hsl(var(--foreground))",
        exitColor = "hsl(var(--destructive))",
    } = animationProps;

    useEffect(() => {
        if (wordPairs && wordPairs.length > 0) {
            setWord(wordPairs[index][0]);
        }
    }, [index, wordPairs]);

    const handleHover = () => {
        setWord(wordPairs[index][1]);
    };

    const handleHoverEnd = () => {
        setWord(wordPairs[index][0]);
    };

    const handleClick = () => {
        setIndex((prev) => (prev + 1) % wordPairs.length);
    };

    const letters = word.split("");

    // Clean, reusable markup
    return (
        <div
            className={cn(
                "relative flex cursor-pointer items-center justify-center text-6xl font-bold sm:text-8xl",
                className
            )}
            onMouseEnter={handleHover}
            onMouseLeave={handleHoverEnd}
            onClick={handleClick}
        >
            <AnimatePresence>
                {letters.map((letter, i) => (
                    <motion.span
                        key={`letter-${i}`}
                        layoutId={`letter-${i}`}
                        // Theming with CSS variables
                        initial={{ opacity: 0, y: 30, scale: 0.8, color: initialColor }}
                        animate={{
                            opacity: 1,
                            y: 0,
                            scale: 1,
                            color: animateColor,
                            transition: {
                                type: "spring" as const,
                                damping: 15,
                                stiffness: 200,
                                delay: i * 0.05,
                            },
                        }}
                        exit={{
                            opacity: 0,
                            y: -30,
                            scale: 0.8,
                            color: exitColor,
                            transition: {
                                type: "spring" as const,
                                damping: 15,
                                stiffness: 200,
                                delay: (letters.length - 1 - i) * 0.05,
                            },
                        }}
                        className="relative"
                    >
                        {letter}
                    </motion.span>
                ))}
            </AnimatePresence>
        </div>
    );
}

