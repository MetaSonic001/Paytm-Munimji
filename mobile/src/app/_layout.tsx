import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import React from 'react';
import { View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { StoreProvider, useStore } from '../lib/store';
import { C } from '../lib/theme';
import { Toast } from '../ui/kit';
import { NarrationHost } from '../ui/Suniye';

function ToastHost() {
  const { toast } = useStore();
  return toast ? <Toast title={toast.title} body={toast.body} tone={toast.tone} /> : null;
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
          </Stack>
          <NarrationHost />
          <ToastHost />
        </View>
      </StoreProvider>
    </SafeAreaProvider>
  );
}
