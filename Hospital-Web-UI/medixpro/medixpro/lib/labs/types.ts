import type { CollectionStatus } from "@/lib/labs/constants/status";
import type { HomeCollectionActionKey } from "@/lib/labs/api/home-collections-types";
import type {
  VisitAppointmentActionKey,
  VisitTimelineEventItem,
} from "@/lib/labs/api/visit-appointments-types";
import type { OrderStatus } from "@/lib/labs/constants/status";
import type { ReportStatus } from "@/lib/labs/constants/status";
import type { DeliveryStatus } from "@/lib/labs/constants/status";
import type { AppointmentStatus } from "@/lib/labs/constants/status";
import type { SampleStatus } from "@/lib/labs/constants/status";
import type { UrgencyLevel } from "@/lib/labs/constants/urgency";
import type { LabOrderActionKey } from "@/lib/labs/orders/order-workflow-config";
import type {
  LabAddressDefaults,
  LabBookingAddress,
  LabOrderPayment,
  LabPatientAddress,
} from "@/lib/labs/api/orders-types";

export type LabTimelineEvent = {
  at: string;
  label: string;
  detail?: string;
  /** Optional actor or system line shown under the event label. */
  actor?: string;
};

export type LabOrderTest = {
  name: string;
  category: string;
  urgency: UrgencyLevel;
  homeEligible: boolean;
  sellingPrice?: string;
  tatHours?: number | null;
  tatLabel?: string;
};

export type LabOrderRow = {
  /** Display order number (e.g. DX260516…). */
  id: string;
  assignmentId: string;
  orderUuid: string;
  patient: string;
  patientPhone: string;
  patientAge: number;
  patientGender: string;
  patientAddress: string;
  patientAddresses?: LabPatientAddress[];
  bookingAddress?: LabBookingAddress | null;
  addressDefaults?: LabAddressDefaults | null;
  doctor: string;
  clinic: string;
  clinicPhone?: string;
  prescriptionUrl?: string;
  tests: LabOrderTest[];
  collectionType: "HOME" | "VISIT";
  preferredSlot: string;
  preferredDate?: string | null;
  preferredSlotValue?: string | null;
  branch: string;
  status: OrderStatus;
  sampleStatus: string | null;
  reportStatus: string | null;
  homeCollection: boolean;
  allowedActions: LabOrderActionKey[];
  createdAt: string;
  urgency: UrgencyLevel;
  timeline: LabTimelineEvent[];
  notes?: string;
  /** ISO timestamp for SLA countdown (from list API assigned_at). */
  assignedAtIso?: string | null;
  acceptedAt?: string | null;
  rejectedAt?: string | null;
  rejectionReason?: string | null;
  payment?: LabOrderPayment | null;
  patientAgreedToBooking?: boolean;
  patientAgreedAmount?: string | null;
};

export type LabCollectionRow = {
  id: string;
  orderNumber: string;
  orderUuid: string;
  assignmentId: string | null;
  patientName: string;
  patientPhone: string;
  patientAge: number | null;
  patientGender: string;
  testCount: number;
  testNames: string[];
  testNamesOverflow: number;
  slotDateLabel: string;
  slotTimeLabel: string;
  preferredDate: string;
  preferredSlot: string;
  confirmedDate: string | null;
  confirmedSlot: string | null;
  assigneeName: string | null;
  assigneeId: string | null;
  assignmentNote: string;
  status: CollectionStatus;
  workflowHint: string;
  allowedActions: HomeCollectionActionKey[];
  addressFormatted: string;
  addressSnapshot: Record<string, unknown>;
  patientNotes: string | null;
  internalNotes: string | null;
  assignedAt: string | null;
  inProgressAt: string | null;
  collectedAt: string | null;
  failedAt: string | null;
  retryCount: number;
  collectionType: string;
};

export type LabAppointmentRow = {
  id: string;
  appointmentId: string;
  orderNumber: string;
  orderUuid: string;
  patientName: string;
  patientPhone: string;
  patientAge: number | null;
  patientGender: string;
  testCount: number;
  testNames: string[];
  testNamesOverflow: number;
  appointmentDate: string;
  appointmentSlot: string;
  slotDateLabel: string;
  slotTimeLabel: string;
  fastingRequired: boolean;
  prepTags: string[];
  prepSummary?: string;
  instructions: string;
  status: AppointmentStatus;
  workflowHint: string;
  allowedActions: VisitAppointmentActionKey[];
  isOverdue: boolean;
  patientNotes: string | null;
  statusUpdatedAt: string;
  confirmedAt?: string | null;
  checkedInAt: string | null;
  completedAt: string | null;
  noShowAt?: string | null;
  cancelledAt: string | null;
  timelineEvents?: VisitTimelineEventItem[];
};

export type LabSampleRow = {
  barcode: string;
  patient: string;
  test: string;
  collectedAt: string;
  receivedAt?: string;
  processingAt?: string;
  status: SampleStatus;
};

export type LabReportQueueRow = {
  id: string;
  patient: string;
  tests: string;
  status: ReportStatus;
  uploadedBy?: string;
  reviewedBy?: string;
  collectedAt?: string;
};

export type LabDeliveryRow = {
  id: string;
  patient: string;
  report: string;
  channel: "WHATSAPP" | "SMS" | "EMAIL";
  status: DeliveryStatus;
  sentAt?: string;
  viewedAt?: string;
};

export type LabPatientRow = {
  id: string;
  name: string;
  lastTest: string;
  orders: number;
  pendingReports: number;
  phone: string;
};

export type LabServiceRow = {
  id: string;
  test: string;
  price: number;
  homeCollection: boolean;
  tatHours: number;
  active: boolean;
};
