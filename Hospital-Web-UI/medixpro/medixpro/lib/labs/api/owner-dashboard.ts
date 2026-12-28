"use client";

import { backendAxiosClient } from "@/lib/axiosClient";

export type OwnerBranch = { id: string; name: string };

export type OwnerTestRank = {
  name: string;
  booked: number;
  completed: number;
  cancelled: number;
  rejected: number;
  lab_payout: string;
  business_value: string;
  platform_fee: string;
};

export type OwnerSummary = {
  month: string;
  month_rule: string;
  branch_id: string;
  branches: OwnerBranch[];
  lab_payout: string;
  business_value: string;
  platform_fee: string;
  collected_amount: null;
  collected_amount_note: string;
  orders_received: number;
  orders_accepted: number;
  orders_completed: number;
  tests_completed: number;
  orders_rejected: number;
  orders_cancelled: number;
  orders_partially_completed: number;
  tests_booked: number;
  tests_cancelled: number;
  tests_rejected: number;
  top_tests_by_quantity: OwnerTestRank[];
  top_tests_by_payout: OwnerTestRank[];
};

export type OwnerTestRow = {
  name: string;
  line_type: string;
  order_number: string;
  assignment_id: string;
  patient_name: string;
  order_date: string;
  branch_name: string;
  booked: boolean;
  completed: boolean;
  cancelled: boolean;
  rejected: boolean;
  selling_price: string;
  lab_payout: string;
  platform_fee: string;
};

export type OwnerOrderRow = {
  order_number: string;
  assignment_id: string;
  patient_name: string;
  order_date: string;
  branch_name: string;
  tests: string[];
  tests_completed: number;
  assignment_status: string;
  order_status: string;
  selling_price: string;
  lab_payout: string;
  platform_fee: string;
  completed: boolean;
};

export type OwnerDetail = {
  month: string;
  branch_id: string;
  group: "test" | "order";
  lab_payout: string;
  business_value: string;
  platform_fee: string;
  collected_amount: null;
  collected_amount_note: string;
  rows: Array<OwnerTestRow | OwnerOrderRow>;
};

export async function fetchOwnerSummary(month: string, branchId: string, signal?: AbortSignal) {
  const { data } = await backendAxiosClient.get<OwnerSummary>("labs/dashboard/owner-summary/", {
    params: { month, branch_id: branchId },
    signal,
  });
  return data;
}

export async function fetchOwnerDetail(month: string, branchId: string, group: "test" | "order") {
  const { data } = await backendAxiosClient.get<OwnerDetail>("labs/dashboard/owner-business/", {
    params: { month, branch_id: branchId, group },
  });
  return data;
}
