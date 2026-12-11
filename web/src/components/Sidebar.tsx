import { useState } from 'react'
import {
  BookOpen,
  FileText,
  FolderPlus,
  MoreHorizontal,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import type { DocumentSource, Notebook } from '../types'

interface SidebarProps {
  notebooks: Notebook[]
  selectedNotebook: Notebook | null
  documents: DocumentSource[]
  open: boolean
  onClose: () => void
  onSelectNotebook: (notebook: Notebook) => void
  onCreateNotebook: () => void
  onRenameNotebook: (notebook: Notebook) => void
  onDeleteNotebook: (notebook: Notebook) => void
  onUpload: () => void
  onDeleteDocument: (document: DocumentSource) => void
}

export default function Sidebar({
  notebooks,
  selectedNotebook,
  documents,
  open,
  onClose,
  onSelectNotebook,
  onCreateNotebook,
  onRenameNotebook,
  onDeleteNotebook,
  onUpload,
  onDeleteDocument,
}: SidebarProps) {
  const [openMenuId, setOpenMenuId] = useState<string | null>(null)

  return (
    <>
      {open && (
        <button
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-slate-950/30 lg:hidden"
          onClick={onClose}
          type="button"
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[292px] shrink-0 flex-col border-r border-slate-200 bg-white transition-transform duration-200 lg:static lg:z-auto lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-[76px] items-center justify-between border-b border-slate-100 px-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-700 text-white shadow-sm">
              <Sparkles size={18} strokeWidth={2.2} />
            </div>
            <div>
              <p className="text-[15px] font-semibold tracking-tight text-slate-900">
                Studyspace
              </p>
              <p className="text-[11px] text-slate-500">Your course library</p>
            </div>
          </div>
          <button
            aria-label="Close sidebar"
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden"
            onClick={onClose}
            type="button"
          >
            <X size={18} />
          </button>
        </div>

        <div className="flex items-center justify-between px-5 pb-2 pt-6">
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
            Your notebooks
          </p>
          <button
            aria-label="Create notebook"
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-emerald-50 hover:text-emerald-700"
            onClick={onCreateNotebook}
            title="Create notebook"
            type="button"
          >
            <Plus size={17} />
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-3">
          {notebooks.length === 0 ? (
            <div className="mx-2 my-3 rounded-xl border border-dashed border-slate-200 px-4 py-5 text-center">
              <FolderPlus className="mx-auto mb-2 text-slate-400" size={20} />
              <p className="text-xs leading-5 text-slate-500">
                Create a notebook to organize your course sources.
              </p>
              <button
                className="mt-3 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
                onClick={onCreateNotebook}
                type="button"
              >
                Create notebook
              </button>
            </div>
          ) : (
            <ul className="space-y-1">
              {notebooks.map((notebook) => {
                const active =
                  notebook.notebook_id === selectedNotebook?.notebook_id
                return (
                  <li
                    className={`group flex items-center gap-2 rounded-xl px-3 py-2.5 transition ${
                      active
                        ? 'bg-emerald-50 text-emerald-900'
                        : 'text-slate-600 hover:bg-slate-50'
                    }`}
                    key={notebook.notebook_id}
                  >
                    <button
                      className="flex min-w-0 flex-1 items-center gap-3 text-left"
                      onClick={() => {
                        onSelectNotebook(notebook)
                        onClose()
                      }}
                      type="button"
                    >
                      <BookOpen
                        className={active ? 'text-emerald-700' : 'text-slate-400'}
                        size={17}
                      />
                      <span className="truncate text-[13px] font-medium">
                        {notebook.name}
                      </span>
                    </button>
                    <div className="relative">
                      <button
                        aria-label={`Actions for ${notebook.name}`}
                        className="rounded-md p-1 text-slate-400 opacity-0 transition hover:bg-white hover:text-slate-700 group-hover:opacity-100 focus:opacity-100"
                        onClick={() =>
                          setOpenMenuId((openId) =>
                            openId === notebook.notebook_id
                              ? null
                              : notebook.notebook_id,
                          )
                        }
                        type="button"
                      >
                        <MoreHorizontal size={17} />
                      </button>
                      <div
                        className={`absolute right-0 top-8 z-20 w-36 rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg ${
                          openMenuId === notebook.notebook_id ? '' : 'hidden'
                        }`}
                      >
                        <button
                          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-slate-700 hover:bg-slate-50"
                          onClick={() => {
                            setOpenMenuId(null)
                            onRenameNotebook(notebook)
                          }}
                          type="button"
                        >
                          <Pencil size={14} /> Rename
                        </button>
                        <button
                          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-xs text-rose-600 hover:bg-rose-50"
                          onClick={() => {
                            setOpenMenuId(null)
                            onDeleteNotebook(notebook)
                          }}
                          type="button"
                        >
                          <Trash2 size={14} /> Delete
                        </button>
                      </div>
                    </div>
                  </li>
                )
              })}
            </ul>
          )}

          <div className="mb-2 mt-8 flex items-center justify-between px-2">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
              Sources
            </p>
            {selectedNotebook && (
              <button
                aria-label="Upload PDF source"
                className="rounded-lg p-1.5 text-slate-500 transition hover:bg-emerald-50 hover:text-emerald-700"
                onClick={onUpload}
                title="Upload PDF"
                type="button"
              >
                <Upload size={15} />
              </button>
            )}
          </div>

          {!selectedNotebook ? (
            <p className="px-2 text-xs leading-5 text-slate-400">
              Select a notebook to see its sources.
            </p>
          ) : documents.length === 0 ? (
            <div className="mx-1 rounded-xl px-3 py-3">
              <p className="text-xs leading-5 text-slate-500">
                No sources yet. Add a course PDF to start asking questions.
              </p>
              <button
                className="mt-3 flex items-center gap-2 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
                onClick={onUpload}
                type="button"
              >
                <Upload size={14} /> Upload a PDF
              </button>
            </div>
          ) : (
            <ul className="space-y-1 pb-5">
              {documents.map((document) => (
                <li
                  className="group flex items-start gap-2 rounded-xl px-2 py-2.5 hover:bg-slate-50"
                  key={document.document_id}
                >
                  <div className="mt-0.5 rounded-lg bg-rose-50 p-1.5 text-rose-600">
                    <FileText size={14} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-medium text-slate-700">
                      {document.filename}
                    </p>
                    <p className="mt-0.5 text-[10px] text-slate-400">
                      {document.page_count} pages | {document.chunk_count} chunks
                    </p>
                  </div>
                  <button
                    aria-label={`Remove ${document.filename}`}
                    className="rounded-md p-1 text-slate-400 opacity-0 transition hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100 focus:opacity-100"
                    onClick={() => onDeleteDocument(document)}
                    type="button"
                  >
                    <Trash2 size={14} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="border-t border-slate-100 px-5 py-4">
          <p className="text-[11px] leading-5 text-slate-400">
            Answers are grounded in your uploaded course material.
          </p>
        </div>
      </aside>
    </>
  )
}
