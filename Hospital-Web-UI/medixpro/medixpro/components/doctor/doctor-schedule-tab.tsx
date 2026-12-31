"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { MISSING_CLINIC_CONTEXT_MESSAGE } from "@/lib/doctor/resolveDoctorContext";
import { DoctorScheduleAppointmentsList, type ScheduleAppointmentRow } from "@/components/doctor/doctor-schedule-appointments-list";
import { DoctorScheduleMetricsStrip, type ScheduleMetrics } from "@/components/doctor/doctor-schedule-metrics-strip";
import {
  DoctorScheduleQueuePanel,
  type ScheduleQueueSnapshot,
  type ScheduleQueueTokenRow,
} from "@/components/doctor/doctor-schedule-queue-panel";

export type DoctorScheduleTabProps = {
  metrics: ScheduleMetrics;
  appointments: ScheduleAppointmentRow[];
  queueSnapshot: ScheduleQueueSnapshot;
  queueTokens: ScheduleQueueTokenRow[];
  totalAppointments?: number;
  loading?: boolean;
  error?: string | null;
  metricsError?: string | null;
  queueError?: string | null;
  highlightQueue?: boolean;
  onRetry?: () => void;
  onViewAppointmentPatient?: (appointment: ScheduleAppointmentRow) => void;
  onStartAppointmentConsultation?: (appointment: ScheduleAppointmentRow) => void;
  onViewQueuePatient?: (token: ScheduleQueueTokenRow) => void;
  onStartQueueConsultation?: (token: ScheduleQueueTokenRow) => void;
};

export function DoctorScheduleTab({
  metrics,
  appointments,
  queueSnapshot,
  queueTokens,
  totalAppointments,
  loading,
  error,
  metricsError,
  queueError,
  highlightQueue,
  onRetry,
  onViewAppointmentPatient,
  onStartAppointmentConsultation,
  onViewQueuePatient,
  onStartQueueConsultation,
}: DoctorScheduleTabProps) {
  if (error && !loading) {
    return (
      <div className="flex flex-col items-center justify-center gap-4 rounded-xl border border-dashed px-6 py-16 text-center">
        <p className="text-sm text-muted-foreground">{error || "Unable to load schedule data."}</p>
        {error === MISSING_CLINIC_CONTEXT_MESSAGE ? (
          <Button type="button" variant="outline" size="sm" asChild>
            <Link href="/profile/?tab=clinic">Open Profile → Clinic</Link>
          </Button>
        ) : onRetry ? (
          <Button type="button" variant="outline" size="sm" onClick={() => void onRetry()}>
            Retry
          </Button>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {metricsError ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50/80 px-4 py-3 text-sm text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100">
          Schedule summary counts may be incomplete: {metricsError}
        </div>
      ) : null}
      {queueError ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50/80 px-4 py-3 text-sm text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100">
          Live queue may be incomplete: {queueError}
        </div>
      ) : null}
      <div>
        <h3 className="mb-3 text-2xl font-semibold tracking-tight">Schedule Summary</h3>
        <DoctorScheduleMetricsStrip metrics={metrics} loading={loading} />
      </div>

      <div className="grid gap-6 lg:grid-cols-10">
        <div className="lg:col-span-7">
          <DoctorScheduleAppointmentsList
            appointments={appointments}
            totalAppointments={totalAppointments}
            loading={loading}
            onViewPatient={onViewAppointmentPatient}
            onStartConsultation={onStartAppointmentConsultation}
          />
        </div>
        <div className="lg:col-span-3">
          <DoctorScheduleQueuePanel
            snapshot={queueSnapshot}
            tokens={queueTokens}
            loading={loading}
            highlight={highlightQueue}
            onViewPatient={onViewQueuePatient}
            onStartConsultation={onStartQueueConsultation}
          />
        </div>
      </div>
    </div>
  );
}
