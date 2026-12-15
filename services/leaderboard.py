def rank_entries(rows, skip, first_rank):
    # Competition ranking preserves ties and leaves gaps after shared ranks.
    entries = []
    previous_score = None
    previous_rank = None
    index = 0

    for row in rows:
        if index == 0:
            rank = first_rank
        elif row["score"] == previous_score:
            rank = previous_rank
        else:
            rank = skip + index + 1

        entry = {
            "rank": rank,
            "username": row["username"],
            "score": row["score"],
        }
        if "level" in row:
            entry["level"] = row["level"]
        entries.append(entry)
        previous_score = row["score"]
        previous_rank = rank
        index += 1

    return entries
