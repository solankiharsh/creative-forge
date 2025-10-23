"use client";

import React, { useState, useRef, useEffect } from 'react';
import { cn } from '@/lib/utils';

export interface TextElementData {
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
    width?: number;
    height?: number;
}

interface TextElementProps {
    element: TextElementData;
    isSelected: boolean;
    onSelect: (element: TextElementData) => void;
    onUpdate: (element: TextElementData) => void;
    onStartDrag: (element: TextElementData, startX: number, startY: number) => void;
}

export const TextElement: React.FC<TextElementProps> = ({
    element,
    isSelected,
    onSelect,
    onUpdate,
    onStartDrag
}) => {
    const [isEditing, setIsEditing] = useState(false);
    const [editText, setEditText] = useState(element.text);
    const textRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        setEditText(element.text);
    }, [element.text]);

    const handleClick = (e: React.MouseEvent) => {
        e.stopPropagation();
        onSelect(element);
    };

    const handleDoubleClick = (e: React.MouseEvent) => {
        e.stopPropagation();
        setIsEditing(true);
    };

    const handleMouseDown = (e: React.MouseEvent) => {
        if (e.detail === 1) { // Single click
            e.stopPropagation();
            onSelect(element);
        }
    };

    const handleDragStart = (e: React.MouseEvent) => {
        if (e.detail === 1) { // Single click drag
            e.stopPropagation();
            onStartDrag(element, e.clientX, e.clientY);
        }
    };

    const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
        setEditText(e.target.value);
    };

    const handleTextBlur = () => {
        setIsEditing(false);
        if (editText !== element.text) {
            onUpdate({
                ...element,
                text: editText
            });
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleTextBlur();
        }
        if (e.key === 'Escape') {
            setEditText(element.text);
            setIsEditing(false);
        }
    };

    const getTextAlignClass = () => {
        switch (element.textAlign) {
            case 'center': return 'text-center';
            case 'right': return 'text-right';
            default: return 'text-left';
        }
    };

    const getTextDecorationClass = () => {
        switch (element.textDecoration) {
            case 'underline': return 'underline';
            case 'line-through': return 'line-through';
            default: return '';
        }
    };

    const getFontWeightClass = () => {
        return element.fontWeight >= 700 ? 'font-bold' : 'font-normal';
    };

    const getFontStyleClass = () => {
        return element.fontStyle === 'italic' ? 'italic' : 'not-italic';
    };

    // Special positioning for disclaimer (bottom center)
    const isDisclaimer = element.type === 'disclaimer';
    const containerStyle = isDisclaimer ? {
        position: 'absolute' as const,
        bottom: '20px',
        left: '50%',
        transform: 'translateX(-50%)',
        width: '100%',
        textAlign: 'center' as const
    } : {
        position: 'absolute' as const,
        left: element.x,
        top: element.y,
        width: element.width || 'auto',
        height: element.height || 'auto'
    };

    return (
        <div
            ref={textRef}
            className={cn(
                "cursor-pointer select-none",
                isSelected && "ring-2 ring-blue-500 ring-opacity-50",
                getTextAlignClass()
            )}
            style={{
                ...containerStyle,
                fontSize: `${element.fontSize}px`,
                fontFamily: element.fontFamily,
                color: element.color,
                minWidth: isDisclaimer ? 'auto' : '50px',
                minHeight: '20px'
            }}
            onClick={handleClick}
            onMouseDown={handleDragStart}
        >
            {isEditing ? (
                <textarea
                    value={editText}
                    onChange={handleTextChange}
                    onBlur={handleTextBlur}
                    onKeyDown={handleKeyDown}
                    className={cn(
                        "w-full h-full resize-none border-none outline-none bg-transparent",
                        getTextAlignClass(),
                        getFontWeightClass(),
                        getFontStyleClass(),
                        getTextDecorationClass()
                    )}
                    style={{
                        fontSize: `${element.fontSize}px`,
                        fontFamily: element.fontFamily,
                        color: element.color,
                        fontWeight: element.fontWeight,
                        fontStyle: element.fontStyle,
                        textDecoration: element.textDecoration
                    }}
                    autoFocus
                />
            ) : (
                <div
                    className={cn(
                        "w-full h-full",
                        getTextAlignClass(),
                        getFontWeightClass(),
                        getFontStyleClass(),
                        getTextDecorationClass()
                    )}
                    style={{
                        fontSize: `${element.fontSize}px`,
                        fontFamily: element.fontFamily,
                        color: element.color,
                        fontWeight: element.fontWeight,
                        fontStyle: element.fontStyle,
                        textDecoration: element.textDecoration
                    }}
                    onDoubleClick={handleDoubleClick}
                >
                    {element.text || 'Click to edit'}
                </div>
            )}
        </div>
    );
};
