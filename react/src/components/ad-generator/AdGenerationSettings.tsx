import React, { useState, useEffect } from 'react'
import { motion } from 'motion/react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  Settings, 
  Save, 
  RefreshCw, 
  CheckCircle, 
  AlertTriangle,
  Info,
  Shield,
  FileText,
  Brain
} from 'lucide-react'
import { 
  getAdGenerationConfig, 
  updateAdGenerationConfig,
  getComplianceConfig,
  updateComplianceConfig,
  getDocumentProcessingConfig,
  updateDocumentProcessingConfig,
  type AdGenerationConfig,
  type ComplianceConfig,
  type DocumentProcessingConfig
} from '@/api/config'

export default function AdGenerationSettings() {
  const [adConfig, setAdConfig] = useState<AdGenerationConfig | null>(null)
  const [complianceConfig, setComplianceConfig] = useState<ComplianceConfig | null>(null)
  const [documentConfig, setDocumentConfig] = useState<DocumentProcessingConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saveStatus, setSaveStatus] = useState<'idle' | 'success' | 'error'>('idle')

  useEffect(() => {
    loadConfigurations()
  }, [])

  const loadConfigurations = async () => {
    try {
      setLoading(true)
      const [adGenConfig, compConfig, docConfig] = await Promise.all([
        getAdGenerationConfig(),
        getComplianceConfig(),
        getDocumentProcessingConfig()
      ])
      
      setAdConfig(adGenConfig)
      setComplianceConfig(compConfig)
      setDocumentConfig(docConfig)
    } catch (error) {
      console.error('Error loading configurations:', error)
      // Set default values to prevent undefined errors
      setAdConfig({
        enabled: true,
        default_target_audience: 'beginner_traders',
        default_campaign_goal: 'user_acquisition',
        max_headlines_per_generation: 10,
        max_social_ads_per_generation: 10,
        max_big_ideas_per_generation: 5,
        strict_compliance_mode: true,
        auto_compliance_check: true,
        compliance_score_threshold: 70,
        max_context_memory_items: 100,
        context_memory_retention_days: 30,
        max_ab_test_variants: 5,
        default_test_duration_days: 7
      })
      setComplianceConfig({
        prohibited_phrases: [],
        required_disclaimers: [],
        compliance_safe_phrases: [],
        scoring_thresholds: { green: 90, yellow: 70, red: 0 }
      })
      setDocumentConfig({
        max_file_size_mb: 10,
        supported_formats: ['pdf', 'txt', 'docx'],
        extract_key_topics: true,
        extract_target_audience: true,
        generate_summary: true,
        max_summary_length: 500
      })
      console.error('Error loading configurations:', error)
      setSaveStatus('error')
    } finally {
      setLoading(false)
    }
  }

  const handleSaveAdConfig = async () => {
    if (!adConfig) return
    
    try {
      setSaving(true)
      await updateAdGenerationConfig(adConfig)
      setSaveStatus('success')
      setTimeout(() => setSaveStatus('idle'), 3000)
    } catch (error) {
      console.error('Error loading configurations:', error)
      // Set default values to prevent undefined errors
      setAdConfig({
        enabled: true,
        default_target_audience: 'beginner_traders',
        default_campaign_goal: 'user_acquisition',
        max_headlines_per_generation: 10,
        max_social_ads_per_generation: 10,
        max_big_ideas_per_generation: 5,
        strict_compliance_mode: true,
        auto_compliance_check: true,
        compliance_score_threshold: 70,
        max_context_memory_items: 100,
        context_memory_retention_days: 30,
        max_ab_test_variants: 5,
        default_test_duration_days: 7
      })
      setComplianceConfig({
        prohibited_phrases: [],
        required_disclaimers: [],
        compliance_safe_phrases: [],
        scoring_thresholds: { green: 90, yellow: 70, red: 0 }
      })
      setDocumentConfig({
        max_file_size_mb: 10,
        supported_formats: ['pdf', 'txt', 'docx'],
        extract_key_topics: true,
        extract_target_audience: true,
        generate_summary: true,
        max_summary_length: 500
      })
      console.error('Error saving ad generation config:', error)
      setSaveStatus('error')
    } finally {
      setSaving(false)
    }
  }

  const handleSaveComplianceConfig = async () => {
    if (!complianceConfig) return
    
    try {
      setSaving(true)
      await updateComplianceConfig(complianceConfig)
      setSaveStatus('success')
      setTimeout(() => setSaveStatus('idle'), 3000)
    } catch (error) {
      console.error('Error loading configurations:', error)
      // Set default values to prevent undefined errors
      setAdConfig({
        enabled: true,
        default_target_audience: 'beginner_traders',
        default_campaign_goal: 'user_acquisition',
        max_headlines_per_generation: 10,
        max_social_ads_per_generation: 10,
        max_big_ideas_per_generation: 5,
        strict_compliance_mode: true,
        auto_compliance_check: true,
        compliance_score_threshold: 70,
        max_context_memory_items: 100,
        context_memory_retention_days: 30,
        max_ab_test_variants: 5,
        default_test_duration_days: 7
      })
      setComplianceConfig({
        prohibited_phrases: [],
        required_disclaimers: [],
        compliance_safe_phrases: [],
        scoring_thresholds: { green: 90, yellow: 70, red: 0 }
      })
      setDocumentConfig({
        max_file_size_mb: 10,
        supported_formats: ['pdf', 'txt', 'docx'],
        extract_key_topics: true,
        extract_target_audience: true,
        generate_summary: true,
        max_summary_length: 500
      })
      console.error('Error saving compliance config:', error)
      setSaveStatus('error')
    } finally {
      setSaving(false)
    }
  }

  const handleSaveDocumentConfig = async () => {
    if (!documentConfig) return
    
    try {
      setSaving(true)
      await updateDocumentProcessingConfig(documentConfig)
      setSaveStatus('success')
      setTimeout(() => setSaveStatus('idle'), 3000)
    } catch (error) {
      console.error('Error loading configurations:', error)
      // Set default values to prevent undefined errors
      setAdConfig({
        enabled: true,
        default_target_audience: 'beginner_traders',
        default_campaign_goal: 'user_acquisition',
        max_headlines_per_generation: 10,
        max_social_ads_per_generation: 10,
        max_big_ideas_per_generation: 5,
        strict_compliance_mode: true,
        auto_compliance_check: true,
        compliance_score_threshold: 70,
        max_context_memory_items: 100,
        context_memory_retention_days: 30,
        max_ab_test_variants: 5,
        default_test_duration_days: 7
      })
      setComplianceConfig({
        prohibited_phrases: [],
        required_disclaimers: [],
        compliance_safe_phrases: [],
        scoring_thresholds: { green: 90, yellow: 70, red: 0 }
      })
      setDocumentConfig({
        max_file_size_mb: 10,
        supported_formats: ['pdf', 'txt', 'docx'],
        extract_key_topics: true,
        extract_target_audience: true,
        generate_summary: true,
        max_summary_length: 500
      })
      console.error('Error saving document config:', error)
      setSaveStatus('error')
    } finally {
      setSaving(false)
    }
  }

  const getStatusIcon = () => {
    switch (saveStatus) {
      case 'success':
        return <CheckCircle className="w-4 h-4 text-green-400" />
      case 'error':
        return <AlertTriangle className="w-4 h-4 text-red-400" />
      default:
        return null
    }
  }

  if (loading) {
    return (
      <Card className="bg-slate-800/50 border-slate-700">
        <CardContent className="flex items-center justify-center py-8">
          <RefreshCw className="w-6 h-6 text-slate-400 animate-spin" />
          <span className="ml-2 text-slate-400">Loading configuration...</span>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Status Bar */}
      <Card className="bg-slate-800/50 border-slate-700">
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Settings className="w-5 h-5 text-white" />
              <h2 className="text-white font-semibold">Ad Generation Settings</h2>
              {getStatusIcon()}
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={loadConfigurations}
                className="text-slate-300 border-slate-600 hover:bg-slate-700"
              >
                <RefreshCw className="w-4 h-4 mr-1" />
                Refresh
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Configuration Tabs */}
      <Tabs defaultValue="ad-generation" className="space-y-4">
        <TabsList className="grid w-full grid-cols-3 bg-slate-800 border-slate-700">
          <TabsTrigger value="ad-generation" className="flex items-center gap-2">
            <Brain className="w-4 h-4" />
            Ad Generation
          </TabsTrigger>
          <TabsTrigger value="compliance" className="flex items-center gap-2">
            <Shield className="w-4 h-4" />
            Compliance
          </TabsTrigger>
          <TabsTrigger value="document" className="flex items-center gap-2">
            <FileText className="w-4 h-4" />
            Document Processing
          </TabsTrigger>
        </TabsList>

        {/* Ad Generation Configuration */}
        <TabsContent value="ad-generation">
          {adConfig && (
            <Card className="bg-slate-800/50 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Brain className="w-5 h-5" />
                  Ad Generation Configuration
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Basic Settings */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">Basic Settings</h3>
                    
                    <div className="flex items-center justify-between">
                      <Label htmlFor="enabled" className="text-slate-300">Enable Ad Generation</Label>
                      <Switch
                        id="enabled"
                        checked={adConfig.enabled}
                        onCheckedChange={(checked) => setAdConfig({...adConfig, enabled: checked})}
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="target_audience" className="text-slate-300">Default Target Audience</Label>
                      <Input
                        id="target_audience"
                        value={adConfig.default_target_audience}
                        onChange={(e) => setAdConfig({...adConfig, default_target_audience: e.target.value})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="campaign_goal" className="text-slate-300">Default Campaign Goal</Label>
                      <Input
                        id="campaign_goal"
                        value={adConfig.default_campaign_goal}
                        onChange={(e) => setAdConfig({...adConfig, default_campaign_goal: e.target.value})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                  </div>

                  {/* Generation Limits */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">Generation Limits</h3>
                    
                    <div className="space-y-2">
                      <Label htmlFor="max_headlines" className="text-slate-300">Max Headlines</Label>
                      <Input
                        id="max_headlines"
                        type="number"
                        value={adConfig.max_headlines_per_generation}
                        onChange={(e) => setAdConfig({...adConfig, max_headlines_per_generation: parseInt(e.target.value)})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="max_ads" className="text-slate-300">Max Social Ads</Label>
                      <Input
                        id="max_ads"
                        type="number"
                        value={adConfig.max_social_ads_per_generation}
                        onChange={(e) => setAdConfig({...adConfig, max_social_ads_per_generation: parseInt(e.target.value)})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="max_ideas" className="text-slate-300">Max Big Ideas</Label>
                      <Input
                        id="max_ideas"
                        type="number"
                        value={adConfig.max_big_ideas_per_generation}
                        onChange={(e) => setAdConfig({...adConfig, max_big_ideas_per_generation: parseInt(e.target.value)})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                  </div>
                </div>

                {/* Compliance Settings */}
                <div className="space-y-4">
                  <h3 className="text-white font-medium">Compliance Settings</h3>
                  
                  <div className="flex items-center justify-between">
                    <Label htmlFor="strict_compliance" className="text-slate-300">Strict Compliance Mode</Label>
                    <Switch
                      id="strict_compliance"
                      checked={adConfig.strict_compliance_mode}
                      onCheckedChange={(checked) => setAdConfig({...adConfig, strict_compliance_mode: checked})}
                    />
                  </div>

                  <div className="flex items-center justify-between">
                    <Label htmlFor="auto_compliance" className="text-slate-300">Auto Compliance Check</Label>
                    <Switch
                      id="auto_compliance"
                      checked={adConfig.auto_compliance_check}
                      onCheckedChange={(checked) => setAdConfig({...adConfig, auto_compliance_check: checked})}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="compliance_threshold" className="text-slate-300">Compliance Score Threshold</Label>
                    <Input
                      id="compliance_threshold"
                      type="number"
                      value={adConfig.compliance_score_threshold}
                      onChange={(e) => setAdConfig({...adConfig, compliance_score_threshold: parseInt(e.target.value)})}
                      className="bg-slate-700 border-slate-600 text-white"
                    />
                  </div>
                </div>

                <Button
                  onClick={handleSaveAdConfig}
                  disabled={saving}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white"
                >
                  <Save className="w-4 h-4 mr-2" />
                  {saving ? 'Saving...' : 'Save Ad Generation Settings'}
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Compliance Configuration */}
        <TabsContent value="compliance">
          {complianceConfig && (
            <Card className="bg-slate-800/50 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Shield className="w-5 h-5" />
                  Compliance Configuration
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Prohibited Phrases */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">Prohibited Phrases</h3>
                    <div className="space-y-2 max-h-40 overflow-y-auto">
                      {(complianceConfig.prohibited_phrases || []).map((phrase, index) => (
                        <Badge key={index} variant="destructive" className="mr-2 mb-2">
                          {phrase}
                        </Badge>
                      ))}
                    </div>
                  </div>

                  {/* Required Disclaimers */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">Required Disclaimers</h3>
                    <div className="space-y-2 max-h-40 overflow-y-auto">
                      {(complianceConfig.required_disclaimers || []).map((disclaimer, index) => (
                        <Badge key={index} variant="secondary" className="mr-2 mb-2">
                          {disclaimer}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Scoring Thresholds */}
                <div className="space-y-4">
                  <h3 className="text-white font-medium">Scoring Thresholds</h3>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="space-y-2">
                      <Label className="text-green-400">Green (Compliant)</Label>
                      <Input
                        type="number"
                        value={complianceConfig.scoring_thresholds?.green || 90}
                        onChange={(e) => setComplianceConfig({
                          ...complianceConfig,
                          scoring_thresholds: {
                            ...(complianceConfig.scoring_thresholds || { green: 90, yellow: 70, red: 0 }),
                            green: parseInt(e.target.value)
                          }
                        })}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label className="text-yellow-400">Yellow (Review)</Label>
                      <Input
                        type="number"
                        value={complianceConfig.scoring_thresholds?.yellow || 70}
                        onChange={(e) => setComplianceConfig({
                          ...complianceConfig,
                          scoring_thresholds: {
                            ...(complianceConfig.scoring_thresholds || { green: 90, yellow: 70, red: 0 }),
                            yellow: parseInt(e.target.value)
                          }
                        })}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label className="text-red-400">Red (Violation)</Label>
                      <Input
                        type="number"
                        value={complianceConfig.scoring_thresholds?.red || 0}
                        onChange={(e) => setComplianceConfig({
                          ...complianceConfig,
                          scoring_thresholds: {
                            ...(complianceConfig.scoring_thresholds || { green: 90, yellow: 70, red: 0 }),
                            red: parseInt(e.target.value)
                          }
                        })}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                  </div>
                </div>

                <Button
                  onClick={handleSaveComplianceConfig}
                  disabled={saving}
                  className="w-full bg-green-600 hover:bg-green-700 text-white"
                >
                  <Save className="w-4 h-4 mr-2" />
                  {saving ? 'Saving...' : 'Save Compliance Settings'}
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Document Processing Configuration */}
        <TabsContent value="document">
          {documentConfig && (
            <Card className="bg-slate-800/50 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <FileText className="w-5 h-5" />
                  Document Processing Configuration
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* File Settings */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">File Settings</h3>
                    
                    <div className="space-y-2">
                      <Label htmlFor="max_file_size" className="text-slate-300">Max File Size (MB)</Label>
                      <Input
                        id="max_file_size"
                        type="number"
                        value={documentConfig.max_file_size_mb}
                        onChange={(e) => setDocumentConfig({...documentConfig, max_file_size_mb: parseInt(e.target.value)})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="supported_formats" className="text-slate-300">Supported Formats</Label>
                      <Input
                        id="supported_formats"
                        value={(documentConfig.supported_formats || []).join(', ')}
                        onChange={(e) => setDocumentConfig({...documentConfig, supported_formats: e.target.value.split(', ').filter(f => f.trim())})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                  </div>

                  {/* Processing Settings */}
                  <div className="space-y-4">
                    <h3 className="text-white font-medium">Processing Settings</h3>
                    
                    <div className="flex items-center justify-between">
                      <Label htmlFor="extract_topics" className="text-slate-300">Extract Key Topics</Label>
                      <Switch
                        id="extract_topics"
                        checked={documentConfig.extract_key_topics}
                        onCheckedChange={(checked) => setDocumentConfig({...documentConfig, extract_key_topics: checked})}
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <Label htmlFor="extract_audience" className="text-slate-300">Extract Target Audience</Label>
                      <Switch
                        id="extract_audience"
                        checked={documentConfig.extract_target_audience}
                        onCheckedChange={(checked) => setDocumentConfig({...documentConfig, extract_target_audience: checked})}
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <Label htmlFor="generate_summary" className="text-slate-300">Generate Summary</Label>
                      <Switch
                        id="generate_summary"
                        checked={documentConfig.generate_summary}
                        onCheckedChange={(checked) => setDocumentConfig({...documentConfig, generate_summary: checked})}
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="max_summary_length" className="text-slate-300">Max Summary Length</Label>
                      <Input
                        id="max_summary_length"
                        type="number"
                        value={documentConfig.max_summary_length}
                        onChange={(e) => setDocumentConfig({...documentConfig, max_summary_length: parseInt(e.target.value)})}
                        className="bg-slate-700 border-slate-600 text-white"
                      />
                    </div>
                  </div>
                </div>

                <Button
                  onClick={handleSaveDocumentConfig}
                  disabled={saving}
                  className="w-full bg-purple-600 hover:bg-purple-700 text-white"
                >
                  <Save className="w-4 h-4 mr-2" />
                  {saving ? 'Saving...' : 'Save Document Processing Settings'}
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  )
}
