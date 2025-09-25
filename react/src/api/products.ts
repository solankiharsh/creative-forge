export interface ProductSubcategory {
    name: string
    value: string
    path: string
}

export interface Product {
    name: string
    value: string
    path: string
    subcategories: ProductSubcategory[]
}

export interface ProductsResponse {
    success: boolean
    products: Record<string, Product>
    error?: string
}

/**
 * Get all available products with their subcategories
 */
export async function listProducts(): Promise<ProductsResponse> {
    try {
        const response = await fetch('/api/list_products')
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
        }
        return await response.json()
    } catch (error) {
        console.error('Failed to fetch products:', error)
        return {
            success: false,
            products: {},
            error: error instanceof Error ? error.message : 'Unknown error'
        }
    }
}

/**
 * Get flattened list of all products and subcategories for dropdown
 */
export async function getProductOptions(): Promise<Array<{ value: string, label: string, category?: string }>> {
    try {
        const response = await listProducts()
        if (!response.success) {
            return []
        }

        const options: Array<{ value: string, label: string, category?: string }> = []

        Object.values(response.products).forEach(product => {
            // Add main category
            options.push({
                value: product.value,
                label: product.name,
                category: 'Main Categories'
            })

            // Add subcategories
            product.subcategories.forEach(subcategory => {
                options.push({
                    value: subcategory.value,
                    label: `${product.name} - ${subcategory.name}`,
                    category: product.name
                })
            })
        })

        return options
    } catch (error) {
        console.error('Failed to get product options:', error)
        return []
    }
}
