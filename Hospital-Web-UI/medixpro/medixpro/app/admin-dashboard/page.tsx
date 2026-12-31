import { redirect } from "next/navigation";

/** Older SuperUser login sent people here. The portal now lives at /super-admin-dashboard/. */
export default function LegacyAdminDashboardRedirect() {
  redirect("/super-admin-dashboard/");
}
