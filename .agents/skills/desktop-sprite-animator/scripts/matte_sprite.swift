import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

guard CommandLine.arguments.count >= 3 else {
    fputs("Usage: swift matte_sprite.swift <input> <output.png> [maxHeight=640]\n", stderr)
    exit(1)
}

let inputPath = CommandLine.arguments[1]
let outputPath = CommandLine.arguments[2]
let maxHeight = CommandLine.arguments.count >= 4 ? (Int(CommandLine.arguments[3]) ?? 640) : 640

let inputUrl = URL(fileURLWithPath: inputPath)
guard let src = CGImageSourceCreateWithURL(inputUrl as CFURL, nil),
      let cgImg = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
    fputs("Failed to load image: \(inputPath)\n", stderr)
    exit(1)
}

let width = cgImg.width
let height = cgImg.height
let bytesPerPixel = 4
let bytesPerRow = width * bytesPerPixel
var pixels = [UInt8](repeating: 0, count: height * bytesPerRow)

let colorSpace = CGColorSpaceCreateDeviceRGB()
guard let ctx = CGContext(
    data: &pixels,
    width: width,
    height: height,
    bitsPerComponent: 8,
    bytesPerRow: bytesPerRow,
    space: colorSpace,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
) else {
    fputs("Failed to create CGContext\n", stderr)
    exit(1)
}
ctx.draw(cgImg, in: CGRect(x: 0, y: 0, width: width, height: height))

// Un-premultiply if needed and sample corner background color
func pixelAt(_ x: Int, _ y: Int) -> (Int, Int, Int, Int) {
    let i = (y * width + x) * 4
    return (Int(pixels[i]), Int(pixels[i+1]), Int(pixels[i+2]), Int(pixels[i+3]))
}

let corners = [
    pixelAt(4, 4),
    pixelAt(width - 5, 4),
    pixelAt(4, height - 5),
    pixelAt(width - 5, height - 5)
]
let bgR = corners.map { $0.0 }.reduce(0, +) / 4
let bgG = corners.map { $0.1 }.reduce(0, +) / 4
let bgB = corners.map { $0.2 }.reduce(0, +) / 4

let isGreenScreen = (bgG - max(bgR, bgB)) > 40
let isMagentaScreen = (min(bgR, bgB) - bgG) > 40

func bgDistance(_ r: Int, _ g: Int, _ b: Int) -> Double {
    let dr = Double(r - bgR)
    let dg = Double(g - bgG)
    let db = Double(b - bgB)
    return sqrt(dr * dr + dg * dg + db * db)
}

func chromaDominance(_ r: Int, _ g: Int, _ b: Int) -> Int {
    if isGreenScreen {
        return g - max(r, b)
    } else if isMagentaScreen {
        return min(r, b) - g
    }
    return 0
}

// 1. Mark definite background pixels via BFS from edges + strong pure-chroma enclosed gaps
var isBg = [Bool](repeating: false, count: width * height)
var queue = [Int]()
queue.reserveCapacity(width * height / 2)

func canFlood(_ idx: Int) -> Bool {
    let p = idx * 4
    let r = Int(pixels[p]), g = Int(pixels[p+1]), b = Int(pixels[p+2])
    let dist = bgDistance(r, g, b)
    let dom = chromaDominance(r, g, b)
    if isGreenScreen || isMagentaScreen {
        return dist < 115.0 || dom > 32
    }
    return dist < 48.0
}

for x in 0..<width {
    for y in [0, height - 1] {
        let idx = y * width + x
        if !isBg[idx] && canFlood(idx) {
            isBg[idx] = true
            queue.append(idx)
        }
    }
}
for y in 0..<height {
    for x in [0, width - 1] {
        let idx = y * width + x
        if !isBg[idx] && canFlood(idx) {
            isBg[idx] = true
            queue.append(idx)
        }
    }
}

// Also seed interior enclosed background holes (between legs, inside arm/wing loops) where chroma is very pure
if isGreenScreen || isMagentaScreen {
    for y in 1..<(height - 1) {
        for x in 1..<(width - 1) {
            let idx = y * width + x
            if isBg[idx] { continue }
            let p = idx * 4
            let r = Int(pixels[p]), g = Int(pixels[p+1]), b = Int(pixels[p+2])
            if chromaDominance(r, g, b) > 78 && bgDistance(r, g, b) < 92.0 {
                isBg[idx] = true
                queue.append(idx)
            }
        }
    }
}

var head = 0
let dx = [-1, 1, 0, 0]
let dy = [0, 0, -1, 1]
while head < queue.count {
    let cur = queue[head]
    head += 1
    let cx = cur % width
    let cy = cur / width
    for k in 0..<4 {
        let nx = cx + dx[k]
        let ny = cy + dy[k]
        if nx >= 0 && nx < width && ny >= 0 && ny < height {
            let nIdx = ny * width + nx
            if !isBg[nIdx] && canFlood(nIdx) {
                isBg[nIdx] = true
                queue.append(nIdx)
            }
        }
    }
}

// 2. Build clean RGBA buffer with edge feathering + chroma despill
var outPixels = [UInt8](repeating: 0, count: height * bytesPerRow)

// Precompute 1-ring & 2-ring adjacency to background for targeted edge despill/feathering
var nearBg = [UInt8](repeating: 0, count: width * height)
for y in 0..<height {
    for x in 0..<width {
        let idx = y * width + x
        if isBg[idx] { continue }
        var touch1 = false
        for oy in -1...1 {
            for ox in -1...1 {
                let nx = x + ox, ny = y + oy
                if nx >= 0 && nx < width && ny >= 0 && ny < height {
                    if isBg[ny * width + nx] { touch1 = true }
                }
            }
        }
        if touch1 {
            nearBg[idx] = 1
        } else {
            var touch2 = false
            for oy in -2...2 {
                for ox in -2...2 {
                    let nx = x + ox, ny = y + oy
                    if nx >= 0 && nx < width && ny >= 0 && ny < height {
                        if isBg[ny * width + nx] { touch2 = true }
                    }
                }
            }
            if touch2 { nearBg[idx] = 2 }
        }
    }
}

var minX = width, minY = height, maxX = 0, maxY = 0

for y in 0..<height {
    for x in 0..<width {
        let idx = y * width + x
        let p = idx * 4
        if isBg[idx] {
            outPixels[p] = 0
            outPixels[p+1] = 0
            outPixels[p+2] = 0
            outPixels[p+3] = 0
            continue
        }
        var r = Int(pixels[p])
        var g = Int(pixels[p+1])
        var b = Int(pixels[p+2])
        var a = 255

        let ring = nearBg[idx]
        if ring > 0 && (isGreenScreen || isMagentaScreen) {
            let dom = chromaDominance(r, g, b)
            if ring == 1 {
                if dom > 22 {
                    a = max(0, min(255, Int(Double(48 - dom) / 26.0 * 255.0)))
                } else if dom > 6 {
                    a = max(120, min(255, Int(Double(36 - dom) / 30.0 * 255.0)))
                }
            }
            // Color despill on edge pixels so zero green/magenta halo survives
            if isGreenScreen && g > max(r, b) {
                g = max(r, b)
            } else if isMagentaScreen {
                let avg = (r + b) / 2
                if avg > g + 10 {
                    let excess = min(r, b) - g
                    if excess > 0 {
                        let clampVal = max(0, g + excess / 4)
                        if r > clampVal && b > clampVal {
                            r = clampVal
                            b = clampVal
                        }
                    }
                }
            }
        }

        if a > 12 {
            if x < minX { minX = x }
            if x > maxX { maxX = x }
            if y < minY { minY = y }
            if y > maxY { maxY = y }
        }

        // Premultiply for CGContext
        let af = Double(a) / 255.0
        outPixels[p] = UInt8(max(0, min(255, Int(round(Double(r) * af)))))
        outPixels[p+1] = UInt8(max(0, min(255, Int(round(Double(g) * af)))))
        outPixels[p+2] = UInt8(max(0, min(255, Int(round(Double(b) * af)))))
        outPixels[p+3] = UInt8(a)
    }
}

guard maxX > minX && maxY > minY else {
    fputs("Error: empty matte after chroma key for \(inputPath)\n", stderr)
    exit(1)
}

// Create matted full CGImage
guard let outCtx = CGContext(
    data: &outPixels,
    width: width,
    height: height,
    bitsPerComponent: 8,
    bytesPerRow: bytesPerRow,
    space: colorSpace,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
), let fullMatted = outCtx.makeImage() else {
    fputs("Failed to make matted CGImage\n", stderr)
    exit(1)
}

// Crop tightly with 4px margin
let pad = 4
let cropX = max(0, minX - pad)
let cropY = max(0, minY - pad)
let cropW = min(width - cropX, (maxX - minX + 1) + pad * 2)
let cropH = min(height - cropY, (maxY - minY + 1) + pad * 2)

guard let cropped = fullMatted.cropping(to: CGRect(x: cropX, y: cropY, width: cropW, height: cropH)) else {
    fputs("Failed to crop image\n", stderr)
    exit(1)
}

// Scale cleanly to target maxHeight (maintaining crisp Retina aspect ratio)
let scale = min(1.0, Double(maxHeight) / Double(cropH))
let finalW = max(1, Int(round(Double(cropW) * scale)))
let finalH = max(1, Int(round(Double(cropH) * scale)))

guard let resizeCtx = CGContext(
    data: nil,
    width: finalW,
    height: finalH,
    bitsPerComponent: 8,
    bytesPerRow: finalW * 4,
    space: colorSpace,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
) else {
    fputs("Failed to create resize context\n", stderr)
    exit(1)
}
resizeCtx.interpolationQuality = .high
resizeCtx.clear(CGRect(x: 0, y: 0, width: finalW, height: finalH))
resizeCtx.draw(cropped, in: CGRect(x: 0, y: 0, width: finalW, height: finalH))

guard let finalImg = resizeCtx.makeImage() else {
    fputs("Failed to finalize resized image\n", stderr)
    exit(1)
}

let outUrl = URL(fileURLWithPath: outputPath)
guard let dest = CGImageDestinationCreateWithURL(outUrl as CFURL, UTType.png.identifier as CFString, 1, nil) else {
    fputs("Failed to create PNG destination: \(outputPath)\n", stderr)
    exit(1)
}
CGImageDestinationAddImage(dest, finalImg, nil)
if !CGImageDestinationFinalize(dest) {
    fputs("Failed to write PNG: \(outputPath)\n", stderr)
    exit(1)
}
print("OK \(outputPath) (\(finalW)x\(finalH)) bg=(\(bgR),\(bgG),\(bgB)) green=\(isGreenScreen) magenta=\(isMagentaScreen)")
