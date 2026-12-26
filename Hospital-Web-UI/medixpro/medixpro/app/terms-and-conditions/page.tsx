import type { Metadata } from "next"
import { LegalDocumentPage } from "@/components/legal/legal-document-page"
import { termsAndConditions } from "@/lib/legal-content"

export const metadata: Metadata = {
  title: "Terms and Conditions | BiggCare AI",
  description: "Terms governing the use of BiggCare AI services.",
}

export default function TermsAndConditionsPage() {
  return <LegalDocumentPage document={termsAndConditions} />
}
