import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';
import React from 'react';
import { C } from '../../lib/theme';

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: C.navy,
        tabBarInactiveTintColor: '#8A99AD',
        tabBarStyle: { height: 64, paddingTop: 6, paddingBottom: 8, borderTopColor: C.border },
        tabBarLabelStyle: { fontSize: 11, fontWeight: '700' },
      }}>
      <Tabs.Screen name="index" options={{ title: 'Home', tabBarIcon: ({ color, size }) => <Ionicons name="home" color={color as string} size={size} /> }} />
      <Tabs.Screen name="munimji" options={{ title: 'Munimji', tabBarIcon: ({ color, size }) => <Ionicons name="analytics" color={color as string} size={size} /> }} />
      <Tabs.Screen name="udhaar" options={{ title: 'Udhaar', tabBarIcon: ({ color, size }) => <Ionicons name="book" color={color as string} size={size} /> }} />
      <Tabs.Screen name="bolo" options={{ title: 'Bolo', tabBarIcon: ({ color, size }) => <Ionicons name="mic" color={color as string} size={size} /> }} />
    </Tabs>
  );
}
