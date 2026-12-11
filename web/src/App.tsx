import { useEffect, useRef, useState, type ChangeEvent } from 'react'
import { Menu, X } from 'lucide-react'
import ChatPanel from './components/ChatPanel'
import NotebookDialog from './components/NotebookDialog'
import Sidebar from './components/Sidebar'
import {
  askQuestion,
  createNotebook,
  deleteDocument,
  deleteNotebook,
  getChatHistory,
  getErrorMessage,
  listDocuments,
  listNotebooks,
  renameNotebook,
  uploadDocument,
} from './lib/api'
import type { ChatTurn, DocumentSource, Notebook } from './types'

type NotebookDialogState =
  | { mode: 'create' }
  | { mode: 'rename'; notebook: Notebook }
  | null

function App() {
  const [notebooks, setNotebooks] = useState<Notebook[]>([])
  const [selectedNotebook, setSelectedNotebook] = useState<Notebook | null>(null)
  const [documents, setDocuments] = useState<DocumentSource[]>([])
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [question, setQuestion] = useState('')
  const [pendingQuestion, setPendingQuestion] = useState<string | null>(null)
  const [dialog, setDialog] = useState<NotebookDialogState>(null)
  const [error, setError] = useState<string | null>(null)
  const [loadingNotebooks, setLoadingNotebooks] = useState(true)
  const [loadedNotebookId, setLoadedNotebookId] = useState<string | null>(null)
  const [savingNotebook, setSavingNotebook] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const uploadInput = useRef<HTMLInputElement>(null)
  const loadingNotebookData =
    selectedNotebook !== null &&
    loadedNotebookId !== selectedNotebook.notebook_id

  useEffect(() => {
    let active = true
    listNotebooks()
      .then((items) => {
        if (!active) return
        setNotebooks(items)
        setSelectedNotebook(items[0] ?? null)
      })
      .catch((requestError: unknown) => {
        if (active) setError(getErrorMessage(requestError))
      })
      .finally(() => {
        if (active) setLoadingNotebooks(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!selectedNotebook) return

    let active = true
    Promise.all([
      listDocuments(selectedNotebook.notebook_id),
      getChatHistory(selectedNotebook.notebook_id),
    ])
      .then(([sourceItems, history]) => {
        if (!active) return
        setDocuments(sourceItems)
        setTurns(history)
        setLoadedNotebookId(selectedNotebook.notebook_id)
      })
      .catch((requestError: unknown) => {
        if (!active) return
        setError(getErrorMessage(requestError))
        setLoadedNotebookId(selectedNotebook.notebook_id)
      })

    return () => {
      active = false
    }
  }, [selectedNotebook])

  async function refreshNotebooks(preferredId?: string) {
    const items = await listNotebooks()
    setNotebooks(items)
    setSelectedNotebook((current) => {
      const preferred = items.find((item) => item.notebook_id === preferredId)
      if (preferred) return preferred
      return (
        items.find((item) => item.notebook_id === current?.notebook_id) ??
        items[0] ??
        null
      )
    })
  }

  async function saveNotebook(name: string) {
    if (!dialog) return
    setSavingNotebook(true)
    setError(null)
    try {
      if (dialog.mode === 'create') {
        const created = await createNotebook(name)
        await refreshNotebooks(created.notebook_id)
      } else {
        const renamed = await renameNotebook(dialog.notebook.notebook_id, name)
        setNotebooks((items) =>
          items.map((item) =>
            item.notebook_id === renamed.notebook_id ? renamed : item,
          ),
        )
        setSelectedNotebook((current) =>
          current?.notebook_id === renamed.notebook_id ? renamed : current,
        )
      }
      setDialog(null)
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setSavingNotebook(false)
    }
  }

  async function handleDeleteNotebook(notebook: Notebook) {
    if (
      !window.confirm(
        `Delete "${notebook.name}" and all of its PDFs and chat history?`,
      )
    ) {
      return
    }
    setError(null)
    try {
      await deleteNotebook(notebook.notebook_id)
      await refreshNotebooks()
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    }
  }

  function openUpload() {
    if (!selectedNotebook) return
    uploadInput.current?.click()
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file || !selectedNotebook) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Choose a PDF file to add it as a source.')
      return
    }

    setUploading(true)
    setError(null)
    try {
      await uploadDocument(selectedNotebook.notebook_id, file)
      const sourceItems = await listDocuments(selectedNotebook.notebook_id)
      setDocuments(sourceItems)
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    } finally {
      setUploading(false)
    }
  }

  async function handleDeleteDocument(document: DocumentSource) {
    if (!selectedNotebook) return
    if (!window.confirm(`Remove "${document.filename}" from this notebook?`)) {
      return
    }

    setError(null)
    try {
      await deleteDocument(
        selectedNotebook.notebook_id,
        document.document_id,
      )
      setDocuments((items) =>
        items.filter((item) => item.document_id !== document.document_id),
      )
    } catch (requestError) {
      setError(getErrorMessage(requestError))
    }
  }

  async function handleAsk(suggestedQuestion?: string) {
    const prompt = (suggestedQuestion ?? question).trim()
    if (!prompt || !selectedNotebook || pendingQuestion) return

    setQuestion('')
    setPendingQuestion(prompt)
    setError(null)
    try {
      const turn = await askQuestion(selectedNotebook.notebook_id, prompt)
      setTurns((items) => [...items, turn])
    } catch (requestError) {
      setQuestion(prompt)
      setError(getErrorMessage(requestError))
    } finally {
      setPendingQuestion(null)
    }
  }

  const activeDialog =
    dialog?.mode === 'rename' ? dialog.notebook : undefined

  return (
    <div className="flex h-[100dvh] min-h-[560px] overflow-hidden bg-[#f7f8f6] text-slate-800">
      <Sidebar
        documents={documents}
        notebooks={notebooks}
        onClose={() => setSidebarOpen(false)}
        onCreateNotebook={() => setDialog({ mode: 'create' })}
        onDeleteDocument={handleDeleteDocument}
        onDeleteNotebook={handleDeleteNotebook}
        onRenameNotebook={(notebook) =>
          setDialog({ mode: 'rename', notebook })
        }
        onSelectNotebook={(notebook) => {
          setError(null)
          setSelectedNotebook(notebook)
        }}
        onUpload={openUpload}
        open={sidebarOpen}
        selectedNotebook={selectedNotebook}
      />

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-[76px] shrink-0 items-center justify-between border-b border-slate-200/80 bg-white/80 px-4 sm:px-7">
          <div className="flex min-w-0 items-center gap-3">
            <button
              aria-label="Open navigation"
              className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 lg:hidden"
              onClick={() => setSidebarOpen(true)}
              type="button"
            >
              <Menu size={19} />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <span>Workspace</span>
                <span>/</span>
                <span className="truncate font-medium text-slate-600">
                  {selectedNotebook?.name ?? 'Notebook'}
                </span>
              </div>
              <p className="mt-1 truncate text-sm font-semibold text-slate-900">
                {selectedNotebook
                  ? `${documents.length} source${documents.length === 1 ? '' : 's'}`
                  : 'Academic study assistant'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="hidden items-center gap-1.5 rounded-full border border-emerald-100 bg-emerald-50 px-3 py-1.5 text-[11px] font-medium text-emerald-800 sm:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
              Source-grounded
            </span>
            <div className="ml-1 flex h-8 w-8 items-center justify-center rounded-full bg-slate-200 text-[11px] font-bold text-slate-600">
              S
            </div>
          </div>
        </header>

        {error && (
          <div
            className="mx-4 mt-4 flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800 sm:mx-7"
            role="alert"
          >
            <p>{error}</p>
            <button
              aria-label="Dismiss error"
              className="shrink-0 rounded-md p-1 text-rose-600 hover:bg-rose-100"
              onClick={() => setError(null)}
              type="button"
            >
              <X size={15} />
            </button>
          </div>
        )}

        <div className="flex min-h-0 flex-1 flex-col">
          {loadingNotebooks ? (
            <div className="flex flex-1 items-center justify-center text-sm text-slate-400">
              <span className="mr-3 h-5 w-5 animate-spin rounded-full border-2 border-slate-200 border-t-emerald-700" />
              Loading your notebooks...
            </div>
          ) : loadingNotebookData ? (
            <div className="flex flex-1 items-center justify-center text-sm text-slate-400">
              <span className="mr-3 h-5 w-5 animate-spin rounded-full border-2 border-slate-200 border-t-emerald-700" />
              Opening notebook...
            </div>
          ) : (
            <ChatPanel
              busy={pendingQuestion !== null}
              hasSources={documents.length > 0}
              onAsk={handleAsk}
              onQuestionChange={setQuestion}
              onUpload={openUpload}
              pendingQuestion={pendingQuestion}
              question={question}
              turns={turns}
              notebook={selectedNotebook}
            />
          )}
        </div>

        <input
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={handleFileChange}
          ref={uploadInput}
          type="file"
        />
        {uploading && (
          <div className="fixed bottom-24 left-1/2 z-20 -translate-x-1/2 rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-medium text-slate-600 shadow-lg">
            Processing PDF and preparing source...
          </div>
        )}
      </main>

      {dialog && (
        <NotebookDialog
          busy={savingNotebook}
          initialName={activeDialog?.name}
          key={activeDialog?.notebook_id ?? 'create'}
          mode={dialog.mode}
          onClose={() => setDialog(null)}
          onSave={saveNotebook}
        />
      )}
    </div>
  )
}

export default App
