import React, { useEffect, useState } from "react";
import { SafeAreaView, StyleSheet } from "react-native";
import { NavigationContainer } from "@react-navigation/native";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import CompanyListScreen from "./src/screens/CompanyListScreen";
import DashboardScreen from "./src/screens/DashboardScreen";
import ChatScreen from "./src/screens/ChatScreen";
import GstGuideScreen from "./src/screens/GstGuideScreen";
import ConnectionScreen from "./src/screens/ConnectionScreen";
import { api } from "./src/services/api";

const Tab = createBottomTabNavigator();

export default function App() {
  const [company, setCompany] = useState(null);
  useEffect(() => { api.init(); }, []);
  const companyDataContext = { company };
  return (
    <SafeAreaView style={styles.safe}>
      <NavigationContainer>
        <Tab.Navigator screenOptions={{ headerTitleAlign: "center" }}>
          <Tab.Screen name="Companies">{() => <CompanyListScreen onSelect={setCompany} />}</Tab.Screen>
          <Tab.Screen name="Dashboard">{() => <DashboardScreen company={company} />}</Tab.Screen>
          <Tab.Screen name="AI Chat">{() => <ChatScreen companyDataContext={companyDataContext} />}</Tab.Screen>
          <Tab.Screen name="GST Guide" component={GstGuideScreen} />
          <Tab.Screen name="Connection" component={ConnectionScreen} />
        </Tab.Navigator>
      </NavigationContainer>
    </SafeAreaView>
  );
}
const styles = StyleSheet.create({ safe: { flex: 1, backgroundColor: "#fff" } });
