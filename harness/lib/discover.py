from lib.common import ALL_NODES, NODE_NAMES, detect_live_nodes as _detect_live_nodes


def get_live_nodes(max_n: int = 9):
    """Return list of (name, ip, ping_ms) for nodes that respond to ping."""
    return _detect_live_nodes(max_n)


def filter_live_node_names(max_n: int = 9):
    """Return node names that are online, limited to max_n."""
    live = get_live_nodes(max_n)
    return [name for name, _, _ in live]


def filter_live_node_ips(max_n: int = 9):
    """Return IPs of online nodes, limited to max_n."""
    live = get_live_nodes(max_n)
    return [ip for _, ip, _ in live]


def get_hosts_for_n(n: int):
    """Get first N live node IPs as a comma-separated host string."""
    live_ips = filter_live_node_ips(9)
    selected = live_ips[:n]
    if len(selected) < n:
        return None, selected
    return ",".join(selected), selected
