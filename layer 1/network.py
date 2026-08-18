from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.database import get_db
from models.asset import Asset, AssetType
from models.schemas import NetworkGraph, NetworkNode, NetworkEdge

router = APIRouter(prefix="/api/network", tags=["Network"])

# Static topology template describing which asset TYPES typically
# connect to which, per the spec's example:
#   Developer-PC -> Application Server -> Database -> Backup
# This is intentionally simple/deterministic (matching the spec's
# "simple network relationship model" ask) rather than inferred
# from live traffic, which would belong in Layer 2.
TYPE_ADJACENCY: list[tuple[AssetType, AssetType]] = [
    (AssetType.WORKSTATION, AssetType.APPLICATION_SERVER),
    (AssetType.APPLICATION_SERVER, AssetType.DATABASE_SERVER),
    (AssetType.DATABASE_SERVER, AssetType.BACKUP_SERVER),
    (AssetType.WEB_SERVER, AssetType.APPLICATION_SERVER),
    (AssetType.FIREWALL, AssetType.WEB_SERVER),
    (AssetType.DOMAIN_CONTROLLER, AssetType.WORKSTATION),
    (AssetType.FILE_SERVER, AssetType.BACKUP_SERVER),
]


@router.get("", response_model=NetworkGraph)
def get_network_graph(db: Session = Depends(get_db)):
    """
    Returns a graph-compatible JSON representation of asset
    relationships, suitable for rendering with any graph library
    (e.g. d3, vis.js, cytoscape) in a future frontend layer.
    """
    assets = db.query(Asset).all()

    nodes = [
        NetworkNode(
            id=str(asset.id),
            label=asset.hostname,
            type=asset.type.value,
            criticality=asset.criticality.value,
        )
        for asset in assets
    ]

    by_type: dict[AssetType, list[Asset]] = {}
    for asset in assets:
        by_type.setdefault(asset.type, []).append(asset)

    edges: list[NetworkEdge] = []
    for source_type, target_type in TYPE_ADJACENCY:
        for source_asset in by_type.get(source_type, []):
            for target_asset in by_type.get(target_type, []):
                edges.append(
                    NetworkEdge(
                        source=str(source_asset.id),
                        target=str(target_asset.id),
                        relationship="connects_to",
                    )
                )

    return NetworkGraph(nodes=nodes, edges=edges)
