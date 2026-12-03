import { Fragment } from 'react'
import { MOCK_PAGES } from '@/lib/mock/mock-data'

/** Renders simulated page text for the mock demo document, which has no real PDF. */
export function DemoPage({ page, zoom, highlight }: { page: number; zoom: number; highlight?: string }) {
  const content = MOCK_PAGES[page - 1]

  return (
    <div
      className="mx-auto w-full origin-top rounded-md bg-white text-neutral-800 shadow-sm ring-1 ring-border"
      style={{ maxWidth: `${560 * zoom}px`, fontSize: `${12 * zoom}px` }}
    >
      <div className="flex aspect-[1/1.294] flex-col gap-[1.1em] overflow-hidden p-[3em] font-serif leading-[1.6]">
        {content?.title && (
          <h2 className="text-center text-[1.55em] leading-tight font-semibold text-balance">{content.title}</h2>
        )}
        {content?.heading && <h3 className="text-[1.15em] font-semibold">{content.heading}</h3>}
        {content?.paragraphs.map((paragraph, index) => (
          <p key={index} className="text-justify">
            <Highlighted text={paragraph} query={highlight} />
          </p>
        ))}
        <p className="mt-auto text-center text-[0.85em] text-neutral-400">{page}</p>
      </div>
    </div>
  )
}

function Highlighted({ text, query }: { text: string; query?: string }) {
  const needle = query?.trim().slice(0, 80)
  if (!needle) return text
  const index = text.toLowerCase().indexOf(needle.toLowerCase())
  if (index === -1) return text
  return (
    <Fragment>
      {text.slice(0, index)}
      <mark className="riq-highlight">{text.slice(index, index + needle.length)}</mark>
      {text.slice(index + needle.length)}
    </Fragment>
  )
}
