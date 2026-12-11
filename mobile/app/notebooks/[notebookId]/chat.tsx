import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
} from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';

import { Notice } from '@/components/Notice';
import AnswerMarkdown from '@/components/AnswerMarkdown';
import { colors } from '@/constants/theme';
import { askQuestion, getChatHistory, getErrorMessage } from '@/lib/api';
import type { ChatTurn } from '@/types';

export default function ChatScreen() {
  const { notebookId } = useLocalSearchParams<{ notebookId: string }>();
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const isDark = useColorScheme() === 'dark';

  useEffect(() => {
    let active = true;
    getChatHistory(notebookId)
      .then((history) => {
        if (active) setTurns(history);
      })
      .catch((loadError: unknown) => {
        if (active) setError(getErrorMessage(loadError));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [notebookId]);

  const sendQuestion = async () => {
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion || sending) return;

    setSending(true);
    setError('');
    setQuestion('');
    try {
      const turn = await askQuestion(notebookId, trimmedQuestion);
      setTurns((current) => [...current, turn]);
    } catch (sendError) {
      setQuestion(trimmedQuestion);
      setError(getErrorMessage(sendError));
    } finally {
      setSending(false);
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      style={[styles.screen, isDark && styles.darkScreen]}
    >
      <View style={[styles.header, isDark && styles.darkHeader]}>
        <Pressable
          accessibilityRole="button"
          onPress={() => router.back()}
          style={styles.back}
        >
          <Text style={[styles.backText, isDark && styles.darkBackText]}>
            ‹
          </Text>
        </Pressable>
        <View style={styles.headerCopy}>
          <Text style={[styles.title, isDark && styles.darkText]}>
            Study chat
          </Text>
          <Text style={[styles.subtitle, isDark && styles.darkMuted]}>
            Answers use this notebook&apos;s sources
          </Text>
        </View>
      </View>

      {error ? (
        <View style={styles.errorWrap}>
          <Notice message={error} />
        </View>
      ) : null}

      <ScrollView
        contentContainerStyle={[
          styles.conversation,
          turns.length === 0 && styles.emptyConversation,
        ]}
        keyboardShouldPersistTaps="handled"
      >
        {loading ? (
          <ActivityIndicator color={colors.accent} size="large" />
        ) : turns.length === 0 ? (
          <View style={styles.emptyCard}>
            <View style={styles.sparkle}>
              <Text style={styles.sparkleText}>✦</Text>
            </View>
            <Text style={styles.emptyTitle}>Ask about your course</Text>
            <Text style={styles.emptyText}>
              Answers are based only on the PDFs in this notebook. Sources and
              page numbers appear with each answer.
            </Text>
          </View>
        ) : (
          turns.map((turn) => (
            <View key={turn.turn_id} style={styles.turn}>
              <View style={styles.questionBubble}>
                <Text style={styles.questionLabel}>YOU</Text>
                <Text style={styles.questionText}>{turn.question}</Text>
              </View>
              <View style={[styles.answerCard, isDark && styles.darkCard]}>
                <AnswerMarkdown
                  answer={turn.answer}
                  citations={turn.citations}
                  isDark={isDark}
                />
              </View>
            </View>
          ))
        )}
        {sending ? (
          <View style={styles.pending}>
            <ActivityIndicator color={colors.accent} />
            <Text style={styles.pendingText}>Searching your sources…</Text>
          </View>
        ) : null}
      </ScrollView>

      <View style={[styles.composer, isDark && styles.darkHeader]}>
        <TextInput
          editable={!sending}
          maxLength={2000}
          multiline
          onChangeText={setQuestion}
          onSubmitEditing={() => void sendQuestion()}
          placeholder="Ask a question about your sources..."
          placeholderTextColor={colors.muted}
          returnKeyType="send"
          style={[styles.input, isDark && styles.darkInput]}
          value={question}
        />
        <Pressable
          accessibilityLabel="Send question"
          accessibilityRole="button"
          disabled={!question.trim() || sending}
          onPress={() => void sendQuestion()}
          style={[
            styles.sendButton,
            (!question.trim() || sending) && styles.sendDisabled,
          ]}
        >
          <Text style={styles.sendText}>↑</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  screen: {
    backgroundColor: colors.background,
    flex: 1,
  },
  darkScreen: {
    backgroundColor: '#111827',
  },
  header: {
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderBottomColor: colors.border,
    borderBottomWidth: 1,
    flexDirection: 'row',
    paddingHorizontal: 16,
    paddingTop: Platform.OS === 'ios' ? 54 : 40,
    paddingBottom: 14,
  },
  darkHeader: {
    backgroundColor: '#1f2937',
    borderBottomColor: '#374151',
    borderTopColor: '#374151',
  },
  back: {
    alignItems: 'center',
    height: 42,
    justifyContent: 'center',
    marginRight: 10,
    width: 34,
  },
  backText: {
    color: colors.accent,
    fontSize: 32,
    lineHeight: 34,
  },
  darkBackText: {
    color: '#86c5a5',
  },
  headerCopy: {
    flex: 1,
  },
  title: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '700',
  },
  subtitle: {
    color: colors.muted,
    fontSize: 12,
    marginTop: 3,
  },
  darkText: {
    color: '#f8fafc',
  },
  darkMuted: {
    color: '#9ca3af',
  },
  errorWrap: {
    paddingHorizontal: 16,
    paddingTop: 12,
  },
  conversation: {
    flexGrow: 1,
    padding: 16,
    paddingBottom: 24,
  },
  emptyConversation: {
    justifyContent: 'center',
  },
  emptyCard: {
    alignItems: 'center',
    alignSelf: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 20,
    borderWidth: 1,
    maxWidth: 420,
    padding: 24,
  },
  sparkle: {
    alignItems: 'center',
    backgroundColor: colors.accentLight,
    borderRadius: 18,
    height: 44,
    justifyContent: 'center',
    marginBottom: 14,
    width: 44,
  },
  sparkleText: {
    color: colors.accent,
    fontSize: 23,
  },
  emptyTitle: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '700',
    marginBottom: 7,
  },
  emptyText: {
    color: colors.muted,
    fontSize: 14,
    lineHeight: 21,
    textAlign: 'center',
  },
  turn: {
    marginBottom: 18,
  },
  questionBubble: {
    alignSelf: 'flex-end',
    backgroundColor: colors.accentLight,
    borderRadius: 16,
    marginBottom: 10,
    maxWidth: '90%',
    paddingHorizontal: 15,
    paddingVertical: 12,
  },
  questionLabel: {
    color: colors.accent,
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.8,
    marginBottom: 5,
  },
  questionText: {
    color: colors.text,
    fontSize: 15,
    lineHeight: 21,
  },
  answerCard: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 16,
    borderWidth: 1,
    padding: 15,
  },
  darkCard: {
    backgroundColor: '#1f2937',
    borderColor: '#374151',
  },
  pending: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 9,
    paddingVertical: 10,
  },
  pendingText: {
    color: colors.muted,
    fontSize: 13,
  },
  composer: {
    alignItems: 'flex-end',
    backgroundColor: colors.surface,
    borderTopColor: colors.border,
    borderTopWidth: 1,
    flexDirection: 'row',
    gap: 9,
    paddingHorizontal: 14,
    paddingTop: 11,
    paddingBottom: Platform.OS === 'ios' ? 24 : 12,
  },
  darkInput: {
    backgroundColor: '#111827',
    borderColor: '#374151',
    color: '#e2e8f0',
  },
  input: {
    backgroundColor: colors.background,
    borderColor: colors.border,
    borderRadius: 15,
    borderWidth: 1,
    color: colors.text,
    flex: 1,
    fontSize: 15,
    maxHeight: 120,
    minHeight: 46,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  sendButton: {
    alignItems: 'center',
    backgroundColor: colors.accent,
    borderRadius: 14,
    height: 46,
    justifyContent: 'center',
    width: 46,
  },
  sendDisabled: {
    opacity: 0.5,
  },
  sendText: {
    color: colors.surface,
    fontSize: 24,
    fontWeight: '700',
    lineHeight: 27,
  },
});
