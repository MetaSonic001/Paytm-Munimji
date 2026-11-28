import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';
import React from 'react';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { tr } from '../../lib/i18n';
import { useStore } from '../../lib/store';
import { C } from '../../lib/theme';

export default function TabsLayout() {
  const insets = useSafeAreaInsets();
  const { lang } = useStore();
  const icon = (on: any, off: any) => ({ focused, color, size }: { focused: boolean; color: any; size: number }) =>
    <Ionicons name={focused ? on : off} color={color} size={size - 2} />;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: C.navy,
        tabBarInactiveTintColor: '#8A99AD',
        tabBarStyle: { height: 68 + insets.bottom, paddingTop: 6, paddingBottom: 10 + insets.bottom, borderTopColor: C.border, backgroundColor: C.white },
        tabBarLabelStyle: { fontSize: 11, fontWeight: '700', lineHeight: 14 },
      }}>
      <Tabs.Screen name="index" options={{ title: tr(lang, 'tab_home'), tabBarIcon: icon('home', 'home-outline') }} />
      <Tabs.Screen name="munimji" options={{ title: tr(lang, 'tab_munimji'), tabBarIcon: icon('pulse', 'pulse-outline') }} />
      <Tabs.Screen name="hisaab" options={{ title: tr(lang, 'tab_hisaab'), tabBarIcon: icon('bar-chart', 'bar-chart-outline') }} />
      <Tabs.Screen name="udhaar" options={{ title: tr(lang, 'tab_udhaar'), tabBarIcon: icon('book', 'book-outline') }} />
      <Tabs.Screen name="bolo" options={{ title: tr(lang, 'tab_bolo'), tabBarIcon: icon('mic', 'mic-outline') }} />
    </Tabs>
  );
}
