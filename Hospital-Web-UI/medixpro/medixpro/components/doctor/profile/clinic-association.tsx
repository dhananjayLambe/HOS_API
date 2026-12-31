"use client"

import { useEffect, useState } from "react"
import { SimpleFormCard } from "@/components/doctor/profile/shared/simple-form-card"
import axiosClient from "@/lib/axiosClient"
import { useToastNotification } from "@/hooks/use-toast-notification"

type AssociatedClinic = {
  id: string
  name: string
}

function parseAssociatedClinics(profileResponse: unknown): AssociatedClinic[] {
  const data = profileResponse as Record<string, unknown>
  const profile =
    (data?.doctor_profile as Record<string, unknown> | undefined) ??
    (data?.data as Record<string, unknown> | undefined) ??
    data
  const rows = (profile?.clinic_association as unknown[]) ?? []
  if (!Array.isArray(rows)) return []
  return rows
    .map((row) => {
      const clinic = row as Record<string, unknown>
      const id = clinic.id ?? clinic.clinic_id
      const name = clinic.name ?? clinic.clinic_name ?? "Clinic"
      return id ? { id: String(id), name: String(name) } : null
    })
    .filter((clinic): clinic is AssociatedClinic => clinic !== null)
}

export function ClinicAssociationSection() {
  const toast = useToastNotification()
  const [associatedClinics, setAssociatedClinics] = useState<AssociatedClinic[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let cancelled = false

    const loadClinics = async () => {
      setIsLoading(true)
      try {
        const profileResponse = await axiosClient.get("/doctor/profile/")
        if (!cancelled) {
          setAssociatedClinics(parseAssociatedClinics(profileResponse.data))
        }
      } catch {
        if (!cancelled) {
          toast.error("Could not load clinic associations")
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void loadClinics()
    return () => {
      cancelled = true
    }
    // Load once on mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <SimpleFormCard
      title="Clinic Association"
      description="The clinic linked to your profile is chosen during registration"
    >
      <div className="space-y-4">
        {isLoading ? (
          <p className="text-sm text-muted-foreground">Loading clinics...</p>
        ) : associatedClinics.length > 0 ? (
          <ul className="space-y-2">
            {associatedClinics.map((clinic) => (
              <li key={clinic.id} className="rounded-lg border px-3 py-2 text-sm">
                {clinic.name}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">
            No clinic is associated with your profile yet. The clinic is chosen during registration.
          </p>
        )}
      </div>
    </SimpleFormCard>
  )
}
