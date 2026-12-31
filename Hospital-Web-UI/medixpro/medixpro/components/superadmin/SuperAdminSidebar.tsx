"use client";

import { superAdminNavItems } from "@/components/superadmin/superAdminNavConfig";
import {
  labSidebarIconActive,
  labSidebarIconInactive,
  labSidebarNavActive,
  labSidebarNavInactive,
  labSidebarNavIndicator,
  labSidebarShell,
} from "@/components/labs/labDesignTokens";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useMobile } from "@/hooks/use-mobile";
import { useAuth } from "@/lib/authContext";
import { hasPortalPermission } from "@/lib/superadmin/permissions";
import { useSuperAdminSession } from "@/lib/superadmin/session/super-admin-session-context";
import { cn } from "@/lib/utils";
import { LogOut, Shield, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

function isNavActive(href: string, pathname: string) {
  if (href === "/super-admin-dashboard/") {
    return pathname === "/super-admin-dashboard/" || pathname === "/super-admin-dashboard";
  }
  if (pathname === href) return true;
  const hrefNoSlash = href.replace(/\/$/, "");
  if (pathname === hrefNoSlash) return true;
  return pathname.startsWith(href);
}

type SuperAdminSidebarProps = {
  isOpen: boolean;
  setIsOpen: (open: boolean) => void;
};

export function SuperAdminSidebar({ isOpen, setIsOpen }: SuperAdminSidebarProps) {
  const pathname = usePathname();
  const isMobile = useMobile();
  const { logout } = useAuth();
  const { data, isPending, isError } = useSuperAdminSession();

  const displayName = data
    ? [data.user.first_name, data.user.last_name].filter(Boolean).join(" ").trim() || "—"
    : "";
  const initials =
    data?.user.first_name && data.user.last_name
      ? `${data.user.first_name[0]}${data.user.last_name[0]}`.toUpperCase()
      : data?.user.first_name?.[0]?.toUpperCase() || "S";

  const visibleItems = superAdminNavItems.filter((item) =>
    hasPortalPermission(data?.permissions, item.permission),
  );

  const grouped = visibleItems.reduce<Array<{ title: string | null; items: typeof visibleItems }>>(
    (acc, item) => {
      const last = acc[acc.length - 1];
      if (!last || last.title !== item.group) {
        acc.push({ title: item.group, items: [item] });
      } else {
        last.items.push(item);
      }
      return acc;
    },
    [],
  );

  const sidebarClasses = cn(labSidebarShell, "transition-transform duration-300 ease-in-out", {
    "translate-x-0": isOpen,
    "-translate-x-full": !isOpen,
  });

  return (
    <aside className={sidebarClasses}>
      <div className="flex items-center justify-between border-b border-[#ECEBFF] px-4 py-3.5 xl:py-4">
        <Link
          href="/super-admin-dashboard/"
          className="flex min-w-0 items-center gap-2.5"
          onClick={() => isMobile && setIsOpen(false)}
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-[#7C5CFC] to-[#8E6CFF] text-xs font-bold text-white ring-1 ring-[color:rgba(124,92,252,0.12)]">
            BC
          </div>
          <div className="flex min-w-0 flex-col leading-tight">
            <span className="truncate text-sm font-semibold tracking-tight text-[#111827]">Bigg Care AI</span>
            <span className="mt-1 inline-flex w-fit items-center gap-1 rounded-full border border-[color:rgba(124,92,252,0.15)] bg-[#F4F1FF] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-[#6D4FF5]">
              <Shield className="h-3 w-3 shrink-0 text-[#7C5CFC]" aria-hidden />
              Super Admin
            </span>
          </div>
        </Link>
        <Button
          variant="ghost"
          size="icon"
          className="text-[#6B7280] hover:bg-[#F4F1FF] hover:text-[#111827] xl:hidden"
          onClick={() => setIsOpen(false)}
        >
          <X className="size-5" />
          <span className="sr-only">Close sidebar</span>
        </Button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-2 pt-3">
        {isPending && !data ? (
          <div className="space-y-2 px-2">
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-8 w-full" />
          </div>
        ) : isError ? (
          <p className="px-3 text-xs font-medium text-destructive">Navigation unavailable</p>
        ) : (
          <nav className="space-y-4">
            {grouped.map((group) => (
              <div key={group.title ?? "overview"} className="space-y-1">
                {group.title ? (
                  <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wide text-[#6B7280]">
                    {group.title}
                  </p>
                ) : null}
                {group.items.map((item) => {
                  const active = isNavActive(item.href, pathname);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={cn("flex items-center", active ? labSidebarNavActive : labSidebarNavInactive)}
                      onClick={() => isMobile && setIsOpen(false)}
                    >
                      {active ? <span className={labSidebarNavIndicator} aria-hidden /> : null}
                      <item.icon className={active ? labSidebarIconActive : labSidebarIconInactive} aria-hidden />
                      {item.title}
                    </Link>
                  );
                })}
              </div>
            ))}
          </nav>
        )}
      </div>

      <div className="shrink-0 border-t border-[#ECEBFF] bg-white/80 px-2 pb-3 pt-2 backdrop-blur-sm xl:px-3 xl:pb-3">
        <div className="rounded-xl border border-[#ECEBFF] bg-[#F4F1FF]/90 px-3 py-2.5 shadow-[0_4px_14px_rgba(124,92,252,0.08)]">
          <div className="flex items-center gap-2.5">
            <Avatar className="h-9 w-9 ring-1 ring-[color:rgba(124,92,252,0.12)]">
              <AvatarFallback className="bg-gradient-to-br from-[#7C5CFC] to-[#8E6CFF] text-xs font-semibold text-white">
                {isPending && !data ? "…" : initials}
              </AvatarFallback>
            </Avatar>
            <div className="min-w-0 flex-1">
              {isPending && !data ? (
                <>
                  <Skeleton className="mb-1 h-3 w-24" />
                  <Skeleton className="h-3 w-32" />
                </>
              ) : (
                <>
                  <p className="truncate text-xs font-semibold text-[#111827]">{displayName}</p>
                  <span className="mt-1 inline-flex rounded-full border border-[color:rgba(124,92,252,0.12)] bg-white/90 px-2 py-0.5 text-[10px] font-medium text-[#6B7280]">
                    Super Admin
                  </span>
                </>
              )}
            </div>
          </div>
          <Button
            type="button"
            variant="ghost"
            className="mt-2 h-9 w-full justify-start gap-2 px-2 text-xs font-medium text-[#6B7280] hover:bg-white hover:text-[#111827]"
            onClick={() => logout()}
          >
            <LogOut className="h-4 w-4" />
            Log out
          </Button>
        </div>
      </div>
    </aside>
  );
}
