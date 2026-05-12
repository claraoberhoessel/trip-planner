"""Build a logical multi-city route from a starting destination."""


# How many cities per pace setting
PACE_CITIES = {
    "relaxed": (2, 3),
    "balanced": (3, 4),
    "packed": (4, 5),
}


def build_route(start_dest: dict, all_destinations: dict, answers: dict) -> list:
    """
    Return an ordered list of destination dicts forming a logical route,
    starting from start_dest. Uses 'logical_next' adjacency list.
    """
    pace = answers.get("pace", "balanced").lower()
    min_cities, max_cities = PACE_CITIES.get(pace, (3, 4))
    days = answers.get("days", 7)

    # Aim for middle of the range
    target_cities = (min_cities + max_cities) // 2

    dest_by_id = {d["id"]: d for d in all_destinations}

    route = [start_dest]
    visited = {start_dest["id"]}

    current = start_dest
    while len(route) < target_cities:
        neighbours = current.get("logical_next", [])
        # Pick the first unvisited neighbour that exists in our dataset
        next_dest = None
        for n_id in neighbours:
            if n_id not in visited and n_id in dest_by_id:
                next_dest = dest_by_id[n_id]
                break
        if next_dest is None:
            break
        route.append(next_dest)
        visited.add(next_dest["id"])
        current = next_dest

    # Assign nights per stop (distribute days evenly, more at first city)
    nights_per_stop = _distribute_nights(route, days)
    for dest, nights in zip(route, nights_per_stop):
        dest = dict(dest)  # copy to avoid mutating shared data

    return [
        {**dest, "nights": nights}
        for dest, nights in zip(route, nights_per_stop)
    ]


def _distribute_nights(route: list, total_days: int) -> list:
    """Give first city slightly more nights, distribute remainder evenly."""
    n = len(route)
    if n == 0:
        return []
    base = total_days // n
    remainder = total_days - base * n
    nights = [base] * n
    # Extra nights to first city
    nights[0] += remainder
    # Enforce minimum 1 night everywhere
    return [max(1, v) for v in nights]
