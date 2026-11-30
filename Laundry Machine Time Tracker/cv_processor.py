import cv2
import numpy as np

DIGIT_PATTERNS = {
    "0": (True,  True,  True,  False, True,  True,  True),
    "1": (False, False, True,  False, False, True,  False),
    "2": (True,  False, True,  True,  True,  False, True),
    "3": (True,  False, True,  True,  False, True,  True),
    "4": (False, True,  True,  True,  False, True,  False),
    "5": (True,  True,  False, True,  False, True,  True),
    "6": (True,  True,  False, True,  True,  True,  True),
    "7": (True,  False, True,  False, False, True,  False),
    "8": (True,  True,  True,  True,  True,  True,  True),
    "9": (True,  True,  True,  True,  False, True,  True),
}


def _fit_to_canvas(digit_mask, target_w=30, target_h=60):
    """Stretches the digit mask to exactly fill the canvas. 
    This normalizes the segment positions perfectly."""
    return cv2.resize(digit_mask, (target_w, target_h), interpolation=cv2.INTER_NEAREST)


def _match_pattern(pattern):
    """Matches a 7-tuple segment state with exact match first, then 1-bit fallback."""
    if pattern in DIGIT_PATTERNS.values():
        for digit, ref in DIGIT_PATTERNS.items():
            if ref == pattern:
                return digit

    best_digit = "?"
    best_dist = 99
    second_best_dist = 99

    for digit, ref in DIGIT_PATTERNS.items():
        dist = sum(a != b for a, b in zip(pattern, ref))
        if dist < best_dist:
            second_best_dist = best_dist
            best_dist = dist
            best_digit = digit
        elif dist < second_best_dist:
            second_best_dist = dist

    # Accept a single-segment mismatch only when unambiguous
    if best_dist == 1 and second_best_dist > 1:
        return best_digit

    return "?"


def recognize_digit(digit_mask):
    """Analyzes a single 7-segment digit mask by checking active segments."""
    # Find the largest contour to ignore any stray background noise
    contours, _ = cv2.findContours(digit_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return "?"
        # '1' has narrow ink (right verticals only). Test the FULL ink extent,
    # not the largest contour (which for '1' is just one segment bar and can
    # be too short/stocky for the guard below, causing it to be stretched to '8').
    
    coords = cv2.findNonZero(digit_mask)
    if coords is not None:
        ix, iy, iw, ih = cv2.boundingRect(coords)
        if iw >= 4 and ih >= 12 and (iw / float(ih)) < 0.4:
            return "1"
    
    largest_contour = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(largest_contour)

    if w < 4 or h < 12:
        return "?"

    aspect = w / float(h)
    # Tall, narrow single-bar detections are typically the digit '1'
    if aspect < 0.35 and h >= 18:
        return "1"

    # Crop tightly to the digit and stretch to 30x60
    tight = digit_mask[y : y + h, x : x + w]
    norm = _fit_to_canvas(tight, target_w=30, target_h=60)
    ch, cw = norm.shape

    # FIXED BOUNDARIES: Small gaps between horizontal and vertical segments 
    # prevent the middle bar from bleeding into the corners.
    segments = {
        "t":  norm[int(ch * 0.02) : int(ch * 0.20), int(cw * 0.25) : int(cw * 0.75)],
        "tl": norm[int(ch * 0.22) : int(ch * 0.45), int(cw * 0.02) : int(cw * 0.22)],
        "tr": norm[int(ch * 0.22) : int(ch * 0.45), int(cw * 0.78) : int(cw * 0.98)],
        "m":  norm[int(ch * 0.46) : int(ch * 0.54), int(cw * 0.25) : int(cw * 0.75)],
        "bl": norm[int(ch * 0.55) : int(ch * 0.78), int(cw * 0.02) : int(cw * 0.22)],
        "br": norm[int(ch * 0.55) : int(ch * 0.78), int(cw * 0.78) : int(cw * 0.98)],
        "b":  norm[int(ch * 0.80) : int(ch * 0.98), int(cw * 0.25) : int(cw * 0.75)],
    }

    pattern = tuple(
        bool(seg.size > 0 and np.mean(seg) > 60)
        for seg in (
            segments["t"],
            segments["tl"],
            segments["tr"],
            segments["m"],
            segments["bl"],
            segments["br"],
            segments["b"],
        )
    )

    return _match_pattern(pattern)


def _filter_display_contours(contours):
    """Keeps substantial contours near the main display cluster to ignore stray glare."""
    valid = [c for c in contours if cv2.contourArea(c) > 100]
    if not valid:
        return []

    boxes = [cv2.boundingRect(c) for c in valid]
    centers = np.array(
        [[x + w * 0.5, y + h * 0.5] for (x, y, w, h) in boxes],
        dtype=np.float32,
    )

    areas = [cv2.contourArea(c) for c in valid]
    anchor_idx = int(np.argmax(areas))
    ax, ay, aw, ah = boxes[anchor_idx]
    anchor_center = centers[anchor_idx]

    max_dist = max(120.0, 2.5 * max(aw, ah))
    kept = []
    for c, center in zip(valid, centers):
        if np.linalg.norm(center - anchor_center) <= max_dist:
            kept.append(c)

    return kept if kept else [valid[anchor_idx]]


def _find_split_column(mask_crop):
    """Finds the column between the two digits using smoothed column sums."""
    crop_w = mask_crop.shape[1]
    default_split = crop_w // 2
    if crop_w < 10:
        return default_split

    col_profile = (mask_crop > 0).astype(np.float32).sum(axis=0)
    kernel_size = max(3, min(9, (crop_w // 12) | 1))
    smoothed = np.convolve(
        col_profile, np.ones(kernel_size, dtype=np.float32) / kernel_size, mode="same"
    )

    start = int(crop_w * 0.35)
    end = int(crop_w * 0.65)
    if end <= start + 2:
        return default_split

    window = smoothed[start:end]
    rel_min_idx = int(np.argmin(window))
    min_val = window[rel_min_idx]
    mean_val = float(np.mean(window))

    if mean_val > 0 and min_val < mean_val * 0.7:
        return start + rel_min_idx

    return default_split


def process_frame(image):
    """
    Returns a dict:
      { "status": "running" | "idle" | "off" | "unreadable", "minutes": int | None, "crop": np.ndarray | None }
    """
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([35, 80, 80]), np.array([85, 255, 255]))

    close_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    clean_mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_kernel, iterations=1)

    contours, _ = cv2.findContours(
        clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    filtered_contours = _filter_display_contours(contours)

    if not filtered_contours:
        print("No green display detected -> machine available")
        return {"status": "off", "minutes": None, "crop": None}

    x, y, w, h = cv2.boundingRect(np.vstack(filtered_contours))

    pad = 10
    x1 = max(0, x - pad)
    y1 = max(0, y - pad)
    x2 = min(image.shape[1], x + w + pad)
    y2 = min(image.shape[0], y + h + pad)

    display_crop = cv2.flip(image[y1:y2, x1:x2], 1)
    mask_crop = cv2.flip(clean_mask[y1:y2, x1:x2], 1)

    split_x = _find_split_column(mask_crop)
    d1 = recognize_digit(mask_crop[:, :split_x])
    d2 = recognize_digit(mask_crop[:, split_x:])

    result_str = f"{d1}{d2}"

    if "?" in result_str:
        print(f"Display found but digits unreadable ({result_str})")
        return {"status": "unreadable", "minutes": None, "crop": display_crop}

    minutes = int(result_str)
    status = "running" if minutes > 0 else "idle"
    print(f"Detected washing machine time: {minutes} min ({status})")

    return {"status": status, "minutes": minutes, "crop": display_crop}
