"""
Blast-radius analysis.

Builds a directed graph of asset relationships (from Layer 1's network
data, or from an in-memory synthetic graph during simulation) and computes
which assets would be reachable from a compromised origin — i.e. how far
the "blast" could spread through network shares, trust relationships, and
permissions.
"""
from __future__ import annotations

from typing import Optional

import networkx as nx

from intelligence.core.layer1_client import layer1_client
from intelligence.core.models import BlastRadiusResult

# In-memory fallback graph used when Layer 1 network data isn't available
# (e.g. running Layer 2 standalone, or during simulation). Keyed by asset id.
# Each node carries: criticality (0-1), sensitive (bool), is_backup (bool).
_FALLBACK_GRAPH: nx.DiGraph = nx.DiGraph()


def seed_fallback_graph(nodes: list[dict], edges: list[tuple[str, str]]) -> None:
    """Used by the simulator to build a small synthetic network topology.

    nodes: [{id, criticality, sensitive, is_backup}, ...]
    edges: [(source_id, target_id), ...]  (source can reach target)
    """
    global _FALLBACK_GRAPH
    g = nx.DiGraph()
    for n in nodes:
        g.add_node(
            n["id"],
            criticality=n.get("criticality", 0.5),
            sensitive=n.get("sensitive", False),
            is_backup=n.get("is_backup", False),
        )
    for source, target in edges:
        g.add_edge(source, target)
    _FALLBACK_GRAPH = g


def get_graph() -> nx.DiGraph:
    return _FALLBACK_GRAPH


async def _build_graph_from_layer1() -> Optional[nx.DiGraph]:
    relationships = await layer1_client.get_network_relationships()
    if not relationships:
        return None
    g = nx.DiGraph()
    for edge in relationships:
        source = edge.get("source")
        target = edge.get("target")
        if not source or not target:
            continue
        g.add_node(source, criticality=edge.get("source_criticality", 0.5))
        g.add_node(target, criticality=edge.get("target_criticality", 0.5))
        g.add_edge(source, target, relationship_type=edge.get("relationship_type", "unknown"))
    return g


async def calculate_blast_radius(origin_asset: str) -> BlastRadiusResult:
    """Compute all assets reachable from `origin_asset` in the network graph.

    Reachability = descendants in the directed graph (i.e. everything the
    origin asset could plausibly infect/spread to given current network
    relationships and permissions).
    """
    graph = await _build_graph_from_layer1()
    if graph is None:
        graph = get_graph()

    total_assets = graph.number_of_nodes()

    if origin_asset not in graph or total_assets == 0:
        return BlastRadiusResult(
            origin_asset=origin_asset,
            affected_assets=[],
            critical_affected=[],
            sensitive_resources=[],
            backup_exposed=False,
            total_assets=total_assets,
            blast_radius_percentage=0.0,
        )

    reachable = nx.descendants(graph, origin_asset)
    affected = sorted(reachable)

    critical_affected = [
        a for a in affected if graph.nodes[a].get("criticality", 0) >= 0.75
    ]
    sensitive_resources = [
        a for a in affected if graph.nodes[a].get("sensitive", False)
    ]
    backup_exposed = any(graph.nodes[a].get("is_backup", False) for a in affected)

    percentage = round((len(affected) / total_assets) * 100, 1) if total_assets else 0.0

    return BlastRadiusResult(
        origin_asset=origin_asset,
        affected_assets=affected,
        critical_affected=critical_affected,
        sensitive_resources=sensitive_resources,
        backup_exposed=backup_exposed,
        total_assets=total_assets,
        blast_radius_percentage=percentage,
    )


def isolate_asset(asset_id: str) -> list[str]:
    """Simulated containment: remove all edges touching `asset_id` from the
    fallback graph, cutting off further spread. Returns removed edge pairs.

    This never touches real infrastructure — it only mutates the in-memory
    (or Layer-1-mirrored) topology used for blast-radius math, which is
    exactly what "simulated containment" means for this engine.
    """
    graph = get_graph()
    if asset_id not in graph:
        return []
    removed = list(graph.in_edges(asset_id)) + list(graph.out_edges(asset_id))
    graph.remove_edges_from(removed)
    return [f"{u}->{v}" for u, v in removed]
