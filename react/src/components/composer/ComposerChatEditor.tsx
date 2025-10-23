"use client";

import { useCallback, useRef, useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
    Loader2
} from "lucide-react";

export interface ComposerChatEditorProps {
    imageUrl: string | undefined;
    onUpdateImage(url: string): void;
    getHotspot?: () => { x: number; y: number } | undefined;
}

async function fetchAsDataUrl(url: string): Promise<string> {
    const res = await fetch(url, { cache: "no-store" });
    const blob = await res.blob();
    return await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result));
        reader.onerror = (e) => reject(e);
        reader.readAsDataURL(blob);
    });
}


export default function ComposerChatEditor({ imageUrl, onUpdateImage, getHotspot }: ComposerChatEditorProps) {
    const [input, setInput] = useState("");
    const [isEditing, setIsEditing] = useState(false);
    const inputRef = useRef<HTMLInputElement>(null);

    // Auto-focus input when component mounts
    useEffect(() => {
        inputRef.current?.focus();
    }, []);

    const handleKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey && !isEditing && input.trim()) {
            e.preventDefault();
            sendEdit();
        }
    };

    const sendEdit = useCallback(async () => {
        if (!imageUrl) return;
        const prompt = input.trim();
        if (!prompt) return;

        setInput("");
        setIsEditing(true);

        try {
            const dataUrl = await fetchAsDataUrl(imageUrl);
            const hotspot = getHotspot?.();
            const resp = await fetch("/api/edit-image", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ imageDataUrl: dataUrl, prompt, hotspot }),
            });
            if (!resp.ok) {
                const text = await resp.text();
                throw new Error(text);
            }
            const { base64 } = await resp.json();
            const newUrl = `data:image/png;base64,${base64}`;
            onUpdateImage(newUrl);
        } catch (e: any) {
            console.error("Edit failed:", e?.message || "unknown error");
        } finally {
            setIsEditing(false);
            setTimeout(() => inputRef.current?.focus(), 100);
        }
    }, [imageUrl, input, onUpdateImage, getHotspot]);

    return (
        <div className="w-full">
            <div className="flex gap-2">
                <Input
                    ref={inputRef}
                    value={input}
                    onChange={(e) => {
                        const value = e.target.value;
                        if (value.length <= 200) {
                            setInput(value);
                        }
                    }}
                    onKeyPress={handleKeyPress}
                    placeholder={imageUrl ? "Describe your edit..." : "Generate an image first"}
                    disabled={!imageUrl || isEditing}
                    className="flex-1 border-2 border-gray-600 bg-white text-black"
                    maxLength={200}
                />
                <Button
                    onClick={sendEdit}
                    disabled={!imageUrl || isEditing || !input.trim()}
                    className="bg-black text-white hover:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed px-4"
                >
                    {isEditing ? "Editing..." : "Edit"}
                </Button>
            </div>
        </div>
    );
}
