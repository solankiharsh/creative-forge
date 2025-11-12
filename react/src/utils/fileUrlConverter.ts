/**
 * Utility to convert localhost URLs and relative URLs to Supabase URLs
 * Prevents Mixed Content errors when page is served over HTTPS
 */

import type { BinaryFileData } from '@excalidraw/excalidraw/types'

// Import supabase URL from environment
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL

/**
 * Extract filename from various URL formats
 */
function extractFilename(url: string): string | null {
    try {
        // Supabase URLs: https://.../canvases/filename.png
        const supabaseMatch = url.match(/canvases\/([^/?]+)/)
        if (supabaseMatch) return supabaseMatch[1]

        // API URLs: /api/file/filename.png or http://localhost:57988/api/file/filename.png
        const apiFileMatch = url.match(/\/api\/file\/([^/?]+)/)
        if (apiFileMatch) return apiFileMatch[1]

        // CDN URLs: Extract filename from URL
        const cdnMatch = url.match(/([^/]+\.(png|jpg|jpeg|gif|webp|mp4|webm))(?:\?|$)/i)
        if (cdnMatch) return cdnMatch[1]

        return null
    } catch {
        return null
    }
}

/**
 * Check if URL is a localhost URL that needs conversion
 */
function isLocalhostUrl(url: string): boolean {
    return (
        url.startsWith('http://localhost') ||
        url.startsWith('http://127.0.0.1') ||
        url.startsWith('/api/file/')
    )
}

/**
 * Check if URL is an expired CDN URL (Freepik CDN with token)
 */
function isExpiredCdnUrl(url: string): boolean {
    // Freepik CDN URLs have token=exp=... parameters
    return url.includes('cdn-magnific.freepik.com') && url.includes('token=exp=')
}

/**
 * Convert localhost URL to relative URL (synchronous)
 * Returns relative URL to prevent Mixed Content errors
 */
export function convertToRelativeUrl(url: string): string {
    // If already a valid HTTPS URL (not localhost), return as-is
    if (url.startsWith('https://') && !url.includes('localhost') && !url.includes('127.0.0.1')) {
        // Check if it's an expired CDN URL - convert to relative URL
        if (isExpiredCdnUrl(url)) {
            const filename = extractFilename(url)
            if (filename) {
                const relativeUrl = `/api/file/${filename}`
                console.log(`🔄 Converting expired CDN URL to relative URL: ${url.substring(0, 50)}... -> ${relativeUrl}`)
                return relativeUrl
            }
        }
        return url
    }

    // If it's a localhost URL, convert to relative URL
    if (isLocalhostUrl(url)) {
        const filename = extractFilename(url)
        if (filename) {
            const relativeUrl = `/api/file/${filename}`
            console.log(`🔄 Converting localhost URL to relative URL: ${url} -> ${relativeUrl}`)
            return relativeUrl
        }
    }

    // If already a relative URL, return as-is
    if (url.startsWith('/api/file/')) {
        return url
    }

    // Fallback: return original URL
    return url
}

/**
 * Convert all file URLs in canvas data to relative URLs (synchronous)
 * This prevents Mixed Content errors when loading canvas data
 */
export function convertCanvasFileUrls(
    files: Record<string, BinaryFileData>
): Record<string, BinaryFileData> {
    if (!files) return files

    const convertedFiles: Record<string, BinaryFileData> = {}

    for (const [fileId, fileData] of Object.entries(files)) {
        if (fileData.dataURL) {
            const convertedUrl = convertToRelativeUrl(fileData.dataURL as string)
            convertedFiles[fileId] = {
                ...fileData,
                dataURL: convertedUrl as any, // Excalidraw uses branded DataURL type
            }
        } else {
            convertedFiles[fileId] = fileData
        }
    }

    return convertedFiles
}

