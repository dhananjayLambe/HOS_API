"use client";

import { OrderDetailCollectionSection } from "@/components/labs/orders/detail/OrderDetailCollectionSection";
import { OrderDetailDoctorSection } from "@/components/labs/orders/detail/OrderDetailDoctorSection";
import { OrderDetailHeader } from "@/components/labs/orders/detail/OrderDetailHeader";
import { OrderDetailInvestigationsSection } from "@/components/labs/orders/detail/OrderDetailInvestigationsSection";
import { OrderDetailPatientSection } from "@/components/labs/orders/detail/OrderDetailPatientSection";
import { OrderDetailPaymentSection } from "@/components/labs/orders/detail/OrderDetailPaymentSection";
import { OrderDetailTimelineSection } from "@/components/labs/orders/detail/OrderDetailTimelineSection";
import { OrderDetailWorkflowFooter } from "@/components/labs/orders/detail/OrderDetailWorkflowFooter";
import { OrderDetailWorkflowSection } from "@/components/labs/orders/detail/OrderDetailWorkflowSection";
import { ReportDrawerSections } from "@/components/labs/reports/detail/ReportDrawerSections";
import { sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Sheet, SheetContent } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { useLabOrderDetail } from "@/hooks/labs/useLabOrderDetail";
import { fetchLabOrderAssignment } from "@/lib/labs/api/fetch-lab-order-assignment";
import type { ReportOrderDrawerPanel } from "@/hooks/labs/useReportOrderDrawer";
import type { LabOrderRow } from "@/lib/labs/types";
import { useEffect, useState } from "react";

export type ReportDrawerActions = {
  onMarkReady?: (reportId: string) => void;
  onRetryDelivery?: (logId: string, reportId?: string) => void;
  onUpload?: (taskId: string) => void;
  actionLoading?: string | null;
};

export function OrderDetailSheet({
  order,
  open,
  onOpenChange,
  onOrderPatched,
  onQueueRefresh,
  reportPanel,
  onRefreshLineage,
  refreshingLineage,
  reportActions,
}: {
  order: LabOrderRow | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onOrderPatched?: (row: LabOrderRow) => void;
  onQueueRefresh?: () => void;
  reportPanel?: ReportOrderDrawerPanel | null;
  onRefreshLineage?: () => void;
  refreshingLineage?: boolean;
  reportActions?: ReportDrawerActions;
}) {
  const [hydratedOrder, setHydratedOrder] = useState<LabOrderRow | null>(null);
  const displayOrder = hydratedOrder ?? order;

  const {
    rejectDialogOpen,
    setRejectDialogOpen,
    rejectReason,
    setRejectReason,
    actionLoading,
    runAction,
    confirmReject,
    isActionEnabled,
  } = useLabOrderDetail(displayOrder, { onOrderPatched, onQueueRefresh });

  useEffect(() => {
    setHydratedOrder(null);
  }, [order?.assignmentId]);

  useEffect(() => {
    if (!open || !order?.assignmentId) return;
    const controller = new AbortController();
    fetchLabOrderAssignment(order.assignmentId, {
      signal: controller.signal,
      branchLabel: order.branch,
    })
      .then((row) => {
        setHydratedOrder({
          ...row,
          timeline: order.timeline,
          notes: order.notes,
        });
      })
      .catch(() => {
        /* Keep the list row if detail hydration fails. */
      });
    return () => controller.abort();
  }, [open, order?.assignmentId, order?.branch, order?.timeline, order?.notes]);

  if (!order || !displayOrder) return null;

  const showReportPanel = !!reportPanel;
  const orderLoading = reportPanel?.loading.order ?? false;
  const hideTimeline = showReportPanel || displayOrder.timeline.length === 0;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="flex w-full flex-col gap-0 border-l border-[#ECEBFF] bg-white p-0 sm:max-w-2xl lg:max-w-3xl"
      >
        <OrderDetailHeader order={displayOrder} />

        <ScrollArea className="min-h-0 flex-1">
          <div className="space-y-4 px-4 py-5 sm:px-6">
            {orderLoading ? (
              <div className="space-y-3" aria-busy="true" aria-label="Loading order details">
                <Skeleton className="h-16 w-full rounded-lg" />
                <Skeleton className="h-24 w-full rounded-lg" />
                <Skeleton className="h-20 w-full rounded-lg" />
              </div>
            ) : (
              <>
                <OrderDetailPatientSection
                  order={displayOrder}
                  onOrderUpdated={(row) => {
                    setHydratedOrder(row);
                    onOrderPatched?.(row);
                  }}
                />
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailDoctorSection order={displayOrder} />
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailInvestigationsSection order={displayOrder} />
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailCollectionSection
                  order={displayOrder}
                  onOrderUpdated={(row) => {
                    setHydratedOrder(row);
                    onOrderPatched?.(row);
                  }}
                />
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailPaymentSection
                  order={displayOrder}
                  onOrderUpdated={(row) => {
                    setHydratedOrder(row);
                    onOrderPatched?.(row);
                  }}
                />
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailWorkflowSection order={displayOrder} />
              </>
            )}

            {showReportPanel && reportPanel ? (
              <>
                <Separator className="bg-[#ECEBFF]" />
                <ReportDrawerSections
                  panel={reportPanel}
                  onRefreshLineage={onRefreshLineage}
                  refreshingLineage={refreshingLineage}
                  reportActions={reportActions}
                />
              </>
            ) : null}

            {!hideTimeline ? (
              <>
                <Separator className="bg-[#ECEBFF]" />
                <OrderDetailTimelineSection events={displayOrder.timeline} />
              </>
            ) : null}
            {displayOrder.notes ? (
              <>
                <Separator className="bg-[#ECEBFF]" />
                <section>
                  <h3 className={sectionTitle}>Notes</h3>
                  <p className="rounded-xl border border-[color:rgba(124,92,252,0.2)] bg-[#F4F1FF]/80 p-3 text-sm leading-relaxed text-[#374151]">
                    {displayOrder.notes}
                  </p>
                </section>
              </>
            ) : null}
          </div>
        </ScrollArea>

        <OrderDetailWorkflowFooter
          order={displayOrder}
          actionLoading={actionLoading}
          isActionEnabled={isActionEnabled}
          onAction={runAction}
          rejectDialogOpen={rejectDialogOpen}
          onRejectDialogOpenChange={setRejectDialogOpen}
          rejectReason={rejectReason}
          onRejectReasonChange={setRejectReason}
          onConfirmReject={confirmReject}
        />
      </SheetContent>
    </Sheet>
  );
}
