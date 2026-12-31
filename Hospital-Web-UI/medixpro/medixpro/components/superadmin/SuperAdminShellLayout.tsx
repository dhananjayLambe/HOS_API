"use client";

import { SuperAdminHeader } from "@/components/superadmin/SuperAdminHeader";
import { SuperAdminSidebar } from "@/components/superadmin/SuperAdminSidebar";
import {
  labMainOffsetSidebarClosed,
  labMainOffsetSidebarOpen,
  labWorkspaceBg,
} from "@/components/labs/labDesignTokens";
import { useMobile } from "@/hooks/use-mobile";
import { cn } from "@/lib/utils";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

function isOverviewHome(pathname: string): boolean {
  return pathname === "/super-admin-dashboard" || pathname === "/super-admin-dashboard/";
}

export function SuperAdminShellLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isDashboardHome = isOverviewHome(pathname ?? "");
  const isMobile = useMobile();
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const sidebarRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isMobile) {
      setIsSidebarOpen(true);
    } else {
      setIsSidebarOpen(false);
    }
  }, [isMobile]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (window.innerWidth < 1200 && sidebarRef.current && !sidebarRef.current.contains(event.target as Node)) {
        setIsSidebarOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const mainOffset = isSidebarOpen ? labMainOffsetSidebarOpen : labMainOffsetSidebarClosed;

  return (
    <div className={cn("flex min-h-screen min-h-[100dvh] w-full max-w-[100vw] flex-col gap-0 overflow-x-hidden", labWorkspaceBg)}>
      <SuperAdminHeader onMenuClick={() => setIsSidebarOpen(!isSidebarOpen)} sidebarOpen={isSidebarOpen} />
      <div className="flex min-h-0 w-full min-w-0 flex-1 items-start overflow-x-hidden">
        <div ref={sidebarRef}>
          <SuperAdminSidebar isOpen={isSidebarOpen} setIsOpen={setIsSidebarOpen} />
        </div>
        <main
          className={cn(
            "relative min-h-0 w-full min-w-0 max-w-full flex-1 overflow-x-hidden overflow-y-auto px-3 sm:px-4 xl:mr-4",
            isDashboardHome ? "pb-3 pt-2 sm:pt-3" : "pb-6 pt-2 sm:pb-8 sm:pt-3 xl:pb-10",
            mainOffset,
            labWorkspaceBg,
          )}
        >
          <div className={cn("relative z-[1]", isDashboardHome ? "space-y-4" : "space-y-6 sm:space-y-8")}>{children}</div>
        </main>
      </div>
    </div>
  );
}
