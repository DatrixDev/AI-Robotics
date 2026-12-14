"""Two black boundaries on white floor; supplemental OpenCV implementation."""
from dataclasses import dataclass
import cv2
import numpy as np

@dataclass
class LaneResult:
    mask: np.ndarray
    bird: np.ndarray
    fits: list
    center: float | None
    error: float | None
    heading: float | None
    count: int
    method: str = "lost"


def narrow_runs(mask: np.ndarray, max_width: int) -> np.ndarray:
    """Keep narrow dark marks bounded by lighter pixels on both sides."""
    filtered = np.zeros_like(mask)
    for y, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(row, prepend=0, append=0))
        for start, end in edges.reshape(-1, 2):
            if 0 < start and end < row.size and 2 <= end - start <= max_width:
                filtered[y, start:end] = 255
    return filtered


def detect(frame, cfg, previous=()):
    width,height=cfg['warp_size'];h,w=frame.shape[:2]
    src=np.float32(cfg['roi'])*[w,h]
    dst=np.float32([[0,height-1],[0,0],[width-1,0],[width-1,height-1]])
    matrix=cv2.getPerspectiveTransform(src.astype(np.float32),dst)
    bird=cv2.warpPerspective(frame,matrix,(width,height),borderValue=(255,255,255))
    gray=cv2.GaussianBlur(cv2.cvtColor(bird,cv2.COLOR_BGR2GRAY),(5,5),0)
    if cfg['adaptive']:mask=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,31,9)
    else:_,mask=cv2.threshold(gray,cfg['threshold'],255,cv2.THRESH_BINARY_INV)
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    mask = narrow_runs(mask, cfg["line_width_max_px"])
    histogram = (mask[height*2//3:] > 0).sum(axis=0)
    ys, xs = np.nonzero(mask)
    margin = cfg['window_margin']
    y = height * .8
    expected_width = cfg['lane_width_px']
    checkpoints = np.array([.35, .6, .8, .95]) * height

    def fit(ids):
        if len(ids) < cfg['min_pixels'] or len(np.unique(ys[ids])) <= height * .45:
            return None
        poly = np.polyfit(ys[ids], xs[ids], 2)
        residual = xs[ids] - np.polyval(poly, ys[ids])
        if np.percentile(residual, 90) - np.percentile(residual, 10) > cfg['line_width_max_px']:
            return None
        return poly

    def valid_pair(fits):
        if len(fits) != 2:
            return False
        gaps = np.polyval(fits[1], checkpoints) - np.polyval(fits[0], checkpoints)
        return bool(np.all(abs(gaps - expected_width) <= expected_width * cfg['lane_width_tolerance']))

    def search():
        # Use several peaks across the width, including when both bases shift to one side.
        peaks = histogram.copy()
        candidates = []
        for _ in range(6):
            peak = int(np.argmax(peaks))
            if peaks[peak] == 0:
                break
            peaks[max(0, peak-margin):peak+margin+1] = 0
            selected = []
            current = peak
            for win in range(9):
                bottom = height - win*height//9
                top = height - (win+1)*height//9
                ids = np.flatnonzero((ys >= top) & (ys < bottom) & (abs(xs-current) < margin))
                if ids.size:
                    if np.ptp(np.percentile(xs[ids], [10, 90])) > cfg['line_width_max_px']:
                        continue
                    selected.extend(ids)
                    current = int(np.median(xs[ids]))
            poly = fit(np.asarray(selected, dtype=int))
            if poly is not None:
                candidates.append(poly)
        candidates.sort(key=lambda poly: np.polyval(poly, y))
        pairs = [(left, right) for i, left in enumerate(candidates)
                 for right in candidates[i+1:] if valid_pair((left, right))]
        if pairs:
            return list(min(pairs, key=lambda pair: abs(
                np.polyval(pair[1]-pair[0], y)-expected_width)))
        return candidates

    fits = []
    method = 'search'
    if len(previous) == 2:
        for poly in previous:
            candidate = fit(np.flatnonzero(abs(xs - np.polyval(poly, ys)) < margin))
            if candidate is not None:
                fits.append(candidate)
        if valid_pair(fits):
            method = 'track'
    if method != 'track':
        tracked = fits
        search_candidates = search()
        fits = search_candidates
        if not valid_pair(fits):
            fits = []
            if len(previous) == 2:
                # Prefer the surviving tracked boundary over unrelated histogram peaks.
                candidates = tracked if len(tracked) == 1 else search_candidates
                matches = []
                for candidate in candidates:
                    distances = [float(np.mean(abs(np.polyval(candidate-old, checkpoints))))
                                 for old in previous]
                    if min(distances) < margin and abs(distances[0]-distances[1]) > margin:
                        matches.append((int(np.argmin(distances)), min(distances), candidate))
                if len({side for side, _, _ in matches}) == 1:
                    fits = [min(matches, key=lambda match: match[1])[2]]

    center = heading = None
    if len(fits) == 2:
        if len(previous) == 2 and all(
            np.max(abs(np.polyval(new-old, checkpoints))) < margin
            for new, old in zip(fits, previous)
        ):
            fits = [.7*new + .3*old for new, old in zip(fits, previous)]
        center = float(np.mean([np.polyval(poly, y) for poly in fits]))
        heading = float(np.mean([np.polyval(np.polyder(poly), y) for poly in fits]))
    elif len(fits) == 1 and len(previous) == 2:
        poly = fits[0]
        distances = [float(np.mean(abs(np.polyval(poly-old, checkpoints)))) for old in previous]
        side = int(np.argmin(distances))
        if distances[side] < margin and abs(distances[0]-distances[1]) > margin:
            center = float(np.polyval(poly, y) + expected_width * (.5 if side == 0 else -.5))
            heading = float(np.polyval(np.polyder(poly), y))
            method = 'single'
    if center is None or not 0 <= center < width:
        return LaneResult(mask, bird, [], None, None, None, 0, 'lost')
    return LaneResult(mask, bird, fits, center, (center-width/2)/(width/2), heading, len(fits), method)
