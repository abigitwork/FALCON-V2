import os
import sys
import time
from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation
import torch
import numpy as np
from PIL import Image
import cv2
MODEL_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")

# Cityscapes classes — confirmed from model
CLASS_MAP = {
    0:  ("road",          "SAFE"),
    1:  ("sidewalk",      "SAFE"),
    2:  ("building",      "OBSTACLE"),
    3:  ("wall",          "OBSTACLE"),
    4:  ("fence",         "OBSTACLE"),
    5:  ("pole",          "OBSTACLE"),
    6:  ("traffic light", "OBSTACLE"),
    7:  ("traffic sign",  "OBSTACLE"),
    8:  ("vegetation",    "OBSTACLE"),      # parks/grass from aerial = landable
    9:  ("terrain",       "SAFE"),      # grass/ground = best landing
    10: ("sky",           "UNKNOWN"),
    11: ("person",        "HAZARD"),
    12: ("rider",         "HAZARD"),
    13: ("car",           "HAZARD"),
    14: ("truck",         "HAZARD"),
    15: ("bus",           "HAZARD"),
    16: ("train",         "HAZARD"),
    17: ("motorcycle",    "HAZARD"),
    18: ("bicycle",       "HAZARD"),
}

# RGB overlay colors
TYPE_COLORS = {
    "HAZARD":   (255, 50,  50),
    "OBSTACLE": (255, 165, 0),
    "SAFE":     (0,   255, 136),
    "UNKNOWN":  (60,  60,  60),
}

_processor = None
_model     = None

def load_model():
    global _processor, _model
    if _model is None:
        model_path = MODEL_NAME
        # Ensure your custom model is present; do not fall back to pre-built HF model
        safetensors_path = os.path.join(model_path, "model.safetensors")
        if not os.path.exists(model_path) or not os.path.exists(safetensors_path) or os.path.getsize(safetensors_path) == 0:
            raise FileNotFoundError(
                f"\n[ERROR] Custom model.safetensors not found or is a placeholder at: {safetensors_path}\n"
                "Please replace the 'dummy model' placeholder file with your actual 300MB+ custom "
                "model.safetensors file and restart the system."
            )
        
        print(f"[Segmenter] Loading local custom model from {model_path}...")
        _processor = SegformerImageProcessor.from_pretrained(model_path)
        _model     = SegformerForSemanticSegmentation.from_pretrained(model_path)
        _model.eval()
        print("[Segmenter] Ready.")
    return _processor, _model


def segment_frame(image: Image.Image):
    processor, model = load_model()
    image = image.resize((512, 512))
    inputs = processor(images=image, return_tensors="pt")

    with torch.no_grad():
        outputs = model(**inputs)

    upsampled = torch.nn.functional.interpolate(
        outputs.logits, size=(512, 512),
        mode="bilinear", align_corners=False
    )
    seg_map = upsampled.argmax(dim=1)[0].numpy().astype(np.int32)

    # Debug
    unique, counts = np.unique(seg_map, return_counts=True)
    top = sorted(zip(unique.tolist(), counts.tolist()), key=lambda x: x[1], reverse=True)[:6]
    print("[Debug] Top classes:", [(CLASS_MAP[i][0], c) for i, c in top if i in CLASS_MAP])

    # Build type map
    type_map = np.full(seg_map.shape, "UNKNOWN", dtype=object)
    for idx, (name, ltype) in CLASS_MAP.items():
        type_map[seg_map == idx] = ltype

    safe_px = int((type_map == "SAFE").sum())
    print(f"[Debug] Safe pixels: {safe_px} / {type_map.size} ({100*safe_px/type_map.size:.1f}%)")

    # Build overlay
    img_np = np.array(image.convert("RGB"))
    color_layer = np.zeros_like(img_np)
    for ltype, rgb in TYPE_COLORS.items():
        color_layer[type_map == ltype] = rgb

    blended = cv2.addWeighted(img_np, 0.5, color_layer, 0.5, 0)
    overlay = Image.fromarray(blended)

    return seg_map, type_map, overlay


def find_safe_zones(type_map: np.ndarray, min_area_ratio=0.001):
    H, W  = type_map.shape
    safe  = (type_map == "SAFE").astype(np.uint8)
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(safe, connectivity=8)

    min_px = int(H * W * min_area_ratio)
    zones  = []

    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        if area < min_px:
            continue
        x, y = stats[i, cv2.CC_STAT_LEFT], stats[i, cv2.CC_STAT_TOP]
        w, h = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        cx, cy = centroids[i]
        center_bonus = 1.0 - (abs(cx/W - 0.5) + abs(cy/H - 0.5))
        score = round((area/(H*W))*80 + center_bonus*20, 1)
        zones.append({
            "x": round(x/W,3), "y": round(y/H,3),
            "w": round(w/W,3), "h": round(h/H,3),
            "cx": round(cx/W,3), "cy": round(cy/H,3),
            "area": area, "score": score
        })

    zones.sort(key=lambda z: z["score"], reverse=True)
    return zones


def get_landing_target(image: Image.Image):
    t0 = time.time()
    seg_map, type_map, overlay = segment_frame(image)
    zones = find_safe_zones(type_map)
    best  = zones[0] if zones else None
    ms    = round((time.time() - t0) * 1000)
    return {
        "landing_target": {"x": best["cx"], "y": best["cy"]} if best else None,
        "safe_zones":      zones[:3],
        "safe_confirmed":  best is not None,
        "frame_ms":        ms,
        "overlay":         overlay,
        "seg_map":         seg_map,
    }


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if not path:
        print("Usage: python segmenter.py <image_path>")
        sys.exit(1)

    img    = Image.open(path).convert("RGB")
    result = get_landing_target(img)
    print(f"\n[Result]")
    print(f"  Safe confirmed : {result['safe_confirmed']}")
    print(f"  Landing target : {result['landing_target']}")
    print(f"  Top zones      : {result['safe_zones'][:2]}")
    print(f"  Inference time : {result['frame_ms']}ms")
    result["overlay"].save("overlay_output.png")
    print(f"  Overlay saved  : overlay_output.png")

    # Auto-update FALCON project report
    try:
        from report_updater import update_report_timestamp
        update_report_timestamp()
    except ImportError:
        import sys
        import os
        current = os.path.abspath(__file__)
        while current and current != os.path.dirname(current):
            current = os.path.dirname(current)
            if os.path.exists(os.path.join(current, "report_updater.py")):
                sys.path.append(current)
                try:
                    from report_updater import update_report_timestamp
                    update_report_timestamp()
                except ImportError:
                    pass
                break
