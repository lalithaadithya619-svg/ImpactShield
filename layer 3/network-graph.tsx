"use client";

import { useMemo } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  BackgroundVariant,
  type Edge,
  type Node,
  MarkerType,
} from "reactflow";
import "reactflow/dist/style.css";
import { NetworkNode, type NetworkNodeData } from "./network-node";
import type { NetworkTopology, AssetType } from "@/lib/types";

const nodeTypes = { asset: NetworkNode };

// Rough layer ordering so the graph reads top-to-bottom like a real network
// diagram (perimeter -> services -> data -> endpoints) instead of randomly.
const LAYER: Record<AssetType, number> = {
  firewall: 0,
  web_server: 1,
  app_server: 2,
  database: 3,
  file_server: 3,
  backup: 3,
  admin_pc: 4,
  developer_pc: 4,
  employee_pc: 4,
};

export function NetworkGraph({ topology }: { topology: NetworkTopology }) {
  const { nodes, edges } = useMemo(() => {
    const layerCounts: Record<number, number> = {};

    const nodes: Node<NetworkNodeData>[] = topology.assets.map((asset) => {
      const layer = LAYER[asset.type] ?? 2;
      const col = layerCounts[layer] ?? 0;
      layerCounts[layer] = col + 1;

      const status = topology.compromised_ids.includes(asset.id)
        ? "compromised"
        : topology.contained_ids.includes(asset.id)
        ? "contained"
        : asset.status;

      return {
        id: asset.id,
        type: "asset",
        position: { x: col * 176, y: layer * 130 },
        data: {
          name: asset.name,
          type: asset.type,
          status,
          trust_score: asset.trust_score,
          risk_score: asset.risk_score,
        },
      };
    });

    const edges: Edge[] = topology.edges.map((e) => {
      const isPropagation = e.kind === "propagation_path";
      const isContained = e.kind === "contained";
      return {
        id: e.id,
        source: e.source,
        target: e.target,
        animated: isPropagation,
        style: {
          stroke: isPropagation ? "#FF4F64" : isContained ? "#33C7F0" : "#2A3444",
          strokeWidth: isPropagation ? 2 : 1.25,
          strokeDasharray: isContained ? "4 3" : undefined,
        },
        markerEnd: isPropagation
          ? { type: MarkerType.ArrowClosed, color: "#FF4F64", width: 14, height: 14 }
          : undefined,
      };
    });

    return { nodes, edges };
  }, [topology]);

  return (
    <div className="h-[520px] w-full overflow-hidden rounded-md border border-hairline bg-grid/40">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        proOptions={{ hideAttribution: true }}
        defaultEdgeOptions={{ type: "smoothstep" }}
      >
        <Background variant={BackgroundVariant.Dots} gap={22} size={1} color="#1C2431" />
        <Controls
          className="[&_button]:border-hairline-bright [&_button]:bg-panel-raised [&_button]:fill-muted [&_button]:text-muted"
          showInteractive={false}
        />
        <MiniMap
          maskColor="rgba(8,11,16,0.85)"
          nodeColor="#2A3444"
          className="!border !border-hairline !bg-panel"
        />
      </ReactFlow>
    </div>
  );
}
