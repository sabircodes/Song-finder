FAN_OUT = 5   # how many later peaks each peak is paired with
MIN_GAP = 1   # skip peaks that happen at the same moment
MAX_GAP = 63  # stop looking after about 2.9 seconds; also the biggest number 6 bits can hold

FREQ_BITS = 10  # frequency rows go from 0 to 512, and 10 bits hold 0 to 1023
GAP_BITS = 6    # 6 bits hold 0 to 63


def pack(f1, f2, gap):
    """Pack a pair into one integer: f1, then f2, then gap, each in its own bits."""
    return (f1 << (FREQ_BITS + GAP_BITS)) | (f2 << GAP_BITS) | gap


def make_fingerprints(peaks):
    """Return a list of (hash, time of the first peak)."""
    peaks = sorted(peaks)
    fingerprints = []
    for i, (t1, f1) in enumerate(peaks):
        count = 0
        for t2, f2 in peaks[i + 1 :]:
            gap = t2 - t1
            if gap < MIN_GAP:
                continue
            if gap > MAX_GAP or count == FAN_OUT:
                break
            fingerprints.append((pack(f1, f2, gap), t1))
            count += 1

    return fingerprints
