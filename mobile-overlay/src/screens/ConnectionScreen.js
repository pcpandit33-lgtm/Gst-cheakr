import React, { useEffect, useState } from "react";
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator } from "react-native";
import { api } from "../services/api";
export default function ConnectionScreen() {
  const [url, setUrl] = useState(api.getBaseUrl());
  const [key, setKey] = useState("");
  const [status, setStatus] = useState("Not tested");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.init().then(() => { setUrl(api.getBaseUrl()); setKey(api.getApiKey()); }); }, []);
  async function saveAndTest() {
    setBusy(true); setStatus("Saving and checking...");
    try {
      const saved = await api.setBaseUrl(url);
      await api.setApiKey(key);
      const { data } = await api.authCheck();
      setStatus(data?.ok ? "Backend connected. Ab Companies tab me refresh karein." : "Server replied, health check failed");
      setUrl(saved);
    } catch (e) { setStatus("Connection failed: " + (e.response?.data?.error || e.message)); }
    finally { setBusy(false); }
  }
  return <View style={styles.container}>
    <Text style={styles.heading}>PC / Backend Connection</Text>
    <Text style={styles.help}>PC par Pandit Ji backend chalaayein. Phone aur PC ek hi Wi-Fi par hone chahiye. PC ka local IP yahan likhein.</Text>
    <Text style={styles.label}>Backend URL</Text>
    <TextInput value={url} onChangeText={setUrl} autoCapitalize="none" autoCorrect={false} keyboardType="url" placeholder="http://192.168.1.10:4000" style={styles.input}/>
    <Text style={styles.label}>Access password / API key</Text>
    <TextInput value={key} onChangeText={setKey} autoCapitalize="none" autoCorrect={false} secureTextEntry placeholder="Backend .env ka API_KEY" style={styles.input}/>
    <TouchableOpacity onPress={saveAndTest} disabled={busy} style={styles.button}>
      {busy ? <ActivityIndicator color="#fff"/> : <Text style={styles.buttonText}>Save & Test Connection</Text>}
    </TouchableOpacity>
    <Text style={styles.status}>{status}</Text>
    <Text style={styles.note}>Backend ko public internet par expose na karein. API key ke saath bhi sirf trusted local network par use karein.</Text>
  </View>;
}
const styles = StyleSheet.create({
  container:{flex:1,backgroundColor:"#f7f7f8",padding:18}, heading:{fontSize:21,fontWeight:"700",marginBottom:12,color:"#111827"},
  help:{fontSize:14,lineHeight:21,color:"#4b5563",marginBottom:20}, label:{fontWeight:"600",marginBottom:7,marginTop:10,color:"#374151"},
  input:{backgroundColor:"#fff",borderWidth:1,borderColor:"#d1d5db",borderRadius:10,padding:13,fontSize:16},
  button:{backgroundColor:"#1d4ed8",padding:14,borderRadius:10,alignItems:"center",marginTop:14}, buttonText:{color:"#fff",fontWeight:"700"},
  status:{marginTop:18,fontWeight:"600",color:"#111827"}, note:{marginTop:28,color:"#9a3412",lineHeight:20}
});
