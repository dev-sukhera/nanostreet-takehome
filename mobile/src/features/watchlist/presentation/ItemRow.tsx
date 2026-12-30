import { StyleSheet, Text, View } from 'react-native';

import type { WatchlistItem } from '../business/models';
import { useRemoveItem } from '../business/useWatchlist';
import { AssetTitle } from './AssetTitle';
import { Button } from './Button';
import { formatChange, formatDay, formatMoment, formatPrice } from './format';
import { ErrorNote } from './StateViews';
import { colors } from './theme';

const CHANGE_COLORS = { up: colors.up, down: colors.danger, flat: colors.muted };

type Props = {
  watchlistId: number;
  item: WatchlistItem;
  isEditing: boolean;
  /** Undefined when the item cannot move that way. */
  onMoveUp?: () => void;
  onMoveDown?: () => void;
  canReorder: boolean;
};

export function ItemRow({
  watchlistId,
  item,
  isEditing,
  onMoveUp,
  onMoveDown,
  canReorder,
}: Props) {
  const remove = useRemoveItem(watchlistId);
  // Both parts: BRK.A and BRK.B share a name, and the two ETHs share a symbol.
  const spokenName = `${item.symbol}, ${item.name}`;
  return (
    <View style={styles.row}>
      <View style={styles.columns}>
        <View style={styles.asset}>
          <AssetTitle symbol={item.symbol} name={item.name} assetType={item.assetType} />
        </View>
        <Price item={item} />
      </View>
      <Text style={styles.dates}>{describeDates(item)}</Text>
      {item.problem && <Text style={styles.problem}>{item.problem}</Text>}
      {isEditing && (
        <View style={styles.actions}>
          {canReorder && (
            <>
              <Button
                label="↑"
                accessibilityLabel={`Move ${spokenName} up`}
                disabled={!onMoveUp}
                onPress={() => onMoveUp?.()}
              />
              <Button
                label="↓"
                accessibilityLabel={`Move ${spokenName} down`}
                disabled={!onMoveDown}
                onPress={() => onMoveDown?.()}
              />
            </>
          )}
          <Button
            label={remove.isPending ? 'Removing…' : 'Remove'}
            accessibilityLabel={`Remove ${spokenName}`}
            disabled={remove.isPending}
            onPress={() => remove.mutate(item.id)}
          />
        </View>
      )}
      {remove.error && <ErrorNote message={remove.error.message} />}
    </View>
  );
}

function Price({ item }: { item: WatchlistItem }) {
  const change = item.changePercent === null ? null : formatChange(item.changePercent);
  return (
    <View style={styles.price}>
      {item.latest ? (
        <Text style={styles.latest}>{formatPrice(item.latest.value, item.currency)}</Text>
      ) : (
        <Text style={styles.missing}>No price</Text>
      )}
      {change ? (
        <Text style={[styles.change, { color: CHANGE_COLORS[change.direction] }]}>
          {change.text}
        </Text>
      ) : (
        <Text style={styles.missing}>No daily change</Text>
      )}
    </View>
  );
}

/** What the change compares, so a gap of several days is visible. */
function describeDates({ assetType, latest, previous }: WatchlistItem): string {
  if (!latest) return '';
  if (assetType === 'crypto') {
    const now = latest.time ? formatMoment(latest.time) : formatDay(latest.date);
    return previous ? `${now} · vs 24 hours earlier` : now;
  }
  const day = formatDay(latest.date);
  return previous ? `${day} · vs close on ${formatDay(previous.date)}` : day;
}

const styles = StyleSheet.create({
  row: {
    backgroundColor: colors.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 14,
    gap: 6,
  },
  columns: { flexDirection: 'row', gap: 12 },
  asset: { flex: 1, minWidth: 0, gap: 2 },
  price: { alignItems: 'flex-end', flexShrink: 1, gap: 2 },
  latest: {
    fontSize: 17,
    fontWeight: '600',
    color: colors.text,
    fontVariant: ['tabular-nums'],
    textAlign: 'right',
  },
  change: { fontSize: 15, fontWeight: '600', fontVariant: ['tabular-nums'] },
  missing: { fontSize: 14, fontStyle: 'italic', color: colors.muted },
  dates: { fontSize: 13, color: colors.muted },
  problem: { fontSize: 13, color: colors.warning },
  actions: { flexDirection: 'row', justifyContent: 'flex-end', gap: 4 },
});
