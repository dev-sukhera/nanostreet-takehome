import { useState } from 'react';
import { FlatList, StyleSheet, Text, TextInput, View } from 'react-native';

import {
  arrangeItems,
  moveItem,
  type SortMode,
  summarizeProblems,
} from '../business/arrangeItems';
import type { WatchlistDetail } from '../business/models';
import { useReorderItems, useWatchlist } from '../business/useWatchlist';
import { Button } from './Button';
import { ItemRow } from './ItemRow';
import { SearchResults } from './SearchResults';
import {
  EmptyView,
  ErrorNote,
  ErrorView,
  LoadingView,
  PartialDataNote,
} from './StateViews';
import { colors } from './theme';

export function WatchlistDetailScreen({ watchlistId }: { watchlistId: number }) {
  const { state, refresh, isRefreshing } = useWatchlist(watchlistId);
  const [searchText, setSearchText] = useState('');

  if (state.kind === 'loading') return <LoadingView label="Loading prices…" />;
  if (state.kind === 'error') {
    return (
      <ErrorView
        title="This watchlist could not be loaded"
        message={state.message}
        onRetry={refresh}
      />
    );
  }

  const watchlist = state.data;
  const isSearching = searchText.trim() !== '';
  return (
    <View style={styles.screen}>
      <Text role="heading" style={styles.title}>
        {watchlist.name}
      </Text>
      <View style={styles.searchRow}>
        <TextInput
          style={styles.input}
          value={searchText}
          onChangeText={setSearchText}
          placeholder="Add a stock or coin"
          placeholderTextColor={colors.muted}
          accessibilityLabel="Search for a stock or coin to add"
          autoCapitalize="none"
          autoCorrect={false}
          maxLength={100}
        />
        {isSearching && <Button label="Done" onPress={() => setSearchText('')} />}
      </View>
      {state.refreshError && (
        <ErrorNote message={`These prices may be out of date. ${state.refreshError}`} />
      )}
      {isSearching ? (
        <SearchResults
          text={searchText}
          watchlistId={watchlistId}
          addedAssetIds={new Set(watchlist.items.map((item) => item.assetId))}
        />
      ) : state.kind === 'empty' ? (
        <EmptyView
          title="Nothing here yet"
          detail="Search above to add your first stock or coin."
        />
      ) : (
        <Items watchlist={watchlist} onRefresh={refresh} isRefreshing={isRefreshing} />
      )}
    </View>
  );
}

function Items({
  watchlist,
  onRefresh,
  isRefreshing,
}: {
  watchlist: WatchlistDetail;
  onRefresh: () => void;
  isRefreshing: boolean;
}) {
  const [sortMode, setSortMode] = useState<SortMode>('saved');
  const [isEditing, setIsEditing] = useState(false);
  const reorder = useReorderItems(watchlist.id);
  const saved = watchlist.items;
  const problems = summarizeProblems(saved);
  // Moving an item by one place only means something in the saved order.
  const canReorder = sortMode === 'saved';
  const move = (itemId: number, step: -1 | 1) =>
    reorder.mutate(moveItem(saved, itemId, step));
  const refresh = () => {
    reorder.reset(); // a message about an earlier move no longer applies
    onRefresh();
  };

  return (
    <View style={styles.items}>
      <View style={styles.toolbar}>
        <View role="radiogroup" accessibilityLabel="Sort by" style={styles.sort}>
          <SortOption
            label="My order"
            isSelected={sortMode === 'saved'}
            onPress={() => setSortMode('saved')}
          />
          <SortOption
            label="Daily change"
            isSelected={sortMode === 'change'}
            onPress={() => setSortMode('change')}
          />
        </View>
        <Button label={isEditing ? 'Done' : 'Edit'} onPress={() => setIsEditing(!isEditing)} />
        <Button
          label="↻"
          accessibilityLabel="Refresh prices"
          disabled={isRefreshing}
          onPress={refresh}
        />
      </View>
      {problems && <PartialDataNote message={problems} />}
      {reorder.error && <ErrorNote message={reorder.error.message} />}
      {isEditing && !canReorder && (
        <Text style={styles.hint}>Switch to “My order” to move items.</Text>
      )}
      <FlatList
        data={arrangeItems(saved, sortMode)}
        keyExtractor={(item) => String(item.id)}
        renderItem={({ item, index }) => (
          <ItemRow
            watchlistId={watchlist.id}
            item={item}
            isEditing={isEditing}
            canReorder={canReorder}
            onMoveUp={index > 0 ? () => move(item.id, -1) : undefined}
            onMoveDown={index < saved.length - 1 ? () => move(item.id, 1) : undefined}
          />
        )}
        contentContainerStyle={styles.list}
        refreshing={isRefreshing}
        onRefresh={refresh}
      />
    </View>
  );
}

function SortOption({
  label,
  isSelected,
  onPress,
}: {
  label: string;
  isSelected: boolean;
  onPress: () => void;
}) {
  return (
    <Text
      role="radio"
      aria-checked={isSelected}
      accessibilityLabel={label}
      onPress={onPress}
      style={[styles.sortOption, isSelected && styles.sortOptionSelected]}
    >
      {label}
    </Text>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, gap: 12, width: '100%', maxWidth: 640, alignSelf: 'center' },
  title: { fontSize: 22, fontWeight: '700', color: colors.text },
  searchRow: { flexDirection: 'row', gap: 4 },
  input: {
    flex: 1,
    minWidth: 0,
    minHeight: 44,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    paddingHorizontal: 12,
    fontSize: 16,
    color: colors.text,
    backgroundColor: colors.surface,
  },
  items: { flex: 1, gap: 12 },
  toolbar: { flexDirection: 'row', alignItems: 'center' },
  sort: {
    flexDirection: 'row',
    marginRight: 'auto',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: colors.border,
    overflow: 'hidden',
  },
  sortOption: {
    paddingHorizontal: 12,
    paddingVertical: 12,
    fontSize: 15,
    color: colors.text,
    backgroundColor: colors.surface,
  },
  sortOptionSelected: { backgroundColor: colors.accent, color: '#FFFFFF', fontWeight: '600' },
  hint: { fontSize: 14, color: colors.muted },
  list: { flexGrow: 1, gap: 8, paddingBottom: 16 },
});
