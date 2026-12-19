
import cv2
import numpy as np
from PIL import Image


def detect_evidence_regions(original: np.ndarray, ela_image: Image.Image):
    """
    Detect candidate high-difference regions in an ELA visualization.

    original: Original image in OpenCV BGR format.
    ela_image: ELA visualization as a PIL image.

    Returns:
        overlay: Original image with highlighted candidate regions.
        regions: Bounding-box details for candidate groups.
        threshold: Intensity threshold used.
    """

    # Convert ELA image to grayscale
    ela_array = np.array(ela_image.convert("RGB"))
    ela_gray = cv2.cvtColor(ela_array, cv2.COLOR_RGB2GRAY)

    height, width = ela_gray.shape
    total_pixels = height * width

    # Adaptive threshold using Otsu and percentile
    otsu_threshold, _ = cv2.threshold(
        ela_gray,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    percentile_threshold = np.percentile(ela_gray, 98.5)

    threshold = max(
        float(otsu_threshold),
        float(percentile_threshold)
    )

    # Generate candidate mask
    _, mask = cv2.threshold(
        ela_gray,
        threshold,
        255,
        cv2.THRESH_BINARY
    )

    # Connect nearby high-difference pixels
    close_kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_CLOSE,
        close_kernel
    )

    # Remove small isolated noise
    open_kernel = np.ones((2, 2), np.uint8)
    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_OPEN,
        open_kernel
    )

    # Find connected components
    count, labels, stats, centroids = (
        cv2.connectedComponentsWithStats(
            mask,
            connectivity=8
        )
    )

    min_area = max(80, int(total_pixels * 0.0001))

    components = []

    for i in range(1, count):
        x, y, w, h, area = stats[i]

        if area < min_area:
            continue

        # Ignore unusually large regions
        if area > total_pixels * 0.20:
            continue

        center_x, center_y = centroids[i]

        components.append({
            "x": int(x),
            "y": int(y),
            "width": int(w),
            "height": int(h),
            "area": int(area),
            "center_x": float(center_x),
            "center_y": float(center_y)
        })

    # Merge nearby candidate boxes safely
    # These groups are candidate detections, not confirmed manipulations.
    merge_gap = 20
    groups = []

    for component in components:

        current = {
            "x": component["x"],
            "y": component["y"],
            "width": component["width"],
            "height": component["height"],
            "area": component["area"],
            "center_x": component["center_x"],
            "center_y": component["center_y"]
        }

        i = 0

        while i < len(groups):
            group = groups[i]

            x1 = current["x"]
            y1 = current["y"]
            x2 = x1 + current["width"]
            y2 = y1 + current["height"]

            gx1 = group["x"]
            gy1 = group["y"]
            gx2 = gx1 + group["width"]
            gy2 = gy1 + group["height"]

            close = (
                x1 <= gx2 + merge_gap
                and x2 >= gx1 - merge_gap
                and y1 <= gy2 + merge_gap
                and y2 >= gy1 - merge_gap
            )

            if close:
                area1 = current["area"]
                area2 = group["area"]
                combined_area = area1 + area2

                # Area-weighted center
                current["center_x"] = (
                    current["center_x"] * area1
                    + group["center_x"] * area2
                ) / combined_area

                current["center_y"] = (
                    current["center_y"] * area1
                    + group["center_y"] * area2
                ) / combined_area

                new_x = min(x1, gx1)
                new_y = min(y1, gy1)
                new_x2 = max(x2, gx2)
                new_y2 = max(y2, gy2)

                current.update({
                    "x": new_x,
                    "y": new_y,
                    "width": new_x2 - new_x,
                    "height": new_y2 - new_y,
                    "area": combined_area
                })

                # Remove the merged group and check again
                groups.pop(i)
                i = 0

            else:
                i += 1

        groups.append(current)

    # Highlight original candidate pixels

    # Sort groups by candidate pixel area
    groups.sort(
        key=lambda group: group["area"],
        reverse=True
    )

    # Apply a subtle tint to all candidate pixels
    color_layer = original.copy()

    color_layer[mask > 0] = (0, 100, 180)

    overlay = cv2.addWeighted(
        color_layer,
        0.20,
        original,
        0.80,
        0
    )

    regions = []

    # Draw only the top 5 bounding boxes
    for index, group in enumerate(groups):

        x = group["x"]
        y = group["y"]
        w = group["width"]
        h = group["height"]
        area = group["area"]

        if index == 0:
            # Strongest candidate
            color = (0, 0, 255)
            thickness = 3
            label = "PRIMARY CANDIDATE"

        elif index < 5:
            # Other notable candidates
            color = (0, 165, 255)
            thickness = 2
            label = f"CANDIDATE {index + 1}"

        else:
            # Keep remaining detections in response,
            # but don't draw their boxes on the image
            color = None

        if color is not None:

            cv2.rectangle(
                overlay,
                (x, y),
                (x + w, y + h),
                color,
                thickness
            )

            # Add labels without going outside the image
            text_y = max(y - 8, 15)

            cv2.putText(
                overlay,
                label,
                (x, text_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                color,
                1,
                cv2.LINE_AA
            )

        # Return every detected region
        regions.append({
            "x": int(x),
            "y": int(y),
            "width": int(w),
            "height": int(h),
            "area": int(area),
            "center": {
                "x": round(group["center_x"], 2),
                "y": round(group["center_y"], 2)
            },
            "area_percentage": round(
                area / total_pixels * 100,
                4
            )
        })

    return overlay, regions, threshold
