import React, { useEffect, useState } from "react";
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator, ScrollView } from "react-native";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { api } from "../services/api";

const PROFILE_KEY = "panditji.connectionProfiles";
const modes = [
  { id: "cloud", title: "Cloud Server", detail: "HTTPS hosted server" },
  { id: "wifi", title: "PC on same Wi-Fi", detail: "Tally running on your office/home PC" },
  { id: "remote", title: "Remote PC", detail: "Use a secure VPN / tunnel URL" },
  { id: "hosted", title: "Hosted Tally / VPS", detail: "Tally on a remote Windows computer" },
  { id: "manual", title: "Manual connection", detail: "Enter your own server details" }
];

export default function ConnectionScreen() {
  const [mode, setMode] = useState("wifi");
  const [url, setUrl] = useState(api.getBaseUrl());
  const [key, setKey] = useState("");
  const [tallyHost, setTallyHost] = useState("127.0.0.1");
  const [tallyPort, setTallyPort] = useState("9000");
  const [account, setAccount] = useState("");
  const [status, setStatus] = useState("Not connected");
  const [busy, setBusy] = useState(false);
  const [backup, setBackup] = useState("Cloud backup is not configured");

  useEffect(() => {
    (async () => {
      await api.init();
      setUrl(api.getBaseUrl());
      setKey(api.getApiKey());
      try {
        const saved = JSON.parse((await AsyncStorage.getItem(PROFILE_KEY)) || "{}");
        setMode(saved.mode || "wifi");
        setTallyHost(saved.tallyHost || "127.0.0.1");
        setTallyPort(saved.tallyPort || "9000");
        setAccount(saved.account || "");
        setBackup(saved.backup || "Cloud backup is not configured");
      } catch (_) {}
    })();
  }, []);

  async function saveSettings() {
    setBusy(true);
    setStatus("Saving connection settings...");
    try {
      const savedUrl = await api.setBaseUrl(url);
      await api.setApiKey(key);
      const profile = { mode, tallyHost: tallyHost.trim(), tallyPort: tallyPort.trim(), account: account.trim(), backup };
      await AsyncStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
      setUrl(savedUrl);
      setStatus("Settings saved on this phone. Tap Test Connection to verify the server.");
    } catch (e) {
      setStatus("Could not save: " + e.message);
    } finally { setBusy(false); }
  }

  async function testConnection() {
    setBusy(true);
    setStatus("Testing server login...");
    try {
      await api.setBaseUrl(url);
      await api.setApiKey(key);
      const { data } = await api.authCheck();
      setStatus(data?.ok ? "Server login successful. Backend is reachable." : "Server replied, but login was not confirmed.");
    } catch (e) {
      setStatus("Connection failed: " + (e.response?.data?.error || e.message));
    } finally { setBusy(false); }
  }

  const field = (label, value, change, placeholder, secure = false) => (
    <View><Text style={styles.label}>{label}</Text><TextInput value={value} onChangeText={change} placeholder={placeholder} secureTextEntry={secure} autoCapitalize="none" autoCorrect={false} style={styles.input}/></View>
  );

  return <ScrollView style={styles.container} contentContainerStyle={styles.content}>
    <Text style={styles.heading}>Pandit Ji • Connections</Text>
    <Text style={styles.help}>Choose how this phone will reach the Pandit Ji backend. The same backend can connect to Tally running on your PC or on a hosted Windows PC.</Text>
    <Text style={styles.section}>1. Connection type</Text>
    {modes.map(item => <TouchableOpacity key={item.id} onPress={() => setMode(item.id)} style={[styles.mode, mode === item.id && styles.modeSelected]}>
      <View style={styles.modeRow}><Text style={styles.modeTitle}>{item.title}</Text><Text style={styles.radio}>{mode === item.id ? "●" : "○"}</Text></View>
      <Text style={styles.modeDetail}>{item.detail}</Text>
    </TouchableOpacity>)}
    <Text style={styles.section}>2. Cloud / backend access</Text>
    {field("Server URL (HTTPS recommended)", url, setUrl, "https://your-domain.example")}
    {field("Access key / password", key, setKey, "Your server access key", true)}
    {field("Account / workspace (optional)", account, setAccount, "Company or workspace name")}
    <Text style={styles.section}>3. Tally connection on the PC</Text>
    {field("Tally PC host / IP", tallyHost, setTallyHost, "192.168.1.20")}
    {field("Tally HTTP port", tallyPort, setTallyPort, "9000")}
    <Text style={styles.note}>For same-Wi-Fi mode, enter the PC backend URL above and keep Tally enabled on that PC. For remote mode, use a private VPN or authenticated HTTPS tunnel. Do not expose Tally port 9000 directly to the public internet.</Text>
    <Text style={styles.section}>4. Sync and backup</Text>
    <Text style={styles.backup}>{backup}</Text>
    <Text style={styles.note}>Cloud sync and automatic backup require a deployed server with storage and backup jobs. These settings do not create a cloud server by themselves.</Text>
    <TouchableOpacity disabled={busy} onPress={saveSettings} style={styles.button}>{busy ? <ActivityIndicator color="#fff"/> : <Text style={styles.buttonText}>Save Connection Settings</Text>}</TouchableOpacity>
    <TouchableOpacity disabled={busy} onPress={testConnection} style={styles.secondary}>{busy ? <ActivityIndicator/> : <Text style={styles.secondaryText}>Test Server Login</Text>}</TouchableOpacity>
    <Text style={styles.status}>{status}</Text>
  </ScrollView>;
}
const styles = StyleSheet.create({
  container:{flex:1,backgroundColor:"#f5f7fb"},content:{padding:16,paddingBottom:32},heading:{fontSize:23,fontWeight:"800",color:"#10234a",marginBottom:8},
  help:{fontSize:14,lineHeight:21,color:"#526078",marginBottom:14},section:{fontSize:17,fontWeight:"800",color:"#16346b",marginTop:18,marginBottom:9},
  mode:{backgroundColor:"#fff",borderWidth:1,borderColor:"#d9e1ef",borderRadius:12,padding:12,marginBottom:8},modeSelected:{borderColor:"#1d4ed8",backgroundColor:"#eef4ff"},
  modeRow:{flexDirection:"row",justifyContent:"space-between"},modeTitle:{fontWeight:"700",fontSize:15,color:"#172554"},radio:{fontSize:18,color:"#1d4ed8"},modeDetail:{fontSize:12,color:"#64748b",marginTop:3},
  label:{fontWeight:"700",marginTop:9,marginBottom:6,color:"#334155"},input:{backgroundColor:"#fff",borderWidth:1,borderColor:"#cbd5e1",borderRadius:10,padding:12,fontSize:15,color:"#111827"},
  note:{fontSize:12,lineHeight:18,color:"#9a3412",marginTop:9},backup:{backgroundColor:"#fff",padding:12,borderRadius:10,color:"#475569"},
  button:{backgroundColor:"#1d4ed8",padding:14,borderRadius:11,alignItems:"center",marginTop:18},buttonText:{color:"#fff",fontWeight:"800"},
  secondary:{borderWidth:1,borderColor:"#1d4ed8",padding:13,borderRadius:11,alignItems:"center",marginTop:9},secondaryText:{color:"#1d4ed8",fontWeight:"800"},
  status:{marginTop:14,fontWeight:"700",color:"#172554",lineHeight:20}
});