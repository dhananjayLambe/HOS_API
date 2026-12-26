import Link from "next/link"
import { LandingBrand } from "@/components/landing/landing-brand"
import {
  LEGAL_EFFECTIVE_DATE,
  LEGAL_LAST_UPDATED,
  LEGAL_PENDING_NOTICE,
  type LegalDocument,
} from "@/lib/legal-content"

export function LegalDocumentPage({ document }: { document: LegalDocument }) {
  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-slate-200 bg-white">
        <div className="container mx-auto flex items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Link href="/" aria-label="Back to welcome page">
            <LandingBrand variant="header" />
          </Link>
          <Link
            href="/"
            className="text-sm font-medium text-purple-700 hover:text-purple-800"
          >
            Back to Home
          </Link>
        </div>
      </header>

      <main className="container mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
        <p className="text-sm font-medium uppercase tracking-wide text-purple-700">
          {document.introLabel}
        </p>
        <h1 className="mt-2 text-4xl font-bold text-slate-900">{document.title}</h1>
        <p className="mt-4 text-slate-600">
          <span className="font-medium text-slate-800">Effective Date:</span> {LEGAL_EFFECTIVE_DATE}
        </p>
        <p className="text-slate-600">
          <span className="font-medium text-slate-800">Last Updated:</span> {LEGAL_LAST_UPDATED}
        </p>
        <p className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          {LEGAL_PENDING_NOTICE}
        </p>

        <div className="mt-10 space-y-10">
          {document.sections.map((section) => (
            <section key={section.id} id={section.id}>
              <h2 className="text-2xl font-semibold text-slate-900">{section.title}</h2>
              <div className="mt-4 space-y-3 text-base leading-7 text-slate-700">
                {section.blocks.map((block, index) => {
                  if (block.type === "subheading") {
                    return (
                      <h3 key={`${section.id}-${index}`} className="pt-2 text-lg font-semibold text-slate-900">
                        {block.text}
                      </h3>
                    )
                  }
                  if (block.type === "bullets") {
                    return (
                      <ul key={`${section.id}-${index}`} className="list-disc space-y-1 pl-6">
                        {block.items.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    )
                  }
                  return <p key={`${section.id}-${index}`}>{block.text}</p>
                })}
              </div>
            </section>
          ))}
        </div>

        <p className="mt-12 text-sm text-slate-500">BiggCare AI – Better Healthcare. Connected.</p>
      </main>
    </div>
  )
}
