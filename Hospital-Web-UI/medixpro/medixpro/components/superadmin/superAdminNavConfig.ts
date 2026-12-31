import type { SidebarNavItem } from "@/lib/sidebarNavTypes";
import {
  Activity,
  Building2,
  ClipboardList,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LifeBuoy,
  Pill,
  ScrollText,
  Shield,
  Stethoscope,
  Truck,
  Users,
  Wallet,
} from "lucide-react";

export type SuperAdminNavConfigItem = SidebarNavItem & {
  permission: string;
  module: string;
  group: string | null;
};

/** Locked Super Admin nav. Visibility is filtered by backend portal permissions. */
export const superAdminNavItems: SuperAdminNavConfigItem[] = [
  {
    title: "Overview Dashboard",
    href: "/super-admin-dashboard/",
    icon: LayoutDashboard,
    permission: "overview.view",
    module: "overview",
    group: null,
  },
  {
    title: "Doctor",
    href: "/super-admin-dashboard/doctors/",
    icon: Stethoscope,
    permission: "doctor.view",
    module: "doctors",
    group: "User and Healthcare Management",
  },
  {
    title: "Clinic",
    href: "/super-admin-dashboard/clinics/",
    icon: Building2,
    permission: "clinic.view",
    module: "clinics",
    group: "User and Healthcare Management",
  },
  {
    title: "Lab",
    href: "/super-admin-dashboard/labs/",
    icon: FlaskConical,
    permission: "lab.view",
    module: "labs",
    group: "User and Healthcare Management",
  },
  {
    title: "Patient",
    href: "/super-admin-dashboard/patients/",
    icon: Users,
    permission: "patient.view",
    module: "patients",
    group: "User and Healthcare Management",
  },
  {
    title: "Orders",
    href: "/super-admin-dashboard/orders/",
    icon: ClipboardList,
    permission: "diagnostic_order.view",
    module: "orders",
    group: "Diagnostic Operations",
  },
  {
    title: "Lab Assignments and Routing",
    href: "/super-admin-dashboard/assignments/",
    icon: Activity,
    permission: "routing.view",
    module: "assignments",
    group: "Diagnostic Operations",
  },
  {
    title: "Sample Collection",
    href: "/super-admin-dashboard/collections/",
    icon: Truck,
    permission: "collection.view",
    module: "collections",
    group: "Diagnostic Operations",
  },
  {
    title: "Test Execution and Reports",
    href: "/super-admin-dashboard/reports/",
    icon: FileText,
    permission: "report.view",
    module: "reports",
    group: "Diagnostic Operations",
  },
  {
    title: "Report Delivery",
    href: "/super-admin-dashboard/report-delivery/",
    icon: FileText,
    permission: "report_delivery.view",
    module: "report-delivery",
    group: "Diagnostic Operations",
  },
  {
    title: "Doctor Performance",
    href: "/super-admin-dashboard/doctor-performance/",
    icon: Stethoscope,
    permission: "doctor_performance.view",
    module: "doctor-performance",
    group: "Performance and Business",
  },
  {
    title: "Lab Performance",
    href: "/super-admin-dashboard/lab-performance/",
    icon: FlaskConical,
    permission: "lab_performance.view",
    module: "lab-performance",
    group: "Performance and Business",
  },
  {
    title: "Revenue and Settlements",
    href: "/super-admin-dashboard/revenue/",
    icon: Wallet,
    permission: "finance.view",
    module: "revenue",
    group: "Performance and Business",
  },
  {
    title: "Support Tickets",
    href: "/super-admin-dashboard/support/",
    icon: LifeBuoy,
    permission: "support.view",
    module: "support",
    group: "Support",
  },
  {
    title: "Feedback",
    href: "/super-admin-dashboard/feedback/",
    icon: ScrollText,
    permission: "feedback.view",
    module: "feedback",
    group: "Support",
  },
  {
    title: "Medicine Catalogue",
    href: "/super-admin-dashboard/medicines/",
    icon: Pill,
    permission: "medicine.view",
    module: "medicines",
    group: "Platform Administration",
  },
  {
    title: "Diagnostic Test Catalogue",
    href: "/super-admin-dashboard/diagnostic-catalog/",
    icon: ClipboardList,
    permission: "diagnostic_catalog.view",
    module: "diagnostic-catalog",
    group: "Platform Administration",
  },
  {
    title: "Admin Users and Permissions",
    href: "/super-admin-dashboard/admin-users/",
    icon: Shield,
    permission: "admin_user.view",
    module: "admin-users",
    group: "Platform Administration",
  },
  {
    title: "Audit Logs",
    href: "/super-admin-dashboard/audit/",
    icon: ScrollText,
    permission: "audit.view",
    module: "audit",
    group: "Platform Administration",
  },
];

export function superAdminNavItemForPath(pathname: string): SuperAdminNavConfigItem | undefined {
  const normalized = pathname.endsWith("/") ? pathname : `${pathname}/`;
  if (normalized === "/super-admin-dashboard/") {
    return superAdminNavItems[0];
  }
  return superAdminNavItems.find((item) => item.href !== "/super-admin-dashboard/" && normalized.startsWith(item.href));
}
