import { lazy, Suspense, useEffect, useRef, type FormEvent } from 'react'
import {
  BookOpenText,
  FileText,
  LoaderCircle,
  MessageSquareText,
  Send,
  Sparkles,
} from 'lucide-react'
import type { ChatTurn, Notebook } from '../types'

const AnswerMarkdown = lazy(() => import('./AnswerMarkdown'))

interface ChatPanelProps {
  notebook: Notebook | null
  turns: ChatTurn[]
  question: string
  pendingQuestion: string | null
  busy: boolean
  hasSources: boolean
  onQuestionChange: (value: string) => void
  onAsk: (question?: string) => void
  onUpload: () => void
}

const suggestions = [
  'Summarize the key ideas in my notes',
  'What concepts should I review before the exam?',
  'Explain a difficult topic step by step',
]

export default function ChatPanel({
  notebook,
  turns,
  question,
  pendingQuestion,
  busy,
  hasSources,
  onQuestionChange,
  onAsk,
  onUpload,
}: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [turns, pendingQuestion])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onAsk()
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full w-full max-w-3xl flex-col px-5 pb-8 pt-8 sm:px-8">
          {!notebook ? (
            <div className="my-auto rounded-3xl border border-dashed border-slate-300 bg-white/70 px-6 py-12 text-center">
              <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                <BookOpenText size={25} />
              </div>
              <h1 className="text-xl font-semibold tracking-tight text-slate-900">
                Your learning space starts here
              </h1>
              <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-slate-500">
                Create a notebook, add your course PDFs, and explore your
                material with a source-grounded study assistant.
              </p>
            </div>
          ) : !hasSources && turns.length === 0 && !pendingQuestion ? (
            <div className="my-auto">
              <div className="mx-auto mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                <Sparkles size={25} />
              </div>
              <p className="text-center text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">
                Your study companion
              </p>
              <h1 className="mx-auto mt-3 max-w-xl text-center text-3xl font-semibold leading-tight tracking-tight text-slate-900 sm:text-4xl">
                Make sense of your course material.
              </h1>
              <p className="mx-auto mt-3 max-w-lg text-center text-sm leading-6 text-slate-500">
                Add lecture notes or a syllabus as a PDF. Answers will come
                exclusively from your sources, with page references.
              </p>
              <button
                className="mx-auto mt-7 flex items-center gap-2 rounded-xl bg-emerald-700 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-800"
                onClick={onUpload}
                type="button"
              >
                <FileText size={17} /> Add your first source
              </button>
              <div className="mx-auto mt-10 grid max-w-2xl gap-3 sm:grid-cols-3">
                {suggestions.map((suggestion) => (
                  <div
                    className="rounded-2xl border border-slate-200 bg-white p-4 text-left"
                    key={suggestion}
                  >
                    <MessageSquareText
                      className="mb-3 text-emerald-700"
                      size={17}
                    />
                    <p className="text-xs leading-5 text-slate-600">
                      {suggestion}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ) : turns.length === 0 && !pendingQuestion ? (
            <div className="my-auto">
              <div className="mx-auto mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                <Sparkles size={25} />
              </div>
              <p className="text-center text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">
                {notebook.name}
              </p>
              <h1 className="mx-auto mt-3 max-w-xl text-center text-3xl font-semibold leading-tight tracking-tight text-slate-900 sm:text-4xl">
                What would you like to understand?
              </h1>
              <p className="mx-auto mt-3 max-w-lg text-center text-sm leading-6 text-slate-500">
                Ask a question about your sources. Each answer includes the
                document and page it came from.
              </p>
              <div className="mx-auto mt-9 grid max-w-2xl gap-3 sm:grid-cols-3">
                {suggestions.map((suggestion) => (
                  <button
                    className="rounded-2xl border border-slate-200 bg-white p-4 text-left text-xs leading-5 text-slate-600 shadow-sm transition hover:-translate-y-0.5 hover:border-emerald-200 hover:shadow-md"
                    key={suggestion}
                    onClick={() => onQuestionChange(suggestion)}
                    type="button"
                  >
                    <MessageSquareText
                      className="mb-3 text-emerald-700"
                      size={17}
                    />
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-8 pb-4">
              {turns.map((turn) => (
                <article className="space-y-5" key={turn.turn_id}>
                  <div className="ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-emerald-700 px-5 py-3.5 text-sm leading-6 text-white shadow-sm sm:max-w-[78%]">
                    {turn.question}
                  </div>
                  <div className="flex items-start gap-3">
                    <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                      <Sparkles size={16} />
                    </div>
                    <div className="min-w-0 flex-1 pt-1">
                      <Suspense
                        fallback={
                          <p className="text-sm text-slate-400">
                            Formatting answer...
                          </p>
                        }
                      >
                        <AnswerMarkdown
                          answer={turn.answer}
                          citations={turn.citations}
                          turnId={turn.turn_id}
                        />
                      </Suspense>
                    </div>
                  </div>
                </article>
              ))}
              {pendingQuestion && (
                <article className="space-y-5">
                  <div className="ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-emerald-700 px-5 py-3.5 text-sm leading-6 text-white shadow-sm sm:max-w-[78%]">
                    {pendingQuestion}
                  </div>
                  <div className="flex items-center gap-3 pl-1 text-sm text-slate-500">
                    <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                      <Sparkles size={16} />
                    </div>
                    <LoaderCircle className="animate-spin" size={16} />
                    <span>Checking your course sources...</span>
                  </div>
                </article>
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </div>
      </div>

      <div className="shrink-0 border-t border-slate-200/80 bg-[#f7f8f6]/95 px-4 pb-4 pt-3 backdrop-blur sm:px-8">
        <form
          className="mx-auto flex max-w-3xl items-end gap-3 rounded-2xl border border-slate-200 bg-white p-2 shadow-[0_8px_24px_rgba(15,23,42,0.06)] focus-within:border-emerald-300 focus-within:ring-4 focus-within:ring-emerald-700/5"
          onSubmit={handleSubmit}
        >
          <textarea
            aria-label="Ask a question about your sources"
            className="max-h-36 min-h-11 flex-1 resize-none bg-transparent px-3 py-3 text-sm leading-5 text-slate-800 outline-none placeholder:text-slate-400"
            disabled={!notebook || !hasSources || busy}
            onChange={(event) => onQuestionChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                onAsk()
              }
            }}
            placeholder={
              !notebook
                ? 'Select or create a notebook to begin'
                : !hasSources
                  ? 'Upload a course PDF to ask questions'
                  : 'Ask anything about your sources...'
            }
            rows={1}
            value={question}
          />
          <button
            aria-label="Send question"
            className="mb-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-700 text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
            disabled={!notebook || !hasSources || busy || !question.trim()}
            type="submit"
          >
            {busy ? (
              <LoaderCircle className="animate-spin" size={17} />
            ) : (
              <Send size={16} />
            )}
          </button>
        </form>
        <p className="mx-auto mt-2 max-w-3xl text-center text-[10px] text-slate-400">
          Responses are generated from your notebook sources. Check cited pages
          for context.
        </p>
      </div>
    </div>
  )
}
