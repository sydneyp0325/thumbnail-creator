// Cut a person out of a photo with Apple Vision (runs on this Mac, nothing downloaded).
//
// Usage: cutout <in.jpg|png|heic> <out.png> [subject|person]
//   subject (default): "lift subject" foreground mask, the cleanest edges on a person against a background.
//   person: person segmentation, use when subject also lifts a chair, desk or object you don't want.
// Writes an RGBA PNG cropped to the person. Exit 3 = no person/subject found.
// Compiled on first use by thumb.py into cutout.bin next to this file.

import CoreImage
import CoreImage.CIFilterBuiltins
import Foundation
import Vision

let args = CommandLine.arguments
guard args.count >= 3 else {
    FileHandle.standardError.write("usage: cutout <in> <out.png> [subject|person]\n".data(using: .utf8)!)
    exit(2)
}
let inURL = URL(fileURLWithPath: args[1]), outURL = URL(fileURLWithPath: args[2])
let mode = args.count > 3 ? args[3] : "subject"

guard let image = CIImage(contentsOf: inURL, options: [.applyOrientationProperty: true]) else {
    FileHandle.standardError.write("can't read \(args[1])\n".data(using: .utf8)!)
    exit(1)
}
let handler = VNImageRequestHandler(ciImage: image)
let ctx = CIContext()
var mask: CIImage

if mode == "person" {
    let req = VNGeneratePersonSegmentationRequest()
    req.qualityLevel = .accurate
    req.outputPixelFormat = kCVPixelFormatType_OneComponent8
    try handler.perform([req])
    guard let buf = req.results?.first?.pixelBuffer else { exit(3) }
    let m = CIImage(cvPixelBuffer: buf)
    mask = m.transformed(by: CGAffineTransform(scaleX: image.extent.width / m.extent.width,
                                               y: image.extent.height / m.extent.height))
} else {
    let req = VNGenerateForegroundInstanceMaskRequest()
    try handler.perform([req])
    guard let obs = req.results?.first, !obs.allInstances.isEmpty else { exit(3) }
    let buf = try obs.generateScaledMaskForImage(forInstances: obs.allInstances, from: handler)
    mask = CIImage(cvPixelBuffer: buf)
}

// Bounding box of the mask (alpha > ~8%), so the PNG is cropped to the person.
let mw = Int(image.extent.width), mh = Int(image.extent.height)
var gray = [UInt8](repeating: 0, count: mw * mh)
ctx.render(mask.cropped(to: image.extent), toBitmap: &gray, rowBytes: mw, bounds: image.extent,
           format: .L8, colorSpace: nil)
var minX = mw, minY = mh, maxX = -1, maxY = -1
for y in 0..<mh {
    let row = y * mw
    for x in 0..<mw where gray[row + x] > 20 {
        if x < minX { minX = x }; if x > maxX { maxX = x }
        if y < minY { minY = y }; if y > maxY { maxY = y }
    }
}
guard maxX >= 0 else { exit(3) }
// render(toBitmap:) writes rows top-down; CIImage's origin is bottom-left.
let crop = CGRect(x: CGFloat(minX), y: CGFloat(mh - 1 - maxY), width: CGFloat(maxX - minX + 1), height: CGFloat(maxY - minY + 1))

let blend = CIFilter.blendWithMask()
blend.inputImage = image
blend.backgroundImage = CIImage.empty()
blend.maskImage = mask
let out = blend.outputImage!.cropped(to: crop)
try ctx.writePNGRepresentation(of: out, to: outURL, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
print("CUTOUT \(Int(crop.width))x\(Int(crop.height))")
