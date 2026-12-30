import { useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import type { Watchlist } from '../business/models';
import {
  useCreateWatchlist,
  useDeleteWatchlist,
  useWatchlists,
} from '../business/useWatchlists';
import { Button } from './Button';
import { EmptyView, ErrorNote, ErrorView, LoadingView } from './StateViews';
import { colors } from './theme';

export function WatchlistListScreen({ onOpen }: { onOpen: (watchlist: Watchlist) => void }) {
  const { state, refresh, isRefreshing } = useWatchlists();

  switch (state.kind) {
    case 'loading':
      return <LoadingView label="Loading your watchlists…" />;
    case 'error':
      return (
        <ErrorView
          title="Your watchlists could not be loaded"
          message={state.message}
          onRetry={refresh}
        />
      );
    case 'empty':
    case 'ready':
      return (
        <View style={styles.screen}>
          <CreateForm />
          {state.refreshError && (
            <ErrorNote message={`This list may be out of date. ${state.refreshError}`} />
          )}
          <FlatList
            data={state.data}
            keyExtractor={(watchlist) => String(watchlist.id)}
            renderItem={({ item }) => <Row watchlist={item} onOpen={() => onOpen(item)} />}
            ListEmptyComponent={
              <EmptyView
                title="No watchlists yet"
                detail="Name your first one above to start following prices."
              />
            }
            contentContainerStyle={styles.list}
            refreshing={isRefreshing}
            onRefresh={refresh}
            keyboardShouldPersistTaps="handled"
          />
        </View>
      );
  }
}

function CreateForm() {
  const [name, setName] = useState('');
  const create = useCreateWatchlist();
  const trimmed = name.trim();
  const canSubmit = trimmed !== '' && !create.isPending;

  const submit = () => {
    // The text is only cleared on success, so a failure never loses it.
    if (canSubmit) create.mutate(trimmed, { onSuccess: () => setName('') });
  };

  return (
    <View style={styles.form}>
      <View style={styles.formRow}>
        <TextInput
          style={styles.input}
          value={name}
          onChangeText={setName}
          onSubmitEditing={submit}
          placeholder="New watchlist name"
          placeholderTextColor={colors.muted}
          accessibilityLabel="New watchlist name"
          maxLength={60}
          returnKeyType="done"
        />
        <Button label="Create" tone="primary" onPress={submit} disabled={!canSubmit} />
      </View>
      {create.error && <ErrorNote message={create.error.message} />}
    </View>
  );
}

function Row({ watchlist, onOpen }: { watchlist: Watchlist; onOpen: () => void }) {
  // Confirmed inside the row, because Alert.alert does nothing in a browser.
  const [isConfirming, setIsConfirming] = useState(false);
  const remove = useDeleteWatchlist();

  if (isConfirming) {
    return (
      <View style={styles.row}>
        <View style={styles.rowContent}>
          <Text style={styles.name}>Delete “{watchlist.name}”?</Text>
          {remove.error && <ErrorNote message={remove.error.message} />}
        </View>
        <Button label="Cancel" onPress={() => setIsConfirming(false)} />
        <Button
          label="Delete"
          accessibilityLabel={`Confirm deleting ${watchlist.name}`}
          tone="danger"
          disabled={remove.isPending}
          onPress={() => remove.mutate(watchlist.id)}
        />
      </View>
    );
  }
  return (
    <View style={styles.row}>
      <Pressable
        role="button"
        accessibilityLabel={`Open ${watchlist.name}`}
        style={styles.rowContent}
        onPress={onOpen}
      >
        <Text style={styles.name}>{watchlist.name}</Text>
      </Pressable>
      <Button
        label="Delete"
        accessibilityLabel={`Delete ${watchlist.name}`}
        onPress={() => {
          remove.reset();
          setIsConfirming(true);
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: 16, gap: 12, width: '100%', maxWidth: 640, alignSelf: 'center' },
  form: { gap: 8 },
  formRow: { flexDirection: 'row', gap: 8 },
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
  list: { flexGrow: 1, gap: 8 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: colors.surface,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border,
    paddingRight: 6,
  },
  rowContent: { flex: 1, minWidth: 0, padding: 16, gap: 8 },
  name: { fontSize: 17, fontWeight: '600', color: colors.text },
});
