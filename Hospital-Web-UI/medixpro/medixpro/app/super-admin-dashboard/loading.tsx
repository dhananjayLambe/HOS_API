import { Skeleton } from "@/components/ui/skeleton";

export default function SuperAdminDashboardLoading() {
  return (
    <div className="flex flex-col gap-3">
      <Skeleton className="h-9 w-64 rounded-md" />
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <Skeleton className="h-[148px] rounded-2xl" />
        <Skeleton className="h-[148px] rounded-2xl" />
        <Skeleton className="h-[148px] rounded-2xl" />
        <Skeleton className="h-[148px] rounded-2xl" />
      </div>
      <Skeleton className="h-64 w-full rounded-2xl" />
    </div>
  );
}
