import { router, Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import React from 'react';
import { View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { useEvents } from '../lib/api';
import { StoreProvider, useStore } from '../lib/store';
import { C } from '../lib/theme';
import { Toast } from '../ui/kit';
import { NarrationHost } from '../ui/Suniye';

function ToastHost() {
  const { toast } = useStore();
  return toast ? <Toast title={toast.title} body={toast.body} tone={toast.tone} /> : null;
}

// Munimji calling Rahul on this phone: any merchant call placed on the 'phone' channel rings here (full-screen).
const rung = new Set<number>();
function CallWatcher() {
  useEvents((e) => {
    const c = e.type === 'call_update' ? e.payload?.call : null;
    if (c && c.channel === 'phone' && c.party_type === 'merchant' && c.direction === 'outgoing' && c.status === 'scheduled' && !rung.has(c.id)) {
      const due = c.scheduled_for ? new Date(c.scheduled_for).getTime() - Date.now() : 0;
      if (due > 90 * 1000) return;     // a callback for later: it rings when the presenter rings it from /calls
      rung.add(c.id);
      router.push({ pathname: '/call', params: { id: String(c.id), reason: c.reason?.split(':')[0] || 'Munimji' } });
    }
  });
  return null;
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <StoreProvider>
        <View style={{ flex: 1, backgroundColor: C.bg }}>
          <StatusBar style="light" />
          <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: C.bg } }}>
            <Stack.Screen name="(tabs)" />
            <Stack.Screen name="onboard" options={{ presentation: 'modal' }} />
            <Stack.Screen name="scan" options={{ presentation: 'modal' }} />
            <Stack.Screen name="privacy" options={{ presentation: 'modal' }} />
            <Stack.Screen name="salah" options={{ presentation: 'modal' }} />
            <Stack.Screen name="call" options={{ presentation: 'fullScreenModal', gestureEnabled: false }} />
          </Stack>
          <CallWatcher />
          <NarrationHost />
          <ToastHost />
        </View>
      </StoreProvider>
    </SafeAreaProvider>
  );
}
