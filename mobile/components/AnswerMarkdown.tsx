import { useMemo, useState } from 'react';
import {
  Alert,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import * as Clipboard from 'expo-clipboard';
import Markdown, {
  createMarkdownIt,
  type MarkdownStyleMap,
  type RenderRules,
} from '@ronradtke/react-native-markdown-display';

import { colors } from '@/constants/theme';
import type { Citation } from '@/types';

interface AnswerMarkdownProps {
  answer: string;
  citations: Citation[];
  isDark: boolean;
}

function createMarkdownParser(citations: Citation[]) {
  const citationIds = new Set(citations.map((citation) => citation.source_id));
  const parser = createMarkdownIt({ typographer: false });

  parser.inline.ruler.before(
    'link',
    'source_citation',
    (state, silent) => {
      const match = /^\[(S\d+)\]/.exec(state.src.slice(state.pos));
      if (!match || !citationIds.has(match[1])) return false;

      const nextCharacter = state.src[state.pos + match[0].length];
      if (nextCharacter === '(' || nextCharacter === '[') return false;

      if (!silent) {
        state.pushPending();
        const opening = state.push('link_open', 'a', 1);
        opening.attrSet('href', `citation:${match[1]}`);
        const label = state.push('text', '', 0);
        label.content = match[0];
        state.push('link_close', 'a', -1);
      }

      state.pos += match[0].length;
      return true;
    },
  );

  return parser;
}

function createMarkdownStyles(isDark: boolean): MarkdownStyleMap {
  const text = isDark ? '#e2e8f0' : colors.text;
  const heading = isDark ? '#f8fafc' : '#0f172a';
  const muted = isDark ? '#94a3b8' : colors.muted;
  const border = isDark ? '#374151' : colors.border;
  const surface = isDark ? '#1f2937' : colors.surface;
  const soft = isDark ? '#273449' : '#f8fafc';
  const codeBackground = isDark ? '#111827' : '#f1f5f9';

  return {
    body: {
      color: text,
      fontSize: 15,
      lineHeight: 24,
      flexWrap: 'wrap',
    },
    heading1: {
      color: heading,
      fontSize: 23,
      fontWeight: '700',
      lineHeight: 30,
      marginBottom: 8,
      marginTop: 16,
    },
    heading2: {
      color: heading,
      fontSize: 19,
      fontWeight: '700',
      lineHeight: 27,
      marginBottom: 7,
      marginTop: 14,
    },
    heading3: {
      color: heading,
      fontSize: 16,
      fontWeight: '700',
      lineHeight: 24,
      marginBottom: 6,
      marginTop: 12,
    },
    paragraph: {
      marginBottom: 9,
      marginTop: 5,
      flexWrap: 'wrap',
      flexDirection: 'row',
      alignItems: 'flex-start',
    },
    strong: {
      color: heading,
      fontWeight: '700',
    },
    em: {
      fontStyle: 'italic',
    },
    bullet_list: {
      marginVertical: 5,
    },
    ordered_list: {
      marginVertical: 5,
    },
    list_item: {
      marginVertical: 2,
    },
    bullet_list_icon: {
      color: muted,
    },
    ordered_list_icon: {
      color: muted,
    },
    blockquote: {
      backgroundColor: soft,
      borderColor: isDark ? '#4b8065' : '#8db29c',
      borderLeftWidth: 3,
      borderRadius: 5,
      marginVertical: 8,
      paddingHorizontal: 10,
      paddingVertical: 3,
    },
    code_inline: {
      backgroundColor: codeBackground,
      borderRadius: 4,
      color: isDark ? '#c4b5fd' : '#6d28d9',
      fontFamily: 'monospace',
      fontSize: 13,
      paddingHorizontal: 4,
    },
    code_block: {
      backgroundColor: codeBackground,
      borderColor: border,
      borderRadius: 9,
      color: text,
      fontFamily: 'monospace',
      fontSize: 12,
      lineHeight: 19,
      padding: 12,
    },
    fence: {
      borderColor: border,
      borderRadius: 9,
      overflow: 'hidden',
    },
    fence_header: {
      backgroundColor: soft,
      borderBottomColor: border,
    },
    fence_language_label: {
      color: muted,
    },
    fence_copy_text: {
      color: muted,
    },
    fence_code: {
      backgroundColor: codeBackground,
      padding: 12,
    },
    fence_token: {
      color: text,
      fontFamily: 'monospace',
      fontSize: 12,
      lineHeight: 19,
    },
    table: {
      backgroundColor: surface,
      borderColor: border,
      borderRadius: 8,
      borderWidth: StyleSheet.hairlineWidth,
      marginVertical: 8,
      minWidth: 360,
    },
    tr: {
      borderBottomColor: border,
      borderBottomWidth: StyleSheet.hairlineWidth,
      flexDirection: 'row',
    },
    th: {
      backgroundColor: soft,
      flex: 1,
      minWidth: 120,
      padding: 8,
    },
    td: {
      backgroundColor: surface,
      flex: 1,
      minWidth: 120,
      padding: 8,
    },
    hr: {
      backgroundColor: border,
      height: StyleSheet.hairlineWidth,
      marginVertical: 12,
    },
    link: {
      color: isDark ? '#86c5a5' : colors.accent,
      textDecorationLine: 'underline',
    },
    text: {
      color: text,
    },
    textgroup: {
      color: text,
    },
  };
}

export default function AnswerMarkdown({
  answer,
  citations,
  isDark,
}: AnswerMarkdownProps) {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'failed'>(
    'idle',
  );
  const markdownit = useMemo(() => createMarkdownParser(citations), [citations]);
  const markdownStyles = useMemo(
    () => createMarkdownStyles(isDark),
    [isDark],
  );
  const citationById = useMemo(
    () => new Map(citations.map((citation) => [citation.source_id, citation])),
    [citations],
  );

  const rules = useMemo<RenderRules>(
    () => ({
      table: (node, children, _parent, styles) => (
        <ScrollView
          horizontal
          key={node.key}
          nestedScrollEnabled
          showsHorizontalScrollIndicator
        >
          <View style={styles.table}>{children}</View>
        </ScrollView>
      ),
      tr: (node, children, _parent, styles) => (
        <View
          key={node.key}
          style={[
            styles.tr,
            node.index % 2 === 1 && {
              backgroundColor: isDark ? '#273449' : '#f8fafc',
            },
          ]}
        >
          {children}
        </View>
      ),
      link: (node, children, _parent, styles) => {
        const href = node.attributes.href ?? '';
        if (href.startsWith('citation:')) {
          const citation = citationById.get(href.slice('citation:'.length));
          if (citation) {
            return (
              <Text
                accessibilityRole="link"
                key={node.key}
                onPress={() =>
                  Alert.alert(
                    citation.filename,
                    `Source [${citation.source_id}], page ${citation.page_number}.`,
                  )
                }
                style={[
                  styles.link,
                  {
                    backgroundColor: isDark ? '#234537' : colors.accentLight,
                    borderRadius: 4,
                    color: isDark ? '#b7e0c8' : colors.accent,
                    fontSize: 12,
                    fontWeight: '700',
                    overflow: 'hidden',
                    paddingHorizontal: 3,
                  },
                ]}
              >
                {children}
              </Text>
            );
          }
        }

        return (
          <Pressable
            accessibilityRole="link"
            key={node.key}
            onPress={() => void Linking.openURL(href)}
          >
            <Text style={styles.link}>{children}</Text>
          </Pressable>
        );
      },
    }),
    [citationById, isDark],
  );

  async function copyAnswer() {
    try {
      await Clipboard.setStringAsync(answer);
      setCopyState('copied');
    } catch {
      setCopyState('failed');
    }
  }

  return (
    <View>
      <View style={styles.toolbar}>
        <Text style={[styles.label, isDark && styles.darkMuted]}>ANSWER</Text>
        <Pressable
          accessibilityRole="button"
          onPress={() => void copyAnswer()}
          style={styles.copyButton}
        >
          <Text style={[styles.copyText, isDark && styles.darkMuted]}>
            {copyState === 'copied'
              ? 'Copied'
              : copyState === 'failed'
                ? 'Copy failed'
                : 'Copy'}
          </Text>
        </Pressable>
      </View>
      <Markdown
        colorScheme={isDark ? 'dark' : 'light'}
        markdownit={markdownit}
        rules={rules}
        style={markdownStyles}
      >
        {answer}
      </Markdown>
      {citations.length > 0 ? (
        <View
          style={[
            styles.citationList,
            isDark && styles.darkCitationList,
          ]}
        >
          <Text style={[styles.citationHeading, isDark && styles.darkMuted]}>
            SOURCES
          </Text>
          {citations.map((citation) => (
            <Pressable
              accessibilityRole="button"
              key={citation.source_id}
              onPress={() =>
                Alert.alert(
                  citation.filename,
                  `Source [${citation.source_id}], page ${citation.page_number}.`,
                )
              }
              style={styles.citationRow}
            >
              <Text style={styles.citationId}>[{citation.source_id}]</Text>
              <Text
                numberOfLines={2}
                style={[styles.citationName, isDark && styles.darkText]}
              >
                {citation.filename} · p. {citation.page_number}
              </Text>
            </Pressable>
          ))}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  toolbar: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  label: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.9,
  },
  darkMuted: {
    color: '#9ca3af',
  },
  darkText: {
    color: '#e2e8f0',
  },
  copyButton: {
    borderRadius: 7,
    paddingHorizontal: 8,
    paddingVertical: 5,
  },
  copyText: {
    color: colors.muted,
    fontSize: 12,
    fontWeight: '600',
  },
  citationList: {
    borderTopColor: colors.border,
    borderTopWidth: StyleSheet.hairlineWidth,
    marginTop: 8,
    paddingTop: 10,
  },
  darkCitationList: {
    borderTopColor: '#374151',
  },
  citationHeading: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.8,
    marginBottom: 6,
  },
  citationRow: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    gap: 7,
    paddingVertical: 4,
  },
  citationId: {
    backgroundColor: colors.accentLight,
    borderRadius: 5,
    color: colors.accent,
    fontSize: 11,
    fontWeight: '700',
    overflow: 'hidden',
    paddingHorizontal: 5,
    paddingVertical: 2,
  },
  citationName: {
    color: colors.accent,
    flex: 1,
    fontSize: 12,
    lineHeight: 18,
  },
});
