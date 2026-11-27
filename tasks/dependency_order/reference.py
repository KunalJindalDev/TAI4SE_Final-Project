import heapq


def solve(payload):
    nodes = payload["nodes"]
    edges = payload["edges"]
    known = set(nodes)
    indegree = {node: 0 for node in nodes}
    successors = {node: set() for node in nodes}
    for before, after in edges:
        if before not in known or after not in known or before == after:
            return None
        if after not in successors[before]:
            successors[before].add(after)
            indegree[after] += 1
    heap = [node for node in nodes if indegree[node] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        node = heapq.heappop(heap)
        order.append(node)
        for after in successors[node]:
            indegree[after] -= 1
            if indegree[after] == 0:
                heapq.heappush(heap, after)
    if len(order) != len(nodes):
        return None
    return order
