"""NetworkX view of the candidate route network.

The graph is a MultiDiGraph because route_edges.csv stores directed edges and may hold
more than one edge between the same pair of nodes. Routing itself lives in routing.py.
"""

from __future__ import annotations

import networkx as nx

from .domain import Dataset, RouteEdge, RouteNode


def build_graph(dataset: Dataset) -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph(name="cityuhk-candidate-route-network")
    for node_id, node in dataset.nodes.items():
        graph.add_node(node_id, **_node_attributes(node))
    for edge in dataset.edges:
        graph.add_edge(edge.from_node_id, edge.to_node_id, key=edge.edge_id, **_edge_attributes(edge))
    return graph


def _node_attributes(node: RouteNode) -> dict:
    return {
        "label": node.label,
        "node_type": node.node_type,
        "building_code": node.building_code,
        "floor_label": node.floor_label,
        "venue_id": node.venue_id,
        "evidence_status": node.evidence_status,
        "source_id": node.source_id,
    }


def _edge_attributes(edge: RouteEdge) -> dict:
    return {
        "edge_type": edge.edge_type,
        "has_steps": edge.has_steps,
        "evidence_status": edge.evidence_status,
        "time_min_seconds": edge.time_min_seconds,
        "time_max_seconds": edge.time_max_seconds,
        "source_id": edge.source_id,
    }


def same_component(graph: nx.MultiDiGraph, origin: str, destination: str) -> bool:
    """True when both nodes exist in the same weakly connected component (ignoring direction)."""
    if origin not in graph or destination not in graph:
        return False
    return destination in nx.node_connected_component(graph.to_undirected(as_view=True), origin)
