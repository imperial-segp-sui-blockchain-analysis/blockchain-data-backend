from typing import Any, List, Tuple

import numpy as np
from scipy.stats import gaussian_kde


def fit_kde_dist(xs: List[float]) -> Tuple[List[float], List[Any]]:
    """KDE estimates a continuous probability density function (PDF) by smoothing the data over a range

    Args:
        xs (List[float]): data to fit a  pdf to

    Returns:
        Tuple[List[float], List[float]]: the new x data and the pdf
    """
    kde = gaussian_kde(xs)
    # sample the distribution at 1000 equally spaced points
    new_x: List[float] = list(np.linspace(min(xs), max(xs), 1000))
    ys = list(np.array(kde(new_x)))
    return new_x, ys
