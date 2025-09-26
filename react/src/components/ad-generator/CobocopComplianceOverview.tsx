import React, { useState } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
    CheckCircle,
    XCircle,
    AlertTriangle,
    Eye,
    RefreshCw,
    Download,
    ChevronDown,
    ChevronUp
} from 'lucide-react'

interface CobocopComplianceResult {
    status: 'COMPLIANT' | 'NON-COMPLIANT'
    category: string
    evidence: string
    severity?: 'MAJOR' | 'MINOR' | 'N/A'
    recommendation?: string
    guidelines: string
    checked_at: string
}

interface ImageComplianceInfo {
    image_id: string
    image_path?: string
    image_base64?: string
    compliance_result?: CobocopComplianceResult
    is_checked: boolean
    created_at?: string
    updated_at?: string
}

interface CobocopComplianceOverviewProps {
    images: ImageComplianceInfo[]
    onRegenerateImage?: (imageId: string) => void
    onApproveImage?: (imageId: string) => void
    onViewDetails?: (imageId: string) => void
    className?: string
}

export default function CobocopComplianceOverview({
    images,
    onRegenerateImage,
    onApproveImage,
    onViewDetails,
    className = ''
}: CobocopComplianceOverviewProps) {
    const [expandedDetails, setExpandedDetails] = useState<Record<string, boolean>>({})

    const getComplianceStats = () => {
        const total = images.length
        const compliant = images.filter(img => img.compliance_result?.status === 'COMPLIANT').length
        const nonCompliant = images.filter(img => img.compliance_result?.status === 'NON-COMPLIANT').length
        const complianceRate = total > 0 ? Math.round((compliant / total) * 100) : 0

        return { total, compliant, nonCompliant, complianceRate }
    }

    const toggleDetails = (imageId: string) => {
        setExpandedDetails(prev => ({
            ...prev,
            [imageId]: !prev[imageId]
        }))
    }

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'COMPLIANT':
                return 'text-green-400 bg-green-400/10 border-green-400/20'
            case 'NON-COMPLIANT':
                return 'text-red-400 bg-red-400/10 border-red-400/20'
            default:
                return 'text-gray-400 bg-gray-400/10 border-gray-400/20'
        }
    }

    const getSeverityColor = (severity?: string) => {
        switch (severity) {
            case 'MAJOR':
                return 'text-red-500 bg-red-500/10'
            case 'MINOR':
                return 'text-yellow-500 bg-yellow-500/10'
            default:
                return 'text-gray-500 bg-gray-500/10'
        }
    }

    const stats = getComplianceStats()

    return (
        <div className={`space-y-6 ${className}`}>
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-2xl font-bold text-white flex items-center gap-2">
                        <CheckCircle className="w-6 h-6 text-blue-400" />
                        Cobocop Compliance Overview
                    </h2>
                    <p className="text-slate-400 mt-1">
                        Automated compliance checking for generated ad images
                    </p>
                </div>

                <div className="flex items-center gap-2">
                    <Button
                        variant="outline"
                        size="sm"
                        className="text-slate-300 border-slate-600 hover:bg-slate-700"
                    >
                        <Download className="w-4 h-4 mr-1" />
                        Export Report
                    </Button>
                </div>
            </div>

            {/* Compliance Rate Summary */}
            <div className="flex items-center gap-4">
                <div className="text-3xl font-bold text-white">
                    Compliance Rate: {stats.complianceRate}% ({stats.compliant}/{stats.total} images passed)
                </div>
                <div className="flex gap-2">
                    <Badge className="text-green-400 bg-green-400/10 border-green-400/20">
                        {stats.compliant} Compliant
                    </Badge>
                    <Badge className="text-red-400 bg-red-400/10 border-red-400/20">
                        {stats.nonCompliant} Non-Compliant
                    </Badge>
                </div>
            </div>

            {/* Individual Image Compliance Cards */}
            <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
                {images.map((image, index) => {
                    const isCompliant = image.compliance_result?.status === 'COMPLIANT'
                    const isExpanded = expandedDetails[image.image_id]

                    return (
                        <motion.div
                            key={image.image_id}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.1 }}
                        >
                            <Card className={`${isCompliant
                                ? 'border-green-400/30 bg-green-400/5'
                                : 'border-red-400/30 bg-red-400/5'
                                } bg-slate-800/50`}>
                                <CardHeader className="pb-3">
                                    <div className="flex items-center justify-between">
                                        <CardTitle className="text-white text-sm">
                                            WhatsApp/Telegram Ad #{index + 1}
                                        </CardTitle>
                                        <div className="flex items-center gap-2">
                                            <Badge className={getStatusColor(image.compliance_result?.status || 'UNKNOWN')}>
                                                {isCompliant ? (
                                                    <>
                                                        <CheckCircle className="w-3 h-3 mr-1" />
                                                        Compliant
                                                    </>
                                                ) : (
                                                    <>
                                                        <XCircle className="w-3 h-3 mr-1" />
                                                        Non-Compliant
                                                    </>
                                                )}
                                            </Badge>
                                            {image.compliance_result?.severity && image.compliance_result.severity !== 'N/A' && (
                                                <Badge className={getSeverityColor(image.compliance_result.severity)}>
                                                    {image.compliance_result.severity} SEVERITY
                                                </Badge>
                                            )}
                                        </div>
                                    </div>
                                </CardHeader>

                                <CardContent className="space-y-4">
                                    {/* Image Preview Placeholder */}
                                    <div className="w-full h-48 bg-slate-700 rounded-lg flex items-center justify-center">
                                        <div className="text-slate-400 text-sm">
                                            {image.image_base64 ? (
                                                <img
                                                    src={`data:image/png;base64,${image.image_base64}`}
                                                    alt="Generated ad"
                                                    className="w-full h-full object-cover rounded-lg"
                                                />
                                            ) : (
                                                <div className="text-center">
                                                    <div className="w-16 h-16 bg-slate-600 rounded-lg mx-auto mb-2 flex items-center justify-center">
                                                        <Eye className="w-8 h-8" />
                                                    </div>
                                                    <p>Image Preview</p>
                                                </div>
                                            )}
                                        </div>
                                    </div>

                                    {/* Compliance Details */}
                                    {image.compliance_result && (
                                        <div className="space-y-3">
                                            <div className="flex items-center gap-2">
                                                <Badge variant="outline" className="text-slate-300 border-slate-600">
                                                    {image.compliance_result.category}
                                                </Badge>
                                            </div>

                                            <div className={`p-3 rounded-lg ${isCompliant
                                                ? 'bg-green-500/10 border border-green-500/20'
                                                : 'bg-red-500/10 border border-red-500/20'
                                                }`}>
                                                <div className="flex items-center gap-2 mb-2">
                                                    {isCompliant ? (
                                                        <CheckCircle className="w-4 h-4 text-green-400" />
                                                    ) : (
                                                        <AlertTriangle className="w-4 h-4 text-red-400" />
                                                    )}
                                                    <span className="font-medium text-white">
                                                        {isCompliant ? 'Cobocop Approved' : 'Compliance Issues Detected'}
                                                    </span>
                                                </div>
                                                <p className="text-sm text-slate-300">
                                                    {image.compliance_result.evidence}
                                                </p>
                                            </div>

                                            {image.compliance_result.recommendation && (
                                                <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                                                    <div className="flex items-center gap-2 mb-2">
                                                        <AlertTriangle className="w-4 h-4 text-yellow-400" />
                                                        <span className="font-medium text-white">Recommendation</span>
                                                    </div>
                                                    <p className="text-sm text-slate-300">
                                                        {image.compliance_result.recommendation}
                                                    </p>
                                                </div>
                                            )}

                                            {/* Expandable Technical Details */}
                                            <div className="space-y-2">
                                                <Button
                                                    variant="ghost"
                                                    size="sm"
                                                    onClick={() => toggleDetails(image.image_id)}
                                                    className="w-full justify-between text-slate-300 hover:bg-slate-700"
                                                >
                                                    <span>View Cobocop Technical Details</span>
                                                    {isExpanded ? (
                                                        <ChevronUp className="w-4 h-4" />
                                                    ) : (
                                                        <ChevronDown className="w-4 h-4" />
                                                    )}
                                                </Button>

                                                {isExpanded && (
                                                    <motion.div
                                                        initial={{ opacity: 0, height: 0 }}
                                                        animate={{ opacity: 1, height: 'auto' }}
                                                        exit={{ opacity: 0, height: 0 }}
                                                        className="p-3 bg-slate-700/50 rounded-lg space-y-2"
                                                    >
                                                        <div className="text-xs text-slate-400 space-y-1">
                                                            <div><strong>Image ID:</strong> {image.image_id}</div>
                                                            <div><strong>Guidelines:</strong> {image.compliance_result.guidelines}</div>
                                                            <div><strong>Checked At:</strong> {new Date(image.compliance_result.checked_at).toLocaleString()}</div>
                                                            <div><strong>Category:</strong> {image.compliance_result.category}</div>
                                                            {image.compliance_result.severity && (
                                                                <div><strong>Severity:</strong> {image.compliance_result.severity}</div>
                                                            )}
                                                        </div>
                                                    </motion.div>
                                                )}
                                            </div>
                                        </div>
                                    )}

                                    {/* Action Buttons */}
                                    <div className="flex gap-2">
                                        {isCompliant ? (
                                            <Button
                                                size="sm"
                                                className="flex-1 bg-green-600 hover:bg-green-700"
                                                onClick={() => onApproveImage?.(image.image_id)}
                                            >
                                                <CheckCircle className="w-4 h-4 mr-1" />
                                                Approve & Use
                                            </Button>
                                        ) : (
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                className="flex-1 border-red-400 text-red-400 hover:bg-red-400/10"
                                                onClick={() => onViewDetails?.(image.image_id)}
                                            >
                                                <AlertTriangle className="w-4 h-4 mr-1" />
                                                Needs Review
                                            </Button>
                                        )}

                                        <Button
                                            size="sm"
                                            variant="outline"
                                            className="border-slate-600 text-slate-300 hover:bg-slate-700"
                                            onClick={() => onRegenerateImage?.(image.image_id)}
                                        >
                                            <RefreshCw className="w-4 h-4" />
                                        </Button>
                                    </div>
                                </CardContent>
                            </Card>
                        </motion.div>
                    )
                })}
            </div>
        </div>
    )
}
