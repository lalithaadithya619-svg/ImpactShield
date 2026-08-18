import { Handle, Position, type NodeProps } from "reactflow";
import {
  ShieldHalf,
  Server,
  Database,
  HardDrive,
  Laptop,
  Monitor,
  UserCog,
  AppWindow,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { AssetType, AssetStatus } from "@/lib/types";

const icons: Record<AssetType, typeof Server> = {
  firewall: ShieldHalf,
  web_server: AppWindow,
  app_server: Server,
  database: Database,
  file_server: HardDrive,
  backup: HardDrive,
  developer_pc: Laptop,
  employee_pc: Monitor,
  admin_pc: UserCog,
};

const ring: Record<AssetStatus, string> = {
  healthy: "border-signal-safe/50",
  watch: "border-signal-warn/60",
  compromised: "border-signal-crit shadow-[0_0_0_3px_rgba(255,79,100,0.15)] animate-pulse-ring",
  contained: "border-signal-info/60",
  recovering: "border-signal-safe/60",
};

export interface NetworkNodeData {
  name: string;
  type: AssetType;
  status: AssetStatus;
  trust_score: number;
  risk_score: number;
}

export function NetworkNode({ data }: NodeProps<NetworkNodeData>) {
  const Icon = icons[data.type] ?? Server;
  return (
    <div
      className={cn(
        "w-[148px] rounded-md border bg-panel-raised/95 px-2.5 py-2 shadow-lg",
        ring[data.status]
      )}
    >
      <Handle type="target" position={Position.Top} className="!bg-hairline-bright !border-0 !h-1.5 !w-1.5" />
      <Handle type="source" position={Position.Bottom} className="!bg-hairline-bright !border-0 !h-1.5 !w-1.5" />
      <div className="flex items-center gap-1.5">
        <Icon className="h-3.5 w-3.5 shrink-0 text-muted" />
        <p className="truncate font-mono text-[10px] font-medium uppercase tracking-wider text-ink">
          {data.name}
        </p>
      </div>
      <div className="mt-1.5 flex items-center justify-between font-mono text-[9px] text-faint">
        <span>
          T <span className="text-signal-info">{data.trust_score}</span>
        </span>
        <span>
          R <span className="text-signal-crit">{data.risk_score}</span>
        </span>
      </div>
    </div>
  );
}
