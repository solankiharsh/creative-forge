export function initUmami(): void {
    const hostnameToWebsiteId: Record<string, string> = {
        'creative-forge-dev.deriv.ai': '51482e34-30b9-4124-82fb-0812e61ec91c',
    }

    const hostname = window.location.hostname
    console.log('[Umami] Current hostname:', hostname)

    const websiteId = hostnameToWebsiteId[hostname]

    if (!websiteId) {
        console.warn('[Umami] No website ID configured for hostname:', hostname, '- tracking disabled')
        return
    }

    console.log('[Umami] Website ID found:', websiteId)

    if (document.querySelector(`script[data-website-id="${websiteId}"]`)) {
        console.log('[Umami] Tracking script already exists, skipping initialization')
        return
    }

    console.log('[Umami] Creating and injecting tracking script...')
    const script = document.createElement('script')
    script.defer = true
    script.src = 'https://analytics-dev.deriv.ai/script.js'
    script.setAttribute('data-website-id', websiteId)

    script.onerror = () => {
        console.error('[Umami] Failed to load tracking script')
    }

    document.head.appendChild(script)
    console.log('[Umami] Tracking script injected successfully')
}

