import {
  DefaultTheme,
  type LinkingOptions,
  NavigationContainer,
} from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StatusBar } from 'expo-status-bar';

import { colors } from './src/features/watchlist/presentation/theme';
import { WatchlistDetailScreen } from './src/features/watchlist/presentation/WatchlistDetailScreen';
import { WatchlistListScreen } from './src/features/watchlist/presentation/WatchlistListScreen';

type Screens = {
  Watchlists: undefined;
  Watchlist: { watchlistId: number; name?: string };
};

const Stack = createNativeStackNavigator<Screens>();

const queryClient = new QueryClient({
  defaultOptions: {
    // Show failures right away with a retry button. `always` matters because by
    // default a device that thinks it is offline shows "loading" forever.
    queries: { retry: false, networkMode: 'always' },
    mutations: { retry: false, networkMode: 'always' },
  },
});

// Gives each watchlist its own address, so reloading the browser stays on it.
const linking: LinkingOptions<Screens> = {
  prefixes: [],
  config: {
    // Puts the list underneath, so there is a way back after a reload.
    initialRouteName: 'Watchlists',
    screens: {
      Watchlists: '',
      Watchlist: { path: 'watchlists/:watchlistId', parse: { watchlistId: Number } },
    },
  },
};

const theme = {
  ...DefaultTheme,
  colors: { ...DefaultTheme.colors, background: colors.background, primary: colors.accent },
};

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <NavigationContainer linking={linking} theme={theme}>
        <Stack.Navigator>
          <Stack.Screen name="Watchlists">
            {({ navigation }) => (
              <WatchlistListScreen
                onOpen={({ id, name }) =>
                  navigation.navigate('Watchlist', { watchlistId: id, name })
                }
              />
            )}
          </Stack.Screen>
          <Stack.Screen
            name="Watchlist"
            options={({ route }) => ({ title: route.params.name ?? 'Watchlist' })}
          >
            {({ route }) => <WatchlistDetailScreen watchlistId={route.params.watchlistId} />}
          </Stack.Screen>
        </Stack.Navigator>
      </NavigationContainer>
      <StatusBar style="auto" />
    </QueryClientProvider>
  );
}
