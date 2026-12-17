import { call } from "@/common/api/core";
import { buildChart, cancelChatStream, isChatConversationLoading, isScalarResultData } from "@/modules/chat/composables/useChatApi";
import type { ChatMessage, Conversation } from "@/modules/chat/types";
import { normalizeTrace } from "@/modules/chat/utils/trace";
import { isChatChartType } from "@/modules/chat/utils/chartType";
import { mapReportMetadata } from "@/modules/chat/utils/report";
import { computed, ref } from "vue";

const STORAGE_PREFIX = "adito_chat_history";
let localConversationSeq = 0;

function createWelcomeMessage(): ChatMessage {
  return {
    id: "welcome",
    type: "ai",
    text: "Olá! Sou o Adito, seu assistente para consultar os dados de pesquisa e extensão do IFES Campus Serra. Como posso ajudar você hoje?",
    timestamp: new Date().toISOString(),
  };
}

export function createConversation(): Conversation {
  const now = new Date().toISOString();
  localConversationSeq += 1;
  return {
    id: `local-${Date.now()}-${localConversationSeq}`,
    title: "Nova Conversa",
    isPinned: false,
    contextoId: null,
    messages: [createWelcomeMessage()],
    createdAt: now,
    updatedAt: now,
  };
}

export function mapBackendMessage(message: any): ChatMessage {
  const metadata = message.metadata || {};
  if (message.role !== "user" && metadata.type === "report") {
    // Relatório: só a definição vem do núcleo; loadRows() busca as linhas de cada seção.
    return {
      id: String(message.id),
      type: "ai",
      text: "",
      timestamp: message.created_at,
      report: mapReportMetadata(metadata, message.created_at),
    };
  }
  // O histórico não guarda linhas; loadRows() reexecuta o SQL no dados.db.
  const table: Array<Record<string, any>> = [];
  const isScalarResult = false;

  return {
    id: String(message.id),
    type: message.role === "user" ? "user" : "ai",
    text:
      message.role === "user"
        ? message.content
        : metadata.type === "fallback"
          ? ""
          : message.content,
    timestamp: message.created_at,
    sql: metadata.sql,
    table,
    chart: null,
    isScalarResult,
    needsRows: message.role !== "user" && !!metadata.sql,
    isFallback: metadata.type === "fallback",
    isChat: metadata.type === "chat",
    fallbackScore: metadata.score,
    fallbackMessage: metadata.message,
    explanation: metadata.explanation,
    suggestions: metadata.suggestions,
    related_attributes: metadata.related_attributes,
    fieldFormats: metadata.field_formats,
    caveats: Array.isArray(metadata.caveats) ? metadata.caveats.filter((c: unknown): c is string => typeof c === 'string' && c.trim().length > 0) : [],
    trace: normalizeTrace(metadata.trace),
    suggestedChartType: isChatChartType(metadata.chart_type) ? metadata.chart_type : undefined,
  };
}

function mapBackendConversation(conversation: any): Conversation {
  return {
    id: String(conversation.id),
    title: conversation.title || "Nova Conversa",
    isPinned: Boolean(conversation.is_pinned),
    contextoId: conversation.contexto ? String(conversation.contexto) : null,
    messages: [
      createWelcomeMessage(),
      ...(conversation.messages || []).map(mapBackendMessage),
    ],
    createdAt: conversation.createdAt || conversation.created_at,
    updatedAt:
      conversation.updatedAt ||
      conversation.updated_at ||
      conversation.created_at,
  };
}

function clearLegacyChatStorage() {
  for (let index = localStorage.length - 1; index >= 0; index -= 1) {
    const key = localStorage.key(index);
    if (key?.startsWith(`${STORAGE_PREFIX}:`)) {
      localStorage.removeItem(key);
    }
  }
}

// Estado compartilhado no módulo: sobrevive à troca de rota (ex.: Chat → Dashboard → Chat)
// mantendo rascunhos e streams em segundo plano intactos.
const conversations = ref<Conversation[]>([]);
const currentConvId = ref<string | null>(null);
const drafts = ref<Record<string, string>>({});
const focusInputSeq = ref(0);
const pendingInputFocus = ref(false);
let hasInitialized = false;
// Conversa local vazia aberta explicitamente (ex.: botão "Nova conversa" ou "Perguntar no Chat" / ?novo=1):
// não deve ser descartada caso um syncFromBackend() em voo resolva antes da 1ª mensagem.
let requestedEmptyLocalId: string | null = null;

function isEmptyLocalConversation(conversation: Conversation): boolean {
  return (
    conversation.id.startsWith("local-") &&
    conversation.messages.length <= 1 &&
    !isChatConversationLoading(conversation.id)
  );
}

function resetToEmptyConversation() {
  const initial = createConversation();
  conversations.value = [initial];
  currentConvId.value = initial.id;
}

export function resetChatHistoryForTests() {
  hasInitialized = false;
  localConversationSeq = 0;
  requestedEmptyLocalId = null;
  conversations.value = [];
  currentConvId.value = null;
  drafts.value = {};
  focusInputSeq.value = 0;
  pendingInputFocus.value = false;
}

export function useChatHistory() {
  clearLegacyChatStorage();

  const updateMessage = (convId: string, messageId: string, patch: Partial<ChatMessage>) => {
    conversations.value = conversations.value.map((conversation) =>
      conversation.id !== convId
        ? conversation
        : {
            ...conversation,
            messages: conversation.messages.map((message) =>
              message.id === messageId ? { ...message, ...patch } : message,
            ),
          },
    );
  };

  /** Reexecuta o SQL de cada seção de um relatório (números sempre atuais; uma seção com erro não derruba as outras). */
  const loadReportRows = async (convId: string, message: ChatMessage) => {
    if (!message.report) return;
    try {
      const data = await call("chat.report_rows", { id: message.id });
      const results: Array<{ data?: any[]; error?: string | null }> = data?.sections || [];
      updateMessage(convId, message.id, {
        report: {
          ...message.report,
          loaded: true,
          sections: message.report.sections.map((section, index) => ({
            ...section,
            data: results[index]?.data || [],
            error: results[index]?.error || null,
          })),
        },
      });
    } catch {
      updateMessage(convId, message.id, {
        report: {
          ...message.report,
          loaded: true,
          sections: message.report.sections.map((section) => ({ ...section, data: [], error: "falha ao carregar" })),
        },
      });
    }
  };

  /** Reexecuta todos os relatórios da conversa (ex.: o dados.db foi atualizado em segundo plano). */
  const reloadReports = async (convId: string | null) => {
    const conversation = conversations.value.find((c) => c.id === convId);
    if (!conversation || !convId || convId.startsWith("local-")) return;
    await Promise.all(
      conversation.messages.filter((m) => m.report).map((m) => loadReportRows(convId, m)),
    );
  };

  /** Recarrega as linhas das respostas da conversa aberta (o histórico só guarda o SQL). */
  const loadRows = async (convId: string | null) => {
    const conversation = conversations.value.find((c) => c.id === convId);
    if (!conversation || convId?.startsWith("local-")) return;

    await Promise.all(
      conversation.messages
        .filter((m) => m.report && !m.report.loaded)
        .map((m) => loadReportRows(convId!, m)),
    );

    const pending = conversation.messages.filter((m) => m.needsRows);
    await Promise.all(
      pending.map(async (message) => {
        try {
          const data = await call("chat.message_rows", { id: message.id });
          const rows = data.data || [];
          const isScalarResult = isScalarResultData(rows);
          updateMessage(convId!, message.id, {
            needsRows: false,
            table: rows,
            isScalarResult,
            chart: isScalarResult ? null : buildChart(rows),
          });
        } catch (error: any) {
          const detail = error?.response?.data?.message || "os dados mudaram; refaça a pergunta";
          updateMessage(convId!, message.id, {
            needsRows: false,
            text: `${message.text}\n\n_Não foi possível recarregar os dados: ${detail}._`,
          });
        }
      }),
    );
  };

  const syncFromBackend = async () => {
    try {
      const data = await call("chat.conversations.list");
      if (!Array.isArray(data)) return;

      // Preserva conversas com stream ativo, locais já interagidas, com rascunho digitado, local vazia aberta explicitamente ou com aviso efêmero de interrupção.
      const preserved = conversations.value.filter(
        (c) =>
          isChatConversationLoading(c.id)
          || (
            c.id.startsWith("local-")
            && (c.messages.length > 1 || c.id === requestedEmptyLocalId || Boolean(drafts.value[c.id]?.trim()))
          )
          || c.messages.some((m) => m.interrupted),
      );

      if (data.length === 0) {
        if (preserved.length > 0) {
          conversations.value = preserved;
          if (!currentConvId.value || !preserved.some((c) => c.id === currentConvId.value)) {
            currentConvId.value = preserved[0].id;
          }
          return;
        }
        resetToEmptyConversation();
        return;
      }

      const remote = data.map(mapBackendConversation);
      const preservedIds = new Set(preserved.map((c) => c.id));
      const merged = [...preserved, ...remote.filter((c) => !preservedIds.has(c.id))];
      conversations.value = merged;

      const keepCurrent = currentConvId.value && preservedIds.has(currentConvId.value);
      if (!keepCurrent) {
        currentConvId.value = merged[0]?.id || null;
      }
      loadRows(currentConvId.value);
    } catch {
      // Mantem fallback local quando o backend esta offline.
    }
  };

  if (!hasInitialized) {
    hasInitialized = true;
    resetToEmptyConversation();
    syncFromBackend();
  } else if (conversations.value.length === 0) {
    resetToEmptyConversation();
  }

  const getDraft = (convId: string | null | undefined): string => {
    if (!convId) return "";
    return drafts.value[convId] ?? "";
  };

  const setDraft = (convId: string | null | undefined, value: string) => {
    if (!convId) return;
    if (!value) {
      if (convId in drafts.value) {
        const { [convId]: _removed, ...rest } = drafts.value;
        drafts.value = rest;
      }
      return;
    }
    if (drafts.value[convId] === value) return;
    drafts.value = { ...drafts.value, [convId]: value };
  };

  const consumeInputFocus = () => {
    pendingInputFocus.value = false;
  };

  const handleNewConversation = () => {
    const existingEmpty = conversations.value.find(isEmptyLocalConversation);
    if (existingEmpty) {
      requestedEmptyLocalId = existingEmpty.id;
      currentConvId.value = existingEmpty.id;
      pendingInputFocus.value = true;
      focusInputSeq.value += 1;
      return;
    }
    const newConversation = createConversation();
    requestedEmptyLocalId = newConversation.id;
    conversations.value = [newConversation, ...conversations.value];
    currentConvId.value = newConversation.id;
    pendingInputFocus.value = true;
    focusInputSeq.value += 1;
  };

  /** Garante foco em uma conversa local limpa, reutilizando uma vazia já aberta e protegendo-a contra syncFromBackend() em voo. */
  const ensureFreshConversation = () => {
    handleNewConversation();
  };

  const handleDeleteConversation = async (id: string) => {
    // Cancela qualquer stream em andamento dessa conversa antes de removê-la.
    cancelChatStream(id);
    if (requestedEmptyLocalId === id) requestedEmptyLocalId = null;
    setDraft(id, "");
    if (!id.startsWith("local-")) {
      await call("chat.conversations.delete", { id });
    }
    const updated = conversations.value.filter((c) => c.id !== id);
    if (updated.length === 0) {
      const next = createConversation();
      conversations.value = [next];
      currentConvId.value = next.id;
      return;
    }

    conversations.value = updated;
    if (currentConvId.value === id) {
      currentConvId.value = updated[0].id;
    }
  };

  const handleRenameConversation = async (id: string, nextTitle: string) => {
    const trimmed = nextTitle.trim().slice(0, 255);
    if (!trimmed) return;
    const target = conversations.value.find((c) => c.id === id);
    if (!target || target.title === trimmed) return;

    const previousTitle = target.title;
    conversations.value = conversations.value.map((c) =>
      c.id === id ? { ...c, title: trimmed } : c,
    );

    if (!id.startsWith("local-")) {
      try {
        await call("chat.conversations.update", { id, title: trimmed });
      } catch (error) {
        conversations.value = conversations.value.map((c) =>
          c.id === id ? { ...c, title: previousTitle } : c,
        );
        throw error;
      }
    }
  };

  const handleTogglePinConversation = async (id: string) => {
    const target = conversations.value.find((c) => c.id === id);
    if (!target) return;

    const previousPinned = Boolean(target.isPinned);
    const nextPinned = !previousPinned;
    conversations.value = conversations.value.map((c) =>
      c.id === id ? { ...c, isPinned: nextPinned } : c,
    );

    if (!id.startsWith("local-")) {
      try {
        await call("chat.conversations.update", { id, is_pinned: nextPinned });
      } catch (error) {
        conversations.value = conversations.value.map((c) =>
          c.id === id ? { ...c, isPinned: previousPinned } : c,
        );
        throw error;
      }
    }
  };

  const updateConversationById = (
    convId: string,
    updater: (conversation: Conversation) => Conversation,
  ) => {
    conversations.value = conversations.value.map((conversation) => {
      if (conversation.id !== convId) return conversation;
      return updater(conversation);
    });
  };

  const updateCurrentConversation = (
    updater: (conversation: Conversation) => Conversation,
  ) => {
    if (!currentConvId.value) return;
    updateConversationById(currentConvId.value, updater);
  };

  const replaceConversationId = (oldId: string, newId: string) => {
    if (!oldId || !newId || oldId === newId) return;
    if (requestedEmptyLocalId === oldId) requestedEmptyLocalId = null;
    if (oldId in drafts.value) {
      const oldDraft = drafts.value[oldId];
      const { [oldId]: _removed, ...rest } = drafts.value;
      drafts.value = newId in rest ? rest : { ...rest, [newId]: oldDraft };
    }
    // Remove eventual cópia já vinda de syncFromBackend() com id === newId para evitar chaves duplicadas.
    conversations.value = conversations.value
      .filter((conversation) => conversation.id !== newId)
      .map((conversation) =>
        conversation.id === oldId ? { ...conversation, id: newId } : conversation,
      );
    if (currentConvId.value === oldId) currentConvId.value = newId;
  };

  const setCurrentConvId = (id: string) => {
    if (requestedEmptyLocalId && id !== requestedEmptyLocalId) {
      requestedEmptyLocalId = null;
    }
    currentConvId.value = id;
    loadRows(id);
  };

  const setConversationContexto = (convId: string, contextoId: string | null) => {
    conversations.value = conversations.value.map((conversation) =>
      conversation.id === convId ? { ...conversation, contextoId } : conversation,
    );
  };

  const currentConversation = computed(
    () =>
      conversations.value.find((c) => c.id === currentConvId.value) ||
      conversations.value[0],
  );

  /** Grava o relatório no núcleo (mensagem da conversa) e carrega as linhas das seções. Não chama LLM. */
  const createReport = async (
    convId: string,
    title: string,
    sections: Array<{ message_id: string; title: string; chart_type?: string | null }>,
  ): Promise<ChatMessage> => {
    const created = await call("chat.reports.create", { conversation_id: convId, title, sections });
    const message = mapBackendMessage(created);
    updateConversationById(convId, (conversation) => ({
      ...conversation,
      messages: [...conversation.messages, message],
      updatedAt: message.timestamp || new Date().toISOString(),
    }));
    await loadReportRows(convId, message);
    return message;
  };

  return {
    conversations,
    currentConvId,
    drafts,
    focusInputSeq,
    pendingInputFocus,
    consumeInputFocus,
    getDraft,
    setDraft,
    createReport,
    reloadReports,
    setCurrentConvId,
    handleNewConversation,
    ensureFreshConversation,
    handleDeleteConversation,
    handleRenameConversation,
    handleTogglePinConversation,
    updateConversationById,
    updateCurrentConversation,
    replaceConversationId,
    setConversationContexto,
    currentConversation,
    syncFromBackend,
  };
}
