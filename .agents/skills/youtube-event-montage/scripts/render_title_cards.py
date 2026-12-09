#!/usr/bin/env python3
"""Render crisp 1920x1080 CJK/English title & chapter cards via macOS CoreGraphics."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SWIFT_SOURCE = r'''
import AppKit
import CoreGraphics
import Foundation

struct CardSpec: Decodable {
    let filename: String
    let badge: String?
    let title: String
    let subtitle: String?
    let footer: String?
    let accent1: [Double]?
    let accent2: [Double]?
    let is_outro: Bool?
}

guard CommandLine.arguments.count >= 3 else {
    fputs("Usage: render_cards <spec.json> <out_dir>\n", stderr)
    exit(1)
}

let specURL = URL(fileURLWithPath: CommandLine.arguments[1])
let outDir = URL(fileURLWithPath: CommandLine.arguments[2])
let data = try Data(contentsOf: specURL)
let cards = try JSONDecoder().decode([CardSpec].self, from: data)

let width = 1920
let height = 1080
let colorSpace = CGColorSpaceCreateDeviceRGB()

func toColor(_ rgb: [Double]?, fallback: NSColor) -> NSColor {
    guard let c = rgb, c.count >= 3 else { return fallback }
    return NSColor(calibratedRed: CGFloat(c[0]), green: CGFloat(c[1]), blue: CGFloat(c[2]), alpha: 1.0)
}

for card in cards {
    guard let ctx = CGContext(
        data: nil, width: width, height: height, bitsPerComponent: 8,
        bytesPerRow: 0, space: colorSpace,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
    ) else { continue }

    let nsCtx = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = nsCtx

    let accent1 = toColor(card.accent1, fallback: NSColor(calibratedRed: 1.0, green: 0.45, blue: 0.10, alpha: 1.0))
    let accent2 = toColor(card.accent2, fallback: NSColor(calibratedRed: 0.10, green: 0.68, blue: 1.0, alpha: 1.0))
    let isOutro = card.is_outro ?? false

    let bgColors = [
        NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.14, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.08, green: 0.11, blue: 0.24, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.03, green: 0.04, blue: 0.10, alpha: 1.0).cgColor
    ] as CFArray
    if let grad = CGGradient(colorsSpace: colorSpace, colors: bgColors, locations: [0.0, 0.5, 1.0]) {
        ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: CGFloat(height)), end: CGPoint(x: CGFloat(width), y: 0), options: [])
    }

    ctx.saveGState()
    let glow1 = CGGradient(colorsSpace: colorSpace, colors: [accent1.withAlphaComponent(0.26).cgColor, NSColor.clear.cgColor] as CFArray, locations: [0.0, 1.0])!
    ctx.drawRadialGradient(glow1, startCenter: CGPoint(x: 380, y: 780), startRadius: 0, endCenter: CGPoint(x: 380, y: 780), endRadius: 650, options: [])
    let glow2 = CGGradient(colorsSpace: colorSpace, colors: [accent2.withAlphaComponent(0.22).cgColor, NSColor.clear.cgColor] as CFArray, locations: [0.0, 1.0])!
    ctx.drawRadialGradient(glow2, startCenter: CGPoint(x: 1560, y: 280), startRadius: 0, endCenter: CGPoint(x: 1560, y: 280), endRadius: 650, options: [])
    ctx.restoreGState()

    ctx.saveGState()
    ctx.setStrokeColor(NSColor.white.withAlphaComponent(0.06).cgColor)
    ctx.setLineWidth(3)
    for r in [340.0, 520.0, 720.0] {
        ctx.strokeEllipse(in: CGRect(x: 960 - r, y: 540 - r, width: r * 2, height: r * 2))
    }
    ctx.restoreGState()

    let lineGrad = CGGradient(colorsSpace: colorSpace, colors: [NSColor.clear.cgColor, accent1.cgColor, accent2.cgColor, NSColor.clear.cgColor] as CFArray, locations: [0.0, 0.3, 0.7, 1.0])!
    ctx.saveGState()
    let lineY: CGFloat = isOutro ? 470 : 495
    ctx.clip(to: CGRect(x: 560, y: lineY, width: 800, height: 5))
    ctx.drawLinearGradient(lineGrad, start: CGPoint(x: 560, y: lineY), end: CGPoint(x: 1360, y: lineY), options: [])
    ctx.restoreGState()

    let shadow = NSShadow()
    shadow.shadowColor = NSColor.black.withAlphaComponent(0.65)
    shadow.shadowOffset = NSSize(width: 0, height: -4)
    shadow.shadowBlurRadius = 16

    func drawCenteredText(_ text: String, y: CGFloat, fontSize: CGFloat, weight: NSFont.Weight, color: NSColor, tracking: CGFloat = 2.0) {
        let font = NSFont(name: "PingFangTC-Semibold", size: fontSize) ?? NSFont.systemFont(ofSize: fontSize, weight: weight)
        let para = NSMutableParagraphStyle()
        para.alignment = .center
        let attrs: [NSAttributedString.Key: Any] = [
            .font: font, .foregroundColor: color, .paragraphStyle: para, .shadow: shadow, .kern: tracking
        ]
        NSAttributedString(string: text, attributes: attrs).draw(in: CGRect(x: 120, y: y, width: CGFloat(width) - 240, height: fontSize * 1.6))
    }

    if let badge = card.badge, !badge.isEmpty {
        let font = NSFont(name: "PingFangTC-Semibold", size: 30) ?? NSFont.systemFont(ofSize: 30, weight: .semibold)
        let measured = (badge as NSString).size(withAttributes: [.font: font, .kern: 4.0]).width
        let pillW = max(360.0, measured + 96.0)
        let pillRect = CGRect(x: (CGFloat(width) - pillW) / 2, y: 690, width: pillW, height: 54)
        let path = NSBezierPath(roundedRect: pillRect, xRadius: 27, yRadius: 27)
        accent1.withAlphaComponent(0.22).setFill()
        path.fill()
        accent1.withAlphaComponent(0.85).setStroke()
        path.lineWidth = 2.5
        path.stroke()
        drawCenteredText(badge, y: 696, fontSize: 30, weight: .semibold, color: NSColor(calibratedRed: 0.95, green: 0.98, blue: 1.0, alpha: 1.0), tracking: 4.0)
    }

    drawCenteredText(card.title, y: isOutro ? 550 : 525, fontSize: isOutro ? 82 : 104, weight: .bold, color: .white, tracking: 6.0)
    if let sub = card.subtitle, !sub.isEmpty {
        drawCenteredText(sub, y: isOutro ? 360 : 385, fontSize: 44, weight: .medium, color: NSColor(calibratedRed: 0.82, green: 0.90, blue: 1.0, alpha: 0.95), tracking: 3.0)
    }
    if let foot = card.footer, !foot.isEmpty {
        drawCenteredText(foot, y: isOutro ? 235 : 285, fontSize: 36, weight: .regular, color: NSColor(calibratedRed: 1.0, green: 0.82, blue: 0.35, alpha: 0.95), tracking: 2.5)
    }

    NSGraphicsContext.restoreGraphicsState()

    if let cgImg = ctx.makeImage(), let png = NSBitmapImageRep(cgImage: cgImg).representation(using: .png, properties: [:]) {
        let dest = outDir.appendingPathComponent(card.filename)
        try png.write(to: dest)
        print("Wrote \(dest.path)")
    }
}
'''


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate 1920x1080 CJK/English PNG title/chapter/outro cards from a JSON spec."
    )
    parser.add_argument("--spec", type=Path, required=True, help="Path to cards.json specification")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory to write PNG cards")
    args = parser.parse_args()

    if not args.spec.is_file():
        print(f"Error: spec file not found: {args.spec}", file=sys.stderr)
        sys.exit(1)

    # Validate JSON upfront
    json.loads(args.spec.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="montage_cards_") as tmp:
        swift_file = Path(tmp) / "render_cards.swift"
        swift_file.write_text(SWIFT_SOURCE, encoding="utf-8")
        subprocess.run(
            ["swift", str(swift_file), str(args.spec), str(args.out_dir)],
            check=True,
        )


if __name__ == "__main__":
    main()
