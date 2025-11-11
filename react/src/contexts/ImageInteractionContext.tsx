import React, { createContext, useContext, useState, ReactNode } from 'react'

interface SelectedImage {
    url: string
    fileId?: string
    elementId?: string
    width?: number
    height?: number
}

interface ImageInteractionContextType {
    selectedImage: SelectedImage | null
    setSelectedImage: (image: SelectedImage | null) => void
    clearSelectedImage: () => void
}

const ImageInteractionContext = createContext<ImageInteractionContextType | undefined>(undefined)

export function ImageInteractionProvider({ children }: { children: ReactNode }) {
    const [selectedImage, setSelectedImage] = useState<SelectedImage | null>(null)

    const clearSelectedImage = () => {
        setSelectedImage(null)
    }

    return (
        <ImageInteractionContext.Provider
            value={{
                selectedImage,
                setSelectedImage,
                clearSelectedImage,
            }}
        >
            {children}
        </ImageInteractionContext.Provider>
    )
}

export function useImageInteraction() {
    const context = useContext(ImageInteractionContext)
    if (context === undefined) {
        throw new Error('useImageInteraction must be used within an ImageInteractionProvider')
    }
    return context
}
