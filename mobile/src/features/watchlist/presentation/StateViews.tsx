import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { Button } from './Button';
import { colors } from './theme';

export function LoadingView({ label }: { label: string }) {
  return (
    <View style={styles.center}>
      <ActivityIndicator color={colors.accent} />
      <Text style={styles.detail}>{label}</Text>
    </View>
  );
}

export function EmptyView({ title, detail }: { title: string; detail: string }) {
  return (
    <View style={styles.center}>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.detail}>{detail}</Text>
    </View>
  );
}

export function ErrorView({
  title,
  message,
  onRetry,
}: {
  title: string;
  message: string;
  onRetry: () => void;
}) {
  return (
    <View style={styles.center}>
      <View role="alert" style={styles.errorBox}>
        <Text style={[styles.title, styles.errorText]}>{title}</Text>
        <Text style={styles.detail}>{message}</Text>
        <Button label="Try again" tone="primary" onPress={onRetry} />
      </View>
    </View>
  );
}

/** For a problem with one action, or a failed refresh above content that still shows. */
export function ErrorNote({ message }: { message: string }) {
  return (
    <Text role="alert" style={styles.note}>
      {message}
    </Text>
  );
}

/** Some data is missing, but everything we do have is still on screen. */
export function PartialDataNote({ message }: { message: string }) {
  return (
    <Text role="status" style={[styles.note, styles.warning]}>
      {message}
    </Text>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 8 },
  title: { fontSize: 18, fontWeight: '600', color: colors.text, textAlign: 'center' },
  detail: { fontSize: 15, color: colors.muted, textAlign: 'center' },
  errorBox: {
    backgroundColor: colors.dangerSurface,
    borderRadius: 12,
    padding: 20,
    gap: 12,
    maxWidth: 420,
  },
  errorText: { color: colors.danger },
  note: {
    backgroundColor: colors.dangerSurface,
    color: colors.danger,
    borderRadius: 8,
    padding: 10,
    fontSize: 14,
    overflow: 'hidden',
    flexShrink: 0, // a long list below must not squeeze the message
  },
  warning: { backgroundColor: colors.warningSurface, color: colors.warning },
});
