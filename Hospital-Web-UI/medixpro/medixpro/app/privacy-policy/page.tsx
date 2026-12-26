import type { Metadata } from "next"
import { LegalDocumentPage } from "@/components/legal/legal-document-page"
import { privacyPolicy } from "@/lib/legal-content"

export const metadata: Metadata = {
  title: "Privacy Policy | BiggCare AI",
  description: "How BiggCare AI collects, processes and protects patient and user data.",
}

export default function PrivacyPolicyPage() {
  return <LegalDocumentPage document={privacyPolicy} />
}
