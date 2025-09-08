/**
 * PNG Metadata Reader - Read PNG file metadata directly
 *
 * PNG file format:
 * - PNG signature: 8字节
 * - Chunks: Each chunk contains length(4 bytes) + type(4 bytes) + data + CRC(4 bytes)
 * - Text information is stored in tEXt、zTXt、iTXt chunks
 * - Optimization: Only read metadata chunks, not image data
 */

interface PngChunk {
  length: number
  type: string
  data: Uint8Array
  crc: number
}

interface PngMetadata {
  success: boolean
  metadata: Record<string, any>
  has_metadata: boolean
  error?: string
}

/**
 * Read 4 bytes big-endian integer from ArrayBuffer
 */
function readUint32BE(buffer: Uint8Array, offset: number): number {
  return (
    (buffer[offset] << 24) |
    (buffer[offset + 1] << 16) |
    (buffer[offset + 2] << 8) |
    buffer[offset + 3]
  )
}

/**
 * Read string from ArrayBuffer
 */
function readString(
  buffer: Uint8Array,
  offset: number,
  length: number
): string {
  return new TextDecoder('utf-8').decode(buffer.slice(offset, offset + length))
}

/**
 * Check PNG file header
 */
function isPNG(buffer: Uint8Array): boolean {
  const pngSignature = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]
  if (buffer.length < 8) return false

  for (let i = 0; i < 8; i++) {
    if (buffer[i] !== pngSignature[i]) return false
  }
  return true
}

/**
 * Parse PNG chunks, only parse metadata related chunks
 */
function parsePNGMetadataChunks(buffer: Uint8Array): PngChunk[] {
  const chunks: PngChunk[] = []
  let offset = 8 // Skip PNG signature

  while (offset < buffer.length - 8) {
    if (offset + 8 > buffer.length) break

    const length = readUint32BE(buffer, offset)
    const type = readString(buffer, offset + 4, 4)

    // If there is not enough data to read the complete chunk, exit the loop
    if (offset + 12 + length > buffer.length) break

    // If the image data chunk is encountered, the metadata part has ended, and the parsing can be stopped
    if (type === 'IDAT') {
      console.log('Reached IDAT chunk, stopping metadata parsing')
      break
    }

    const data = buffer.slice(offset + 8, offset + 8 + length)
    const crc = readUint32BE(buffer, offset + 8 + length)

    chunks.push({ length, type, data, crc })

    offset += 12 + length

    // If the IEND chunk is encountered, the parsing can be stopped
    if (type === 'IEND') break
  }

  return chunks
}

/**
 * Parse tEXt chunk
 */
function parseTextChunk(data: Uint8Array): [string, string] | null {
  try {
    const text = new TextDecoder('latin1').decode(data)
    const nullIndex = text.indexOf('\0')
    if (nullIndex === -1) return null

    const keyword = text.substring(0, nullIndex)
    const value = text.substring(nullIndex + 1)

    return [keyword, value]
  } catch (error) {
    console.error('Error parsing tEXt chunk:', error)
    return null
  }
}

/**
 * Parse zTXt chunk (compressed text)
 */
function parseZTextChunk(data: Uint8Array): [string, string] | null {
  try {
    const text = new TextDecoder('latin1').decode(data)
    const nullIndex = text.indexOf('\0')
    if (nullIndex === -1) return null

    const keyword = text.substring(0, nullIndex)
    // Skip compression method byte
    const compressedData = data.slice(nullIndex + 2)

    // Here we need to decompress zlib, for simplicity we skip zTXt
    console.warn('zTXt chunk found but decompression not implemented')
    return [keyword, '[Compressed Text - Not Implemented]']
  } catch (error) {
    console.error('Error parsing zTXt chunk:', error)
    return null
  }
}

/**
 * Parse iTXt chunk (international text)
 */
function parseITextChunk(data: Uint8Array): [string, string] | null {
  try {
    let offset = 0
    const text = new TextDecoder('utf-8').decode(data)

    // Find the first null character (keyword end)
    const keywordEnd = text.indexOf('\0')
    if (keywordEnd === -1) return null

    const keyword = text.substring(0, keywordEnd)
    offset = keywordEnd + 1

    // Skip compression flag and compression method
    offset += 2

    // Find language tag end
    const languageEnd = text.indexOf('\0', offset)
    if (languageEnd === -1) return null
    offset = languageEnd + 1

    // Find translated keyword end
    const translatedEnd = text.indexOf('\0', offset)
    if (translatedEnd === -1) return null
    offset = translatedEnd + 1

    // The remaining is the text content
    const value = text.substring(offset)

    return [keyword, value]
  } catch (error) {
    console.error('Error parsing iTXt chunk:', error)
    return null
  }
}

/**
 * Progressive read PNG file, only read metadata part
 */
async function readPNGHeaderAndMetadata(filePath: string): Promise<Uint8Array> {
  let totalBuffer = new Uint8Array(0)
  let offset = 0
  const chunkSize = 8192 // Read 8KB each time
  let maxReadSize = 512 * 1024 // Max read 512KB, avoid infinite read

  try {
    while (offset < maxReadSize) {
      // Use Range request to read specific byte range
      const endByte = Math.min(offset + chunkSize - 1, maxReadSize - 1)
      const response = await fetch(filePath, {
        headers: { Range: `bytes=${offset}-${endByte}` },
      })

      if (!response.ok) {
        if (response.status === 416 || response.status === 206) {
          // Already read to file end or complete part of the content read
          break
        }
        throw new Error(`Failed to fetch file: ${response.status}`)
      }

      const chunk = await response.arrayBuffer()
      if (chunk.byteLength === 0) break

      // Merge buffer
      const newBuffer = new Uint8Array(totalBuffer.length + chunk.byteLength)
      newBuffer.set(totalBuffer)
      newBuffer.set(new Uint8Array(chunk), totalBuffer.length)
      totalBuffer = newBuffer

      // Check if it is a PNG file (when reading for the first time)
      if (offset === 0 && !isPNG(totalBuffer)) {
        throw new Error('Not a valid PNG file')
      }

      // Try to parse the current data, see if it already contains enough metadata
      if (totalBuffer.length >= 8) {
        let parseOffset = 8 // Skip PNG signature
        let foundIDAT = false
        let hasValidChunks = false

        while (parseOffset < totalBuffer.length - 8) {
          if (parseOffset + 8 > totalBuffer.length) break

          const length = readUint32BE(totalBuffer, parseOffset)
          if (parseOffset + 12 + length > totalBuffer.length) {
            // The current chunk has not been completely downloaded, continue reading
            break
          }

          const type = readString(totalBuffer, parseOffset + 4, 4)
          hasValidChunks = true

          if (type === 'IDAT') {
            foundIDAT = true
            console.log(
              `Found IDAT at offset ${parseOffset}, stopping progressive read`
            )
            break
          }

          parseOffset += 12 + length
        }

        // If the IDAT is found or there are valid chunks, the reading can be stopped
        if (
          foundIDAT ||
          (hasValidChunks && parseOffset >= totalBuffer.length - 8)
        ) {
          console.log(
            `Progressive read complete. Total read: ${totalBuffer.length} bytes`
          )
          break
        }
      }

      offset += chunk.byteLength

      // If the read data is less than the requested data, it means the file end has been reached
      if (chunk.byteLength < chunkSize) {
        break
      }
    }

    return totalBuffer
  } catch (error) {
    console.error('Error during progressive read:', error)
    throw error
  }
}

/**
 * Extract metadata from PNG file (optimized version)
 */
export async function readPNGMetadata(filePath: string): Promise<PngMetadata> {
  try {
    console.log('Starting PNG metadata extraction for:', filePath)

    // Progressive read PNG file header and metadata part
    const buffer = await readPNGHeaderAndMetadata(filePath)

    console.log(`Read ${buffer.length} bytes for metadata extraction`)

    // Parse PNG chunks (only parse metadata related)
    const chunks = parsePNGMetadataChunks(buffer)
    const metadata: Record<string, any> = {}

    console.log(`Found ${chunks.length} chunks before image data`)

    // Process text chunks
    for (const chunk of chunks) {
      let result: [string, string] | null = null

      switch (chunk.type) {
        case 'tEXt':
          result = parseTextChunk(chunk.data)
          break
        case 'zTXt':
          result = parseZTextChunk(chunk.data)
          break
        case 'iTXt':
          result = parseITextChunk(chunk.data)
          break
      }

      if (result) {
        const [key, value] = result
        try {
          // Try to parse JSON
          if (value.startsWith('{') || value.startsWith('[')) {
            metadata[key] = JSON.parse(value)
          } else {
            metadata[key] = value
          }
        } catch (e) {
          metadata[key] = value
        }
      }
    }

    console.log(`Extracted ${Object.keys(metadata).length} metadata entries`)

    return {
      success: true,
      metadata,
      has_metadata: Object.keys(metadata).length > 0,
    }
  } catch (error) {
    console.error('Error reading PNG metadata:', error)
    return {
      success: false,
      metadata: {},
      has_metadata: false,
      error: error instanceof Error ? error.message : 'Unknown error',
    }
  }
}

/**
 * Check if the file is a PNG format (optimized version)
 */
export async function isPNGFile(filePath: string): Promise<boolean> {
  try {
    const response = await fetch(filePath, {
      headers: { Range: 'bytes=0-7' }, // Only get the first 8 bytes
    })

    if (!response.ok) return false

    const arrayBuffer = await response.arrayBuffer()
    const buffer = new Uint8Array(arrayBuffer)

    return isPNG(buffer)
  } catch (error) {
    console.error('Error checking PNG file:', error)
    return false
  }
}
