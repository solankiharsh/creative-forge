"use client";

import { createContext, useContext, useState, ReactNode } from 'react';

interface LayoutContextType {
    hideSidebar: boolean;
    setHideSidebar: (hide: boolean) => void;
}

const LayoutContext = createContext<LayoutContextType | undefined>(undefined);

export function LayoutProvider({ children }: { children: ReactNode }) {
    const [hideSidebar, setHideSidebar] = useState(false);

    return (
        <LayoutContext.Provider value={{ hideSidebar, setHideSidebar }}>
            {children}
        </LayoutContext.Provider>
    );
}

export function useLayout() {
    const context = useContext(LayoutContext);
    if (context === undefined) {
        throw new Error('useLayout must be used within a LayoutProvider');
    }
    return context;
}
