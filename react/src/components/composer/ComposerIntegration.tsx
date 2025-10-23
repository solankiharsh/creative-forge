"use client";

import React, { useState } from 'react';
import { ComposerChatEditor, ImageLoadingOverlay } from './index';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

/**
 * Simple integration component that can be added to any existing page
 * This shows how to use the composer components in a minimal way
 */
export default function ComposerIntegration() {
    const [imageUrl, setImageUrl] = useState<string | undefined>(undefined);
    const [isLoading, setIsLoading] = useState(false);
    const [activeTab, setActiveTab] = useState('chat');

    const handleUpdateImage = (url: string) => {
        setImageUrl(url);
    };

    const handleGenerateImage = async () => {
        setIsLoading(true);
        // Simulate API call
        setTimeout(() => {
            setImageUrl('https://via.placeholder.com/400x500/6366f1/ffffff?text=Generated+Image');
            setIsLoading(false);
        }, 2000);
    };

    const handleClearImage = () => {
        setImageUrl(undefined);
    };

    return (
        <div className="w-full max-w-4xl mx-auto p-4">
            <Card>
                <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                        🎨 Composer Integration
                        <span className="text-sm font-normal text-gray-500">
                            AI-powered image editing
                        </span>
                    </CardTitle>
                </CardHeader>
                <CardContent>
                    <Tabs value={activeTab} onValueChange={setActiveTab}>
                        <TabsList className="grid w-full grid-cols-2">
                            <TabsTrigger value="chat">Chat Editor</TabsTrigger>
                            <TabsTrigger value="preview">Image Preview</TabsTrigger>
                        </TabsList>

                        <TabsContent value="chat" className="space-y-4">
                            <div className="space-y-4">
                                <div className="flex gap-2">
                                    <Button
                                        onClick={handleGenerateImage}
                                        disabled={isLoading}
                                        className="flex-1"
                                    >
                                        {isLoading ? 'Generating...' : 'Generate Sample Image'}
                                    </Button>
                                    {imageUrl && (
                                        <Button
                                            onClick={handleClearImage}
                                            variant="outline"
                                        >
                                            Clear
                                        </Button>
                                    )}
                                </div>

                                <ComposerChatEditor
                                    imageUrl={imageUrl}
                                    onUpdateImage={handleUpdateImage}
                                />
                            </div>
                        </TabsContent>

                        <TabsContent value="preview" className="space-y-4">
                            <div className="relative">
                                <div className="w-full h-96 bg-gray-100 rounded-lg flex items-center justify-center border-2 border-dashed border-gray-300">
                                    {imageUrl ? (
                                        <img
                                            src={imageUrl}
                                            alt="Generated"
                                            className="max-w-full max-h-full object-contain rounded-lg"
                                        />
                                    ) : (
                                        <div className="text-center text-gray-500">
                                            <div className="text-4xl mb-2">🖼️</div>
                                            <p>No image generated yet</p>
                                            <p className="text-sm">Click "Generate Sample Image" to get started</p>
                                        </div>
                                    )}
                                </div>

                                <ImageLoadingOverlay
                                    isVisible={isLoading}
                                    mode="creative"
                                />
                            </div>
                        </TabsContent>
                    </Tabs>
                </CardContent>
            </Card>
        </div>
    );
}
