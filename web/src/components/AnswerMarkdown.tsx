import { useState } from 'react'
import { Check, Copy } from 'lucide-react'
import Markdown from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import remarkGfm from 'remark-gfm'
import { SKIP, visit } from 'unist-util-visit'
import type { PhrasingContent, Root } from 'mdast'
import type { Plugin } from 'unified'
import type { Citation } from '../types'

interface AnswerMarkdownProps {
  answer: string
  citations: Citation[]
  turnId: string
}

function citationAnchor(turnId: string, sourceId: string) {
  return `citation-${turnId}-${sourceId}`
}

const remarkCitationBadges: Plugin<[Citation[], string], Root> =
  (citations, turnId) => (tree) => {
    const citationById = new Map(
      citations.map((citation) => [citation.source_id, citation]),
    )

    visit(tree, 'text', (node, index, parent) => {
      if (!parent || index === undefined) return

      const replacement: PhrasingContent[] = []
      const marker = /\[(S\d+)\]/g
      let lastIndex = 0
      let match: RegExpExecArray | null

      while ((match = marker.exec(node.value)) !== null) {
        const citation = citationById.get(match[1])
        if (!citation) continue

        if (match.index > lastIndex) {
          replacement.push({
            type: 'text',
            value: node.value.slice(lastIndex, match.index),
          })
        }
        replacement.push({
          type: 'link',
          url: `#${citationAnchor(turnId, citation.source_id)}`,
          title: null,
          children: [{ type: 'text', value: match[0] }],
        })
        lastIndex = match.index + match[0].length
      }

      if (lastIndex === 0) return
      if (lastIndex < node.value.length) {
        replacement.push({ type: 'text', value: node.value.slice(lastIndex) })
      }
      parent.children.splice(index, 1, ...replacement)
      return SKIP
    })
  }

export default function AnswerMarkdown({
  answer,
  citations,
  turnId,
}: AnswerMarkdownProps) {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'failed'>(
    'idle',
  )

  async function copyAnswer() {
    try {
      if (!navigator.clipboard) {
        setCopyState('failed')
        return
      }
      await navigator.clipboard.writeText(answer)
      setCopyState('copied')
    } catch {
      setCopyState('failed')
    }
  }

  return (
    <div className="answer-content">
      <div className="answer-toolbar">
        <span className="answer-label">Answer</span>
        <button
          aria-label={
            copyState === 'copied'
              ? 'Answer copied'
              : copyState === 'failed'
                ? 'Could not copy answer'
                : 'Copy answer'
          }
          className="answer-copy"
          onClick={() => void copyAnswer()}
          type="button"
        >
          {copyState === 'copied' ? <Check size={14} /> : <Copy size={14} />}
          <span>
            {copyState === 'copied'
              ? 'Copied'
              : copyState === 'failed'
                ? 'Copy failed'
                : 'Copy'}
          </span>
        </button>
      </div>

      <div className="answer-markdown">
        <Markdown
          components={{
            a({ children, href, ...props }) {
              if (href?.startsWith('#citation-')) {
                return (
                  <a className="answer-citation-badge" href={href} {...props}>
                    {children}
                  </a>
                )
              }
              return (
                <a href={href} rel="noreferrer" target="_blank" {...props}>
                  {children}
                </a>
              )
            },
            table({ children, ...props }) {
              return (
                <div className="answer-table-scroll">
                  <table {...props}>{children}</table>
                </div>
              )
            },
          }}
          rehypePlugins={[rehypeHighlight]}
          remarkPlugins={[
            remarkGfm,
            [remarkCitationBadges, citations, turnId],
          ]}
        >
          {answer}
        </Markdown>
      </div>

      {citations.length > 0 && (
        <div className="answer-sources">
          <p className="answer-sources-heading">Sources</p>
          <div className="answer-source-list">
            {citations.map((citation) => (
              <a
                className="answer-source"
                href={`#${citationAnchor(turnId, citation.source_id)}`}
                id={citationAnchor(turnId, citation.source_id)}
                key={`${turnId}-${citation.source_id}`}
                title={`${citation.filename}, page ${citation.page_number}`}
              >
                <span className="answer-source-id">[{citation.source_id}]</span>
                <span className="answer-source-name">{citation.filename}</span>
                <span className="answer-source-page">
                  p. {citation.page_number}
                </span>
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
