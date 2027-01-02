from collections import Counter,defaultdict
MIN_VOTES = 15  # with fewer votes than this, say "no match"


def build_index(songs):
    index = defaultdict(list)
    for name, fingerprints in songs.items():
        for hash_value, t in fingerprints:
            index[hash_value].append((name, t))
    return index

def find_match(clip,index):
    votes = Counter()
    for hash_value,clip_t in clip:
        for name,song_t in index.get(hash_value,[]):
            votes[(name,song_t-clip_t)]+=1
    return votes.most_common(3)


def best_match(clip, index):
    results = find_match(clip, index)
    if not results or results[0][1] < MIN_VOTES:
        return None
    return results[0]