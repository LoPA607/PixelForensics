import cv2
import numpy as np


def detect_copy_move(image: np.ndarray):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create(
        nfeatures=3000,
        scaleFactor=1.2,
        nlevels=8
    )

    keypoints, descriptors = orb.detectAndCompute(gray, None)

    output = image.copy()

    if descriptors is None or len(keypoints) < 2:
        return output, 0

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    pairs = matcher.knnMatch(descriptors, descriptors, k=2)

    suspicious = []

    for pair in pairs:
        if len(pair) < 2:
            continue

        first, second = pair

        if first.distance < 0.7 * second.distance:
            p1 = np.array(keypoints[first.queryIdx].pt)
            p2 = np.array(keypoints[first.trainIdx].pt)

            # Ignore self-matches and nearby features.
            if np.linalg.norm(p1 - p2) > 40:
                suspicious.append((first, second))

    for first, second in suspicious:
        p1 = tuple(map(int, keypoints[first.queryIdx].pt))
        p2 = tuple(map(int, keypoints[first.trainIdx].pt))

        cv2.circle(output, p1, 5, (0, 255, 0), 2)
        cv2.circle(output, p2, 5, (0, 0, 255), 2)
        cv2.line(output, p1, p2, (255, 0, 0), 1)

    return output, len(suspicious)