import { labCardSurface, labPageTitle, labTextMuted } from "@/components/labs/labDesignTokens";
import { cn } from "@/lib/utils";

type SuperAdminAccessMessageProps = {
  kind: "not_authorized" | "not_implemented";
  title: string;
};

export function SuperAdminAccessMessage({ kind, title }: SuperAdminAccessMessageProps) {
  const heading = kind === "not_authorized" ? "Not authorized" : "Module not connected yet";
  const description =
    kind === "not_authorized"
      ? "You do not have permission to open this Super Admin page."
      : "This module is available to you, but it is not connected in the Super Admin portal yet.";

  return (
    <div className={cn(labCardSurface, "p-6")}>
      <p className="text-xs font-semibold uppercase tracking-wide text-[#6D4FF5]">{title}</p>
      <h1 className={cn(labPageTitle, "mt-2 text-2xl")}>{heading}</h1>
      <p className={cn(labTextMuted, "mt-2 text-sm")}>{description}</p>
    </div>
  );
}
