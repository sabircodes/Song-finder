import numpy as np
from scipy.ndimage import maximum_filter

NEIGHBORHOOD = 20  # box size, in grid cells: a peak must be the loudest point inside it
MAX_DROP_DB = 50   # ignore points more than this many dB below the loudest point
SILENCE_DB = -90    # ignore points quieter than this: pure silence measures -100

def find_peaks(loudness):
    local_max = maximum_filter(loudness,size=NEIGHBORHOOD)
    is_peak = loudness == local_max
    is_loud = loudness > loudness.max() - MAX_DROP_DB
    is_audible = loudness > SILENCE_DB
    positions = np.argwhere(is_peak & is_loud & is_audible)
    return [(int(t) ,int (f) ) for f,t in positions]
