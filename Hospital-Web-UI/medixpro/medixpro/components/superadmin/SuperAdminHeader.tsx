"use client";

import {
  labIconButton,
  labMainOffsetSidebarClosed,
  labMainOffsetSidebarOpen,
} from "@/components/labs/labDesignTokens";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/lib/authContext";
import { useSuperAdminSession } from "@/lib/superadmin/session/super-admin-session-context";
import { cn } from "@/lib/utils";
import { LogOut, Menu } from "lucide-react";
import { usePathname } from "next/navigation";
import { superAdminNavItemForPath } from "./superAdminNavConfig";

type SuperAdminHeaderProps = {
  onMenuClick: () => void;
  sidebarOpen: boolean;
};

export function SuperAdminHeader({ onMenuClick, sidebarOpen }: SuperAdminHeaderProps) {
  const pathname = usePathname();
  const { logout } = useAuth();
  const { data, isPending } = useSuperAdminSession();
  const current = superAdminNavItemForPath(pathname ?? "");
  const fullName = data
    ? [data.user.first_name, data.user.last_name].filter(Boolean).join(" ").trim() || "—"
    : "";
  const initials =
    data?.user.first_name && data.user.last_name
      ? `${data.user.first_name[0]}${data.user.last_name[0]}`.toUpperCase()
      : data?.user.first_name?.[0]?.toUpperCase() || "S";

  return (
    <header
      className={cn(
        "sticky top-0 z-40 shrink-0 px-3 pt-3 sm:px-4 sm:pt-4",
        sidebarOpen ? labMainOffsetSidebarOpen : labMainOffsetSidebarClosed,
        "xl:mr-4 xl:pr-0",
      )}
    >
      <div className="flex min-h-20 w-full min-w-0 items-center justify-between gap-2 rounded-2xl border border-[#ECEBFF] bg-white/88 px-2 py-2.5 shadow-[0_8px_32px_rgba(124,92,252,0.06)] backdrop-blur-xl sm:gap-3 sm:px-3">
        <button
          type="button"
          onClick={onMenuClick}
          className={cn(labIconButton, "shrink-0 border-transparent bg-transparent shadow-none hover:bg-[#F4F1FF]")}
          aria-expanded={sidebarOpen}
          aria-label="Toggle sidebar"
        >
          <Menu className="h-5 w-5" strokeWidth={2} />
        </button>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-[#111827]">{current?.title ?? "Super Admin"}</p>
          <p className="truncate text-xs text-[#6B7280]">BiggCare AI platform administration</p>
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              className="h-11 shrink-0 gap-2 rounded-xl px-2 hover:bg-[#F4F1FF]"
              aria-label="Open account menu"
            >
              <Avatar className="h-8 w-8 ring-1 ring-[color:rgba(124,92,252,0.12)]">
                <AvatarFallback className="bg-gradient-to-br from-[#7C5CFC] to-[#8E6CFF] text-xs font-semibold text-white">
                  {isPending && !data ? "…" : initials}
                </AvatarFallback>
              </Avatar>
              <span className="hidden min-w-0 text-left sm:block">
                {isPending && !data ? (
                  <Skeleton className="h-4 w-24" />
                ) : (
                  <>
                    <span className="block truncate text-sm font-medium text-[#111827]">{fullName}</span>
                    <span className="block truncate text-xs text-[#6B7280]">{data?.user.email || data?.user.username}</span>
                  </>
                )}
              </span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-56" align="end">
            <DropdownMenuLabel className="font-normal">
              <p className="text-sm font-medium text-[#111827]">{fullName || "Super Admin"}</p>
              <p className="text-xs text-[#6B7280]">Super Admin</p>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => logout()} className="flex cursor-pointer items-center gap-2">
              <LogOut className="h-4 w-4" />
              Log out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
