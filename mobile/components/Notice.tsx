import { StyleSheet, Text, View } from 'react-native';

import { colors } from '@/constants/theme';

interface NoticeProps {
  message: string;
  kind?: 'error' | 'info';
}

export function Notice({ message, kind = 'error' }: NoticeProps) {
  return (
    <View style={[styles.container, kind === 'error' && styles.error]}>
      <Text style={[styles.text, kind === 'error' && styles.errorText]}>
        {message}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: colors.notice,
    borderRadius: 12,
    marginBottom: 16,
    padding: 12,
  },
  error: {
    backgroundColor: colors.dangerLight,
  },
  text: {
    color: colors.text,
    fontSize: 14,
    lineHeight: 20,
  },
  errorText: {
    color: colors.danger,
  },
});
