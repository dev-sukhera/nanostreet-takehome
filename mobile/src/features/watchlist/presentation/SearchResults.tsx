import { FlatList, StyleSheet, Text, View } from 'react-native';

import type { SearchResult } from '../business/models';
import { useSearch } from '../business/useSearch';
import { useAddItem } from '../business/useWatchlist';
import { AssetTitle } from './AssetTitle';
import { Button } from './Button';
import {
  EmptyView,
  ErrorNote,
  ErrorView,
  LoadingView,
  PartialDataNote,
} from './StateViews';
import { colors } from './theme';

type Props = { text: string; watchlistId: number; addedAssetIds: Set<string> };

export function SearchResults({ text, watchlistId, addedAssetIds }: Props) {
  const { state, retry } = useSearch(text);

  if (state.kind === 'loading') return <LoadingView label="Searching…" />;
  if (state.kind === 'error') {
    return <ErrorView title="Search failed" message={state.message} onRetry={retry} />;
  }

  const { results, problems } = state.data;
  if (results.length === 0 && problems.length > 0) {
    // Not "no matches": we could not look everywhere.
    return (
      <ErrorView title="Search is incomplete" message={problems.join(' ')} onRetry={retry} />
    );
  }
  return (
    <View style={styles.panel}>
      {problems.length > 0 && (
        <PartialDataNote message={`Some results may be missing. ${problems.join(' ')}`} />
      )}
      <FlatList
        data={results}
        keyExtractor={(result) => result.assetId}
        renderItem={({ item }) => (
          <ResultRow
            result={item}
            watchlistId={watchlistId}
            isAdded={addedAssetIds.has(item.assetId)}
          />
        )}
        ListEmptyComponent={
          <EmptyView title="No matches" detail="Try a symbol like BRK.B, or a name." />
        }
        contentContainerStyle={styles.list}
        keyboardShouldPersistTaps="handled"
      />
    </View>
  );
}

function ResultRow({
  result,
  watchlistId,
  isAdded,
}: {
  result: SearchResult;
  watchlistId: number;
  isAdded: boolean;
}) {
  const add = useAddItem(watchlistId);
  return (
    <View style={styles.row}>
      <View style={styles.columns}>
        <View style={styles.asset}>
          <AssetTitle symbol={result.symbol} name={result.name} assetType={result.assetType} />
          <Text style={styles.detail}>{result.detail}</Text>
        </View>
        {isAdded ? (
          <Text style={styles.added}>Added</Text>
        ) : (
          <Button
            label={add.isPending ? 'Adding…' : 'Add'}
            accessibilityLabel={`Add ${result.name} (${result.assetId})`}
            tone="primary"
            disabled={add.isPending}
            onPress={() => add.mutate(result.assetId)}
          />
        )}
      </View>
      {add.error && !isAdded && <ErrorNote message={add.error.message} />}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: { flex: 1, gap: 12 },
  list: { flexGrow: 1, gap: 8 },
  row: {
    backgroundColor: colors.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 14,
    gap: 8,
  },
  columns: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  asset: { flex: 1, minWidth: 0, gap: 2 },
  detail: { fontSize: 13, color: colors.muted },
  added: { fontSize: 15, fontWeight: '600', color: colors.up, paddingHorizontal: 10 },
});
