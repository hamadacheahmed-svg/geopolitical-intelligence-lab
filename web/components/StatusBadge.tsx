import { STATUS_LABELS, type FeatureStatus } from "@/lib/modules";

const STYLES: Record<FeatureStatus, string> = {
  functional: "border-ok/50 text-ok",
  demonstration: "border-vio/50 text-vio",
  "needs-integration": "border-warn/50 text-warn",
  planned: "border-line2 text-mut",
};

export function StatusBadge({ status }: { status: FeatureStatus }) {
  return (
    <span
      data-status={status}
      className={`inline-flex min-w-fit items-center rounded-full border px-2.5 py-0.5 text-[13px] font-medium ${STYLES[status]}`}
    >
      {STATUS_LABELS[status]}
    </span>
  );
}
