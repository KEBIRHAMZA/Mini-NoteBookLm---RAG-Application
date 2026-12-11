import { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Modal,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { router } from 'expo-router';

import { AppButton } from '@/components/AppButton';
import { Notice } from '@/components/Notice';
import { colors } from '@/constants/theme';
import {
  createNotebook,
  deleteNotebook,
  getErrorMessage,
  listNotebooks,
  renameNotebook,
} from '@/lib/api';
import type { Notebook } from '@/types';

export default function NotebookListScreen() {
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [modalVisible, setModalVisible] = useState(false);
  const [editingNotebook, setEditingNotebook] = useState<Notebook | null>(null);
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);

  const loadNotebooks = useCallback(async () => {
    try {
      const result = await listNotebooks();
      setError('');
      setNotebooks(result);
    } catch (loadError) {
      setError(getErrorMessage(loadError));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    listNotebooks()
      .then((result) => {
        if (active) setNotebooks(result);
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
  }, []);

  const startCreate = () => {
    setEditingNotebook(null);
    setName('');
    setModalVisible(true);
  };

  const startRename = (notebook: Notebook) => {
    setEditingNotebook(notebook);
    setName(notebook.name);
    setModalVisible(true);
  };

  const saveNotebook = async () => {
    const trimmedName = name.trim();
    if (!trimmedName) {
      setError('Enter a name for this notebook.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      if (editingNotebook) {
        await renameNotebook(editingNotebook.notebook_id, trimmedName);
      } else {
        await createNotebook(trimmedName);
      }
      setModalVisible(false);
      await loadNotebooks();
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = (notebook: Notebook) => {
    Alert.alert(
      'Delete notebook?',
      `This will permanently delete "${notebook.name}" and its sources.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: () => {
            void (async () => {
              try {
                await deleteNotebook(notebook.notebook_id);
                await loadNotebooks();
              } catch (deleteError) {
                setError(getErrorMessage(deleteError));
              }
            })();
          },
        },
      ],
    );
  };

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              void loadNotebooks();
            }}
            tintColor={colors.accent}
          />
        }
      >
        <View style={styles.header}>
          <View style={styles.brand}>
            <Text style={styles.eyebrow}>YOUR STUDY SPACE</Text>
            <Text style={styles.title}>Notebooks</Text>
          </View>
          <Text style={styles.subtitle}>
            Keep course material together and ask questions grounded in your
            sources.
          </Text>
        </View>

        {error ? <Notice message={error} /> : null}
        <AppButton label="＋  New notebook" onPress={startCreate} />

        <View style={styles.sectionHeading}>
          <Text style={styles.sectionTitle}>Your library</Text>
          <Text style={styles.count}>{notebooks.length}</Text>
        </View>

        {loading ? (
          <ActivityIndicator
            color={colors.accent}
            size="large"
            style={styles.loader}
          />
        ) : notebooks.length === 0 ? (
          <View style={styles.emptyCard}>
            <Text style={styles.emptyTitle}>Start with a notebook</Text>
            <Text style={styles.emptyText}>
              Create one for a course, then add lecture notes or readings as
              PDFs.
            </Text>
          </View>
        ) : (
          notebooks.map((notebook) => (
            <View key={notebook.notebook_id} style={styles.notebookCard}>
              <Pressable
                accessibilityRole="button"
                onPress={() =>
                  router.push({
                    pathname: '/notebooks/[notebookId]',
                    params: { notebookId: notebook.notebook_id },
                  })
                }
                style={styles.notebookMain}
              >
                <View style={styles.notebookIcon}>
                  <Text style={styles.notebookIconText}>N</Text>
                </View>
                <View style={styles.notebookDetails}>
                  <Text style={styles.notebookName}>{notebook.name}</Text>
                  <Text style={styles.notebookDate}>
                    Updated {new Date(notebook.updated_at).toLocaleDateString()}
                  </Text>
                </View>
                <Text style={styles.chevron}>›</Text>
              </Pressable>
              <View style={styles.actions}>
                <Pressable
                  accessibilityRole="button"
                  onPress={() => startRename(notebook)}
                  style={styles.actionButton}
                >
                  <Text style={styles.actionText}>Rename</Text>
                </Pressable>
                <Pressable
                  accessibilityRole="button"
                  onPress={() => confirmDelete(notebook)}
                  style={[styles.actionButton, styles.deleteAction]}
                >
                  <Text style={[styles.actionText, styles.deleteText]}>
                    Delete
                  </Text>
                </Pressable>
              </View>
            </View>
          ))
        )}
      </ScrollView>

      <Modal
        animationType="fade"
        transparent
        visible={modalVisible}
        onRequestClose={() => setModalVisible(false)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>
              {editingNotebook ? 'Rename notebook' : 'Create notebook'}
            </Text>
            <TextInput
              autoFocus
              maxLength={80}
              onChangeText={setName}
              onSubmitEditing={() => void saveNotebook()}
              placeholder="e.g. Biology 201"
              placeholderTextColor={colors.muted}
              returnKeyType="done"
              style={styles.input}
              value={name}
            />
            <View style={styles.modalActions}>
              <View style={styles.modalAction}>
                <AppButton
                  label="Cancel"
                  onPress={() => setModalVisible(false)}
                  secondary
                />
              </View>
              <View style={styles.modalAction}>
                <AppButton
                  label={editingNotebook ? 'Save' : 'Create'}
                  onPress={() => void saveNotebook()}
                  loading={saving}
                />
              </View>
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.background,
  },
  content: {
    paddingHorizontal: 20,
    paddingTop: 64,
    paddingBottom: 40,
  },
  header: {
    marginBottom: 25,
  },
  brand: {
    marginBottom: 9,
  },
  eyebrow: {
    color: colors.accent,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 1.4,
  },
  title: {
    color: colors.text,
    fontSize: 32,
    fontWeight: '700',
    marginTop: 5,
  },
  subtitle: {
    color: colors.muted,
    fontSize: 15,
    lineHeight: 22,
  },
  sectionHeading: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 9,
    marginTop: 30,
    marginBottom: 13,
  },
  sectionTitle: {
    color: colors.text,
    fontSize: 17,
    fontWeight: '700',
  },
  count: {
    color: colors.muted,
    fontSize: 13,
  },
  loader: {
    marginTop: 40,
  },
  emptyCard: {
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 17,
    borderWidth: 1,
    marginTop: 4,
    padding: 25,
  },
  emptyTitle: {
    color: colors.text,
    fontSize: 17,
    fontWeight: '700',
    marginBottom: 7,
  },
  emptyText: {
    color: colors.muted,
    fontSize: 14,
    lineHeight: 21,
    textAlign: 'center',
  },
  notebookCard: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 16,
    borderWidth: 1,
    marginBottom: 12,
    padding: 14,
  },
  notebookMain: {
    alignItems: 'center',
    flexDirection: 'row',
    minHeight: 54,
  },
  notebookIcon: {
    alignItems: 'center',
    backgroundColor: colors.accentLight,
    borderRadius: 12,
    height: 42,
    justifyContent: 'center',
    marginRight: 12,
    width: 42,
  },
  notebookIconText: {
    color: colors.accent,
    fontSize: 18,
    fontWeight: '700',
  },
  notebookDetails: {
    flex: 1,
  },
  notebookName: {
    color: colors.text,
    fontSize: 16,
    fontWeight: '600',
  },
  notebookDate: {
    color: colors.muted,
    fontSize: 12,
    marginTop: 5,
  },
  chevron: {
    color: colors.muted,
    fontSize: 26,
    marginLeft: 8,
  },
  actions: {
    borderTopColor: colors.border,
    borderTopWidth: StyleSheet.hairlineWidth,
    flexDirection: 'row',
    justifyContent: 'flex-end',
    marginTop: 10,
    paddingTop: 10,
  },
  actionButton: {
    borderRadius: 9,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  deleteAction: {
    marginLeft: 6,
  },
  actionText: {
    color: colors.accent,
    fontSize: 13,
    fontWeight: '600',
  },
  deleteText: {
    color: colors.danger,
  },
  modalBackdrop: {
    alignItems: 'center',
    backgroundColor: 'rgba(15, 23, 42, 0.4)',
    flex: 1,
    justifyContent: 'center',
    padding: 20,
  },
  modalCard: {
    backgroundColor: colors.surface,
    borderRadius: 20,
    padding: 22,
    width: '100%',
  },
  modalTitle: {
    color: colors.text,
    fontSize: 20,
    fontWeight: '700',
    marginBottom: 17,
  },
  input: {
    borderColor: colors.border,
    borderRadius: 12,
    borderWidth: 1,
    color: colors.text,
    fontSize: 16,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  modalActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 18,
  },
  modalAction: {
    flex: 1,
  },
});
