"use client";

import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Palette, ImageIcon, Type, Shapes, Sparkles } from 'lucide-react';

/**
 * Demo component showing the Canva-style interface features
 */
export default function CanvaStyleDemo() {
    const [activeDemo, setActiveDemo] = useState<string>('overview');

    const features = [
        {
            icon: Palette,
            title: "Design Tools",
            description: "Professional design interface with sidebar navigation",
            color: "bg-blue-500"
        },
        {
            icon: ImageIcon,
            title: "Image Management",
            description: "Upload, generate, and manage images with AI",
            color: "bg-green-500"
        },
        {
            icon: Type,
            title: "Text Editing",
            description: "Rich text editing with font controls and formatting",
            color: "bg-purple-500"
        },
        {
            icon: Shapes,
            title: "Shapes & Graphics",
            description: "Add shapes, icons, and graphic elements",
            color: "bg-orange-500"
        },
        {
            icon: Sparkles,
            title: "AI Integration",
            description: "AI-powered content generation and editing",
            color: "bg-pink-500"
        }
    ];

    return (
        <div className="w-full max-w-6xl mx-auto p-6">
            <div className="mb-8 text-center">
                <h1 className="text-3xl font-bold mb-2">Canva-Style Editor</h1>
                <p className="text-gray-600">
                    Professional design interface inspired by Canva's clean and intuitive layout
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                {/* Features Grid */}
                <div className="space-y-4">
                    <h2 className="text-xl font-semibold mb-4">Key Features</h2>
                    {features.map((feature, index) => (
                        <Card key={index} className="p-4">
                            <div className="flex items-start gap-3">
                                <div className={`p-2 rounded-lg ${feature.color} text-white`}>
                                    <feature.icon className="size-5" />
                                </div>
                                <div>
                                    <h3 className="font-medium">{feature.title}</h3>
                                    <p className="text-sm text-gray-600">{feature.description}</p>
                                </div>
                            </div>
                        </Card>
                    ))}
                </div>

                {/* Interface Preview */}
                <div>
                    <h2 className="text-xl font-semibold mb-4">Interface Layout</h2>
                    <Card className="p-4">
                        <div className="space-y-3">
                            <div className="flex items-center gap-2">
                                <Badge variant="outline">Top Navigation</Badge>
                                <span className="text-sm text-gray-600">File operations, undo/redo, export</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <Badge variant="outline">Left Sidebar</Badge>
                                <span className="text-sm text-gray-600">Design, Image, Text, Shapes, AI tools</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <Badge variant="outline">Tool Panel</Badge>
                                <span className="text-sm text-gray-600">Context-specific controls</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <Badge variant="outline">Canvas Area</Badge>
                                <span className="text-sm text-gray-600">Main design workspace</span>
                            </div>
                        </div>
                    </Card>
                </div>
            </div>

            {/* Demo Actions */}
            <div className="text-center">
                <Button
                    onClick={() => window.open('/composer', '_blank')}
                    size="lg"
                    className="mr-4"
                >
                    <Palette className="size-4 mr-2" />
                    Open Composer
                </Button>
                <Button
                    variant="outline"
                    size="lg"
                    onClick={() => setActiveDemo(activeDemo === 'details' ? 'overview' : 'details')}
                >
                    {activeDemo === 'details' ? 'Hide' : 'Show'} Details
                </Button>
            </div>

            {activeDemo === 'details' && (
                <div className="mt-8 p-6 bg-gray-50 rounded-lg">
                    <h3 className="text-lg font-semibold mb-4">Implementation Details</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                        <div>
                            <h4 className="font-medium mb-2">Layout Structure</h4>
                            <ul className="space-y-1 text-gray-600">
                                <li>• Fixed top navigation bar</li>
                                <li>• Collapsible left sidebar (100px width)</li>
                                <li>• Dynamic tool panels</li>
                                <li>• Responsive canvas area</li>
                            </ul>
                        </div>
                        <div>
                            <h4 className="font-medium mb-2">Design System</h4>
                            <ul className="space-y-1 text-gray-600">
                                <li>• Clean white backgrounds</li>
                                <li>• Subtle gray borders</li>
                                <li>• Consistent spacing</li>
                                <li>• Professional typography</li>
                            </ul>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
