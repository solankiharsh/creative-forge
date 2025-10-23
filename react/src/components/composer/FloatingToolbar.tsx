"use client";

import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ColorPicker } from '@/components/ui/color-picker';
import { cn } from '@/lib/utils';
import {
    Bold,
    Italic,
    Underline,
    Strikethrough,
    AlignLeft,
    AlignCenter,
    AlignRight,
    Type,
    Minus,
    Plus,
    Trash,
    Copy,
    ArrowUp,
    ArrowDown
} from 'lucide-react';

interface TextElement {
    id: string;
    type: 'headline' | 'subheadline' | 'disclaimer';
    text: string;
    fontSize: number;
    fontFamily: string;
    fontWeight: number;
    fontStyle: 'normal' | 'italic';
    textDecoration: 'none' | 'underline' | 'line-through';
    textAlign: 'left' | 'center' | 'right';
    color: string;
    x: number;
    y: number;
}

interface FloatingToolbarProps {
    selectedElement: TextElement | null;
    onUpdateElement: (element: TextElement) => void;
    onDeleteElement: (id: string) => void;
    onDuplicateElement: (element: TextElement) => void;
    onBringForward: (id: string) => void;
    onSendBackward: (id: string) => void;
    onClose: () => void;
}

export const FloatingToolbar: React.FC<FloatingToolbarProps> = ({
    selectedElement,
    onUpdateElement,
    onDeleteElement,
    onDuplicateElement,
    onBringForward,
    onSendBackward,
    onClose
}) => {
    const [properties, setProperties] = useState({
        fontSize: 16,
        fontFamily: 'Inter',
        fontWeight: 400,
        fontStyle: 'normal' as const,
        textDecoration: 'none' as const,
        textAlign: 'left' as const,
        color: '#000000'
    });

    useEffect(() => {
        if (selectedElement) {
            setProperties({
                fontSize: selectedElement.fontSize,
                fontFamily: selectedElement.fontFamily,
                fontWeight: selectedElement.fontWeight,
                fontStyle: selectedElement.fontStyle,
                textDecoration: selectedElement.textDecoration,
                textAlign: selectedElement.textAlign,
                color: selectedElement.color
            });
        }
    }, [selectedElement]);

    const updateProperty = (key: keyof typeof properties, value: any) => {
        if (!selectedElement) return;

        const newProperties = { ...properties, [key]: value };
        setProperties(newProperties);

        const updatedElement: TextElement = {
            ...selectedElement,
            [key]: value
        };
        onUpdateElement(updatedElement);
    };

    const toggleBold = () => {
        const newWeight = properties.fontWeight >= 700 ? 400 : 700;
        updateProperty('fontWeight', newWeight);
    };

    const toggleItalic = () => {
        const newStyle = properties.fontStyle === 'italic' ? 'normal' : 'italic';
        updateProperty('fontStyle', newStyle);
    };

    const toggleUnderline = () => {
        const newDecoration = properties.textDecoration === 'underline' ? 'none' : 'underline';
        updateProperty('textDecoration', newDecoration);
    };

    const toggleStrikethrough = () => {
        const newDecoration = properties.textDecoration === 'line-through' ? 'none' : 'line-through';
        updateProperty('textDecoration', newDecoration);
    };

    const changeFontSize = (value: number) => {
        updateProperty('fontSize', Math.max(8, Math.min(200, value)));
    };

    const incrementFontSize = () => {
        changeFontSize(properties.fontSize + 1);
    };

    const decrementFontSize = () => {
        changeFontSize(properties.fontSize - 1);
    };

    if (!selectedElement) {
        return (
            <div className="shrink-0 h-[56px] border-b bg-white w-full flex items-center overflow-x-auto z-[49] p-2 gap-x-2" />
        );
    }

    return (
        <div className="shrink-0 h-[56px] border-b bg-white w-full flex items-center overflow-x-auto z-[49] p-2 gap-x-2">
            {/* Font Family */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-auto px-2 text-sm"
                >
                    <Type className="w-4 h-4 mr-1" />
                    <span className="max-w-[100px] truncate">{properties.fontFamily}</span>
                </Button>
            </div>

            {/* Font Size */}
            <div className="flex items-center h-full justify-center">
                <div className="flex items-center border border-gray-300 rounded">
                    <Button
                        variant="ghost"
                        size="icon"
                        onClick={decrementFontSize}
                        className="h-8 w-8 border-r rounded-r-none"
                    >
                        <Minus className="w-3 h-3" />
                    </Button>
                    <Input
                        value={properties.fontSize}
                        onChange={(e) => changeFontSize(parseInt(e.target.value) || 16)}
                        className="w-12 h-8 text-center border-0 rounded-none focus:ring-0"
                    />
                    <Button
                        variant="ghost"
                        size="icon"
                        onClick={incrementFontSize}
                        className="h-8 w-8 border-l rounded-l-none"
                    >
                        <Plus className="w-3 h-3" />
                    </Button>
                </div>
            </div>

            {/* Text Formatting */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={toggleBold}
                    className={cn(
                        "h-8 w-8",
                        properties.fontWeight >= 700 && "bg-gray-100"
                    )}
                >
                    <Bold className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={toggleItalic}
                    className={cn(
                        "h-8 w-8",
                        properties.fontStyle === 'italic' && "bg-gray-100"
                    )}
                >
                    <Italic className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={toggleUnderline}
                    className={cn(
                        "h-8 w-8",
                        properties.textDecoration === 'underline' && "bg-gray-100"
                    )}
                >
                    <Underline className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={toggleStrikethrough}
                    className={cn(
                        "h-8 w-8",
                        properties.textDecoration === 'line-through' && "bg-gray-100"
                    )}
                >
                    <Strikethrough className="w-4 h-4" />
                </Button>
            </div>

            {/* Text Alignment */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => updateProperty('textAlign', 'left')}
                    className={cn(
                        "h-8 w-8",
                        properties.textAlign === 'left' && "bg-gray-100"
                    )}
                >
                    <AlignLeft className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => updateProperty('textAlign', 'center')}
                    className={cn(
                        "h-8 w-8",
                        properties.textAlign === 'center' && "bg-gray-100"
                    )}
                >
                    <AlignCenter className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => updateProperty('textAlign', 'right')}
                    className={cn(
                        "h-8 w-8",
                        properties.textAlign === 'right' && "bg-gray-100"
                    )}
                >
                    <AlignRight className="w-4 h-4" />
                </Button>
            </div>

            {/* Color Picker */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                >
                    <div
                        className="rounded-sm size-4 border"
                        style={{ backgroundColor: properties.color }}
                    />
                </Button>
            </div>

            {/* Layer Controls */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onBringForward(selectedElement.id)}
                    className="h-8 w-8"
                >
                    <ArrowUp className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onSendBackward(selectedElement.id)}
                    className="h-8 w-8"
                >
                    <ArrowDown className="w-4 h-4" />
                </Button>
            </div>

            {/* Actions */}
            <div className="flex items-center h-full justify-center">
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onDuplicateElement(selectedElement)}
                    className="h-8 w-8"
                >
                    <Copy className="w-4 h-4" />
                </Button>
                <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => onDeleteElement(selectedElement.id)}
                    className="h-8 w-8 text-red-600 hover:text-red-700"
                >
                    <Trash className="w-4 h-4" />
                </Button>
            </div>
        </div>
    );
};
