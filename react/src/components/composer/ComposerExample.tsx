"use client";

import React, { useState } from 'react';
import { CanvaStyleCreativeCanvas, ComposerChatEditor, ImageLoadingOverlay } from './index';

/**
 * Example component demonstrating how to use the composer components
 * This shows the basic integration pattern for the composer functionality
 */
export default function ComposerExample() {
    const [imageUrl, setImageUrl] = useState<string | undefined>(undefined);
    const [isLoading, setIsLoading] = useState(false);

    const handleUpdateImage = (url: string) => {
        setImageUrl(url);
    };

    const handleBack = () => {
        console.log('Back button clicked');
    };

    const handleGenerate = async () => {
        setIsLoading(true);
        // Simulate API call
        setTimeout(() => {
            setImageUrl('https://via.placeholder.com/400x500');
            setIsLoading(false);
        }, 2000);
    };

    return (
        <div className="w-full h-screen flex flex-col">
            {/* Header */}
            <div className="p-4 border-b">
                <h1 className="text-2xl font-bold">Composer Integration Example</h1>
                <p className="text-gray-600">This demonstrates the composer components from ad-generator</p>
            </div>

            {/* Main Content */}
            <div className="flex-1 flex">
                {/* Left Panel - Composer Canvas */}
                <div className="flex-1 p-4">
                    <CanvaStyleCreativeCanvas
                        onBack={handleBack}
                        onGenerate={handleGenerate}
                        imageUrl={imageUrl}
                        onUpdateImage={handleUpdateImage}
                    // Add other props as needed based on your requirements
                    />
                </div>

                {/* Right Panel - Chat Editor */}
                <div className="w-80 border-l p-4">
                    <div className="space-y-4">
                        <h3 className="font-semibold">Image Editor</h3>
                        <ComposerChatEditor
                            imageUrl={imageUrl}
                            onUpdateImage={handleUpdateImage}
                        />

                        {/* Loading Overlay Example */}
                        <div className="relative">
                            <div className="w-full h-32 bg-gray-100 rounded-lg flex items-center justify-center">
                                {imageUrl ? (
                                    <img
                                        src={imageUrl}
                                        alt="Generated"
                                        className="max-w-full max-h-full object-contain"
                                    />
                                ) : (
                                    <span className="text-gray-500">No image</span>
                                )}
                            </div>
                            <ImageLoadingOverlay
                                isVisible={isLoading}
                                mode="creative"
                            />
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
