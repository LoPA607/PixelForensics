import cv2
import numpy as np


def generate_noise_map(image: np.ndarray):
    """
    Estimate high-frequency residuals using Gaussian smoothing.
    Input: BGR image from OpenCV.
    Output: normalised 8-bit noise visualisation.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    smooth = cv2.GaussianBlur(
        gray,
        (5, 5),
        sigmaX=1.0
    )

    residual = cv2.absdiff(gray, smooth)

    noise_map = cv2.normalize(
        residual,
        None,
        0,
        255,
        cv2.NORM_MINMAX
    )

    return noise_map