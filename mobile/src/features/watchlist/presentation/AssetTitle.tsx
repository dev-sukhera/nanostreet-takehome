import { StyleSheet, Text, View } from 'react-native';

import type { AssetType } from '../business/models';
import { colors } from './theme';

const LABELS: Record<AssetType, string> = { stock: 'Stock', crypto: 'Crypto' };

type Props = { symbol: string; name: string; assetType: AssetType };

/** Symbol, type and name together, because ETH alone could be two assets. */
export function AssetTitle({ symbol, name, assetType }: Props) {
  return (
    <>
      <View style={styles.line}>
        <Text style={styles.symbol}>{symbol}</Text>
        <Text style={[styles.badge, assetType === 'crypto' && styles.cryptoBadge]}>
          {LABELS[assetType]}
        </Text>
      </View>
      <Text style={styles.name} numberOfLines={2}>
        {name}
      </Text>
    </>
  );
}

const styles = StyleSheet.create({
  line: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 6 },
  symbol: { fontSize: 17, fontWeight: '700', color: colors.text, flexShrink: 1 },
  badge: {
    fontSize: 12,
    fontWeight: '600',
    color: colors.accent,
    backgroundColor: '#E7EEFB',
    borderRadius: 4,
    paddingHorizontal: 6,
    paddingVertical: 2,
    overflow: 'hidden',
  },
  cryptoBadge: { color: '#6A2BA8', backgroundColor: '#F1E8FA' },
  name: { fontSize: 14, color: colors.muted },
});
