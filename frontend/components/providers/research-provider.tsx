'use client'

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useReducer,
  useEffect,
  useRef,
  type ReactNode,
} from 'react'
import { toast } from 'sonner'
import { getResearchService } from '@/lib/api'
import { API_URL, DEFAULT_USE_MOCK, MAX_UPLOAD_BYTES } from '@/lib/config'
import { MOCK_DEMO_BACKEND_ID, MOCK_DEMO_DOCUMENT } from '@/lib/mock/mock-data'
import { buildDemoAnswer } from '@/lib/mock/mock-service'
import type {
  AssistantMessage,
  ChatMessage,
  Conversation,
  DataOrigin,
  ResearchDocument,
} from '@/lib/types'

interface ViewerState {
  page: number
  zoom: number
  /** Incremented whenever a citation requests a jump, so repeated clicks re-trigger it. */
  jumpToken: number
  /** Passage to highlight on the current page, when known. */
  highlight?: string
}

interface State {
  useMock: boolean
  documents: ResearchDocument[]
  conversations: Conversation[]
  activeDocumentId: string | null
  activeConversationId: string | null
  viewer: ViewerState
  pdfPanelOpen: boolean
}

type Action =
  | { type: 'set-mock'; useMock: boolean }
  | { type: 'add-document'; document: ResearchDocument; autoSelect?: boolean }
  | { type: 'update-document'; id: string; patch: Partial<ResearchDocument> }
  | { type: 'remove-document'; id: string }
  | { type: 'select-document'; id: string }
  | { type: 'new-chat' }
  | { type: 'new-conversation'; conversation: Conversation }
  | { type: 'select-conversation'; id: string }
  | { type: 'delete-conversation'; id: string }
  | { type: 'append-messages'; conversationId: string; messages: ChatMessage[]; title?: string }
  | { type: 'update-message'; conversationId: string; id: string; patch: Partial<AssistantMessage> }
  | { type: 'viewer'; patch: Partial<ViewerState> }
  | { type: 'jump'; page: number; highlight?: string }
  | { type: 'pdf-panel'; open: boolean }

const DEMO_DOC_ID = 'doc-demo'
const uid = () => crypto.randomUUID()

function seedMockState(): Pick<State, 'documents' | 'conversations'> {
  const now = Date.now()
  const question = 'What are the key findings?'
  return {
    documents: [
      {
        id: DEMO_DOC_ID,
        backendId: MOCK_DEMO_BACKEND_ID,
        name: MOCK_DEMO_DOCUMENT.name,
        sizeBytes: MOCK_DEMO_DOCUMENT.sizeBytes,
        pageCount: MOCK_DEMO_DOCUMENT.pageCount,
        status: 'ready',
        progress: 100,
        uploadedAt: now - 1000 * 60 * 60 * 26,
        origin: 'mock',
        isDemo: true,
      },
    ],
    conversations: [
      {
        id: 'conv-demo-findings',
        documentId: DEMO_DOC_ID,
        title: 'Key findings',
        updatedAt: now - 1000 * 60 * 60 * 25,
        messages: [
          { id: 'm1', role: 'user', content: question, createdAt: now - 1000 * 60 * 60 * 25 },
          {
            id: 'm2',
            role: 'assistant',
            question,
            status: 'done',
            result: buildDemoAnswer(question),
            createdAt: now - 1000 * 60 * 60 * 25,
          },
        ],
      },
    ],
  }
}

function createInitialState(): State {
  const seed = DEFAULT_USE_MOCK ? seedMockState() : { documents: [], conversations: [] }
  return {
    useMock: DEFAULT_USE_MOCK,
    ...seed,
    activeDocumentId: seed.documents[0]?.id ?? null,
    activeConversationId: null,
    viewer: { page: 1, zoom: 1, jumpToken: 0 },
    pdfPanelOpen: true,
  }
}

const updateConversation = (
  conversations: Conversation[],
  id: string,
  update: (conversation: Conversation) => Conversation,
) => conversations.map((conversation) => (conversation.id === id ? update(conversation) : conversation))

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'set-mock': {
      const origin: DataOrigin = action.useMock ? 'mock' : 'live'
      let documents = state.documents
      let conversations = state.conversations
      if (action.useMock && !documents.some((doc) => doc.isDemo)) {
        const seed = seedMockState()
        documents = [...seed.documents, ...documents]
        conversations = [...seed.conversations, ...conversations]
      }
      const firstDoc = documents.find((doc) => doc.origin === origin)
      return {
        ...state,
        useMock: action.useMock,
        documents,
        conversations,
        activeDocumentId: firstDoc?.id ?? null,
        activeConversationId: null,
        viewer: { ...state.viewer, page: 1 },
      }
    }
    case 'add-document':
      return {
        ...state,
        documents: [action.document, ...state.documents],
        activeDocumentId:
          action.autoSelect === false
            ? state.activeDocumentId
            : action.document.id,
        activeConversationId:
          action.autoSelect === false
            ? state.activeConversationId
            : null,
        viewer:
          action.autoSelect === false
            ? state.viewer
            : { ...state.viewer, page: 1 },
      }
    case 'update-document':
      return {
        ...state,
        documents: state.documents.map((doc) =>
          doc.id === action.id ? { ...doc, ...action.patch } : doc,
        ),
      }
    case 'remove-document': {
      const documents = state.documents.filter((doc) => doc.id !== action.id)
      const conversations = state.conversations.filter((c) => c.documentId !== action.id)
      const wasActive = state.activeDocumentId === action.id
      const origin: DataOrigin = state.useMock ? 'mock' : 'live'
      return {
        ...state,
        documents,
        conversations,
        activeDocumentId: wasActive
          ? (documents.find((doc) => doc.origin === origin)?.id ?? null)
          : state.activeDocumentId,
        activeConversationId: wasActive ? null : state.activeConversationId,
      }
    }
    case 'select-document':
      if (state.activeDocumentId === action.id) return state
      return {
        ...state,
        activeDocumentId: action.id,
        activeConversationId: null,
        viewer: { ...state.viewer, page: 1 },
      }
    case 'new-chat':
      return { ...state, activeConversationId: null }
    case 'new-conversation':
      return {
        ...state,
        conversations: [action.conversation, ...state.conversations],
        activeConversationId: action.conversation.id,
      }
    case 'select-conversation': {
      const conversation = state.conversations.find((c) => c.id === action.id)
      if (!conversation) return state
      return {
        ...state,
        activeConversationId: conversation.id,
        activeDocumentId: conversation.documentId,
      }
    }
    case 'delete-conversation':
      return {
        ...state,
        conversations: state.conversations.filter((c) => c.id !== action.id),
        activeConversationId:
          state.activeConversationId === action.id ? null : state.activeConversationId,
      }
    case 'append-messages':
      return {
        ...state,
        conversations: updateConversation(state.conversations, action.conversationId, (c) => ({
          ...c,
          title: action.title ?? c.title,
          messages: [...c.messages, ...action.messages],
          updatedAt: Date.now(),
        })),
      }
    case 'update-message':
      return {
        ...state,
        conversations: updateConversation(state.conversations, action.conversationId, (c) => ({
          ...c,
          messages: c.messages.map((message) =>
            message.id === action.id && message.role === 'assistant'
              ? { ...message, ...action.patch }
              : message,
          ),
        })),
      }
    case 'viewer':
      return { ...state, viewer: { ...state.viewer, ...action.patch } }
    case 'jump':
      return {
        ...state,
        pdfPanelOpen: true,
        viewer: {
          ...state.viewer,
          page: action.page,
          highlight: action.highlight,
          jumpToken: state.viewer.jumpToken + 1,
        },
      }
    case 'pdf-panel':
      return { ...state, pdfPanelOpen: action.open }
    default:
      return state
  }
}

const titleFromQuestion = (question: string) => {
  const trimmed = question.trim().replace(/\s+/g, ' ').replace(/[?.!]+$/, '')
  return trimmed.length > 48 ? `${trimmed.slice(0, 46)}…` : trimmed
}

interface ResearchContextValue {
  useMock: boolean
  documents: ResearchDocument[]
  conversations: Conversation[]
  activeDocument: ResearchDocument | null
  activeConversation: Conversation | null
  viewer: ViewerState
  pdfPanelOpen: boolean
  isAnswering: boolean
  setUseMock: (useMock: boolean) => void
  uploadFiles: (files: FileList | File[]) => void
  removeDocument: (id: string) => void
  selectDocument: (id: string) => void
  startNewChat: () => void
  selectConversation: (id: string) => void
  deleteConversation: (id: string) => void
  ask: (question: string) => void
  regenerate: (messageId: string) => void
  jumpToPage: (page: number, highlight?: string) => void
  setPageCount: (documentId: string, pageCount: number) => void
  setViewer: (patch: Partial<ViewerState>) => void
  setPdfPanelOpen: (open: boolean) => void
}

const ResearchContext = createContext<ResearchContextValue | null>(null)

export function ResearchProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, undefined, createInitialState)
  const stateRef = useRef(state)
  stateRef.current = state
  useEffect(() => {
  if (state.useMock) return

  let cancelled = false

  fetch(`${API_URL}/demo/documents`)
    .then(res => {
      if (!res.ok) throw new Error('Could not load papers')
      return res.json()
    })
    .then(async (papers: { document_id: string; filename: string }[]) => {
      if (cancelled) return

      for (const paper of papers) {
        const fileUrl = `/papers/${paper.document_id}.pdf`
        let sizeBytes = 0
        try {
          const head = await fetch(fileUrl, { method: 'HEAD' })
          sizeBytes = Number(head.headers.get('content-length')) || 0
        } catch {}
        if (cancelled) return

        if (stateRef.current.documents.some(
          doc => doc.backendId === paper.document_id
        )) continue

        dispatch({
          type: 'add-document',
          autoSelect: false,
          document: {
            id: paper.document_id,
            backendId: paper.document_id,
            name: paper.filename,
            sizeBytes,
            fileUrl,
            status: 'ready',
            progress: 100,
            uploadedAt: Date.now(),
            origin: 'live',
          },
        })
      }
    })
    .catch(() => toast.error('Could not load preloaded papers'))

  return () => { cancelled = true }
}, [state.useMock])
  const pendingRequests = useRef(new Map<string, AbortController>())

  const origin: DataOrigin = state.useMock ? 'mock' : 'live'
  const documents = useMemo(
    () => state.documents.filter((doc) => doc.origin === origin),
    [state.documents, origin],
  )
  const documentIds = useMemo(() => new Set(documents.map((doc) => doc.id)), [documents])
  const conversations = useMemo(
    () =>
      state.conversations
        .filter((c) => documentIds.has(c.documentId) && c.messages.length > 0)
        .sort((a, b) => b.updatedAt - a.updatedAt),
    [state.conversations, documentIds],
  )
  const activeDocument = documents.find((doc) => doc.id === state.activeDocumentId) ?? null
  const activeConversation =
    state.conversations.find((c) => c.id === state.activeConversationId) ?? null
  const isAnswering =
    activeConversation?.messages.some((m) => m.role === 'assistant' && m.status === 'pending') ??
    false

  const uploadFiles = useCallback((input: FileList | File[]) => {
    const files = Array.from(input)
    for (const file of files) {
      const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
      if (!isPdf) {
        toast.error(`${file.name} isn't a PDF`, { description: 'ResearchIQ only accepts PDF files.' })
        continue
      }
      if (file.size > MAX_UPLOAD_BYTES) {
        toast.error(`${file.name} is too large`, { description: 'The maximum file size is 50 MB.' })
        continue
      }

      const { useMock } = stateRef.current
      const id = uid()
      dispatch({
        type: 'add-document',
        autoSelect: false,
        document: {
          id,
          name: file.name,
          sizeBytes: file.size,
          status: 'uploading',
          progress: 0,
          fileUrl: URL.createObjectURL(file),
          uploadedAt: Date.now(),
          origin: useMock ? 'mock' : 'live',
        },
      })

      getResearchService(useMock)
        .uploadDocument(file, {
          onProgress: (progress) => {
            dispatch({
              type: 'update-document',
              id,
              patch: progress >= 100 ? { progress, status: 'processing' } : { progress },
            })
          },
        })
        .then((result) => {
          dispatch({
            type: 'update-document',
            id,
            patch: {
              status: 'ready',
              progress: 100,
              backendId: result.documentId,
              pageCount: result.pageCount,
            },
          })
          toast.success('Document ready', { description: file.name })
        })
        .catch((error: Error) => {
          dispatch({
            type: 'update-document',
            id,
            patch: { status: 'error', error: error.message || 'Upload failed.' },
          })
        })
    }
  }, [])

  const removeDocument = useCallback((id: string) => {
    const doc = stateRef.current.documents.find((d) => d.id === id)
    if (doc?.fileUrl) URL.revokeObjectURL(doc.fileUrl)
    dispatch({ type: 'remove-document', id })
  }, [])

  const runQuestion = useCallback(
    (conversationId: string, messageId: string, documentId: string, question: string) => {
      const current = stateRef.current
      const doc = current.documents.find((d) => d.id === documentId)
      if (!doc?.backendId) return

      pendingRequests.current.get(messageId)?.abort()
      const controller = new AbortController()
      pendingRequests.current.set(messageId, controller)

      getResearchService(doc.origin === 'mock')
        .askQuestion(doc.backendId, question, controller.signal)
        .then((result) => {
          dispatch({
            type: 'update-message',
            conversationId,
            id: messageId,
            patch: { status: 'done', result, error: undefined },
          })
        })
        .catch((error: Error) => {
          if (error.name === 'AbortError') return
          dispatch({
            type: 'update-message',
            conversationId,
            id: messageId,
            patch: { status: 'error', error: error.message || 'Something went wrong.' },
          })
        })
        .finally(() => pendingRequests.current.delete(messageId))
    },
    [],
  )

  const ask = useCallback(
    (rawQuestion: string) => {
      const question = rawQuestion.trim()
      const current = stateRef.current
      const doc = current.documents.find((d) => d.id === current.activeDocumentId)
      if (!question || !doc || doc.status !== 'ready') return

      let conversationId = current.activeConversationId
      const existing = current.conversations.find((c) => c.id === conversationId)
      const isFresh = !existing || existing.documentId !== doc.id
      if (isFresh) {
        conversationId = uid()
        dispatch({
          type: 'new-conversation',
          conversation: {
            id: conversationId,
            documentId: doc.id,
            title: titleFromQuestion(question),
            messages: [],
            updatedAt: Date.now(),
          },
        })
      }

      const assistantId = uid()
      dispatch({
        type: 'append-messages',
        conversationId: conversationId!,
        title: existing?.messages.length ? undefined : titleFromQuestion(question),
        messages: [
          { id: uid(), role: 'user', content: question, createdAt: Date.now() },
          { id: assistantId, role: 'assistant', question, status: 'pending', createdAt: Date.now() },
        ],
      })
      runQuestion(conversationId!, assistantId, doc.id, question)
    },
    [runQuestion],
  )

  const regenerate = useCallback(
    (messageId: string) => {
      const current = stateRef.current
      const conversation = current.conversations.find((c) =>
        c.messages.some((m) => m.id === messageId),
      )
      const message = conversation?.messages.find((m) => m.id === messageId)
      if (!conversation || message?.role !== 'assistant') return
      dispatch({
        type: 'update-message',
        conversationId: conversation.id,
        id: messageId,
        patch: { status: 'pending', error: undefined, result: undefined },
      })
      runQuestion(conversation.id, messageId, conversation.documentId, message.question)
    },
    [runQuestion],
  )

  const value = useMemo<ResearchContextValue>(
    () => ({
      useMock: state.useMock,
      documents,
      conversations,
      activeDocument,
      activeConversation,
      viewer: state.viewer,
      pdfPanelOpen: state.pdfPanelOpen,
      isAnswering,
      setUseMock: (useMock) => dispatch({ type: 'set-mock', useMock }),
      uploadFiles,
      removeDocument,
      selectDocument: (id) => dispatch({ type: 'select-document', id }),
      startNewChat: () => dispatch({ type: 'new-chat' }),
      selectConversation: (id) => dispatch({ type: 'select-conversation', id }),
      deleteConversation: (id) => dispatch({ type: 'delete-conversation', id }),
      ask,
      regenerate,
      jumpToPage: (page, highlight) => dispatch({ type: 'jump', page, highlight }),
      setPageCount: (id, pageCount) =>
        dispatch({ type: 'update-document', id, patch: { pageCount } }),
      setViewer: (patch) => dispatch({ type: 'viewer', patch }),
      setPdfPanelOpen: (open) => dispatch({ type: 'pdf-panel', open }),
    }),
    [
      state.useMock,
      state.viewer,
      state.pdfPanelOpen,
      documents,
      conversations,
      activeDocument,
      activeConversation,
      isAnswering,
      uploadFiles,
      removeDocument,
      ask,
      regenerate,
    ],
  )

  return <ResearchContext.Provider value={value}>{children}</ResearchContext.Provider>
}

export function useResearch() {
  const context = useContext(ResearchContext)
  if (!context) throw new Error('useResearch must be used within ResearchProvider')
  return context
}
