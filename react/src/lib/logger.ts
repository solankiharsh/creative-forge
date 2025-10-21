interface LogEvent {
    userId?: string
    sessionId?: string
    action: string
    details?: Record<string, any>
    timestamp: string
    userAgent: string
    url: string
}

class Logger {
    private userId: string | null = null
    private sessionId: string | null = null

    setUser(userId: string | null) {
        this.userId = userId
        console.log('📝 Logger: User set to', userId)
    }

    setSession(sessionId: string | null) {
        this.sessionId = sessionId
        console.log('📝 Logger: Session set to', sessionId)
    }

    log(action: string, details?: Record<string, any>) {
        const event: LogEvent = {
            userId: this.userId || undefined,
            sessionId: this.sessionId || undefined,
            action,
            details,
            timestamp: new Date().toISOString(),
            userAgent: navigator.userAgent,
            url: window.location.href,
        }

        // Log to console for development
        console.log('📝 User Action:', event)

        // In production, you would send this to your logging service
        // Example: sendToLoggingService(event)
    }

    // Specific logging methods for common actions
    logLogin(method: 'email' | 'google' | 'github') {
        this.log('user_login', { method })
    }

    logLogout() {
        this.log('user_logout')
    }

    logCanvasCreate(canvasId: string, templateId?: string) {
        this.log('canvas_create', { canvasId, templateId })
    }

    logCanvasOpen(canvasId: string) {
        this.log('canvas_open', { canvasId })
    }

    logCanvasSave(canvasId: string) {
        this.log('canvas_save', { canvasId })
    }

    logCanvasShare(canvasId: string, method: 'link' | 'export') {
        this.log('canvas_share', { canvasId, method })
    }

    logCanvasExport(canvasId: string, format: string) {
        this.log('canvas_export', { canvasId, format })
    }

    logChatMessage(canvasId: string, messageType: 'text' | 'image' | 'video', length?: number) {
        this.log('chat_message', { canvasId, messageType, length })
    }

    logImageGeneration(canvasId: string, prompt: string, model: string) {
        this.log('image_generation', { canvasId, prompt, model })
    }

    logVideoGeneration(canvasId: string, prompt: string, model: string) {
        this.log('video_generation', { canvasId, prompt, model })
    }

    logTemplateUse(templateId: string, templateName: string) {
        this.log('template_use', { templateId, templateName })
    }

    logError(error: string, context?: Record<string, any>) {
        this.log('error', { error, context })
    }

    logPageView(page: string) {
        this.log('page_view', { page })
    }

    logSessionStart() {
        this.log('session_start')
    }

    logSessionEnd() {
        this.log('session_end')
    }

    logUserInteraction(action: string, context?: Record<string, any>) {
        this.log('user_interaction', { action, ...context })
    }
}

export const logger = new Logger()
export default logger
