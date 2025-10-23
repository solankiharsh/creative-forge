"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

interface ComplianceWarningProps {
    isOpen: boolean;
    onClose: () => void;
    onConfirm: () => void;
    elementName: string;
}

export function ComplianceWarning({ isOpen, onClose, onConfirm, elementName }: ComplianceWarningProps) {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <Card className="p-6 max-w-md w-full mx-4 bg-white">
                <div className="text-center space-y-4">
                    <div className="text-4xl">🚦</div>
                    <h3 className="text-lg font-semibold">Heads up</h3>
                    <p className="text-sm text-muted-foreground">
                        You&apos;re moving beyond AI&apos;s brand-safe layout for <strong>{elementName}</strong>.
                        <br /><br />
                        Only proceed if you&apos;re part of the design team and understand Deriv&apos;s brand guidelines.
                        <br /><br />
                        Any manual edits here will be your responsibility.
                    </p>

                    <div className="flex gap-3 pt-4">
                        <Button
                            variant="outline"
                            onClick={onClose}
                            className="flex-1"
                        >
                            Go Back (Stay Safe)
                        </Button>
                        <Button
                            onClick={onConfirm}
                            className="flex-1"
                        >
                            I Understand, Continue
                        </Button>
                    </div>
                </div>
            </Card>
        </div>
    );
}
