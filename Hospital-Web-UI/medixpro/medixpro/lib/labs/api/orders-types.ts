import type { CollectionType } from "@/lib/labs/constants/collection-type";
import type { OrderStatus } from "@/lib/labs/constants/status";
import type { UrgencyLevel } from "@/lib/labs/constants/urgency";

export type LabAddressType = "home" | "work" | "other";

export type LabPatientAddress = {
  id: string;
  address_type: LabAddressType;
  street: string;
  city: string;
  state: string;
  country: string;
  pincode: string;
  formatted?: string;
};

export type LabBookingAddress = {
  patient_address_id?: string;
  address_type?: LabAddressType;
  address_line_1?: string;
  street?: string;
  city?: string;
  state?: string;
  country?: string;
  pincode?: string;
  area?: string;
  landmark?: string;
  formatted?: string;
};

export type LabAddressDefaults = {
  city?: string;
  state?: string;
  pincode?: string;
  country?: string;
  source?: string;
};

export const LAB_PREFERRED_SLOT_OPTIONS = [
  "8 AM - 10 AM",
  "10 AM - 12 PM",
  "12 PM - 2 PM",
  "2 PM - 4 PM",
  "4 PM - 6 PM",
  "Flexible",
] as const;

export type LabPreferredSlot = (typeof LAB_PREFERRED_SLOT_OPTIONS)[number];

export type LabBookingSlotWrite = {
  preferred_date: string;
  preferred_slot: LabPreferredSlot | string;
};

export type LabPaymentLine = {
  name: string;
  selling_price: string;
  collected_amount?: string;
  mrp?: string;
  discount_amount?: string;
};

export type LabOrderPayment = {
  lines: LabPaymentLine[];
  collected_amount: string;
  mrp: string;
  discount_amount: string;
  currency?: string;
};

export type LabBookingConfirmationWrite = {
  patient_agreed_to_booking: boolean;
};

export type LabBookingAddressWrite = {
  patient_address_id?: string;
  address_type?: LabAddressType;
  street?: string;
  address_line_1?: string;
  city?: string;
  state?: string;
  country?: string;
  pincode?: string;
  area?: string;
  landmark?: string;
};

/** Wire format for GET /api/labs/orders/ list rows. */
export type LabOrderListItem = {
  id: string;
  order_number: string;
  patient_name: string;
  patient_phone: string;
  patient_age?: number | null;
  patient_gender?: string | null;
  patient_address?: string | null;
  patient_addresses?: LabPatientAddress[];
  booking_address?: LabBookingAddress | null;
  address_defaults?: LabAddressDefaults | null;
  doctor_name: string;
  clinic_name?: string | null;
  clinic_phone?: string | null;
  test_names: string[];
  tests?: Array<{
    name: string;
    is_home_collection_eligible: boolean;
    category?: string | null;
    selling_price?: string | null;
    tat_hours?: number | null;
    tat_label?: string | null;
  }>;
  collection_type: CollectionType;
  preferred_slot_label: string;
  preferred_date?: string | null;
  preferred_slot?: string | null;
  urgency: UrgencyLevel;
  status: OrderStatus;
  created_at: string;
  assignment_id?: string;
  sample_status?: string | null;
  report_status?: string | null;
  home_collection?: boolean;
  assigned_at?: string | null;
  accepted_at?: string | null;
  rejected_at?: string | null;
  rejection_reason?: string | null;
  payment?: LabOrderPayment | null;
  patient_agreed_to_booking?: boolean;
  patient_agreed_amount?: string | null;
};

export type LabOrderWorkflowResponse = {
  success: boolean;
  status: OrderStatus;
  message: string;
  accepted_at?: string | null;
  rejected_at?: string | null;
  rejection_reason?: string | null;
  assignment_id?: string;
};

export type LabOrdersListResponse = {
  results: LabOrderListItem[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
};
