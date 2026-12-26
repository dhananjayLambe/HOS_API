export const LEGAL_POLICY_VERSION = "2026-12-26"
export const LEGAL_EFFECTIVE_DATE = "26 December 2026"
export const LEGAL_LAST_UPDATED = "26 December 2026"
export const LEGAL_SUPPORT_EMAIL = "support@biggcarepro.com"
export const LEGAL_WEBSITE = "https://biggcarepro.com"
export const LEGAL_PENDING_NOTICE =
  "Certain legal identity and contact details are being finalised and will be updated once verified company information is available."

export type LegalBlock =
  | { type: "paragraph"; text: string }
  | { type: "bullets"; items: string[] }
  | { type: "subheading"; text: string }

export type LegalSection = {
  id: string
  title: string
  blocks: LegalBlock[]
}

export type LegalDocument = {
  slug: "privacy-policy" | "terms-and-conditions"
  title: string
  introLabel: string
  sections: LegalSection[]
}

export const DIGITAL_SIGNATURE_CONSENT_TEXT =
  "I consent to use digital signatures for medical documents and prescriptions as per applicable regulations."

export const privacyPolicy: LegalDocument = {
  slug: "privacy-policy",
  title: "Privacy Policy",
  introLabel: "BiggCare AI",
  sections: [
    {
      id: "introduction",
      title: "1. Introduction",
      blocks: [
        { type: "paragraph", text: "Welcome to BiggCare AI." },
        {
          type: "paragraph",
          text: "BiggCare AI is a healthcare technology platform designed to connect doctors, clinics, patients and diagnostic service providers through digital healthcare solutions.",
        },
        { type: "paragraph", text: "Our platform provides services including:" },
        {
          type: "bullets",
          items: [
            "Electronic Medical Records (EMR).",
            "Digital prescriptions.",
            "Patient registration and management.",
            "Appointment booking and consultation management.",
            "Diagnostic test ordering and report management.",
            "Healthcare-related notifications and communication.",
            "Other healthcare technology services introduced from time to time.",
          ],
        },
        {
          type: "paragraph",
          text: "We understand that healthcare information is highly personal. Protecting personal information and health records is a priority.",
        },
        {
          type: "paragraph",
          text: "This Privacy Policy explains how BiggCare AI collects, uses, stores, processes, shares and protects personal information when you access our website, applications and services.",
        },
      ],
    },
    {
      id: "information-we-collect",
      title: "2. Information We Collect",
      blocks: [
        {
          type: "paragraph",
          text: "Depending on how you use our platform, we may collect the following categories of information.",
        },
        { type: "subheading", text: "2.1 Personal Information" },
        {
          type: "bullets",
          items: [
            "Full name.",
            "Mobile number.",
            "Email address.",
            "Date of birth and age.",
            "Gender, where required.",
            "Address and location information.",
            "Account and login information.",
          ],
        },
        { type: "subheading", text: "2.2 Health Information" },
        {
          type: "paragraph",
          text: "When patients use our healthcare services, the platform may process:",
        },
        {
          type: "bullets",
          items: [
            "Medical history.",
            "Existing medical conditions.",
            "Allergies.",
            "Symptoms and consultation notes.",
            "Diagnoses recorded by healthcare professionals.",
            "Prescriptions and medication information.",
            "Diagnostic test orders.",
            "Laboratory and imaging reports.",
            "Other medical records uploaded or maintained through the platform.",
          ],
        },
        { type: "subheading", text: "2.3 Doctor and Healthcare Professional Information" },
        {
          type: "paragraph",
          text: "For doctors and healthcare professionals, we may collect:",
        },
        {
          type: "bullets",
          items: [
            "Name and contact details.",
            "Medical qualifications.",
            "Registration and professional identification details.",
            "Specialisation and experience.",
            "Clinic and hospital information.",
            "Professional verification and onboarding information.",
          ],
        },
        { type: "subheading", text: "2.4 Technical and Authentication Information" },
        {
          type: "paragraph",
          text: "We may collect technical and authentication information such as:",
        },
        {
          type: "bullets",
          items: [
            "IP address.",
            "Browser and device information.",
            "Operating system.",
            "Login activity and OTP verification records.",
            "Application usage information.",
            "Security and audit logs.",
            "Communication delivery information for SMS, WhatsApp, email and application notifications.",
          ],
        },
      ],
    },
    {
      id: "how-we-use",
      title: "3. How We Use Your Information",
      blocks: [
        {
          type: "paragraph",
          text: "We use personal information only for appropriate and specified purposes, including:",
        },
        {
          type: "bullets",
          items: [
            "Creating and managing user accounts.",
            "Authenticating users through OTP verification.",
            "Connecting patients with doctors and clinics.",
            "Managing appointments and consultations.",
            "Creating and accessing digital prescriptions.",
            "Managing diagnostic test bookings and reports.",
            "Sending appointment and prescription notifications.",
            "Providing technical support.",
            "Maintaining platform security.",
            "Preventing fraud and unauthorised access.",
            "Meeting applicable legal and regulatory obligations.",
          ],
        },
        {
          type: "paragraph",
          text: "We do not sell personal health information to advertisers.",
        },
      ],
    },
    {
      id: "medical-records",
      title: "4. Medical Records and Patient Privacy",
      blocks: [
        {
          type: "paragraph",
          text: "Medical records are sensitive information and must be handled responsibly.",
        },
        {
          type: "paragraph",
          text: "BiggCare AI provides digital tools for authorised healthcare professionals to create, maintain and access patient records.",
        },
        {
          type: "paragraph",
          text: "Access to medical information should be restricted according to the user's role and authorised permissions.",
        },
        {
          type: "paragraph",
          text: "Patients' medical information must not be disclosed to unauthorised persons.",
        },
        {
          type: "paragraph",
          text: "Doctors and healthcare providers are responsible for the accuracy and appropriateness of the clinical information they enter into the platform.",
        },
      ],
    },
    {
      id: "sharing",
      title: "5. Sharing of Information",
      blocks: [
        {
          type: "paragraph",
          text: "We may share information with the following categories of service providers where necessary for providing our services:",
        },
        {
          type: "bullets",
          items: [
            "Doctors and authorised healthcare professionals.",
            "Clinics and hospitals.",
            "Diagnostic laboratories involved in requested tests.",
            "Technology and cloud hosting providers.",
            "SMS and OTP communication providers.",
            "WhatsApp communication service providers.",
            "Other authorised service partners.",
          ],
        },
        {
          type: "paragraph",
          text: "Information will only be shared for appropriate service-related purposes and subject to applicable consent, contractual and legal requirements.",
        },
        {
          type: "paragraph",
          text: "We do not permit service providers to use patient health information for unrelated purposes.",
        },
        {
          type: "paragraph",
          text: "We may disclose information where required by applicable law or a valid legal request.",
        },
      ],
    },
    {
      id: "communications",
      title: "6. WhatsApp, SMS and Communication",
      blocks: [
        {
          type: "paragraph",
          text: "BiggCare AI may use SMS and WhatsApp communication services for:",
        },
        {
          type: "bullets",
          items: [
            "OTP verification.",
            "Account notifications.",
            "Appointment confirmations.",
            "Appointment reminders.",
            "Prescription availability notifications.",
            "Other service-related communications.",
          ],
        },
        {
          type: "paragraph",
          text: "Messages may be processed through authorised communication providers.",
        },
        {
          type: "paragraph",
          text: "Users should understand that third-party communication platforms have their own privacy policies and terms.",
        },
        {
          type: "paragraph",
          text: "We will take reasonable steps to avoid exposing sensitive medical information in ordinary notification messages.",
        },
      ],
    },
    {
      id: "security",
      title: "7. Data Security",
      blocks: [
        {
          type: "paragraph",
          text: "We take reasonable technical and organisational measures to protect personal information.",
        },
        { type: "paragraph", text: "These measures may include:" },
        {
          type: "bullets",
          items: [
            "Secure authentication mechanisms.",
            "Role-based access controls.",
            "Encrypted communication using HTTPS.",
            "Access monitoring and audit logging.",
            "Secure database and infrastructure configurations.",
            "Backup and recovery procedures.",
            "Restricted access to production systems.",
          ],
        },
        {
          type: "paragraph",
          text: "No electronic system can guarantee absolute security. We continuously work to improve the security of our platform.",
        },
      ],
    },
    {
      id: "retention",
      title: "8. Data Retention",
      blocks: [
        {
          type: "paragraph",
          text: "We retain personal information only for as long as reasonably necessary for the purposes for which it was collected, including:",
        },
        {
          type: "bullets",
          items: [
            "Providing healthcare technology services.",
            "Maintaining patient records.",
            "Meeting applicable legal and regulatory requirements.",
            "Resolving disputes.",
            "Maintaining security and audit records.",
          ],
        },
        {
          type: "paragraph",
          text: "Different categories of information may have different retention requirements.",
        },
        {
          type: "paragraph",
          text: "Where information is no longer required and no legal retention obligation applies, it will be deleted or anonymised in accordance with our retention procedures.",
        },
      ],
    },
    {
      id: "rights",
      title: "9. User Rights and Choices",
      blocks: [
        {
          type: "paragraph",
          text: "Subject to applicable laws, users may have the right to:",
        },
        {
          type: "bullets",
          items: [
            "Request information about their personal data.",
            "Request correction of inaccurate information.",
            "Request deletion where legally permissible.",
            "Withdraw consent where processing is based on consent.",
            "Raise privacy-related complaints.",
            "Nominate another individual where permitted by applicable law.",
          ],
        },
        {
          type: "paragraph",
          text: "Requests can be submitted using the contact information provided below.",
        },
        {
          type: "paragraph",
          text: "Withdrawal of consent may affect our ability to provide certain services.",
        },
      ],
    },
    {
      id: "children",
      title: "10. Children's Personal Information",
      blocks: [
        {
          type: "paragraph",
          text: "Where our services involve children, personal information and health records must be handled with appropriate safeguards.",
        },
        {
          type: "paragraph",
          text: "We require appropriate consent from a parent or lawful guardian wherever required under applicable law.",
        },
        {
          type: "paragraph",
          text: "We do not knowingly permit children to independently provide personal information where parental consent is legally required.",
        },
      ],
    },
    {
      id: "third-parties",
      title: "11. Third-Party Services",
      blocks: [
        {
          type: "paragraph",
          text: "Our platform may integrate with third-party services, including communication providers, diagnostic partners and other healthcare service providers.",
        },
        {
          type: "paragraph",
          text: "These services may operate under their own privacy policies.",
        },
        {
          type: "paragraph",
          text: "BiggCare AI is not responsible for the independent privacy practices of third-party platforms, although we take reasonable steps to work with appropriate service providers.",
        },
      ],
    },
    {
      id: "changes",
      title: "12. Changes to This Privacy Policy",
      blocks: [
        {
          type: "paragraph",
          text: "We may update this Privacy Policy from time to time to reflect changes in our services, technology, business operations or applicable laws.",
        },
        {
          type: "paragraph",
          text: "Updated versions will be published on our website with a revised effective date.",
        },
      ],
    },
    {
      id: "contact",
      title: "13. Contact and Grievance Redressal",
      blocks: [
        {
          type: "paragraph",
          text: "For privacy-related questions, data requests or complaints, please contact:",
        },
        { type: "paragraph", text: "BiggCare AI" },
        { type: "paragraph", text: `Email: ${LEGAL_SUPPORT_EMAIL}` },
        { type: "paragraph", text: `Website: ${LEGAL_WEBSITE}` },
        { type: "paragraph", text: LEGAL_PENDING_NOTICE },
        {
          type: "paragraph",
          text: "We will handle privacy-related requests in accordance with applicable laws.",
        },
      ],
    },
  ],
}

export const termsAndConditions: LegalDocument = {
  slug: "terms-and-conditions",
  title: "Terms and Conditions",
  introLabel: "BiggCare AI",
  sections: [
    {
      id: "introduction",
      title: "1. Introduction",
      blocks: [
        { type: "paragraph", text: "Welcome to BiggCare AI." },
        {
          type: "paragraph",
          text: "These Terms and Conditions govern access to and use of the BiggCare AI website, applications, Electronic Medical Records (EMR) platform and related healthcare technology services.",
        },
        {
          type: "paragraph",
          text: "By accessing or using our services, you agree to these Terms and Conditions.",
        },
        {
          type: "paragraph",
          text: "If you do not agree with these terms, please do not use our services.",
        },
      ],
    },
    {
      id: "about",
      title: "2. About BiggCare AI",
      blocks: [
        {
          type: "paragraph",
          text: "BiggCare AI is a healthcare technology platform designed to support:",
        },
        {
          type: "bullets",
          items: [
            "Doctors and healthcare professionals.",
            "Clinics and hospitals.",
            "Patients.",
            "Diagnostic laboratories and healthcare service partners.",
          ],
        },
        {
          type: "paragraph",
          text: "Our services include digital medical records, appointment management, consultation workflows, digital prescriptions, diagnostic test management and related technology services.",
        },
        {
          type: "paragraph",
          text: "BiggCare AI provides technology infrastructure and does not independently provide medical treatment or healthcare diagnosis.",
        },
      ],
    },
    {
      id: "accounts",
      title: "3. User Accounts and Registration",
      blocks: [
        {
          type: "paragraph",
          text: "Users may be required to create an account to access certain services.",
        },
        { type: "paragraph", text: "Users agree to:" },
        {
          type: "bullets",
          items: [
            "Provide accurate and complete information.",
            "Maintain the confidentiality of their login credentials.",
            "Keep their registered mobile number and contact details updated.",
            "Avoid sharing OTPs or authentication credentials.",
            "Notify us of suspected unauthorised account access.",
          ],
        },
        {
          type: "paragraph",
          text: "We may suspend or restrict accounts where we identify suspicious activities, inaccurate information or violations of these Terms.",
        },
      ],
    },
    {
      id: "doctor-responsibilities",
      title: "4. Doctor and Healthcare Professional Responsibilities",
      blocks: [
        {
          type: "paragraph",
          text: "Doctors and healthcare professionals using BiggCare AI agree to:",
        },
        {
          type: "bullets",
          items: [
            "Provide accurate professional registration and qualification details.",
            "Maintain valid professional licences and registrations.",
            "Use the platform only for legitimate healthcare activities.",
            "Ensure prescriptions and clinical records are accurate.",
            "Maintain patient confidentiality.",
            "Obtain appropriate patient consent before providing services or processing health information.",
            "Follow applicable medical regulations and professional standards.",
          ],
        },
        {
          type: "paragraph",
          text: "Doctors remain independently responsible for their clinical decisions, diagnoses, prescriptions and treatment recommendations.",
        },
        {
          type: "paragraph",
          text: "BiggCare AI does not replace professional medical judgement.",
        },
      ],
    },
    {
      id: "patient-responsibilities",
      title: "5. Patient Responsibilities",
      blocks: [
        { type: "paragraph", text: "Patients using the platform agree to:" },
        {
          type: "bullets",
          items: [
            "Provide accurate personal and medical information.",
            "Provide correct contact information.",
            "Use the platform responsibly.",
            "Avoid sharing another person's account without authorisation.",
            "Follow applicable appointment and consultation procedures.",
            "Contact a qualified healthcare professional for medical advice.",
          ],
        },
        {
          type: "paragraph",
          text: "Patients should not rely exclusively on digital records or automated notifications for urgent medical decisions.",
        },
      ],
    },
    {
      id: "medical-disclaimer",
      title: "6. Medical Disclaimer",
      blocks: [
        {
          type: "paragraph",
          text: "BiggCare AI is a technology platform and is not itself a hospital, clinic, medical practitioner or emergency medical service.",
        },
        {
          type: "paragraph",
          text: "Medical decisions are made by independent registered healthcare professionals.",
        },
        { type: "paragraph", text: "BiggCare AI does not:" },
        {
          type: "bullets",
          items: [
            "Guarantee any particular medical outcome.",
            "Replace physical medical examination where required.",
            "Independently diagnose diseases.",
            "Guarantee the accuracy of information entered by third parties.",
            "Replace emergency medical services.",
          ],
        },
        {
          type: "paragraph",
          text: "In case of a medical emergency, users should immediately contact the appropriate emergency medical service or visit the nearest hospital.",
        },
      ],
    },
    {
      id: "prescriptions",
      title: "7. Digital Prescriptions",
      blocks: [
        {
          type: "paragraph",
          text: "The platform may allow authorised healthcare professionals to create, manage and share digital prescriptions.",
        },
        { type: "paragraph", text: "Users acknowledge that:" },
        {
          type: "bullets",
          items: [
            "Prescriptions are created by healthcare professionals.",
            "The prescribing doctor is responsible for the clinical content.",
            "Patients should follow the prescribing doctor's instructions.",
            "Prescription availability through the platform does not guarantee medicine availability.",
            "Digital prescription access links may be subject to security and expiry restrictions.",
          ],
        },
        {
          type: "paragraph",
          text: "Users must not modify, forge or misuse prescriptions generated through the platform.",
        },
      ],
    },
    {
      id: "diagnostics",
      title: "8. Diagnostic Services",
      blocks: [
        {
          type: "paragraph",
          text: "BiggCare AI may provide functionality for diagnostic test selection, booking and report management.",
        },
        {
          type: "paragraph",
          text: "Diagnostic tests may be fulfilled by independent laboratories and diagnostic service providers.",
        },
        {
          type: "paragraph",
          text: "The availability of tests, appointment confirmation, sample collection, pricing and report timelines may depend on the respective laboratory.",
        },
        {
          type: "paragraph",
          text: "Laboratories are responsible for their testing procedures and the accuracy of reports they issue.",
        },
        {
          type: "paragraph",
          text: "BiggCare AI does not independently conduct laboratory tests unless expressly stated for a particular service.",
        },
      ],
    },
    {
      id: "communications",
      title: "9. Communication and Notifications",
      blocks: [
        { type: "paragraph", text: "BiggCare AI may send communications through:" },
        {
          type: "bullets",
          items: ["SMS.", "WhatsApp.", "Email.", "Application notifications."],
        },
        {
          type: "paragraph",
          text: "These communications may include OTPs, appointment updates, prescription notifications and service-related messages.",
        },
        {
          type: "paragraph",
          text: "Users are responsible for providing accurate contact details and maintaining access to their registered communication channels.",
        },
        {
          type: "paragraph",
          text: "Delivery may be affected by network connectivity, third-party service providers or technical issues.",
        },
      ],
    },
    {
      id: "fees",
      title: "10. Fees and Payments",
      blocks: [
        {
          type: "paragraph",
          text: "Certain services may be offered free of charge, while other services may require subscription fees or transaction charges.",
        },
        {
          type: "paragraph",
          text: "Applicable fees will be communicated before the relevant paid service is activated.",
        },
        { type: "paragraph", text: "Where payment functionality is introduced:" },
        {
          type: "bullets",
          items: [
            "Users must provide accurate payment information.",
            "Payments may be processed through authorised payment providers.",
            "Refunds and cancellations will follow the applicable service-specific policy.",
            "Users are responsible for applicable taxes and charges where required.",
          ],
        },
      ],
    },
    {
      id: "privacy",
      title: "11. Privacy and Personal Information",
      blocks: [
        {
          type: "paragraph",
          text: "Your use of BiggCare AI is also governed by our Privacy Policy.",
        },
        {
          type: "paragraph",
          text: "We may collect and process personal information, including healthcare information, as described in that policy and in accordance with applicable laws.",
        },
        {
          type: "paragraph",
          text: "Users must not access, disclose, copy or misuse another person's medical information without appropriate authorisation.",
        },
      ],
    },
    {
      id: "acceptable-use",
      title: "12. Acceptable Use",
      blocks: [
        { type: "paragraph", text: "Users must not:" },
        {
          type: "bullets",
          items: [
            "Attempt unauthorised access to the platform.",
            "Misuse another user's account.",
            "Upload malicious software or harmful content.",
            "Forge prescriptions or medical records.",
            "Use the platform for fraudulent activities.",
            "Interfere with platform availability or security.",
            "Extract or misuse other users' personal information.",
            "Use the platform for any unlawful purpose.",
          ],
        },
        {
          type: "paragraph",
          text: "We reserve the right to restrict accounts involved in prohibited activities.",
        },
      ],
    },
    {
      id: "availability",
      title: "13. Platform Availability",
      blocks: [
        {
          type: "paragraph",
          text: "We aim to provide reliable and continuous access to our services.",
        },
        { type: "paragraph", text: "However, availability may be affected by:" },
        {
          type: "bullets",
          items: [
            "Planned maintenance.",
            "Technical failures.",
            "Internet or network interruptions.",
            "Third-party service outages.",
            "Security incidents.",
            "Circumstances beyond our reasonable control.",
          ],
        },
        {
          type: "paragraph",
          text: "We do not guarantee uninterrupted or error-free availability.",
        },
      ],
    },
    {
      id: "ip",
      title: "14. Intellectual Property",
      blocks: [
        {
          type: "paragraph",
          text: "All rights relating to the BiggCare AI brand, website, software, platform design, logos, trademarks, documentation and related intellectual property belong to their respective owners.",
        },
        {
          type: "paragraph",
          text: "Users may not reproduce, modify, distribute, reverse engineer or commercially exploit our intellectual property without prior written permission, except where permitted by law.",
        },
        {
          type: "paragraph",
          text: "Medical information and records supplied by users or healthcare providers remain subject to their respective legal rights and applicable data protection requirements.",
        },
      ],
    },
    {
      id: "third-parties",
      title: "15. Third-Party Services",
      blocks: [
        {
          type: "paragraph",
          text: "BiggCare AI may integrate with external service providers, including diagnostic laboratories, pharmacies, communication providers and payment service providers.",
        },
        {
          type: "paragraph",
          text: "These services may have separate terms and conditions.",
        },
        {
          type: "paragraph",
          text: "We are not responsible for the independent acts or omissions of third-party providers, subject to applicable law and our contractual obligations.",
        },
      ],
    },
    {
      id: "termination",
      title: "16. Suspension and Termination",
      blocks: [
        { type: "paragraph", text: "We may suspend or terminate access to our services where:" },
        {
          type: "bullets",
          items: [
            "These Terms are violated.",
            "Fraudulent or unlawful activity is identified.",
            "There is a security risk.",
            "Access is required to be restricted by law.",
            "The relevant service is discontinued.",
          ],
        },
        {
          type: "paragraph",
          text: "Users may request account closure through the available support channels.",
        },
        {
          type: "paragraph",
          text: "Account closure and data deletion will be handled subject to applicable legal and medical record retention requirements.",
        },
      ],
    },
    {
      id: "liability",
      title: "17. Limitation of Liability",
      blocks: [
        {
          type: "paragraph",
          text: "To the maximum extent permitted by applicable law, BiggCare AI shall not be responsible for indirect or consequential losses arising from the use or inability to use the platform.",
        },
        {
          type: "paragraph",
          text: "Nothing in these Terms excludes liability that cannot legally be excluded, including liability arising from applicable statutory obligations or misconduct.",
        },
        {
          type: "paragraph",
          text: "Healthcare professionals remain responsible for their independent clinical decisions and professional conduct.",
        },
      ],
    },
    {
      id: "changes",
      title: "18. Changes to These Terms",
      blocks: [
        { type: "paragraph", text: "We may update these Terms from time to time." },
        {
          type: "paragraph",
          text: "Changes will be published on our website with an updated effective date.",
        },
        {
          type: "paragraph",
          text: "Continued use of the platform after changes take effect will be subject to the updated Terms, with additional consent obtained where legally required.",
        },
      ],
    },
    {
      id: "law",
      title: "19. Governing Law and Jurisdiction",
      blocks: [
        {
          type: "paragraph",
          text: "These Terms shall be governed by the laws of India.",
        },
        { type: "paragraph", text: LEGAL_PENDING_NOTICE },
      ],
    },
    {
      id: "contact",
      title: "20. Contact Information",
      blocks: [
        {
          type: "paragraph",
          text: "For questions about these Terms and Conditions, please contact:",
        },
        { type: "paragraph", text: "BiggCare AI" },
        { type: "paragraph", text: `Email: ${LEGAL_SUPPORT_EMAIL}` },
        { type: "paragraph", text: `Website: ${LEGAL_WEBSITE}` },
        { type: "paragraph", text: LEGAL_PENDING_NOTICE },
      ],
    },
  ],
}

export function legalDocumentPlainText(document: LegalDocument): string {
  const lines = [document.title, document.introLabel]
  for (const section of document.sections) {
    lines.push(section.title)
    for (const block of section.blocks) {
      if (block.type === "bullets") {
        lines.push(...block.items)
      } else {
        lines.push(block.text)
      }
    }
  }
  return lines.join("\n")
}
