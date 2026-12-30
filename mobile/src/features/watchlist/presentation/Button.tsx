import { Pressable, StyleSheet, Text } from 'react-native';

import { colors } from './theme';

type Props = {
  label: string;
  onPress: () => void;
  /** What a screen reader says, when the visible label alone is not enough. */
  accessibilityLabel?: string;
  tone?: 'primary' | 'plain' | 'danger';
  disabled?: boolean;
};

export function Button({
  label,
  onPress,
  accessibilityLabel = label,
  tone = 'plain',
  disabled = false,
}: Props) {
  const isFilled = tone !== 'plain';
  return (
    <Pressable
      role="button"
      accessibilityLabel={accessibilityLabel}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        tone === 'primary' && { backgroundColor: colors.accent },
        tone === 'danger' && { backgroundColor: colors.danger },
        (pressed || disabled) && styles.faded,
      ]}
    >
      <Text style={[styles.label, isFilled && styles.filledLabel]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: 44,
    minWidth: 44,
    paddingHorizontal: 14,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  faded: { opacity: 0.5 },
  label: { fontSize: 16, fontWeight: '600', color: colors.accent },
  filledLabel: { color: '#FFFFFF' },
});
