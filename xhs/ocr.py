"""macOS Vision OCR (zh-Hans works only with fast recognition level)."""
import Quartz
import Vision
from Foundation import NSURL


def ocr_image(path, langs=("zh-Hans", "zh-Hant", "en-US")):
    url = NSURL.fileURLWithPath_(path)
    src = Quartz.CGImageSourceCreateWithURL(url, None)
    if src is None:
        raise RuntimeError(f"cannot read image: {path}")
    img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRevision_(3)
    req.setRecognitionLevel_(0)          # 0=fast: zh-Hans is only supported here
    req.setRecognitionLanguages_(list(langs))
    req.setUsesLanguageCorrection_(True)
    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    handler.performRequests_error_([req], None)
    out = []
    for r in (req.results() or []):
        c = r.topCandidates_(1)
        if not c:
            continue
        bb = r.boundingBox()
        out.append({
            "text": c[0].string(), "conf": round(float(c[0].confidence()), 3),
            "x": round(bb.origin.x, 4), "y": round(bb.origin.y, 4),
            "w": round(bb.size.width, 4), "h": round(bb.size.height, 4),
        })
    return out


if __name__ == "__main__":
    import sys
    for it in ocr_image(sys.argv[1]):
        print(f"{it['conf']:.2f}  ({it['x']},{it['y']},{it['w']},{it['h']})  {it['text']}")
