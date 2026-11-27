def solve(payload):
    nodes = payload["nodes"]
    edges = payload["edges"]
    indegree = {node: 0 for node in nodes}
    successors = {node: [] for node in nodes}
    for before, after in edges:
        successors[before].append(after)
        indegree[after] += 1
    queue = [node for node in nodes if indegree[node] == 0]
    order = []
    while queue:
        node = queue.pop(0)
        order.append(node)
        for after in successors[node]:
            indegree[after] -= 1
            if indegree[after] == 0:
                queue.append(after)
    return order
