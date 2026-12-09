import AppKit
import CoreGraphics
import Foundation

struct OutroText: Decodable {
    let badge: String
    let title: String
    let subtitle: String
    let cta: String
    let duration: Double
    let burst_time: Double
}

guard CommandLine.arguments.count >= 3 else {
    fputs("Usage: outro_overlay.swift <config.json> <output.rgba>\n", stderr)
    exit(1)
}
let cfg = try JSONDecoder().decode(
    OutroText.self,
    from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
)
let outPath = CommandLine.arguments[2]
FileManager.default.createFile(atPath: outPath, contents: nil)
guard let outHandle = FileHandle(forWritingAtPath: outPath) else { exit(1) }
defer { try? outHandle.close() }

let W = 1920
let H = 1080
let FPS = 30
let TOTAL_FRAMES = Int(round(cfg.duration * Double(FPS)))
let BURST_T = cfg.burst_time

struct Spark { let angle, speed, size, life: Double; let colorType: Int }
struct Ember { let x0, y0, vy, vx, size, phase: Double; let colorType: Int }

var rngState: UInt64 = 20261121
func nextRand() -> Double {
    rngState = rngState &* 6364136223846793005 &+ 1442695040888963407
    return Double((rngState >> 33) & 0x7fffffff) / Double(0x7fffffff)
}

let burstSparks: [Spark] = (0..<150).map { _ in
    Spark(angle: nextRand() * 2.0 * .pi, speed: 220 + nextRand() * 980, size: 3.0 + nextRand() * 7.5, life: 0.7 + nextRand() * 1.4, colorType: Int(nextRand() * 3) % 3)
}
let embers: [Ember] = (0..<55).map { _ in
    Ember(x0: nextRand() * Double(W), y0: nextRand() * Double(H), vy: 35 + nextRand() * 65, vx: (nextRand() - 0.5) * 30, size: 2.5 + nextRand() * 5.0, phase: nextRand() * 6.28, colorType: Int(nextRand() * 3) % 3)
}

func clamp01(_ x: Double) -> Double { max(0.0, min(1.0, x)) }
func easeOutBack(_ t: Double) -> Double { let c1 = 1.70158; let u = clamp01(t) - 1.0; return 1.0 + (c1 + 1.0) * u * u * u + c1 * u * u }
func easeOutCubic(_ t: Double) -> Double { let u = 1.0 - clamp01(t); return 1.0 - u * u * u }

let colorSpace = CGColorSpaceCreateDeviceRGB()
let bytesPerRow = W * 4
let frameBytes = bytesPerRow * H
let buf = UnsafeMutableRawPointer.allocate(byteCount: frameBytes, alignment: 64)
defer { buf.deallocate() }

let orange = NSColor(calibratedRed: 1.0, green: 0.48, blue: 0.12, alpha: 1.0)
let cyan   = NSColor(calibratedRed: 0.14, green: 0.76, blue: 1.0, alpha: 1.0)
let gold   = NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.25, alpha: 1.0)

let shadow = NSShadow()
shadow.shadowColor = NSColor.black.withAlphaComponent(0.85)
shadow.shadowOffset = NSSize(width: 0, height: -5)
shadow.shadowBlurRadius = 20

let fontBadge = NSFont(name: "PingFangTC-Semibold", size: 28) ?? NSFont.systemFont(ofSize: 28, weight: .semibold)
let fontHero  = NSFont(name: "PingFangTC-Semibold", size: 88) ?? NSFont.systemFont(ofSize: 88, weight: .bold)
let fontSub   = NSFont(name: "PingFangTC-Medium", size: 42)   ?? NSFont.systemFont(ofSize: 42, weight: .medium)
let fontCTA   = NSFont(name: "PingFangTC-Semibold", size: 34) ?? NSFont.systemFont(ofSize: 34, weight: .semibold)

let paraCenter = NSMutableParagraphStyle()
paraCenter.alignment = .center

func drawText(_ ctx: CGContext, _ text: String, y: CGFloat, font: NSFont, color: NSColor, alpha: Double, scale: Double = 1.0, tracking: CGFloat = 3.0) {
    guard alpha > 0.005, !text.isEmpty else { return }
    ctx.saveGState()
    let cy = y + font.pointSize * 0.5
    ctx.translateBy(x: CGFloat(W) / 2.0, y: cy)
    ctx.scaleBy(x: CGFloat(scale), y: CGFloat(scale))
    ctx.translateBy(x: -CGFloat(W) / 2.0, y: -cy)
    ctx.setAlpha(CGFloat(alpha))
    NSAttributedString(string: text, attributes: [
        .font: font, .foregroundColor: color, .paragraphStyle: paraCenter, .shadow: shadow, .kern: tracking
    ]).draw(in: CGRect(x: 100, y: y, width: CGFloat(W) - 200, height: font.pointSize * 1.6))
    ctx.restoreGState()
}

let badgeW = max(400.0, (cfg.badge as NSString).size(withAttributes: [.font: fontBadge, .kern: 3.0]).width + 96.0)
let ctaW   = max(420.0, (cfg.cta as NSString).size(withAttributes: [.font: fontCTA, .kern: 3.5]).width + 100.0)

for f in 0..<TOTAL_FRAMES {
    let t = Double(f) / Double(FPS)
    memset(buf, 0, frameBytes)
    guard let ctx = CGContext(data: buf, width: W, height: H, bitsPerComponent: 8, bytesPerRow: bytesPerRow, space: colorSpace, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { continue }
    let nsCtx = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = nsCtx

    let endFade = 1.0 - clamp01((t - (cfg.duration - 1.2)) / 1.1)
    let bt = t - BURST_T

    if bt >= 0.0 && bt < 2.2 {
        let p1 = clamp01(bt / 0.85)
        if p1 < 1.0 {
            let r1 = CGFloat(60.0 + easeOutCubic(p1) * 950.0)
            ctx.setStrokeColor(gold.withAlphaComponent(CGFloat((1.0 - p1) * 0.85)).cgColor)
            ctx.setLineWidth(CGFloat(14.0 * (1.0 - p1) + 2.0))
            ctx.strokeEllipse(in: CGRect(x: 960 - r1, y: 540 - r1, width: r1 * 2, height: r1 * 2))
        }
        let p2 = clamp01((bt - 0.12) / 0.95)
        if p2 > 0.0 && p2 < 1.0 {
            let r2 = CGFloat(40.0 + easeOutCubic(p2) * 1050.0)
            ctx.setStrokeColor(cyan.withAlphaComponent(CGFloat((1.0 - p2) * 0.7)).cgColor)
            ctx.setLineWidth(CGFloat(10.0 * (1.0 - p2) + 1.5))
            ctx.strokeEllipse(in: CGRect(x: 960 - r2, y: 540 - r2, width: r2 * 2, height: r2 * 2))
        }
        for s in burstSparks where bt < s.life {
            let prog = bt / s.life
            let dist = s.speed * (1.0 - pow(1.0 - prog, 2.2)) * 0.65
            let x = 960.0 + cos(s.angle) * dist
            let y = 540.0 + sin(s.angle) * dist - 45.0 * prog * prog
            let xPrev = 960.0 + cos(s.angle) * max(0.0, dist - 26.0 * (1.0 - prog))
            let yPrev = 540.0 + sin(s.angle) * max(0.0, dist - 26.0 * (1.0 - prog)) - 45.0 * prog * prog
            let col = s.colorType == 0 ? gold : (s.colorType == 1 ? orange : cyan)
            ctx.setStrokeColor(col.withAlphaComponent(CGFloat((1.0 - prog) * endFade)).cgColor)
            ctx.setLineWidth(CGFloat(s.size * (1.0 - 0.5 * prog)))
            ctx.setLineCap(.round)
            ctx.move(to: CGPoint(x: xPrev, y: yPrev))
            ctx.addLine(to: CGPoint(x: x, y: y))
            ctx.strokePath()
        }
    }

    if t >= BURST_T + 0.15 {
        let et = t - (BURST_T + 0.15)
        let ea = clamp01(et / 0.8) * endFade
        for e in embers {
            let rx = (e.x0 + e.vx * et + sin(et * 2.0 + e.phase) * 18.0).truncatingRemainder(dividingBy: Double(W))
            let y = (e.y0 + e.vy * et).truncatingRemainder(dividingBy: Double(H))
            let tw = 0.45 + 0.55 * sin(et * 4.5 + e.phase)
            let col = e.colorType == 0 ? gold : (e.colorType == 1 ? orange : cyan)
            let r = CGFloat(e.size)
            ctx.setFillColor(col.withAlphaComponent(CGFloat(ea * tw * 0.75)).cgColor)
            ctx.fillEllipse(in: CGRect(x: CGFloat(rx < 0 ? rx + Double(W) : rx) - r, y: CGFloat(y) - r, width: r * 2, height: r * 2))
        }
    }

    let tText = BURST_T + 0.20
    if t >= tText {
        let bgA = easeOutCubic((t - tText) / 0.5) * endFade
        if let rad = CGGradient(colorsSpace: colorSpace, colors: [NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.10, alpha: CGFloat(0.62 * bgA)).cgColor, NSColor.clear.cgColor] as CFArray, locations: [0.0, 1.0]) {
            ctx.drawRadialGradient(rad, startCenter: CGPoint(x: 960, y: 540), startRadius: 0, endCenter: CGPoint(x: 960, y: 540), endRadius: 820, options: [])
        }
        let pBadge = clamp01((t - (tText + 0.20)) / 0.45)
        if pBadge > 0 && !cfg.badge.isEmpty {
            let a = easeOutCubic(pBadge) * endFade
            let sc = 0.85 + 0.15 * easeOutBack(pBadge)
            ctx.saveGState()
            ctx.translateBy(x: 960, y: 725); ctx.scaleBy(x: CGFloat(sc), y: CGFloat(sc)); ctx.translateBy(x: -960, y: -725)
            ctx.setAlpha(CGFloat(a))
            let path = NSBezierPath(roundedRect: CGRect(x: 960 - badgeW / 2, y: 697, width: badgeW, height: 56), xRadius: 28, yRadius: 28)
            NSColor(calibratedRed: 0.06, green: 0.10, blue: 0.22, alpha: 0.72).setFill(); path.fill()
            gold.withAlphaComponent(0.9).setStroke(); path.lineWidth = 2.5; path.stroke()
            ctx.restoreGState()
            drawText(ctx, cfg.badge, y: 704, font: fontBadge, color: NSColor(calibratedRed: 1.0, green: 0.96, blue: 0.86, alpha: 1.0), alpha: a, scale: sc, tracking: 3.0)
        }
        let pHero = clamp01((t - tText) / 0.55)
        drawText(ctx, cfg.title, y: 535, font: fontHero, color: .white, alpha: easeOutCubic(pHero) * endFade, scale: 1.28 - 0.28 * easeOutBack(pHero), tracking: 6.0)
        let pLine = clamp01((t - (tText + 0.30)) / 0.55)
        if pLine > 0 {
            let halfW = CGFloat(460.0 * easeOutCubic(pLine))
            let lineA = easeOutCubic(pLine) * endFade
            if let lg = CGGradient(colorsSpace: colorSpace, colors: [NSColor.clear.cgColor, orange.withAlphaComponent(CGFloat(lineA)).cgColor, gold.withAlphaComponent(CGFloat(lineA)).cgColor, cyan.withAlphaComponent(CGFloat(lineA)).cgColor, NSColor.clear.cgColor] as CFArray, locations: [0.0, 0.22, 0.5, 0.78, 1.0]) {
                ctx.saveGState()
                ctx.clip(to: CGRect(x: 960 - halfW, y: 492, width: halfW * 2, height: 6))
                ctx.drawLinearGradient(lg, start: CGPoint(x: 960 - halfW, y: 495), end: CGPoint(x: 960 + halfW, y: 495), options: [])
                ctx.restoreGState()
            }
        }
        let pSub = clamp01((t - (tText + 0.60)) / 0.5)
        if pSub > 0 {
            let dy = CGFloat((1.0 - easeOutCubic(pSub)) * 24.0)
            drawText(ctx, cfg.subtitle, y: 385 - dy, font: fontSub, color: NSColor(calibratedRed: 0.86, green: 0.94, blue: 1.0, alpha: 1.0), alpha: easeOutCubic(pSub) * endFade, tracking: 3.5)
        }
        let pCTA = clamp01((t - (tText + 1.00)) / 0.5)
        if pCTA > 0 && !cfg.cta.isEmpty {
            let a = easeOutCubic(pCTA) * endFade
            let dy = CGFloat((1.0 - easeOutCubic(pCTA)) * 22.0)
            let pulse = 1.0 + 0.015 * sin((t - (tText + 1.00)) * 4.0)
            ctx.saveGState()
            ctx.translateBy(x: 960, y: 276 - dy); ctx.scaleBy(x: CGFloat(pulse), y: CGFloat(pulse)); ctx.translateBy(x: -960, y: -(276 - dy))
            ctx.setAlpha(CGFloat(a))
            let path = NSBezierPath(roundedRect: CGRect(x: 960 - ctaW / 2, y: 242 - dy, width: ctaW, height: 66), xRadius: 33, yRadius: 33)
            orange.withAlphaComponent(0.24).setFill(); path.fill()
            gold.withAlphaComponent(0.95).setStroke(); path.lineWidth = 2.5; path.stroke()
            ctx.restoreGState()
            drawText(ctx, cfg.cta, y: 252 - dy, font: fontCTA, color: gold, alpha: a, scale: pulse, tracking: 3.5)
        }
    }

    NSGraphicsContext.restoreGraphicsState()
    outHandle.write(Data(bytesNoCopy: buf, count: frameBytes, deallocator: .none))
}
