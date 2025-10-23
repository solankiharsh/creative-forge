"use client";

import { Lock, Unlock } from "lucide-react";

interface LockIconProps {
    isLocked: boolean;
    onClick?: () => void;
    className?: string;
}

export function LockIcon({ isLocked, onClick, className = "" }: LockIconProps) {
    return (
        <button
            onClick={onClick}
            className={`inline-flex items-center justify-center w-6 h-6 rounded-full bg-white border-2 shadow-sm hover:shadow-md transition-all ${isLocked
                ? 'border-orange-400 text-orange-600 hover:border-orange-500'
                : 'border-green-400 text-green-600 hover:border-green-500'
                } ${className}`}
            title={isLocked ? "Click to unlock (requires design team approval)" : "Element is unlocked for editing"}
        >
            {isLocked ? (
                <Lock className="w-3 h-3" />
            ) : (
                <Unlock className="w-3 h-3" />
            )}
        </button>
    );
}
