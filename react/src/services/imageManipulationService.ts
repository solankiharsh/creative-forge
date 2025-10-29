/**
 * Image Manipulation Service
 * Handles API calls to backend for image manipulation operations
 */

export interface RemoveBackgroundRequest {
    image_url: string;
}

export interface RemoveBackgroundResponse {
    success: boolean;
    result_url?: string;
    error?: string;
}

export interface UpscaleRequest {
    image_data: string;
    scale_factor?: string;
    optimized_for?: string;
    creativity?: number;
}

export interface UpscaleResponse {
    success: boolean;
    result_url?: string;
    error?: string;
}

export interface ExpandRequest {
    image_data: string;
    left?: number;
    right?: number;
    top?: number;
    bottom?: number;
    prompt?: string;
}

export interface ExpandResponse {
    success: boolean;
    result_url?: string;
    error?: string;
}

import { BASE_API_URL } from '@/constants'

class ImageManipulationService {
    private baseUrl = `${BASE_API_URL}/api/image-manipulation`;

    private async makeRequest<T>(
        endpoint: string,
        data: any,
        options: RequestInit = {}
    ): Promise<T> {
        const url = `${this.baseUrl}${endpoint}`;

        const defaultOptions: RequestInit = {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        };

        const mergedOptions = { ...defaultOptions, ...options };

        try {
            const response = await fetch(url, mergedOptions);

            if (!response.ok) {
                // Try to get error details from response
                let errorMessage = `HTTP error! status: ${response.status}`;
                try {
                    const errorData = await response.json();
                    errorMessage = errorData.detail || errorData.message || errorMessage;
                } catch (e) {
                    // If we can't parse JSON, use the status text
                    errorMessage = response.statusText || errorMessage;
                }
                throw new Error(errorMessage);
            }

            const result = await response.json();
            return result;
        } catch (error) {
            console.error(`Error calling ${endpoint}:`, error);
            throw error;
        }
    }

    /**
     * Remove background from an image
     */
    async removeBackground(imageData: string): Promise<string> {
        try {
            // Handle both base64 data and URLs
            let imageUrl = imageData;

            // If it's a regular URL (not base64), use it directly
            // If it's base64 data, send it as image_url for the API to handle
            if (!imageData.startsWith('data:') && !imageData.startsWith('http')) {
                // If it's neither base64 nor URL, it might be a local file path
                // Convert to full URL
                imageUrl = `${window.location.origin}${imageData}`;
            }

            const request: RemoveBackgroundRequest = {
                image_url: imageUrl,
            };

            const response = await this.makeRequest<RemoveBackgroundResponse>(
                '/remove-background',
                request
            );

            if (!response.success || !response.result_url) {
                throw new Error(response.error || 'Failed to remove background');
            }

            return response.result_url;
        } catch (error) {
            console.error('Error removing background:', error);
            throw new Error(`Failed to remove background: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    }

    /**
     * Upscale an image
     */
    async upscaleImage(
        imageData: string,
        options: {
            scale_factor?: string;
            optimized_for?: string;
            creativity?: number;
        } = {}
    ): Promise<string> {
        try {
            const request: UpscaleRequest = {
                image_data: imageData,
                scale_factor: options.scale_factor || '2x',
                optimized_for: options.optimized_for || 'standard',
                creativity: options.creativity || 2,
            };

            const response = await this.makeRequest<UpscaleResponse>(
                '/upscale',
                request
            );

            if (!response.success || !response.result_url) {
                throw new Error(response.error || 'Failed to upscale image');
            }

            return response.result_url;
        } catch (error) {
            console.error('Error upscaling image:', error);
            throw new Error(`Failed to upscale image: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    }

    /**
     * Expand image boundaries
     */
    async expandImage(
        imageData: string,
        options: {
            left?: number;
            right?: number;
            top?: number;
            bottom?: number;
            prompt?: string;
        } = {}
    ): Promise<string> {
        try {
            const request: ExpandRequest = {
                image_data: imageData,
                left: options.left || 1024,
                right: options.right || 1024,
                top: options.top || 1024,
                bottom: options.bottom || 1024,
                prompt: options.prompt || '',
            };

            const response = await this.makeRequest<ExpandResponse>(
                '/expand',
                request
            );

            if (!response.success || !response.result_url) {
                throw new Error(response.error || 'Failed to expand image');
            }

            return response.result_url;
        } catch (error) {
            console.error('Error expanding image:', error);
            throw new Error(`Failed to expand image: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    }

    /**
     * Check service health
     */
    async checkHealth(): Promise<boolean> {
        try {
            const response = await fetch(`${this.baseUrl}/health`);
            const result = await response.json();
            return result.status === 'healthy';
        } catch (error) {
            console.error('Error checking service health:', error);
            return false;
        }
    }
}

// Export singleton instance
export const imageManipulationService = new ImageManipulationService();
