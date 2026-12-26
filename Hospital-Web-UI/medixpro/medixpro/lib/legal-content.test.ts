import { describe, expect, it } from "vitest"
import {
  LEGAL_PENDING_NOTICE,
  LEGAL_SUPPORT_EMAIL,
  LEGAL_WEBSITE,
  legalDocumentPlainText,
  privacyPolicy,
  termsAndConditions,
} from "./legal-content"

describe("legal content", () => {
  it("publishes only verified support contact details", () => {
    const text = `${legalDocumentPlainText(privacyPolicy)}\n${legalDocumentPlainText(termsAndConditions)}`
    expect(text).toContain(LEGAL_SUPPORT_EMAIL)
    expect(text).toContain(LEGAL_WEBSITE)
    expect(text).toContain(LEGAL_PENDING_NOTICE)
    expect(text).not.toContain("123 Healthcare Ave")
    expect(text).not.toContain("+1 (555) 123-4567")
    expect(text).not.toContain("privacy@biggcarepro.com")
    expect(text).not.toMatch(/HIPAA/i)
  })
})
