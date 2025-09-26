import React from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { CheckCircle, XCircle, AlertTriangle } from 'lucide-react'

interface ComplianceDetailsPreviewProps {
    className?: string
}

export default function ComplianceDetailsPreview({ className = '' }: ComplianceDetailsPreviewProps) {
    // Sample compliance data for preview
    const sampleCompliantResult = {
        status: 'COMPLIANT' as const,
        category: 'No Inappropriate Content',
        evidence: 'The image shows a professional trading interface with no inappropriate or guideline-related content that violates financial advertising standards.',
        severity: 'N/A' as const,
        recommendation: undefined,
        guidelines: 'internal_marketing',
        checked_at: '2024-01-01T00:00:00Z'
    }

    const sampleNonCompliantResult = {
        status: 'NON-COMPLIANT' as const,
        category: 'Compliance & Risk',
        evidence: 'The image contains the phrases "EASY MONEY" and "QUICK PROFITS", which violate the guideline against suggesting guarantees or quick profit.',
        severity: 'MAJOR' as const,
        recommendation: 'Remove phrases that suggest guarantees, quick profits, or easy money and include appropriate risk warnings instead.',
        guidelines: 'internal_marketing',
        checked_at: '2024-01-01T00:00:00Z'
    }

    const sampleError = 'Failed to connect to Cobocop API. Please check your network connection.'

    return (
        <div className={`space-y-6 ${className}`}>
            <div>
                <h3 className="text-lg font-semibold text-white mb-4">
                    Compliance Details Preview
                </h3>
                <p className="text-slate-400 text-sm">
                    This shows how compliance details will appear below each generated ad image.
                </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Compliant Example */}
                <Card className="bg-slate-700 border-slate-600">
                    <CardHeader>
                        <CardTitle className="text-white text-sm">
                            Compliant Ad Example
                        </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        {/* Mock Image */}
                        <div className="w-full h-48 bg-slate-600 rounded-lg flex items-center justify-center">
                            <div className="text-center text-slate-400">
                                <div className="w-16 h-16 bg-green-500 rounded-lg mx-auto mb-2 flex items-center justify-center">
                                    <CheckCircle className="w-8 h-8 text-white" />
                                </div>
                                <p>Compliant Ad Image</p>
                            </div>
                        </div>

                        {/* Compliance Details */}
                        <div className="mt-3 p-3 rounded-lg bg-green-500/10 border border-green-500/30">
                            <div className="flex items-center gap-2 mb-2">
                                <CheckCircle className="w-4 h-4 text-green-400" />
                                <span className="font-medium text-sm text-green-400">
                                    Cobocop Approved
                                </span>
                            </div>

                            <p className="text-xs text-slate-300 mb-2">
                                {sampleCompliantResult.evidence}
                            </p>
                        </div>
                    </CardContent>
                </Card>

                {/* Non-Compliant Example */}
                <Card className="bg-slate-700 border-slate-600">
                    <CardHeader>
                        <CardTitle className="text-white text-sm">
                            Non-Compliant Ad Example
                        </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        {/* Mock Image */}
                        <div className="w-full h-48 bg-slate-600 rounded-lg flex items-center justify-center">
                            <div className="text-center text-slate-400">
                                <div className="w-16 h-16 bg-red-500 rounded-lg mx-auto mb-2 flex items-center justify-center">
                                    <XCircle className="w-8 h-8 text-white" />
                                </div>
                                <p>Non-Compliant Ad Image</p>
                            </div>
                        </div>

                        {/* Compliance Details */}
                        <div className="mt-3 p-3 rounded-lg bg-red-500/10 border border-red-500/30">
                            <div className="flex items-center gap-2 mb-2">
                                <XCircle className="w-4 h-4 text-red-400" />
                                <span className="font-medium text-sm text-red-400">
                                    Compliance Issues Detected
                                </span>
                                <Badge className="text-xs bg-red-600 text-white">
                                    MAJOR SEVERITY
                                </Badge>
                            </div>

                            <p className="text-xs text-slate-300 mb-2">
                                {sampleNonCompliantResult.evidence}
                            </p>

                            <div className="p-2 rounded bg-yellow-500/10 border border-yellow-500/20">
                                <div className="flex items-center gap-1 mb-1">
                                    <AlertTriangle className="w-3 h-3 text-yellow-400" />
                                    <span className="text-xs font-medium text-yellow-400">Recommendation</span>
                                </div>
                                <p className="text-xs text-slate-300">
                                    {sampleNonCompliantResult.recommendation}
                                </p>
                            </div>
                        </div>
                    </CardContent>
                </Card>
            </div>

            {/* Error Example */}
            <Card className="bg-slate-700 border-slate-600">
                <CardHeader>
                    <CardTitle className="text-white text-sm">
                        Compliance Check Error Example
                    </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                    {/* Mock Image */}
                    <div className="w-full h-48 bg-slate-600 rounded-lg flex items-center justify-center">
                        <div className="text-center text-slate-400">
                            <div className="w-16 h-16 bg-yellow-500 rounded-lg mx-auto mb-2 flex items-center justify-center">
                                <AlertTriangle className="w-8 h-8 text-white" />
                            </div>
                            <p>Ad Image with Error</p>
                        </div>
                    </div>

                    {/* Error Details */}
                    <div className="mt-3 p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                        <div className="flex items-center gap-2 mb-2">
                            <AlertTriangle className="w-4 h-4 text-yellow-400" />
                            <span className="font-medium text-yellow-400 text-sm">Compliance Check Error</span>
                        </div>
                        <p className="text-xs text-slate-300">
                            {sampleError}
                        </p>
                    </div>
                </CardContent>
            </Card>
        </div>
    )
}
